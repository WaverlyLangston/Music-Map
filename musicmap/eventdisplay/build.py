"""Choose the best value of every display field for every event, score map fit, write the stage outputs.

  python -m musicmap.eventdisplay.build
"""
from __future__ import annotations

import json
from pathlib import Path
import math
import re
from collections import Counter, defaultdict

import numpy as np
import pandas as pd

from musicmap.eventdedupe.norm import canon_url, unwrap
from musicmap.eventdisplay import fit as FIT
from musicmap.eventdisplay import linkinfo as LI
from musicmap.eventdisplay import runs as RUNS
from musicmap.eventdisplay import signals as S
from musicmap.eventdisplay import title_rules as TR
from musicmap.eventdisplay.single_shows import promote, trim_set_times
from musicmap.events import price as PR
from musicmap.eventdisplay.common import AGGREGATORS, CURATED, MUSIC_ONLY, OUT, REVIEW, SELLERS, VENUE_SITE, WORK, con, trust
from musicmap.eventdisplay.text import (clean_title, clean_venue, fix_case, is_address, is_generic, key, similar, ENSEMBLE_RX)

FIELDS = ["name", "performers", "date", "start", "doors", "end", "venue_name", "room", "ticket_url", "info_url",
          "price", "age_policy", "status"]
DEFAULT_THR = {"name": 0.70, "performers": 0.70, "date": 0.90, "start": 0.95, "doors": 0.95, "end": 0.97,
               "venue_name": 0.70, "room": 0.70, "ticket_url": 0.70, "info_url": 0.70, "price": 0.80,
               "age_policy": 0.80, "status": 0.80, "performer_each": 0.60}
# measured start-time reliability (docs/events/2-dedupe/date-reliability.md, start within 30 min of the selling page)
TIME_REL = {"donyc": 0.96, "songkick": 0.95, "ohmyrockness": 0.92, "nycnoise": 0.96, "jambase": 0.97,
            "nycjazzrecord": 0.88, "salsavida": 0.9, "brooklynpaper_events": 0.9, "clubfreetime": 0.9,
            "allevents": 0.85, "amny_events": 0.88, "classicalvoice": 0.92}
SK_PLACEHOLDER = {"03:30", "06:00", "09:00", "12:00"}
INSTRUMENT_RX = re.compile(r"(and |& )?(piano|saxophone|sax|bass|drums|guitar|trumpet|violin|cello|vocals?|voice|"
                           r"percussion|organ|clarinet|flute|trombone|harp|viola|keys|electronics)", re.I)
EVENT_WORDS = re.compile(r"\b(jam|session|recital|show|concert|festival|holiday|anniversary|presents?|series|night|"
                         r"party|tour|cafe|happy hour|showcase|nyc|celebrat\w*|tribute|evening|matinee|brunch|"
                         r"spectacular|edition|experience|weekender|christmas|hanukkah|new year)\b|\d+/\d+|\bat\s",
                         re.I)
NOT_PERF_RX = re.compile(r"(@|\btickets?\b|^\W*$|^(tba|tbd|special guests?|more|guests?|friends|live music|music|"
                         r"jazz|blues|dj|djs|band|vinyl|open mic|jam session|jam|various artists|residents?|"
                         r"live band|house band|surprise guest|headliner|support|opener|free|"
                         r"all ages|21\+|18\+|doors|show|happy hour|brunch|party|nye|new year'?s eve)$)", re.I)


def thresholds() -> dict:
    p = REVIEW / "thresholds.json"
    t = dict(DEFAULT_THR)
    if p.exists():
        t.update(json.loads(p.read_text()))
    return t


def conf_from(top: float, rival: float = 0.0, k: float = 1.6) -> float:
    if top <= 0:
        return 0.0
    return (1 - math.exp(-k * top)) * (0.45 + 0.55 * top / (top + rival))


def hm(ts) -> str | None:
    if not isinstance(ts, str) or "T" not in ts:
        return None
    return ts[11:16]


def hhmm_min(s: str) -> int:
    return int(s[:2]) * 60 + int(s[3:5])


# ------------------------------------------------------------------ load ------
def load():
    c = con()
    obs = c.execute("""
      select l.event_id, l.role, o.event_obs_id obs_id, o.source, o.source_type, o.title, o.subtitle, o.date,
             o.start_local, o.doors_local, o.end_local, o.status_raw, o.price_min, o.price_max, o.free, o.price_text,
             o.age_policy, o.ticket_url, o.source_url, o.genre_raw, o.tags_raw, o.category_raw, o.music_evidence,
             o.dj_evidence, o.exclusion_signals, o.scope, o.borough, o.fetched_at, o.description_excerpt,
             o.organizer_name, o.extras, o.filter_tags, v.name_raw venue_raw, v.room_raw, v.website venue_web, v.city, v.lat, v.lon
      from lk l join o on o.event_obs_id = l.event_obs_id
      left join (select event_obs_id, any_value(name_raw) name_raw, any_value(room_raw) room_raw,
                        any_value(website) website, any_value(city) city, any_value(lat) lat,
                        any_value(lon) lon from ov group by 1) v on v.event_obs_id = o.event_obs_id
    """).df()
    # umbrella venue labels: DoNYC's "Smalls Jazz Club" covers three SmallsLIVE rooms; use the room its ticket page names
    from ..events.corrections import ticket_venue_map
    room = ticket_venue_map(dict(zip(obs.obs_id, obs.venue_raw)))
    sel = obs.obs_id.isin(room)
    global ROOM_FIX, UMBRELLA_LABELS
    UMBRELLA_LABELS = {key(clean_venue(v) or "") for v in obs.loc[sel, "venue_raw"].dropna()} - {""}
    ROOM_FIX = dict(zip(obs.loc[sel, "obs_id"], obs.loc[sel, "obs_id"].map(room)))
    obs.loc[sel, "venue_raw"] = obs.loc[sel, "obs_id"].map(room)
    obs.loc[sel, ["room_raw", "venue_web", "lat", "lon"]] = None
    perf = c.execute("""
      select k.event_obs_id obs_id, k.source, k.name_raw, k.performer_key, k.role, k.role_basis, k.link_basis,
             k.name_variants, k.link_evidence, p.billing_order, p.name_basis, p.performer_url_on_source purl
      from pk k left join op p on p.perf_obs_id = k.perf_obs_id""").df()
    ev = c.execute("select * from ev").df()
    vkeys = c.execute("select event_id, list(distinct value) ks from v_venue where field='venue_key' group by 1").df()
    dcon = c.execute("select * from dc").df()
    return ev, obs, perf, vkeys, dcon


def first_source(srcs, g) -> str | None:
    try:
        lst = json.loads(srcs) if isinstance(srcs, str) and srcs.startswith("[") else \
            [x for x in (srcs or "").split(",") if x]
    except json.JSONDecodeError:
        lst = []
    if lst:
        return lst[0]
    return g["source"].iloc[0] if len(g) else None


def checks_by_canon():
    ck = LI.load_checks()
    ck = ck.astype(object).where(pd.notna(ck), None)
    out = {r["canon"]: r for r in ck.to_dict("records")}
    LI.host_stats(out)          # LK4: how each host's pages read, for the pages that weren't read
    return out


# ------------------------------------------------------------------ fields ----
def short_own_title(t: str) -> str:
    """ES5b: the venue's own long title without its presenter and without the bill, which the performers line shows."""
    m = re.match(r"^.{2,80}?\bpresents?\s*:\s*(\S.{8,})$", t, re.I)
    if m:
        t = m.group(1)                          # "National Sawdust and New Sounds Live Present: Silkroad Up-Close featuring ..."
    parts = re.split(r"\s+[-–]\s+", t)
    if len(parts) >= 4:                         # "STANDARDS, REIMAGINED - DEVON GATES - Kevin Oliver Jr. - ... - Set and Session"
        return parts[0]
    head, _, rest = t.partition(": ")
    if len(head.split()) >= 3 and rest.count(",") + rest.count(" / ") >= 3:
        return head                             # "X's 75th Birthday Celebration: A, B / C & D / E"
    return t


def choose_name(g: pd.DataFrame, venues: list[str], ld_names: list[tuple[str, str]]):
    """g = member observations of one event. Returns record dict."""
    variants = defaultdict(lambda: {"srcs": set(), "obs": [], "spell": Counter()})
    others = " ".join(key(t) for t in g.loc[g["source"] != "songkick", "title"].dropna())
    for r in g.itertuples():
        ct = clean_title(r.title, venues)
        if not ct:
            continue
        k = key(ct)
        # Songkick titles are "Headliner @ Venue"; a headliner no other source mentions is noise (Mezzrow rows)
        if r.source == "songkick" and others and k not in others:
            continue
        v = variants[k]
        v["srcs"].add(r.source)
        v["obs"].append(r.obs_id)
        v["spell"][(ct, r.source)] += 1
    for nm, src in ld_names:
        ct = clean_title(nm, venues)
        if ct:
            v = variants[key(ct)]
            v["srcs"].add(src)
            v["obs"].append("fetch:" + src)
            v["spell"][(ct, src)] += 1
    if not variants:
        return None
    # near-exact merge (cleaned keys)
    keys = sorted(variants, key=lambda k: -len(variants[k]["srcs"]))
    groups: list[list[str]] = []
    for k in keys:
        for grp in groups:
            short, long_ = sorted((k, grp[0]), key=len)
            if (similar(k, grp[0]) >= 0.95 and abs(len(k) - len(grp[0])) <= max(4, 0.15 * len(grp[0]))) or \
                    (len(short) >= 6 and long_.startswith(short)):
                grp.append(k)
                break
        else:
            groups.append([k])

    def gsup(grp):
        srcs = set().union(*(variants[k]["srcs"] for k in grp))
        return sum(trust(s.replace("fetch:", "")) for s in srcs), srcs
    scored = sorted(((gsup(grp), grp) for grp in groups), key=lambda x: -x[0][0])
    (top, srcs), grp = scored[0]
    rival = scored[1][0][0] if len(scored) > 1 else 0.0
    # within-group containment rivals (one source has a longer title) are not rivals
    spells = Counter()
    for k in grp:
        for (sp, src), n in variants[k]["spell"].items():
            # prefer well-cased spellings from trusted sources
            q = trust(src) + (0.3 if sp != sp.upper() else 0) + 0.05 * n
            spells[sp] = max(spells[sp], q)
    # containment group: the shortest well-supported variant is the headline ("X Quartet" over "X Quartet with ...")
    kmin = min(grp, key=len)
    cand = {sp: q for sp, q in spells.items() if key(sp) == kmin} if len(grp) > 1 and not is_generic(
        max(spells, key=spells.get), venues) else {}
    if cand and not is_generic(max(cand, key=cand.get), venues):
        disp = max(cand, key=lambda s: (cand[s], -len(s)))
    else:
        disp = max(spells, key=lambda s: (spells[s], -len(s)))
    own = [sp for k in grp for (sp, src) in variants[k]["spell"] if src == "venue_site"]
    near = [sp for sp in own if sp != disp and abs(len(key(sp)) - len(key(disp))) <= 2 and similar(key(sp), key(disp)) >= 0.95]
    if near and disp not in own:            # a typing slip on a listing site never beats the venue's spelling
        disp = near[0]
    full = [sp for sp in spells if MEMORIAL_RX.match(sp)]
    if full:                                # never shorten "X Memorial Concert" to X
        disp = max(full, key=lambda s: spells[s])
    conf = conf_from(top, rival)
    reason = f"{len(srcs)} source(s) agree" + (f"; rival title support {rival:.2f}" if rival else "")
    if is_generic(disp, venues):
        conf *= 0.45
        reason += "; generic or venue-only title"
    whole = disp
    if len(disp) > 90:
        if "venue_site" in srcs:                # ES5b: length is a doubt about listing sites, not about the venue's own title
            disp = short_own_title(disp)
            reason += "; long title, the venue's own"
        else:
            conf *= 0.8
            reason += "; long title"
    obs_ids = [o for k in grp for o in variants[k]["obs"]]
    return dict(value=whole, display_value=disp, confidence=round(conf, 3), sources=sorted(srcs), obs_ids=obs_ids,
                method="fetch_confirmed" if any(o.startswith("fetch:") for o in obs_ids) and len(srcs) > 1 else "rule",
                reason=reason, alternatives_n=len(groups) - 1, agreement=round(top / (top + rival), 3),
                alternatives=[max(((sp, q) for k in g2 for (sp, _), q in variants[k]["spell"].items()),
                                  key=lambda x: x[1])[0] for _, g2 in scored[1:4]])


# ticket and billing text that a lineup split leaves behind ("$15 ADV", "Support by", "Solo Piano", "Surprise Headliner")
BILL_TEXT_RX = re.compile(r"\$\s*\d|^\W*(?:support(?:ed)? (?:by|from)|solo piano|(?:vocal )?open mic|surprise (?:headliner|guests?)|presented by .*|(?:plus |and )?special guests?|(?:his|her|their) (?:big )?(?:orchestra|band|trio|quartet|quintet|sextet|septet|octet|group|friends)|"
                          r"more tba|tba|doors?|adv|dos)\W*$", re.I)


# what a party package offers, never an act: "5 Hour Premium Open Bar", "Sony Hall NYE 2027 Party"
PACKAGE_RX = re.compile(r"\bopen bar\b|\bbottle service\b|\bchampagne toast\b|\b(?:nye|new year'?s?(?: eve)?)\b.*\bparty$", re.I)


def valid_perf(name: str | None, venues: list[str]) -> bool:
    if not isinstance(name, str) or len(name.strip()) < 2 or len(name) > 70 or PACKAGE_RX.search(name.strip()):
        return False
    if NOT_PERF_RX.search(name.strip()) or ENSEMBLE_RX.match(name.strip()) or BILL_TEXT_RX.search(name):
        return False
    if re.fullmatch(r"[\d\s:./-]+", name) or INSTRUMENT_RX.fullmatch(name.strip()):
        return False
    k = key(name)
    return not any(k and k == key(v) for v in venues)


# people a night is about, not on stage: "The Music of Charles Mingus, Gil Evans, and Gerry Mulligan"
HONOR_RX = re.compile(r"\b(?:(?:music|songs|works|compositions|legacy|genius) of|tribute to|honou?ring|celebrating)\s+(.+?)"
                      r"(?=\s+(?:w/|with|feat\.?|ft\.?|featuring|by|at)\s|\s[|–—-]\s|[()]|$)", re.I)


def honorees(titles) -> set[str]:
    out = set()
    for t in titles:
        for m in HONOR_RX.finditer(t) if isinstance(t, str) else ():
            txt = m.group(1)
            if re.search(r"\d", txt):          # "Celebrating 20 years of X": X plays
                continue
            head, _, tail = txt.partition(":")   # "Big Band Vocalists: A, B, and C" honours the list; "…: X Quintet" plays
            for x in [head] + ([tail] if "," in tail else []):
                out |= {key(re.sub(r"^and\s+", "", y.strip(), flags=re.I)) for y in re.split(r",|\s(?:and|&)\s", x)}
    return out - {""}


TWO_NAMES_RX = re.compile(r"([A-Z]\w+ [A-Z]\w+) and ([A-Z]\w+ [A-Z]\w+)")
MEMORIAL_RX = re.compile(r"^(.+?)\s+memorial (?:concert|tribute|show|celebration)\b", re.I)
WORK_RX = re.compile(r":\s*[\"“'‘](.+?)[,.]?[\"”'’](?=\s|,|$)")


def not_playing(titles) -> set[str]:
    """Names the titles themselves rule out as acts: the person a memorial concert is for, and a piece named in quotes after
    the act ("Mary Prescott: 'Ancestral Table'")."""
    out = set()
    for t in titles:
        if isinstance(t, str):
            m = MEMORIAL_RX.match(t)
            out |= {key(m.group(1))} if m else set()
            out |= {key(w) for w in WORK_RX.findall(t)}
    return out - {""}


def unseries(name: str, titles: list[str]) -> str:
    """"Cloverdale Records: Low Gap" from the bill "Cloverdale Records: Low Gap, Jack Barksdale, …" is Low Gap. An
    all-capitals short form there ("Emo Revival: TWIABP") names nobody by itself: blank."""
    if ": " not in name or not any(t.strip().lower().startswith(name.lower() + ",") for t in titles):
        return name
    act = name.split(": ", 1)[1].strip()
    return "" if re.fullmatch(r"[A-Z]{4,}", act) else act


def against_venue_lineup(names: list[str], venue_names: list[str], titles: list[str]) -> set[str]:
    """Pieces of another site's title to drop when the venue's own site gives the lineup: those that contain none of its
    names ("Salsa Meets Jazz", "Fat Tuesday"), unless the title bills them after "with" / "featuring"."""
    vk = [key(v) for v in venue_names if key(v)]
    billed = key(" ".join(m for t in titles if isinstance(t, str) for m in re.findall(r"\b(?:with|feat(?:uring)?\.?|ft\.?)\s+(.*)", t, re.I)))
    return {n for n in names if vk and not any(v in key(n) for v in vk) and key(n) not in billed}


def drop_title_scraps(out: list[dict], thr: float) -> list[dict]:
    """ES9: a weak candidate never hides a confident act.

    - A weak longer wording that contains a confident act goes ("Veronica Swift: Love Inside Out", "Cautious Clay At").
    - A weak piece of the title that is event wording goes when a confident act is billed ("An Evening" / Patti Smith).
    Only an act that a source lists as a performer, or that two independent sources name, can replace a weak one; a piece of
    one source's title or a flyer reading cannot ("viola & composer", "Breaking").
    """
    good = [p for p in out if p["conf"] >= thr and p.get("listed")]
    if not good:
        return out
    gk = [key(p["name"]) for p in good]
    return [p for p in out if p["conf"] >= thr or not (
        any(k and k in key(p["name"]) for k in gk) or p.get("scrap"))]


# a nickname in quotes inside a person's name (David "Doc" French) is not a quoted title
NICK_IN_RX = re.compile(r"(?<=\w )[\"“”‘’'](\w+)[\"“”‘’'](?= \w)")
NICKNAME_RX = re.compile(r"(?<=\w )[\"“”‘’']\w+[\"“”‘’'](?= \w)")


def after_party_name(title: str, have: set) -> str:
    """'Ear, Nose, & Throat: hazzi, Tagof, bsm' -> 'hazzi, Tagof, bsm': the words before the colon (or 'ft.') name the party when
    an act we already have stands after it and none stands before it. Twice for 'NYD: Ritual: The Illustrious Blacks, Kim Anh'."""
    acts = [k for k in have if len(k) >= 3]
    while m := re.match(r"(.*?)(?::| ft\.?| feat\.?| featuring)\s+(.+)$", title, re.I | re.S):
        if not any(k in key(m[2]) for k in acts) or any(k in key(m[1]) for k in acts):
            break
        title = m[2]
    return title


def choose_performers(g: pd.DataFrame, pf: pd.DataFrame, venues: list[str], title: str | None,
                      name_index: dict, thr_each: float):
    srcs_listing = set(pf["source"]) if len(pf) else set()
    honored = honorees(list(g["title"].dropna()) + ([title] if title else []))
    ruled = not_playing(g["title"].dropna())
    keys = {}
    rows_ = []
    split_n = Counter(r.obs_id for r in pf.itertuples() if r.name_basis == "title_split")
    for r in pf.itertuples():
        nm = r.name_raw if isinstance(r.name_raw, str) else ""
        two = TWO_NAMES_RX.fullmatch(nm)
        if two and r.name_basis == "title_split" and split_n[r.obs_id] >= 3:      # "A B, C D and E F": the last two acts
            rows_ += [r._replace(name_raw=x, performer_key=f"{r.performer_key}#{j}") for j, x in enumerate(two.groups())]
            continue
        if nm.count(",") >= 1 and all(1 <= len(x.split()) <= 4 for x in nm.split(",")) and not re.search(r"\b(jr|sr|inc)\b", nm, re.I):
            for j, x in enumerate(nm.split(",")):
                rows_.append(r._replace(name_raw=x.strip(), performer_key=f"{r.performer_key}#{j}"))
        else:
            rows_.append(r)
    for r in rows_:
        if not valid_perf(r.name_raw, venues):
            continue
        d = keys.setdefault(r.performer_key, {"srcs": set(), "obs": set(), "names": Counter(), "link": False,
                                               "ocr_only": True, "roles": Counter(), "order": [], "linked_src": set(),
                                               "bases": set()})
        d["bases"].add(r.name_basis if isinstance(r.name_basis, str) else "?")
        d["srcs"].add(r.source)
        d["obs"].add(r.obs_id)
        nm0 = re.sub(r"\s\((\d+|us|uk|de|fr|it|nl|es|jp|ca|au|br|mx|gr|sl|nyc|tx|la)\)$", "", r.name_raw.strip(), flags=re.I)
        nm0 = re.sub(r"\s*\((w/|with)[^)]*$", "", nm0).strip(" (")
        nm0 = re.sub(r"\s*\((?:(?:album|record|ep|single)? ?release(?: show| party)?|live|solo|dj set|full band|early|late"
                     r"(?: show| set)?)\)$", "", nm0, flags=re.I).strip()
        nm0 = re.sub(r"\s*\((?:[^()]*fest(?:ival)?|\d+ ?h(?:ou)?rs?(?: set)?)\)$", "", nm0, flags=re.I).strip()     # "aja monet (Winter Jazzfest)"
        for v in venues:
            if isinstance(v, str) and len(v) >= 4 and nm0.lower().endswith(" " + v.lower()):
                nm0 = nm0[: -len(v)].strip(" -@,")
        if nm0.count("(") != nm0.count(")"):
            nm0 = nm0.replace("(", "").replace(")", "").strip()
        nm0 = re.sub(r"^and\s+(?=[A-ZÀ-Þ])", "", nm0)          # "A, B, and C" split at its commas
        if r.name_basis == "title_split" or not isinstance(r.name_basis, str):
            hk = key(nm0)
            if hk in honored or key(re.sub(r"^.*?\bof\s+", "", nm0)) in honored:
                continue
        if not valid_perf(nm0, venues) or nm0.startswith("["):
            continue
        if key(nm0) in ruled:
            continue
        if TR.is_series_billing(nm0, g["title"].dropna()):       # ES21: the series is not an act
            continue
        nm0 = TR.clean_billing(nm0)
        if nm0 and r.name_basis == "title_split":
            nm0 = re.sub(r"\s+live!*$", "", nm0, flags=re.I) or nm0
        if not nm0 or (r.name_basis == "title_split" and r.link_basis != "link" and TR.not_an_act(nm0) in ("genre words", "composers")):
            continue                        # ES11: genres and composers in a title are not the people playing
        well = nm0 if nm0 != nm0.upper() or len(nm0) <= 5 else fix_case(nm0)
        d["names"][well] += 1 + (1 if isinstance(r.purl, str) else 0)
        if r.link_basis == "link" or isinstance(r.purl, str):
            d["link"] = True
            d["linked_src"].add(r.source)
        if not (isinstance(r.name_basis, str) and r.name_basis.startswith("image_ocr")):
            d["ocr_only"] = False
        elif r.name_basis == "image_ocr_title_confirmed":
            d["ocr_only"] = False
        d["roles"][r.role] += 1
        bo = r.billing_order if pd.notna(r.billing_order) else 50
        d["order"].append((0 if r.role == "headliner" else 1, -trust(r.source), bo))
    vs_names = [n for d in keys.values() if "venue_site_lineup" in d["bases"] for n in d["names"]]
    if vs_names:
        pieces = {k: max(d["names"], key=d["names"].get) for k, d in keys.items()
                  if d["names"] and d["bases"] <= {"title_split", "?"} and not d["link"] and len(d["srcs"]) == 1}
        bad = against_venue_lineup(list(pieces.values()), vs_names, list(g["title"].dropna()))
        for k in [k for k, n in pieces.items() if n in bad]:
            del keys[k]
    out = []
    tkey = key(title or "")
    for pkey, d in keys.items():
        if not d["names"]:
            continue
        sup = sum(trust(s) for s in d["srcs"]) + (0.4 if d["link"] else 0)
        conf = 1 - math.exp(-1.6 * sup)
        why = [f"{len(d['srcs'])} source(s)"] + (["performer link"] if d["link"] else [])
        nm = max(d["names"], key=lambda n: (d["names"][n], n != n.upper()))
        in_title = bool(tkey) and key(nm) and key(nm) in tkey
        if re.search(r":\s|['\"“”‘’]{1}.*['\"“”‘’]|\bpresents?\b|\btour\b|\bwith\b$", NICKNAME_RX.sub("", nm), re.I):
            conf_pen = 0.4
        else:
            conf_pen = 1.0
        if d["ocr_only"]:
            if in_title or len(d["srcs"]) > 1:
                conf = min(conf, 0.75)
                why.append("flyer OCR corroborated")
            else:
                conf = 0.25
                why.append("flyer OCR only")
        others = srcs_listing - d["srcs"]
        if len(d["srcs"]) == 1 and not d["link"] and len(others) >= 2 and not in_title:
            conf *= 0.4
            why.append("other listing sources omit it")
        if in_title:
            conf = min(0.99, conf + 0.1)
            why.append("in title")
        if d["bases"] <= {"title_split", "?"} and not d["link"] and EVENT_WORDS.search(nm):
            conf_pen *= 0.2
            why.append("event wording split from title")
        if d["srcs"] == {"songkick"} and len(srcs_listing) > 1 and not in_title:
            conf_pen *= 0.2
            why.append("Songkick-only headliner other sources omit")
        conf *= conf_pen
        out.append(dict(key=pkey, name=nm, conf=round(conf, 3), obs=sorted(d["obs"]), srcs=sorted(d["srcs"]),
                        listed=any(not b.startswith(("title_split", "image_ocr", "?")) for b in d["bases"]) or
                        (not d["ocr_only"] and len(independent_sources(d["srcs"])) >= 2),
                        ocr=any(b.startswith("image_ocr") for b in d["bases"]), scrap=d["bases"] <= {"title_split", "?"} and (not d["link"] or ":" in nm),
                        order=min(d["order"]), why=", ".join(why)))
    method = "rule"
    if not out and title and not is_generic(title, venues) and not TR.series_of([title]):
        # the title is the act's name: corroborated by a performer identity elsewhere in the dataset
        k = key(title)
        hit = name_index.get(k)
        if hit:
            conf = 0.82 if hit["link"] else 0.66
            srcs = sorted(set(g["source"]))
            out.append(dict(key=hit["key"], name=title, conf=conf, obs=sorted(g["obs_id"]), srcs=srcs,
                            order=(0, 0, 0), why=f"title is a known act ({'linked' if hit['link'] else 'name'} "
                                                 f"performer elsewhere)"))
            method = "title_act"
    if not out:
        return None
    # lineup titles ("A, B // C • D"): order by title position; add corroborated missing names
    titles = [t for t in g.loc[~g["source"].isin(["songkick", "jambase"]), "title"].dropna()] + ([title] if title else [])
    tkeys = [key(t) for t in titles]
    def tpos(nm):
        k = key(nm)
        ps = [tk.find(k) for tk in tkeys if k and tk.find(k) >= 0]
        return min(ps) if ps else 10 ** 6
    for p in out:
        p["order"] = (0 if tpos(p["name"]) < 10 ** 6 else 1, tpos(p["name"]), p["order"])
    if title and out:
        lineup = after_party_name(title, {key(p["name"]) for p in out})
        parts = [x.strip(" .!&+") for x in re.split(r"\s*(?:,|//|•|\|| / | w/ | with | & more)\s*", lineup) if x.strip()]
        parts = [x for x in parts if 1 <= len(x.split()) <= 5 and valid_perf(x, venues) and not EVENT_WORDS.search(x)
                 and not INSTRUMENT_RX.fullmatch(x.strip())]
        parts = [y for x in parts if (y := TR.clean_billing(re.sub(r"^and\s+(?=[A-ZÀ-Þ])", "", x)))]
        parts = [x for x in parts if key(x) not in honored and key(re.sub(r"^.*?\bof\s+", "", x)) not in honored]
        if len(parts) >= 3 and (two := TWO_NAMES_RX.fullmatch(parts[-1])):
            parts = parts[:-1] + list(two.groups())
        have = {key(p["name"]) for p in out}
        if len(parts) >= 2 and sum(key(x) in have for x in parts) >= 1:
            for x in parts:
                if key(x) not in have and not re.fullmatch(r"(and )?more!?|special guests?|tba|friends", x, re.I):
                    out.append(dict(key=None, name=fix_case(x), conf=0.75, obs=sorted(g["obs_id"]), srcs=sorted(set(g["source"])),
                                    order=(0, tpos(x), (9, 0, 99)), why="named in a lineup title with corroborated acts"))
    out.sort(key=lambda x: x["order"])
    seen, dedup = set(), []
    for p in out:                       # one display name per spelling, typing slips included (Geoffrey / Geoffery Keezer)
        k = key(p["name"])
        if k in seen or (len(k) >= 10 and any(len(s) == len(k) and sorted(s) == sorted(k) for s in seen)):
            continue
        seen.add(k)
        dedup.append(p)
    dedup = drop_title_scraps(dedup, thr_each)
    nick = {key(n) for p in dedup for n in NICK_IN_RX.findall(p["name"])}       # "Doc" beside David "Doc" French
    dedup = [p for p in dedup if key(p["name"]) not in nick] or dedup
    # a core name repeated inside a longer billing ("Emmet Cohen" with "Emmet Cohen Trio") is one act
    keys_ = [key(p["name"]) for p in dedup]
    out = [p for p, k in zip(dedup, keys_)
           if not any(o != k and k in o and (len(k) >= 5 or p["key"] is None) and
                      (q["conf"] >= thr_each or p["conf"] < thr_each or p.get("ocr")) for q, o in zip(dedup, keys_))]
    if len(out) > 1:                    # wording only: which acts are confident enough to show is already settled
        named = [dict(p, name=unseries(p["name"], titles)) for p in out]
        named = [p for j, p in enumerate(named) if p["name"] and key(p["name"]) not in {key(q["name"]) for q in named[j + 1:]}]
        out = named or out
    shown = [p for p in out if p["conf"] >= thr_each]
    head = out[0]
    conf = head["conf"] if head in shown else head["conf"]
    srcs = sorted(set(s for p in out for s in p["srcs"]))
    agree = (sum(1 for p in out if len(p["srcs"]) > 1 or p["conf"] >= thr_each) / len(out))
    return dict(value=json.dumps([{"name": p["name"], "performer_key": p["key"], "confidence": p["conf"]}
                                  for p in out]),
                display_value=" · ".join(p["name"] for p in shown) or None,
                confidence=round(conf, 3), sources=srcs, obs_ids=sorted({o for p in out for o in p["obs"]}),
                method=method, reason=f"headliner {head['name']}: {head['why']}"[:200],
                alternatives_n=len(out) - len(shown), agreement=round(agree, 3), alternatives=[])


def ld_for_event(urls: list[str], ck: dict, date: str | None, names: list[str], perfs: list[str]):
    """Matched JSON-LD nodes from fetched pages: list of (url, tier, node, verdict, check)."""
    res = []
    for u in urls:
        k = canon_url(u)
        r = ck.get(k)
        if r is None:
            continue
        node, verdict = LI.match_ld(LI.ld_list(r), date, names, perfs)
        res.append((u, LI.tier(r.get("final_url") or u), node, verdict, r))
    return res


def _night(d: str, start) -> str:
    """Calendar date + start -> the night it belongs to (starts before 5 am: the evening before, as in the dedupe)."""
    if isinstance(start, str) and start[:10] == d and start[11:16] < "05:00" and start[11:16] != "00:00":
        return (pd.Timestamp(d) - pd.Timedelta(days=1)).strftime("%Y-%m-%d")
    return d


def choose_date(ev_row, g, matched, dconf_ids):
    date = ev_row.date if isinstance(ev_row.date, str) else None
    if not date:
        return None, True, "no date candidate"
    srcs = sorted(set(g["source"]))
    # sources give the calendar day; the event's date is the night, so a 12:15 am set listed on the 2nd agrees with the 1st
    nights = [(r.source, _night(r.date, r.start_local)) for r in g.itertuples() if isinstance(r.date, str)]
    disagree = [s for s, n in nights if n != date]
    sellers_ok = [m for m in matched if m[3] == "same" and m[1] == "seller"]
    seller_bad = [m for m in matched if m[3] in ("same_name_other_date",) and m[1] == "seller"]
    # Songkick entries that start at 2-7 am are bad records (3:30 am "Ripe" the night before the real show, 2026-12-28)
    dawn = len(g) and all(r.source == "songkick" and isinstance(r.start_local, str) and "02:00" <= r.start_local[11:16] < "07:00"
                          for r in g.itertuples())
    if dawn:
        conf, why, meth = 0.5, "only Songkick, at an hour no show starts", "rule"
    elif ev_row.event_id in dconf_ids or ev_row.date_conflict:
        conf, why, meth = 0.5, "date conflict between sources", "rule"
        if sellers_ok:
            conf, why, meth = 0.97, "date conflict resolved by the selling page", "fetch_confirmed"
    elif disagree:
        conf, why, meth = 0.5, f"sources disagree ({', '.join(disagree)})", "rule"
    elif seller_bad and not sellers_ok:
        conf, why, meth = 0.4, "selling page shows another date", "fetch_confirmed"
    elif sellers_ok:
        conf, why, meth = 0.995, "selling page confirms", "fetch_confirmed"
    elif len(srcs) >= 2:
        conf, why, meth = 0.99, f"{len(srcs)} sources agree, none disagree", "rule"
    elif srcs and (srcs[0] in SELLERS or srcs[0] in CURATED or srcs[0] in AGGREGATORS or srcs[0] in VENUE_SITE):
        # VS7: an accepted venue site's own date counts as one reliable source (it ranks below curated facts only)
        conf, why, meth = 0.97, f"one reliable source ({srcs[0]}), no conflict", "rule"
    else:
        conf, why, meth = 0.8, "one source", "rule"
    # recurring-series pages that only list the first occurrence are not confirmation
    if any(isinstance(r.title, str) and re.search(r"\b(every|weekly|daily|through|thru|until)\b", r.title, re.I)
           for r in g.itertuples()) and not sellers_ok and len(srcs) == 1 and srcs[0] not in VENUE_SITE:
        # (an accepted venue-site collector already gives every night of a run its own date, VS7)
        conf = min(conf, 0.85)
        why += "; title suggests a run of dates"
    rec = dict(value=date, display_value=date, confidence=conf, sources=srcs, obs_ids=sorted(g["obs_id"]),
               method=meth, reason=why, alternatives_n=len(set(disagree)), agreement=1.0 if not disagree else
               round(1 - len(disagree) / max(1, len(g)), 3), alternatives=sorted(set(
                   n for _, n in nights if n != date)))
    return rec, conf < 0.9, why


def choose_clock(g, matched, col: str, ld_key: str, date: str | None, field: str):
    """start / doors / end: candidates from observations and matched selling pages."""
    cands = defaultdict(lambda: {"srcs": set(), "obs": [], "rel": []})
    swaps = []
    for r in g.itertuples():
        t = hm(getattr(r, col))
        if not t:
            continue
        if field == "start" and (t == "00:00" or (r.source == "songkick" and t in SK_PLACEHOLDER)):
            continue    # date-only placeholders
        c = cands[t]
        c["srcs"].add(r.source)
        c["obs"].append(r.obs_id)
        c["rel"].append(0.999 if r.source in VENUE_SITE else
                        0.99 if r.source in SELLERS else TIME_REL.get(r.source, 0.9))
    for u, tr, node, verdict, rr in matched:
        if verdict != "same" or not node:
            continue
        v = node.get(ld_key)
        if not isinstance(v, str):
            continue
        if "T" in v:
            t = LI.local_dt(v)[1]
        else:
            t = v[:5] if re.fullmatch(r"\d{1,2}:\d\d(:\d\d)?", v) else None
        if not t or (field == "start" and t == "00:00"):
            continue
        if len(t) == 4:
            t = "0" + t
        c = cands[t]
        c["srcs"].add("fetch:" + LI.host_of(u))
        c["obs"].append("fetch:" + u[:120])
        c["rel"].append(0.995 if tr == "seller" else (0.9 if tr == "aggregator" else 0.95))
    if not cands:
        return None
    # AM/PM swaps: a morning time with an evening twin 12 h later -> merge into the evening
    for t in list(cands):
        h = int(t[:2])
        if 6 <= h <= 11:
            twin = f"{h + 12:02d}{t[2:]}"
            if twin in cands:
                cands[twin]["srcs"] |= cands[t]["srcs"]
                cands[twin]["obs"] += cands[t]["obs"]
                cands[twin]["rel"] += cands[t]["rel"]
                swaps.append(f"{t}->{twin}")
                del cands[t]
    # UTC twins (rule T6): a page time written in UTC reads 5 h (4 h in summer) later than New York time
    for t in list(cands):
        for off in (5, 4):
            twin = f"{(int(t[:2]) - off) % 24:02d}{t[2:]}"
            if t in cands and twin in cands and twin != t and int(t[:2]) < 6:
                cands[twin]["srcs"] |= cands[t]["srcs"]
                cands[twin]["obs"] += cands[t]["obs"]
                cands[twin]["rel"] += cands[t]["rel"]
                swaps.append(f"{t}->{twin} (UTC)")
                del cands[t]
    def p_of(c):
        return 1 - float(np.prod([1 - r for r in c["rel"]]))
    if field == "start":
        return _start_rule(cands, g, date, swaps)
    # the selling page wins; otherwise the most reliable support
    best_t, best = max(cands.items(), key=lambda kv: (any(r >= 0.99 for r in kv[1]["rel"]), p_of(kv[1]),
                                                      len(kv[1]["srcs"])))
    # near-agreement (<=30 min) supports; real disagreement lowers confidence
    sup = p_of(best)
    rivals = [(t, c) for t, c in cands.items() if t != best_t]
    conflict = [t for t, c in rivals if abs(hhmm_min(t) - hhmm_min(best_t)) > 30]
    near = [t for t, c in rivals if abs(hhmm_min(t) - hhmm_min(best_t)) <= 30]
    conf = sup
    reason = f"{len(best['srcs'])} source(s)"
    if any(r >= 0.99 for r in best["rel"]):
        reason += ", selling platform"
    if near:
        reason += f"; near values {','.join(near)}"
        conf = min(conf, 0.97) if not any(r >= 0.99 for r in best["rel"]) else conf
    if conflict:
        rival_p = max(p_of(cands[t]) for t in conflict)
        conf = conf * (0.45 + 0.55 * sup / (sup + rival_p)) if not any(r >= 0.99 for r in best["rel"]) else conf * 0.97
        reason += f"; conflicting {','.join(conflict)}"
    if swaps:
        reason += f"; AM/PM swap resolved ({','.join(swaps)})"
    if field == "end":
        conf *= 0.97
    srcs = sorted(best["srcs"])
    meth = "fetch_confirmed" if any(s.startswith("fetch:") for s in srcs) else "rule"
    return dict(value=f"{date}T{best_t}" if date else best_t, display_value=fmt_time(best_t),
                confidence=round(min(conf, 0.999), 4), sources=srcs, obs_ids=best["obs"], method=meth,
                reason=reason[:200], alternatives_n=len(rivals), agreement=round(len(best["srcs"]) /
                                                                                 sum(len(c["srcs"]) for c in cands.values()), 3),
                alternatives=[t for t, _ in rivals][:3], swaps=swaps)


# Start-time rule (docs/rules.md T1-T5): 1) a ticket seller's time; 2) otherwise a time every source that gives one
# agrees on (two or more sources = "agree", one source = "single"); 3) any disagreement (sellers among themselves, or
# non-seller sources with no seller time) -> no time shown and the event is flagged for review. Exact clock times are
# compared (an AM/PM twin 12 h apart is the same time). The later set times a jazz calendar lists for the same act
# are not a disagreement.
START_CONF = {"venue_site": 0.995, "seller": 0.99, "agree": 0.97, "single": 0.95, "conflict": 0.3}


# a fetched page on a listing site's own domain is that source again, not a second source
OWN_DOMAIN = {"donyc.com": "donyc", "songkick.com": "songkick", "ohmyrockness.com": "ohmyrockness",
              "allevents.in": "allevents", "nyc-noise.com": "nycnoise", "jambase.com": "jambase",
              "clubfreetime.com": "clubfreetime", "dice.fm": "dice", "eventbrite.com": "eventbrite",
              "ra.co": "resident_advisor", "ticketweb.com": "ticketweb_events", "nycjazzrecord.com": "nycjazzrecord"}
SAME_SITE = {"eventbrite_api": "eventbrite", "humanitix_events": "humanitix"}


def independent_sources(srcs) -> set:
    out = set()
    for s in srcs:
        s = OWN_DOMAIN.get(s[6:], s[6:]) if s.startswith("fetch:") else s
        out.add(SAME_SITE.get(s, s))
    return out


def _set_times(g) -> list[list[str]]:
    out = []
    for x in g["extras"].dropna():
        try:
            ex = json.loads(x) if isinstance(x, str) else x
        except (TypeError, json.JSONDecodeError):
            continue
        st = (ex or {}).get("set_times") if isinstance(ex, dict) else None
        if isinstance(st, list) and len(st) > 1:
            out.append([str(t)[:5] for t in st])
    return out


def _start_rule(cands, g, date, swaps):
    venue = {t: c for t, c in cands.items() if any(r >= 0.999 for r in c["rel"])}
    sellers = {t: c for t, c in cands.items() if any(r >= 0.99 for r in c["rel"])}
    sets = _set_times(g)
    later_sets = {t for st in sets for t in st[1:]}
    if venue:                       # VS1: the venue's own calendar wins (curated facts are applied later, above it)
        pool, tier = venue, "venue_site"
    elif sellers:
        pool, tier = sellers, "seller"
    else:
        pool = {t: c for t, c in cands.items() if t not in later_sets} or cands
        tier = None
    if len(pool) > 1:
        tier = "conflict"
        best_t, best = max(pool.items(), key=lambda kv: (len(kv[1]["srcs"]), max(kv[1]["rel"])))
    elif tier == "venue_site":
        (best_t, best), = pool.items()
    else:
        (best_t, best), = pool.items()
        if tier is None:
            tier = "agree" if len(independent_sources(best["srcs"])) >= 2 else "single"
    conf = START_CONF[tier]
    h = int(best_t[:2])
    reason = f"{tier}: {len(best['srcs'])} source(s)"
    if tier == "venue_site":
        others = sorted(t for t in cands if t != best_t)
        if others:
            reason += "; venue site overrides " + ",".join(others)
    if tier == "conflict":
        reason += "; times disagree " + ",".join(sorted(pool))
    if tier in ("agree", "single") and 6 <= h <= 10:   # T5: an early-morning time from a listing is usually a placeholder
        conf *= 0.9
        reason += "; early-morning start"
    if swaps:
        reason += f"; AM/PM swap resolved ({','.join(swaps)})"
    st = next((x for x in sets if x[0] == best_t), None) if tier != "conflict" else None
    srcs = sorted(best["srcs"])
    rivals = [t for t in cands if t != best_t]
    return dict(value=f"{date}T{best_t}" if date else best_t,
                display_value=fmt_time(best_t), confidence=round(conf, 4), sources=srcs,
                obs_ids=best["obs"], method="fetch_confirmed" if any(s.startswith("fetch:") for s in srcs) else "rule",
                reason=reason[:200], alternatives_n=len(rivals),
                agreement=round(len(best["srcs"]) / sum(len(c["srcs"]) for c in cands.values()), 3),
                alternatives=rivals[:3], swaps=swaps, tier=tier, set_times=st)


def fmt_times(ts: list[str]) -> str:
    """['19:00','20:45','22:15'] -> '7, 8:45 & 10:15 pm'; mixed am/pm keeps each marker."""
    parts = []
    for i, t in enumerate(ts):
        h, m = int(t[:2]), t[3:5]
        ap = "am" if h < 12 else "pm"
        nxt = ts[i + 1] if i + 1 < len(ts) else None
        same_ap_next = nxt is not None and ((int(nxt[:2]) < 12) == (h < 12))
        parts.append(f"{h % 12 or 12}{':' + m if m != '00' else ''}" + ("" if same_ap_next else f" {ap}"))
    return ", ".join(parts[:-1]) + " & " + parts[-1] if len(parts) > 1 else parts[0]


def fmt_time(t: str) -> str:
    h, m = int(t[:2]), t[3:5]
    ap = "am" if h < 12 else "pm"
    h12 = h % 12 or 12
    return f"{h12}{':' + m if m != '00' else ''} {ap}"


ROOM_FIX: dict = {}
UMBRELLA_LABELS: set = set()


def choose_venue(g, matched):
    cands = defaultdict(lambda: {"srcs": set(), "obs": [], "spell": Counter()})
    fixed = [o for o in g["obs_id"] if o in ROOM_FIX]
    for o in fixed:                               # the ticket page that named the room counts as a fetched source
        v = clean_venue(ROOM_FIX[o])
        cands[key(v)]["srcs"].add("fetch:smallslive.com")
        cands[key(v)]["obs"].append("ticketpage:" + o)
        cands[key(v)]["spell"][v] += 1.0
    for r in g.itertuples():
        v = clean_venue(r.venue_raw)
        if not v:
            continue
        k = key(v)
        cands[k]["srcs"].add(r.source)
        cands[k]["obs"].append(r.obs_id)
        cands[k]["spell"][v] += trust(r.source) + (0.2 if v != v.upper() else 0)
    for u, tr, node, verdict, rr in matched:
        if verdict == "same" and node and node.get("location"):
            v = clean_venue(node["location"])
            if fixed and v and key(v) in UMBRELLA_LABELS:
                continue                          # the listing page repeats the umbrella label
            if v and not is_address(v):
                k = key(v)
                cands[k]["srcs"].add("fetch:" + LI.host_of(u))
                cands[k]["obs"].append("fetch:" + u[:120])
                cands[k]["spell"][v] += 1.0
    if not cands:
        return None
    # merge contained names (Sugar Mouse NYC ~ Sugar Mouse; Dizzy's Club ~ Dizzy's Club Coca-Cola)
    ks = sorted(cands, key=lambda k: -len(cands[k]["srcs"]))
    groups = []
    for k in ks:
        for grp in groups:
            g0 = grp[0]
            if k == g0 or (min(len(k), len(g0)) >= 5 and (k.startswith(g0) or g0.startswith(k))) or \
                    similar(k, g0) >= 0.92:
                grp.append(k)
                break
        else:
            groups.append([k])

    def gs(grp):
        srcs = set().union(*(cands[k]["srcs"] for k in grp))
        return sum(trust(s.replace("fetch:", "")) if not s.startswith("fetch:") else 1.0 for s in srcs), srcs
    sc = sorted(((gs(grp), grp) for grp in groups), key=lambda x: -x[0][0])
    (top, srcs), grp = sc[0]
    rival = sc[1][0][0] if len(sc) > 1 else 0
    spell = Counter()
    for k in grp:
        for sp, q in cands[k]["spell"].items():
            spell[sp] += q
    # an address as name gives way to a real name in the same group set
    disp = max(spell, key=lambda s: (not is_address(s), spell[s], -abs(len(s) - 18)))
    conf = conf_from(top, rival)
    why = f"{len(srcs)} source(s)"
    if re.match(r"^(tba|tbd|secret|undisclosed|location|private location|online)\b|^(new york city|nyc|new york|"
                r"brooklyn|manhattan|queens|bronx|staten island)\W*(\(\s*nyc\s*\))?\W*$|"
                r"secret location|location (emailed|tba|revealed|sent)|\(location", disp, re.I):
        conf *= 0.3
        why += "; placeholder / secret location"
    if is_address(disp):
        other = [s for (gsup, g2) in sc[1:] for k in g2 for s in cands[k]["spell"] if not is_address(s)]
        if other:
            disp = other[0]
            why += "; address replaced by a venue name from another source"
            conf *= 0.85
        else:
            conf *= 0.4
            why += "; address used as name"
    if rival:
        why += f"; rival venue support {rival:.2f}"
    room = None
    rooms = [r.room_raw for r in g.itertuples() if isinstance(r.room_raw, str) and r.room_raw.strip()]
    if rooms:
        room = Counter(rooms).most_common(1)[0][0]
    return dict(value=disp, display_value=disp, confidence=round(conf, 3), sources=sorted(srcs),
                obs_ids=[o for k in grp for o in cands[k]["obs"]], method="rule", reason=why[:200],
                alternatives_n=len(groups) - 1, agreement=round(top / (top + rival), 3),
                alternatives=[max(cands[g2[0]]["spell"], key=cands[g2[0]]["spell"].get) for _, g2 in sc[1:4]],
                room=room, room_srcs=len(rooms))


PRICE_RX = re.compile(r"\$?\s?(\d+(?:\.\d\d)?)")


def parse_price_text(t: str | None):
    p = PR.parse(t)
    if p is not None:
        p = dict(p)
        if p.get("max") is None:
            p["max"] = p["min"]
        return p
    if not isinstance(t, str) or not t.strip():
        return None
    s = t.lower()
    out = {}
    if re.search(r"\bfree\b|\bno cover\b", s) and not PRICE_RX.search(s):
        return {"free": True}
    adv = re.search(r"\$?\s?(\d+)\s*(adv|advance|presale)", s)
    door = re.search(r"\$?\s?(\d+)\s*(door|dos|at the door)", s)
    if adv:
        out["adv"] = float(adv.group(1))
    if door:
        out["door"] = float(door.group(1))
    nums = [float(x) for x in PRICE_RX.findall(s)]
    if nums:
        out["min"], out["max"] = min(nums), max(nums)
    if re.search(r"\bfree\b", s) and nums:
        out["min"] = 0.0
    return out or None


def fmt_money(x: float) -> str:
    return f"${x:.0f}" if abs(x - round(x)) < 0.005 else f"${x:.2f}"


def _site_price_authoritative() -> set[str]:
    """Collectors whose config sets `site_price_authoritative: true` (rule VS4)."""
    import yaml
    out = set()
    for f in sorted((Path(__file__).resolve().parents[2] / "config/venuesites").glob("v_*.yaml")):
        c = yaml.safe_load(f.read_text()) or {}
        if c.get("site_price_authoritative"):
            out.add(c["venue_id"])
    return out


SITE_PRICE_AUTH = None


def choose_price(g, matched, ticket_host: str | None):
    global SITE_PRICE_AUTH
    if SITE_PRICE_AUTH is None:
        SITE_PRICE_AUTH = _site_price_authoritative()
    # VS4: for a venue whose site is authoritative on price (SmallsLIVE rooms), the venue page's silence means no
    # price. The one exception is the price on the page the venue links to for buying that event's tickets.
    auth_links = set()
    for r in g.itertuples():
        if r.source in VENUE_SITE and isinstance(r.extras, str):
            try:
                x = json.loads(r.extras)
            except ValueError:
                continue
            if str(x.get("sub_source", "")).split(":", 1)[-1] in SITE_PRICE_AUTH:
                if isinstance(r.ticket_url, str) and r.ticket_url:
                    auth_links.add(canon_url(r.ticket_url))
                else:
                    auth_links.add("")
    if auth_links:
        site = [r for r in g.itertuples() if r.source in VENUE_SITE]
        if not any(pd.notna(r.price_min) or pd.notna(r.price_max) or (pd.notna(r.free) and bool(r.free))
                   or (isinstance(r.price_text, str) and r.price_text.strip()) for r in site):
            keep = [m for m in matched if canon_url(m[0]) in auth_links and m[1] == "seller" and m[3] == "same"]
            cands = []
            for r in g.itertuples():     # a seller observation of that very ticket page (e.g. the TicketWeb source)
                if r.source in SELLERS and auth_links & {canon_url(u) for u in (r.source_url, r.ticket_url)
                                                          if isinstance(u, str) and u}:
                    if pd.notna(r.price_min) or pd.notna(r.price_max):
                        mn = r.price_min if pd.notna(r.price_min) else r.price_max
                        mx = r.price_max if pd.notna(r.price_max) else mn
                        cands.append((r.source, float(mn), float(mx), mx == 0, trust(r.source), r.obs_id, None, None))
            for u, tr, node, verdict, rr in keep:
                if node and node.get("price_min") is not None:
                    mn, mx = float(node["price_min"]), float(node.get("price_max") or node["price_min"])
                    cands.append(("fetch:" + LI.host_of(u), mn, mx, mx == 0, 1.2, "fetch:" + u[:120], None, None))
            if not cands:
                return None
            out = _price_rule(cands, ticket_host)
            if out:
                out["reason"] = ("VS4: venue site shows no price; price from its ticket link. " + out["reason"])[:200]
            return out
    cands = []   # (source, min, max, free, weight, obs, adv, door)
    for r in g.itertuples():
        pt = parse_price_text(r.price_text)
        mn, mx = r.price_min, r.price_max
        fr = bool(r.free) if pd.notna(r.free) else None
        if r.source == "resident_advisor" and isinstance(r.price_text, str) and r.price_text.strip() == "0":
            cands.append(("ra_zero", 0.0, 0.0, True, 0.5, r.obs_id, None, None))   # RA "0" may mean unset
            continue
        if pt:
            mn = pt.get("min", mn) if pd.isna(mn) else mn
            mx = pt.get("max", mx) if pd.isna(mx) else mx
            fr = fr if fr is not None else pt.get("free")
        if fr and (pd.isna(mx) or mx == 0):
            cands.append((r.source, 0.0, 0.0, True, trust(r.source), r.obs_id, None, None))
        elif pd.notna(mn) or pd.notna(mx):
            mn = mn if pd.notna(mn) else mx
            mx = mx if pd.notna(mx) else mn
            w = trust(r.source) * (0.6 if r.source == "allevents" else 1.0)
            if r.source == "eventbrite_api":
                w *= 0.9   # API prices can include fees
            cands.append((r.source, float(mn), float(mx), mn == 0 and mx == 0, w, r.obs_id,
                          (pt or {}).get("adv"), (pt or {}).get("door")))
    for u, tr, node, verdict, rr in matched:
        if verdict == "same" and node and tr == "seller":
            if node.get("price_min") is not None:
                mn, mx = float(node["price_min"]), float(node.get("price_max") or node["price_min"])
                cands.append(("fetch:" + LI.host_of(u), mn, mx, mx == 0, 1.2, "fetch:" + u[:120], None, None))
            elif node.get("free"):
                cands.append(("fetch:" + LI.host_of(u), 0.0, 0.0, True, 1.2, "fetch:" + u[:120], None, None))
    if not cands:
        return None
    return _price_rule(cands, ticket_host)


# Price rule (docs/rules.md P1-P6): same order as start times. 1) ticket sellers' prices; 2) otherwise the prices of
# the other sources when they all agree; a source saying "free" shows "Free" (a seller's price beats it). Prices agree
# when equal (within $1) or when one is a range that includes the other (the range is shown). Any disagreement ->
# no price shown, event flagged for review. Resident Advisor's "0" means "not set" and is ignored.
PRICE_CONF = {"venue_site": 0.995, "seller": 0.99, "agree": 0.97, "free": 0.95, "single": 0.9, "conflict": 0.3}


def _merge_prices(cs):
    """All candidates agree -> (min, max); else None."""
    cs = sorted(cs, key=lambda c: -((c[2] if c[2] is not None else c[1]) - c[1]))   # widest range first
    cur = (cs[0][1], cs[0][2])
    for c in cs[1:]:
        cur = PR.covers(cur, (c[1], c[2]))
        if cur is None:
            return None
    return cur


def _price_rule(cands, ticket_host):
    cands = [c for c in cands if c[0] != "ra_zero"]
    if not cands:
        return None
    is_seller = (lambda c: c[0] in SELLERS or c[0].startswith("fetch:"))
    venue = [c for c in cands if c[0] in VENUE_SITE]
    sellers = [c for c in cands if is_seller(c)]
    others = [c for c in cands if not is_seller(c) and c[0] not in VENUE_SITE]
    flags = []
    if venue:                       # VS2: the venue's own price wins; a venue range covering itself is shown
        pool, tier = venue, "venue_site"
        rng = _merge_prices(pool) or (min(c[1] for c in pool), max(c[2] for c in pool))
        if any(c not in venue and PR.covers(rng, (c[1], c[2])) is None for c in cands):
            flags.append("venue site differs from other sources")
    elif sellers:
        pool, tier = sellers, "seller"
        rng = _merge_prices(pool)
        if rng is None and len(independent_sources({c[0] for c in pool})) == 1:
            # one seller, its listing and its own page differ (fees, price tiers): show the span of its prices (P3)
            rng = (min(c[1] for c in pool), max(c[2] for c in pool))
            flags.append("one seller, several prices")
        if rng is None:
            tier = "conflict"
    else:
        free_c = [c for c in others if c[3]]
        if free_c:
            pool, tier, rng = free_c, "free", (0.0, 0.0)
            if any(not c[3] and c[1] > 0 for c in others):
                flags.append("free vs priced")
        else:
            pool = others
            rng = _merge_prices(pool)
            tier = "conflict" if rng is None else (
                "agree" if len(independent_sources({c[0] for c in pool})) >= 2 else "single")
    srcs = sorted({c[0] for c in pool})
    if tier == "conflict":
        vals = sorted({(c[1], c[2]) for c in pool})
        return dict(value=json.dumps({"candidates": vals}), display_value=None, confidence=PRICE_CONF[tier],
                    sources=srcs, obs_ids=[c[5] for c in pool], method="rule",
                    reason=("conflict: prices disagree " + "; ".join(f"{a:g}-{b:g}" for a, b in vals))[:200],
                    alternatives_n=len(vals) - 1, agreement=0.0, alternatives=[f"{a:g}-{b:g}" for a, b in vals[:4]],
                    tier=tier)
    mn, mx = rng
    if mn == 0 and (mx or 0) == 0:
        rsvp = ticket_host and re.search(r"partiful|eventbrite|lu\.?ma|withfriends|posh", ticket_host or "")
        disp = "Free w/ RSVP" if rsvp else "Free"
    else:
        disp = PR.display(mn, mx)
        adv = next((c[6] for c in pool if c[6]), None)
        door = next((c[7] for c in pool if c[7]), None)
        if adv and door and adv != door:
            disp = f"{PR.money(adv)} adv / {PR.money(door)} door"
    others_vals = sorted({(c[1], c[2]) for c in cands} - {(mn, mx)})
    return dict(value=json.dumps({"min": mn, "max": mx}), display_value=disp, confidence=PRICE_CONF[tier],
                sources=srcs, obs_ids=[c[5] for c in pool],
                method="fetch_confirmed" if any(x.startswith("fetch:") for x in srcs) else "rule",
                reason=(f"{tier}: {len(srcs)} source(s)" + (f"; {', '.join(flags)}" if flags else ""))[:200],
                alternatives_n=len(others_vals), agreement=round(len(pool) / len(cands), 3),
                alternatives=[f"{a:g}-{b:g}" for a, b in others_vals[:4]], tier=tier, flags=flags)


AGE_NORM = {"all_ages": "all ages", "all ages": "all ages", "21+": "21+", "18+": "18+", "16+": "16+",
            "under_14_with_guardian": "under-14 with guardian"}


def choose_age(g, matched, dfeat: dict):
    cands = defaultdict(lambda: {"srcs": set(), "obs": [], "w": 0.0})

    def add(v, src, oid, w):
        if v is None or (isinstance(v, float) and math.isnan(v)) or not str(v).strip() or str(v) == "nan":
            return
        v = AGE_NORM.get(str(v).strip().lower().replace(" ", "_") if "_" in str(v) else str(v).strip().lower(),
                         str(v).strip().lower())
        c = cands[v]
        if src not in c["srcs"]:
            c["w"] += w
        c["srcs"].add(src)
        c["obs"].append(oid)
    for r in g.itertuples():
        add(r.age_policy, r.source, r.obs_id, trust(r.source))
        a = S.age_of(r.title) if isinstance(r.title, str) else None
        add(a, r.source, r.obs_id, trust(r.source) * 0.9)
        f = dfeat.get(r.obs_id)
        if f and f.get("age"):
            add(f["age"], r.source + ":desc", r.obs_id, trust(r.source) * 0.7)
    for u, tr, node, verdict, rr in matched:
        if verdict == "same" and node and node.get("age"):
            add(S.age_of(str(node["age"])) or str(node["age"]), "fetch:" + LI.host_of(u), "fetch:" + u[:120], 1.0)
        elif verdict == "same" and tr == "seller" and rr.get("n_ld_events") == 1 and rr.get("text_age"):
            add(rr["text_age"], "fetchtext:" + LI.host_of(u), "fetch:" + u[:120], 0.7)
    if not cands:
        return None
    sc = sorted(cands.items(), key=lambda kv: -kv[1]["w"])
    v, best = sc[0]
    rival = sum(c["w"] for _, c in sc[1:])
    conf = conf_from(best["w"], rival, k=1.9)
    return dict(value=v, display_value=v, confidence=round(conf, 3), sources=sorted(best["srcs"]),
                obs_ids=best["obs"], method="rule", reason=(f"{len(best['srcs'])} statement(s)" +
                                                            (f"; conflicting {','.join(k for k, _ in sc[1:])}" if rival else ""))[:200],
                alternatives_n=len(sc) - 1, agreement=round(best["w"] / (best["w"] + rival), 3),
                alternatives=[k for k, _ in sc[1:]])


STATUS_MAP = [("cancel", "cancelled"), ("postpon", "postponed"), ("reschedul", "rescheduled"), ("moved", "moved"),
              ("soldout", "sold out"), ("sold out", "sold out"), ("limitedavailability", "low tickets"),
              ("low tickets", "low tickets"), ("delay", "delayed")]


def norm_status(s: str | None) -> list[str]:
    if not isinstance(s, str):
        return []
    t = s.lower().replace("_", " ")
    out = []
    for a, b in STATUS_MAP:
        if a in t.replace(" ", "") or a in t:
            out.append(b)
    return sorted(set(out))


def choose_status(g, matched, dfeat, evidence: list | None = None, event_id=None):
    """ES7. Every sighting behind a status (and every live page that showed a normal sale) goes to `evidence`, one row
    each: it becomes data/eventdisplay/status_evidence.csv (ES19), so a flag can be checked against its source."""
    ev0 = len(evidence) if evidence is not None else 0

    def note(status, src, how, wording, url, seen, oid, w):
        if evidence is not None:
            evidence.append(dict(event_id=event_id, status=status, source=src, how=how, wording=str(wording or "")[:160],
                                 url=url if isinstance(url, str) else None, seen_at=seen, obs_id=oid, weight=round(w, 2)))
    cands = defaultdict(lambda: {"srcs": set(), "obs": [], "w": 0.0, "seen": []})
    normal_fresh = False

    def add(v, src, oid, w, seen):
        c = cands[v]
        if src not in c["srcs"]:
            c["w"] += w
        c["srcs"].add(src)
        c["obs"].append(oid)
        c["seen"].append(seen)
    for r in g.itertuples():
        for s in norm_status(r.status_raw):
            w = 0.9 if r.source in SELLERS else trust(r.source) * 0.9
            add(s, r.source, r.obs_id, w, (r.fetched_at or "")[:10])
            note(s, r.source, "listing's status field", r.status_raw, r.source_url, r.fetched_at, r.obs_id, w)
        for s in S.status_of(r.title) if isinstance(r.title, str) else []:
            if s in ("cancelled", "postponed", "sold out", "rescheduled", "moved"):
                add(s, r.source + ":title", r.obs_id, 0.8, (r.fetched_at or "")[:10])
                note(s, r.source, "words in the title", r.title, r.source_url, r.fetched_at, r.obs_id, 0.8)
    for u, tr, node, verdict, rr in matched:
        if verdict != "same" or not node:
            continue
        sts = norm_status(node.get("eventStatus")) + norm_status(node.get("availability"))
        if tr != "seller":
            sts = [x for x in sts if x != "low tickets"]
        if sts:
            for s in sts:
                w = 1.1 if tr == "seller" else 0.6
                add(s, "fetch:" + LI.host_of(u), "fetch:" + u[:120], w, (rr.get("fetched_at") or "")[:10])
                note(s, LI.host_of(u), "ticket page opened" if tr == "seller" else "event page opened",
                     " / ".join(filter(None, [node.get("eventStatus"), node.get("availability")])), u,
                     rr.get("fetched_at"), None, w)
        elif tr == "seller" and (node.get("eventStatus") or node.get("availability")):
            normal_fresh = True
            note("normal sale", LI.host_of(u), "ticket page opened",
                 " / ".join(filter(None, [node.get("eventStatus"), node.get("availability")])), u,
                 rr.get("fetched_at"), None, 1.1)
    if not cands:
        if evidence is not None:
            del evidence[ev0:]          # normal sale everywhere: nothing to vet
        return None
    if normal_fresh:
        # the live selling page (fresher than the collection) says scheduled / in stock: older flags lose weight
        for v, c in cands.items():
            if not any(s.startswith("fetch:") for s in c["srcs"]):
                c["w"] *= 0.35
    v, best = max(cands.items(), key=lambda kv: kv[1]["w"])
    conf = 1 - math.exp(-1.8 * best["w"])
    return dict(value=v, display_value=v, confidence=round(conf, 3), sources=sorted(best["srcs"]),
                obs_ids=best["obs"], method="fetch_confirmed" if any(s.startswith("fetch:") for s in best["srcs"])
                else "rule", reason=(f"seen {max(best['seen'])}" + ("; live page now shows normal sale"
                                                                      if normal_fresh else ""))[:200],
                alternatives_n=len(cands) - 1, agreement=1.0, alternatives=[k for k in cands if k != v],
                seen=max(best["seen"]))


def url_candidates(g):
    out = defaultdict(lambda: {"srcs": set(), "obs": [], "kind": set()})
    for r in g.itertuples():
        for col, kind in (("ticket_url", "ticket"), ("source_url", "source")):
            u = getattr(r, col)
            if not isinstance(u, str) or not u.startswith("http"):
                continue
            u = LI.rewrite_link(unwrap(u.strip()))          # LK1: white-label Eventim -> www.eventim.us
            k = canon_url(u)
            if not k or re.search(r"\.pdf(\?|$)", u, re.I):
                continue
            d = out[k]
            d["url"] = d.get("url") or u
            d["srcs"].add(r.source)
            d["obs"].append(r.obs_id)
            # a selling platform's own listing page is a ticket page
            d["kind"].add("ticket" if kind == "ticket" or (kind == "source" and r.source in SELLERS) else kind)
            if r.source == "eventbrite_api" and canon_url(unwrap(str(r.source_url or ""))) == k:
                d["own_api"] = True    # the Eventbrite API's own record of this event: its address is the event's page
    return out


def clean_link(u: str) -> str:
    k = canon_url(u)
    if not k:
        return u
    return "https://" + (k.split("?")[0] if re.search(r"(dice\.fm|eventbrite\.|ra\.co|songkick)", k) else k)


def choose_links(cands, matched_by_canon, ck, vweb: set, free: bool, event_id=None, pages=None, run_pages=frozenset()):
    """pages: RUNS.Pages over every listing; run_pages: pages confirmed for another night of this event's run."""
    tix, info = [], []
    for k, d in cands.items():
        r = ck.get(k)
        u = d["url"]
        tr = LI.tier((r or {}).get("final_url") or u)
        h = LI.host_of(u)
        own = any(h == w or h.endswith("." + w) for w in vweb)
        # LK2: never one show's page (search results, calendar file, widget file, festival-wide page): not a candidate
        if LI.not_event_page(u) or LI.not_event_page((r or {}).get("final_url")):
            continue
        outcome = (r or {}).get("outcome") or "unchecked"
        if r and LI.soft_dead(r):
            outcome = "dead"              # LK3: loads, but says the page is gone
        elif r and outcome in ("live", "redirected") and not (r.get("page_title") or "").strip() \
                and not (r.get("n_ld_events") or 0) and LI.host_renders_content(u):
            outcome = "empty"             # LK3: answered with nothing on a host whose pages normally show the event
        trusted = LI.host_trusted(u)      # LK4
        verdict = matched_by_canon.get(k, (None, "unchecked"))[1]
        node = matched_by_canon.get(k, (None, None))[0]
        alive = {"live": 1.0, "redirected": 0.95, "blocked": 0.8, "skipped_host_blocked": 0.8, "unchecked": 0.75,
                 "error": 0.5, "empty": 0.5, "dead": 0.0}.get(outcome, 0.5)
        same = {"same": 1.0, "ambiguous": 0.75, "no_ld": 0.9, "unchecked": 0.8, "same_name_other_date": 0.15,
                "other_event": 0.0}.get(verdict, 0.7)
        if outcome in ("blocked", "skipped_host_blocked"):
            same = 0.95   # a block says nothing about whether the page is this event
        # LK4: a page known to work (read and not gone), or not read on a host whose read pages almost all work
        works = verdict not in ("other_event", "same_name_other_date") and (
            outcome in ("live", "redirected") or (outcome in ("blocked", "skipped_host_blocked", "unchecked") and trusted))
        if d.get("own_api") and outcome == "unchecked":
            # fixcheck F4: the Eventbrite API returned this address for this very event, so an unchecked one counts as
            # live and the same event. A link check that found it dead or another event still wins.
            alive = 1.0
            same = 1.0 if verdict == "unchecked" else same
        listed = False
        if pages is not None:
            # ES17: the page lists this night by the venue's (or the seller's) own account, or it is the run's page and
            # was confirmed for another night. "Other date" on a page that covers the run is not a contradiction.
            own_page = pages.lists(k, event_id)
            run_page = k in run_pages or (own_page and pages.shared(k))
            if pages.wrong_night(u, k):
                if verdict != "same":
                    same = min(same, 0.5)       # one night's sale given for several nights: not this night's link
            elif outcome not in ("dead", "empty") and verdict != "other_event" and (
                    run_page or (own_page and verdict != "same_name_other_date")):
                listed, same, alive = True, max(same, 0.97), max(alive, 0.95)
        path = LI.path_of((r or {}).get("final_url") or u)
        generic = bool(LI.GENERIC_PATH.match(path)) and tr != "seller"
        addon = bool(LI.ADDON_RX.search(path))
        nsrc = len(d["srcs"])
        # ticket link
        if "ticket" in d["kind"] or tr in ("seller", "resale"):
            tw = {"seller": 1.0, "other": 0.9 if own else 0.8, "aggregator": 0.4, "resale": 0.25}[tr]
            sc = tw * alive * same * (0.3 if generic else 1) * (0.2 if addon else 1)
            sc = min(0.99, sc * (1 + 0.05 * (nsrc - 1)))
            tix.append(dict(url=clean_link(u), canon=k, score=round(sc, 3), tier=tr, outcome=outcome,
                            verdict=verdict, srcs=sorted(d["srcs"]), obs=d["obs"], generic=generic, listed=listed,
                            works=works))
        # info link: completeness of the page
        comp = 0.4
        if node:
            comp = 0.4 + 0.6 * sum(bool(node.get(f)) for f in ("startDate", "doorTime", "performers", "location",
                                                                "price_min", "age", "desc_len")) / 7
        iw = 1.0 if own else {"seller": 0.9, "other": 0.85, "aggregator": 0.7, "resale": 0.2}[tr]
        isc = iw * alive * same * comp * (0.5 if generic else 1)
        if listed and not generic:
            isc = max(isc, iw * alive * same * 0.65)
        info.append(dict(url=clean_link(u), canon=k, score=round(min(0.99, isc + 0.25) if (alive or not LI.enabled()) else 0.0, 3), tier=tr,
                         own=own, outcome=outcome, verdict=verdict, srcs=sorted(d["srcs"]), obs=d["obs"], listed=listed,
                         works=works))
    return tix, info


FORMATS: dict[str, dict] = {}   # venue -> how often its titles matched the listed performers (ES12c), filled in main()
BILLED: dict[str, set] = {}     # performer name -> events that list it (ES12b), filled in main()


def shown_venue(rec) -> str | None:
    v = rec.get("venue_name") or {}
    return v.get("display_value") or v.get("value")


def let_through(rec, shown, g, pf, venues, name_index, fr) -> dict:
    """ES10-ES12: what stands in for a missing event name or missing performers. Fills rec / shown; returns the basis."""
    basis = {"name": "title" if shown.get("name") else None, "performers": "listed" if shown.get("performers") else None}
    title = rec["name"]["value"] if rec.get("name") else None
    series = TR.series_of([title])
    if series and shown.get("name") and not shown.get("performers") and fr["fit_class"] in ("fit", "likely_fit") \
            and series["shown_without_names"] == "yes":
        basis["performers"] = "title only"      # ES21: a showcase series with no lineup given is still a show, under its own name
    if fr["fit_class"] not in ("fit", "likely_fit") or not (shown.get("date") and shown.get("venue_name") and shown.get("start")):
        return basis
    ans = TR.answer_for([title, *g["title"].dropna()], (rec.get("date") or {}).get("value"))

    def put(field, value, text, conf, method, reason):
        rec[field] = dict(value=value, display_value=text, confidence=conf, sources=sorted(set(g["source"])),
                          obs_ids=sorted(g["obs_id"]), method=method, reason=reason, alternatives_n=0, agreement=1.0,
                          alternatives=[])
        shown[field] = text is not None

    def put_acts(acts, method, reason):
        ks = [{"name": a, "performer_key": (name_index.get(key(a)) or {}).get("key"), "confidence": 0.9} for a in acts]
        put("performers", json.dumps(ks), " · ".join(acts), 0.9, method, reason)
        basis["performers"] = method
    # ES12: the act is in the title and in our performer records. Waverly's own answer wins over any reading
    if shown.get("name") and ans and ans["decision"] == "act" and ans.get("performers"):
        put_acts([x.strip() for x in ans["performers"].split(";") if x.strip()], "reviewed title", "data/curated/title_acts.csv")
    if shown.get("name") and not shown.get("performers"):
        if series and not ans:                  # "Winter Jazzfest: Skylar Tang": the act follows the series name
            one = TR.act_after_series(title, venues)
            if one:
                put_acts([one], "act after the series name", f"{series['series']}: {one}")
        elif not ans:
            hits = [a for a in TR.title_acts(title, venues)["acts"] if TR.match_known(a)]
            if hits:
                put_acts(hits, "known performer in title", "; ".join(
                    f"{a}: {TR.match_known(a)['how']}, {TR.match_known(a)['level']}" for a in hits)[:200])
            else:
                # ES12b (Waverly 2026-12-20): a strict reading of the title, only when nothing above named the act
                st = TR.strict_title_act(title, venues, BILLED, set(g["event_id"]))
                if st:
                    put_acts([st["act"]], "strict title reading", f"{st['act']}: {st['how']}"[:200])
                else:
                    # ES12c (Waverly 2026-12-31): everything else is trusted and this venue titles its shows with the act
                    ti = TR.title_is_act(title, shown_venue(rec), venues, g["source"], FORMATS, independent_sources)
                    if ti:
                        put_acts(ti["acts"], "title is the act", f"{'; '.join(ti['acts'])}: {ti['how']}"[:200])
    if ans and ans["decision"] in ("genre", "name") and shown.get("name") and not shown.get("performers"):
        basis["performers"] = "genre title" if ans["decision"] == "genre" else "title only"     # a person said so
        return basis
    # Waverly 2026-12-17: a missing price holds nothing back (some events are free); a link must be there to find out
    if not (shown.get("price") or shown.get("ticket_url") or shown.get("info_url")):
        return basis
    # ES18 (Waverly 2026-12-20): open mics and recitals stay; whoever plays is not announced, so the title is enough
    if shown.get("name") and not shown.get("performers") and not ans and TR.OPEN_STAGE_RX.search(title or ""):
        basis["performers"] = "title only"
        return basis
    # ES10: no event name, but the lineup is confident and seen repeatedly -> the performers are the name
    if not shown.get("name") and shown.get("performers") and "RA club listing" not in (fr["fit_reasons"] or ""):  # M5
        acts = rec["performers"]["display_value"].split(" · ")
        n2 = [TR.times_seen(a, g, pf, independent_sources) >= 2 for a in acts]
        if n2[0] and sum(n2) * 2 >= len(acts) and not any(TR.not_an_act(a) for a in acts):
            put("name", ", ".join(acts), ", ".join(acts), 0.9, "performers", "no confident event name; performers repeated")
            basis["name"] = "performers"
    # ES11: neither worked, and the wording is only genre terms
    if not (shown.get("name") and shown.get("performers")):
        best = next((x for x in [title, *g["title"].dropna()] if TR.genre_reading(x, venues)["fit"] == "full"), None)
        if best and not (ans and ans["decision"] == "hold"):
            if not shown.get("name"):
                put("name", best or title, best or title, 0.9, "genre", "genre terms only")
            basis["name"], basis["performers"] = "genre", basis["performers"] or "genre title"
    return basis


# ------------------------------------------------------------------ main ------
def main():
    thr = thresholds()
    ev, obs, perf, vkeys, dcon = load()
    BILLED.clear()
    BILLED.update(TR.billed_index(perf, obs))
    FORMATS.clear()
    FORMATS.update(TR.measure_formats(obs, perf))
    ck = checks_by_canon()
    dfeat_df = pd.read_parquet(OUT / "desc_features.parquet") if (OUT / "desc_features.parquet").exists() else None
    dfeat = {}
    if dfeat_df is not None:
        for r in dfeat_df[dfeat_df["field"] == "description"].to_dict("records"):
            dfeat[r["event_obs_id"]] = r
    vk = {r.event_id: list(r.ks) for r in vkeys.itertuples()}
    dconf_ids = set(dcon.loc[dcon["field"] == "date", "event_id"])
    # name index of performer identities for title-as-act
    name_index = {}
    for r in perf.itertuples():
        k = key(r.name_raw)
        if len(k) < 4:
            continue
        cur = name_index.get(k)
        lnk = r.link_basis == "link"
        if cur is None or (lnk and not cur["link"]):
            name_index[k] = {"key": r.performer_key, "link": lnk}
    obs_g = {k: v for k, v in obs.groupby("event_id")}
    # venue music / DJ shares for map fit, this window plus earlier ones
    from musicmap.eventdisplay.venue_history import with_history
    # the filter stage's record: every listing's tags and verdict (rule FT1); set-aside listings don't count for a room
    from musicmap.eventdisplay import filters as FL
    tagl = [FL.tags_of(r) for r in obs.itertuples()]
    verd = FL.verdicts(obs, tagl)
    FL.log_frame(obs, tagl, verd).to_parquet(OUT / "filter_log.parquet", index=False)
    # bare DJ mentions are left out too, as they were before they were collected: a room's share of music listings keeps
    # its meaning and its 0.7 / 0.9 limits
    music, dj = with_history(obs[[v is None and not FL.silent(t) for v, t in zip(verd, tagl)]])
    left = pd.Series([not FL.lends_nothing(v) for v in verd], index=obs.index)
    FIT.READER_DOUBT.clear()
    FIT.READER_DOUBT.update(obs.loc[[bool(v) and v["rule"] == "VF" and not FL.online_copy(v) for v in verd], "event_id"])
    out = ~left & left.groupby(obs["event_id"]).transform("any")            # shows with no other listing keep theirs: they are out anyway
    print(f"filter stage: {int((~left).sum())} listings set aside, {int(out.sum())} of them beside other listings of the show")
    gone = set(obs.loc[out, "obs_id"])
    obs, perf = obs[~out], perf[~perf["obs_id"].isin(gone)]                  # FT12
    FIT.VSTATS_DJ.clear()
    FIT.VSTATS_DJ.update(dj)
    FIT.VSTATS.clear()
    FIT.VSTATS.update(music)
    FIT.COMEDY_NAMES.clear()
    FIT.COMEDY_NAMES.update(FIT.comedy_names(obs, perf))
    music_obs = set(obs.loc[obs["source"].isin(MUSIC_ONLY - {"resident_advisor"}), "obs_id"])
    FIT.MUSIC_ACTS.clear()
    FIT.MUSIC_ACTS.update({key(n) for n in perf.loc[perf["obs_id"].isin(music_obs), "name_raw"].dropna()} - {""})
    perf_by_obs = {k: v for k, v in perf.groupby("obs_id")}
    fields_rows, ev_rows, fit_rows, link_choice, status_rows = [], [], [], [], []
    # ES15-ES17: runs of nights, and the pages that cover them
    nights = {e.event_id: e.date for e in ev.itertuples() if isinstance(e.date, str)}
    pages = RUNS.Pages(obs)
    grps = RUNS.groups(obs, nights, pages)
    run_of = {x: i for i, gr in enumerate(grps) for x in gr["events"]}
    names_by = obs.dropna(subset=["title"]).groupby("event_id")["title"].unique().to_dict()
    confirmed = defaultdict(set)            # run -> pages confirmed for at least one of its nights
    for x, i in run_of.items():
        g0 = obs_g.get(x)
        urls = [d["url"] for k, d in url_candidates(g0).items() if pages.shared(k)] if g0 is not None else []
        for u, _, _, verdict, _ in ld_for_event(urls, ck, nights[x], list(names_by.get(x, [])), []):
            if verdict == "same":
                confirmed[i].add(canon_url(u))
    stash = []
    for e in ev.itertuples():
        g = obs_g.get(e.event_id)
        if g is None:
            g = obs.iloc[0:0]
        venues = [v for v in g["venue_raw"].dropna().unique()]
        parts = [perf_by_obs[o] for o in g["obs_id"] if o in perf_by_obs]
        pf = pd.concat(parts) if parts else perf.iloc[0:0]
        cands = url_candidates(g)
        names0 = [x for x in g["title"].dropna().unique()]
        perfs0 = [x for x in pf["name_raw"].dropna().unique()] if len(pf) else []
        date0 = e.date if isinstance(e.date, str) else None
        matched = ld_for_event([d["url"] for d in cands.values()], ck, date0, names0, perfs0)
        matched_by_canon = {canon_url(m[0]): (m[2], m[3]) for m in matched}
        rec = {}
        ld_names = [(m[2]["name"], "fetch:" + LI.host_of(m[0])) for m in matched
                    if m[3] == "same" and m[2] and m[2].get("name") and m[1] == "seller"]
        rec["name"] = choose_name(g, venues, ld_names) if len(g) else None
        title_disp = rec["name"]["value"] if rec["name"] else None
        rec["performers"] = choose_performers(g, pf, venues, title_disp, name_index, thr["performer_each"]) \
            if len(g) else None
        drec, date_unconf, _ = choose_date(e, g, matched, dconf_ids) if len(g) else (None, True, "")
        rec["date"] = drec
        rec["start"] = choose_clock(g, matched, "start_local", "startDate", date0, "start") if len(g) else None
        rec["doors"] = choose_clock(g, matched, "doors_local", "doorTime", date0, "doors") if len(g) else None
        rec["end"] = choose_clock(g, matched, "end_local", "endDate", date0, "end") if len(g) else None
        if rec["doors"]:
            d_ = hhmm_min(rec["doors"]["value"][-5:])
            s_ = hhmm_min(rec["start"]["value"][-5:]) if rec["start"] else None
            bad = (s_ is not None and not (0 <= (s_ - d_) % 1440 <= 240)) or (s_ is None and 11 * 60 <= d_ <= 14 * 60)
            if bad:
                rec["doors"]["confidence"] = round(rec["doors"]["confidence"] * 0.2, 3)
                rec["doors"]["reason"] = (rec["doors"]["reason"] + "; doors implausible vs start (placeholder)")[:200]
        vrec = choose_venue(g, matched) if len(g) else None
        rec["venue_name"] = vrec
        if vrec and vrec.get("room"):
            rec["room"] = dict(value=vrec["room"], display_value=vrec["room"],
                               confidence=round(min(vrec["confidence"], conf_from(0.85 * vrec["room_srcs"])), 3),
                               sources=vrec["sources"], obs_ids=vrec["obs_ids"], method="rule",
                               reason="room stated by source", alternatives_n=0, agreement=1.0, alternatives=[])
        else:
            rec["room"] = None
        vweb = {LI.host_of(k.split(":", 1)[1]) for k in vk.get(e.event_id, []) if k.startswith("web:")}
        vweb |= {LI.host_of(w) for w in g["venue_web"].dropna()} if len(g) else set()
        vweb.discard("")
        tix, info = choose_links(cands, matched_by_canon, ck, vweb, False, e.event_id, pages,
                                 confirmed.get(run_of.get(e.event_id, -1), frozenset()))
        for m in matched:   # offers.url on matched pages as ticket candidates
            n = m[2]
            if m[3] == "same" and n and isinstance(n.get("offer_url"), str) and n["offer_url"].startswith("http"):
                ou = LI.rewrite_link(n["offer_url"])                     # LK1
                k = canon_url(ou)
                if k and k not in {t["canon"] for t in tix} and not LI.not_event_page(ou):   # LK2
                    tr = LI.tier(ou)
                    if tr in ("seller", "other"):
                        tix.append(dict(url=clean_link(ou), canon=k, score=0.8 if tr == "seller" else 0.7,
                                        tier=tr, outcome="unchecked", verdict="via_page", srcs=["fetch:" + LI.host_of(m[0])],
                                        obs=["fetch:" + m[0][:120]], generic=False, works=LI.host_trusted(ou)))
        # LK4: same order as before (score first); among equal scores a link known to work goes first, and a working
        # link that clears the bar is chosen over a higher-scored one that was never read or read empty.
        lk = LI.enabled()
        if lk:
            tix.sort(key=lambda x: (-x["score"], not x.get("works")))
            info.sort(key=lambda x: (-x["score"], not x.get("works"), not x["own"]))
        else:
            tix.sort(key=lambda x: -x["score"])
            info.sort(key=lambda x: (-x["score"], not x["own"]))
        primary = [t for t in tix if t["tier"] != "resale" and t["score"] > 0.05]
        resale_only = bool(tix) and not primary and any(t["tier"] == "resale" for t in tix)
        if tix:
            pool = primary or tix
            best = next((t for t in pool if t.get("works") and t["score"] >= thr["ticket_url"]), pool[0]) if lk \
                else pool[0]
            conf = best["score"] * (0.6 if resale_only else 1)
            rec["ticket_url"] = dict(value=best["url"], display_value=best["url"], confidence=round(conf, 3),
                                     sources=best["srcs"], obs_ids=best["obs"],
                                     method="fetch_confirmed" if best["outcome"] in ("live", "redirected") and
                                     best["verdict"] == "same" else "rule",
                                     reason=f"{best['tier']} link, page {best['outcome']}, {best['verdict']}"[:200],
                                     alternatives_n=len(tix) - 1, agreement=round(len(best["srcs"]) / max(1, len(g)), 3),
                                     alternatives=[t["url"] for t in tix[1:4]])
        else:
            rec["ticket_url"] = None
        if info:
            b = next((x for x in info if x.get("works") and x["score"] >= thr["info_url"]), info[0]) if lk else info[0]
            # LK4: a ticket link nobody could read gives way to a working page for this show on the venue's own site or
            # a box office (never to an aggregator listing, which would change the order of priority)
            if lk and rec["ticket_url"] and not best.get("works") and b.get("works") and b["score"] >= thr["info_url"] \
                    and (b["own"] or b["tier"] in ("seller", "other")) \
                    and rec["ticket_url"]["confidence"] >= thr["ticket_url"]:
                rec["ticket_url"]["confidence"] = round(thr["ticket_url"] - 0.01, 3)
                rec["ticket_url"]["reason"] = (rec["ticket_url"]["reason"] + "; not read, a working event page shown "
                                               "instead (LK4)")[:200]
            rec["info_url"] = dict(value=b["url"], display_value=b["url"], confidence=b["score"], sources=b["srcs"],
                                   obs_ids=b["obs"], method="fetch_confirmed" if b["outcome"] in ("live", "redirected")
                                   else "rule", reason=f"{'venue site' if b['own'] else b['tier']}, page {b['outcome']},"
                                                       f" {b['verdict']}{', listed for this night' if b.get('listed') else ''}"[:200],
                                   alternatives_n=len(info) - 1,
                                   agreement=round(len(b["srcs"]) / max(1, len(g)), 3),
                                   alternatives=[x["url"] for x in info[1:4]])
        else:
            rec["info_url"] = None
        th = LI.host_of(rec["ticket_url"]["value"]) if rec["ticket_url"] else None
        rec["price"] = choose_price(g, matched, th) if len(g) else None
        rec["age_policy"] = choose_age(g, matched, dfeat) if len(g) else None
        rec["status"] = choose_status(g, matched, dfeat, evidence=status_rows, event_id=e.event_id) if len(g) else None
        stash.append((e, g, pf, venues, matched, rec, date_unconf, tix, info, resale_only))
    run_log = RUNS.carry({s[0].event_id: {"rec": s[5], "night": nights[s[0].event_id]} for s in stash
                          if s[0].event_id in run_of}, grps, thr)
    for e, g, pf, venues, matched, rec, date_unconf, tix, info, resale_only in stash:
        # ---- map fit
        fr = FIT.score_event(e, g, pf, matched, dfeat, rec)
        fit_rows.append({"event_id": e.event_id, **fr})
        # ---- rows
        shown = {}
        for f in FIELDS:
            r = rec.get(f)
            if r is None:
                continue
            t = thr.get(f, 0.8)
            show = r["confidence"] >= t and r.get("display_value") not in (None, "")
            if f == "date" and date_unconf:
                show = False
            shown[f] = show
            fields_rows.append({"event_id": e.event_id, "field": f, "value": r["value"],
                                "display_value": r.get("display_value"), "confidence": float(r["confidence"]),
                                "show": bool(show), "sources": json.dumps(r["sources"]),
                                "obs_ids": json.dumps(r["obs_ids"][:40]), "method": r["method"],
                                "reason": (r.get("reason") or "")[:200], "alternatives_n": int(r["alternatives_n"]),
                                "agreement": float(r["agreement"]),
                                "alternatives": json.dumps(r.get("alternatives", [])[:4])})
        req = ["date", "venue_name", "name", "performers"]
        basis = let_through(rec, shown, g, pf, venues, name_index, fr)
        if any((rec.get(f) or {}).get("carried_from") for f in ("name", "performers", "venue_name")) and basis["name"] == "title":
            basis["name"] = "run"           # ES16: shown because of the run's other nights
        missing = [f for f in FIELDS if not shown.get(f)]
        req_missing = [f for f in req if not shown.get(f) and not (f == "performers" and basis["performers"] in ("genre title", "title only"))]
        fit_ok = fr["fit_class"] in ("fit", "likely_fit")
        reasons = [f"missing:{f}" for f in req_missing] + ([] if fit_ok else [f"fit:{fr['fit_class']}"])
        disp = (lambda f: rec[f]["display_value"] if rec.get(f) and shown.get(f) else None)
        time_conflict = bool(rec["start"] and rec["start"].get("tier") == "conflict")
        price_conflict = bool(rec["price"] and (rec["price"].get("tier") == "conflict" or
                                                       "free vs priced" in (rec["price"].get("flags") or [])))
        st_ = rec["start"].get("set_times") if rec["start"] and shown.get("start") else None
        needs_review = bool((e.review_flag if isinstance(e.review_flag, str) else None) or time_conflict or
                            price_conflict or
                            (rec["date"] and rec["date"]["confidence"] < 0.9 and fit_ok) or
                            fr["fit_class"] == "borderline" or
                            (rec["name"] and rec["name"]["alternatives_n"] and rec["name"]["agreement"] < 0.6))
        st = rec["status"]
        ev_rows.append({
            "event_id": e.event_id, "event_kind": e.event_kind, "scope": e.scope,
            "name": disp("name"), "performers": disp("performers"), "date": disp("date"), "start": disp("start"),
            "times_text": fmt_times(st_) if st_ else None, "start_rule": (rec["start"] or {}).get("tier"),
            "price_rule": (rec["price"] or {}).get("tier"), "time_conflict": time_conflict,
            "price_conflict": price_conflict,
            "doors": disp("doors"), "end": disp("end"), "venue_name": disp("venue_name"), "room": disp("room"),
            "ticket_url": disp("ticket_url"), "info_url": disp("info_url"), "price": disp("price"),
            "age_policy": disp("age_policy"), "status": disp("status"),
            "status_seen": st.get("seen") if st and shown.get("status") else None,
            **{f"conf_{f}": (float(rec[f]["confidence"]) if rec.get(f) else None) for f in FIELDS},
            "fit_confidence": fr["fit_confidence"], "fit_class": fr["fit_class"],
            "fit_category": fr["fit_category"], "fit_reasons": fr["fit_reasons"],
            "parent_id": e.parent_id, "same_night_group": e.same_night_group, "series_id": e.series_id,
            "addon_of": e.addon_of, "borough": e.borough, "n_sources": int(e.n_sources) if pd.notna(e.n_sources) else 0,
            "sources": e.sources, "first_source": first_source(e.sources, g),
            "displayable": not req_missing and fit_ok, "not_displayable_reasons": json.dumps(reasons),
            "missing_fields": json.dumps(missing), "date_unconfirmed": bool(date_unconf),
            "needs_review": needs_review, "resale_only": resale_only,
            "review_flag": e.review_flag if isinstance(e.review_flag, str) else None,
            "time_swaps": json.dumps((rec["start"] or {}).get("swaps", [])) if rec.get("start") else "[]",
            "name_basis": basis["name"], "performers_basis": basis["performers"],
        })
        link_choice.append({"event_id": e.event_id,
                            "ticket_candidates": json.dumps([{k: t[k] for k in ("url", "score", "tier", "outcome",
                                                                                 "verdict")} for t in tix[:6]]),
                            "info_candidates": json.dumps([{k: t[k] for k in ("url", "score", "tier", "outcome",
                                                                               "verdict", "own")} for t in info[:6]])})
    fd = pd.DataFrame(fields_rows)
    ed = pd.DataFrame(ev_rows)
    fm = pd.DataFrame(fit_rows)
    for j, o in TR.other_sets(ed):          # ES14
        if not ed.at[j, "performers"] or ed.at[j, "performers"] != ed.at[j, "performers"]:
            ed.at[j, "performers"], ed.at[j, "performers_basis"] = ed.at[o, "performers"], "other set"
        ed.at[j, "displayable"], ed.at[j, "not_displayable_reasons"] = True, "[]"
    single = promote(ed)                    # L1b: "festivals" that are one show
    trim_set_times(ed)
    for eid, other in TR.hold_duplicates(ed[ed.event_kind.eq("performance")]).items():
        j = ed.index[ed.event_id == eid]
        ed.loc[j, "displayable"] = False
        ed.loc[j, "not_displayable_reasons"] = json.dumps([f"duplicate_of:{other}"])
    OUT.mkdir(parents=True, exist_ok=True)
    WORK.mkdir(parents=True, exist_ok=True)
    fd.to_parquet(OUT / "display_fields.parquet", index=False)
    ed.to_parquet(OUT / "event_display.parquet", index=False)
    # review list (rules T4, P5): displayable events whose sources disagree on start time or price
    rv = ed[(ed["time_conflict"] | ed["price_conflict"]) & ed["displayable"]]
    alt = fd[fd["field"].isin(["start", "price"])].set_index(["event_id", "field"])
    rows = []
    for r in rv.itertuples():
        for f, on in (("start", r.time_conflict), ("price", r.price_conflict)):
            if on and (r.event_id, f) in alt.index:
                a = alt.loc[(r.event_id, f)]
                rows.append({"event_id": r.event_id, "date": r.date, "venue": r.venue_name, "name": r.name,
                             "field": f, "reason": a["reason"], "sources": a["sources"], "values": a["value"]})
    REVIEW.mkdir(parents=True, exist_ok=True)
    pd.DataFrame(rows, columns=["event_id", "date", "venue", "name", "field", "reason", "sources", "values"]) \
        .sort_values(["field", "date", "venue"]).to_csv(REVIEW / "time_price_conflicts.csv", index=False)
    single.sort_values(["did", "date", "venue"]).to_csv(REVIEW / "single_shows.csv", index=False)
    print("L1b", single.did.value_counts().to_dict())
    fm.to_parquet(OUT / "map_fit.parquet", index=False)
    pd.DataFrame(run_log, columns=["event_id", "date", "field", "value", "from_event", "from_date", "own_confidence",
                                   "nights"]).to_csv(REVIEW / "run_carried.csv", index=False)
    write_status_evidence(status_rows, ed)
    TR.group_sizes(obs, ed).to_csv(REVIEW / "group_size_conflicts.csv", index=False)
    TR.title_review(ed, fd, obs).to_csv(REVIEW / "title_review.csv", index=False)
    TR.format_watch(ed, FORMATS).to_csv(REVIEW / "title_formats_watch.csv", index=False)      # ES12c, read by quality check Q9
    ed[ed.displayable & ed.performers_basis.eq("title is the act")][["event_id", "date", "venue_name", "name", "performers", "sources"]] \
        .sort_values(["venue_name", "name", "date"]).to_csv(REVIEW / "title_is_act.csv", index=False)
    pd.DataFrame(link_choice).to_parquet(WORK / "link_choice.parquet", index=False)
    write_desc_choice(ev, obs, dfeat_df, ck)
    write_link_checks(ck)
    print(f"events {len(ed)}; displayable {int(ed.displayable.sum())}; date_unconfirmed {int(ed.date_unconfirmed.sum())}")
    print(fm.fit_class.value_counts().to_string())
    print(fd.groupby("field").agg(n=("show", "size"), shown=("show", "sum")).to_string())
    return ed, fd, fm


def write_status_evidence(rows: list[dict], ed: pd.DataFrame):
    """ES19: one row per sighting of a sold-out / cancelled / postponed ... status, kept across builds of a window."""
    cols = ["event_id", "date", "venue", "event", "status", "source", "how", "wording", "url", "seen_at", "weight",
            "status_shown", "on_map", "obs_id", "first_recorded"]
    d = ed.set_index("event_id")
    n = pd.DataFrame(rows, columns=["event_id", "status", "source", "how", "wording", "url", "seen_at", "obs_id", "weight"])
    n["date"], n["venue"] = n.event_id.map(d["date"]), n.event_id.map(d["venue_name"])
    n["event"] = n.event_id.map(d["name"]).fillna(n.event_id.map(d["performers"]))
    n["first_recorded"] = pd.Timestamp.now(tz="UTC").strftime("%Y-%m-%d")
    p = OUT / "status_evidence.csv"
    if p.exists():
        n = pd.concat([pd.read_csv(p, dtype={"obs_id": str}), n], ignore_index=True)
    n["status_shown"] = n.event_id.map(d["status"])
    n["on_map"] = n.event_id.map(d["displayable"]).fillna(False).astype(bool)
    n["seen_day"] = n.seen_at.astype(str).str[:10]
    n = n[cols + ["seen_day"]].drop_duplicates(["event_id", "status", "source", "how", "url", "seen_day"]).drop(columns="seen_day")
    n.sort_values(["date", "venue", "event_id", "seen_at"], na_position="last").to_csv(p, index=False)
    print(f"status evidence: {len(n)} sightings of {n.event_id.nunique()} events")


def write_desc_choice(ev, obs, dfeat_df, ck):
    """Best and second-best description pointers per event (no text)."""
    rows = []
    if dfeat_df is None:
        dfeat_df = pd.DataFrame(columns=["event_obs_id", "source", "field", "len", "hash"])
    d = dfeat_df.merge(obs[["obs_id", "event_id"]], left_on="event_obs_id", right_on="obs_id", how="inner")
    # fetched JSON-LD descriptions on matched selling / venue pages
    def score(r) -> tuple[float, str]:
        src = r["source"]
        t = trust(src)
        L = r["len"] or 0
        s = 0.35 * t + 0.25 * min(1.0, math.log1p(L) / math.log1p(1200))
        why = [f"{src} {r['field']} {L} chars"]
        if r.get("names_n", 0):
            s += 0.15 * min(1.0, r["name_hits"] / max(1, r["names_n"]))
            if r["name_hits"]:
                why.append("names the acts")
        s += 0.1 * (r.get("title_hit") or 0)
        info = min(3, (r.get("n_settime") or 0) > 0) + (r.get("n_price", 0) > 0) + bool(r.get("has_age"))
        s += 0.04 * info
        if info:
            why.append("has time/price/age")
        bs = r.get("boiler_share") or 0
        if bs > 0.3:
            s -= 0.3 * bs
            why.append(f"boilerplate {bs:.0%}")
        if (r.get("hash_repeat") or 1) > 3:
            s -= 0.2
            why.append(f"text repeated on {int(r['hash_repeat'])} listings")
        if r.get("n_boiler", 0) >= 3:
            s -= 0.05
        if r.get("truncated"):
            s -= 0.08
            why.append("truncated")
        if (r.get("dates_other") or 0) > 0 and not (r.get("dates_same") or 0):
            s -= 0.25
            why.append("mentions another date")
        if L < 40:
            s -= 0.2
        if src in ("donyc", "songkick", "jambase") and L < 260:
            s -= 0.35          # listing templates ("X at Venue in City, Day. Tickets, set times ...")
            why.append("listing template text")
        return round(s, 3), "; ".join(why)
    for eid, gg in d.groupby("event_id"):
        cand = []
        for r in gg.to_dict("records"):
            sc, why = score(r)
            cand.append((sc, r, why))
        cand.sort(key=lambda x: -x[0])
        best = cand[0]
        second = next((c for c in cand[1:] if c[1]["source"] != best[1]["source"] and c[1]["hash"] != best[1]["hash"]),
                      next((c for c in cand[1:] if c[1]["hash"] != best[1]["hash"]), None))
        row = {"event_id": eid}
        for tag, c in (("best", best), ("second", second)):
            if c is None:
                for k in ("obs_id", "source", "field", "length", "hash", "score", "reason"):
                    row[f"{tag}_{k}"] = None
                continue
            sc, r, why = c
            row.update({f"{tag}_obs_id": r["event_obs_id"], f"{tag}_source": r["source"], f"{tag}_field": r["field"],
                        f"{tag}_length": int(r["len"]), f"{tag}_hash": r["hash"], f"{tag}_score": sc,
                        f"{tag}_reason": why[:200]})
        row["candidates_n"] = len(cand)
        rows.append(row)
    pd.DataFrame(rows).to_parquet(OUT / "description_choice.parquet", index=False)


def write_link_checks(ck):
    if not ck:
        return
    df = pd.DataFrame(list(ck.values()))
    keep = ["canon", "url", "host", "outcome", "status", "final_url", "redirects", "content_type", "page_title",
            "og_title", "n_ld_events", "ld_events", "text_status", "text_age", "elapsed_s", "error", "fetched_at"]
    for k in keep:
        if k not in df:
            df[k] = None
    df[keep].to_parquet(OUT / "link_checks.parquet", index=False)


if __name__ == "__main__":
    main()
