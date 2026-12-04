"""Choose user-facing display values for every trusted performer (confirmed or highly certain).

    python -m musicmap.performerdisplay.build

Reads data/performers/ (read-only), writes data/performerdisplay/:
  performer_display.parquet   one row per performer (name, one link per site, bio pointers, identifiers, flags)
  display_fields.parquet      one row per performer x field (value, source, alternatives, confidence, reason, stale)
  display_history.parquet     every replaced value (append-only)
  performer_ids.parquet       performer_id -> every identifier, one row each
  performer_display_events.parquet  events each trusted performer is linked to (confirmed: performer_events;
                              highly certain: same name + same link on a displayable event)
  performerdisplay.duckdb     (gitignored) views performer_card and performer_schedule

Every run recomputes all candidates from the current inputs and merges with the stored values: a better value
replaces the stored one (old value -> history), a value whose inputs disappeared is kept and flagged stale.
performer_id is never changed.
"""
from __future__ import annotations

import json
import re
from collections import Counter, defaultdict
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import urlsplit

import duckdb
import pandas as pd

from musicmap.performers.names import fold, segments

ROOT = Path(__file__).resolve().parents[2]
IN = ROOT / "data/performers"
OUT = ROOT / "data/performerdisplay"
DISPLAY = ROOT / "data/eventdisplay"
REV = OUT / "review"

SITES = ["website", "spotify", "apple_music", "bandcamp", "youtube", "soundcloud", "tidal", "deezer", "audiomack"]
FIELDS = ["display_name"] + [f"{s}_url" for s in SITES] + ["bio_best", "bio_second"]
# own-media profiles: deliberate profile names first, website last (titles carry furniture / design caps)
OWN_PRIORITY = {"spotify": 0, "apple_music": 0, "tidal": 0, "deezer": 0, "bandcamp": 1, "audiomack": 1,
                "soundcloud": 2, "youtube": 2, "website": 3}
OK_OUTCOMES = {"live", "redirected"}
NAME_FIELDS_PROFILE = {"og:title", "twitter:title", "title", "bandcamp:title", "og:site_name", "ld:MusicGroup",
                       "ld:Person", "ld:PerformingGroup", "ld:ProfilePage"}
# trailing furniture on a page's name ("Turbo Goth OFFICIAL", "April Varner Music", "Thesaurus Rex Band");
# stripped only when what is left is the performer's name
TAIL_RX = re.compile(r"\s*[-–|:,]?\s*\b(official(\s+(web\s*site|website|site|page|channel|music))?|music|band|"
                     r"hq|vevo|tv|jazz)\s*$", re.I)
POSS_RX = re.compile(r"[’']s$")  # "Alexander Claffy's Official Website" -> "Alexander Claffy"
HEAD_RX = re.compile(r"^\s*(home|welcome( to)?|music|tour|news|band)\s*[-–|:]\s*", re.I)
BIO_FLOOR = 0.35


def nn(x):
    """None for every missing marker (None, NaN, pd.NA)."""
    try:
        return None if x is None or pd.isna(x) else x
    except (TypeError, ValueError):
        return x


def now() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def jl(x) -> list:
    if x is None or (isinstance(x, float) and pd.isna(x)):
        return []
    if isinstance(x, (list, tuple)):
        return list(x)
    if hasattr(x, "tolist"):
        return list(x.tolist())
    try:
        v = json.loads(x)
    except (TypeError, ValueError):
        return [x]
    return v if isinstance(v, list) else [v]


def demojibake(s: str) -> str:
    if isinstance(s, str) and "â" in s:
        try:
            return s.encode("latin-1").decode("utf-8")
        except (UnicodeEncodeError, UnicodeDecodeError):
            return s
    return s


def case_style(s: str) -> str:
    """'upper' also for near-all-caps designs ("JON McLAUGHLIN": 12 of 13 letters capital)."""
    letters = [ch for ch in s if ch.isalpha()]
    if not letters:
        return "mixed"
    up = sum(ch.isupper() for ch in letters) / len(letters)
    if up == 1 or (up >= 0.85 and len(letters) >= 8):
        return "upper"
    if up == 0:
        return "lower"
    return "mixed"


def clean_name(s: str) -> str:
    s = demojibake(s or "").replace("\n", " ")
    s = re.sub(r"\s+", " ", s).strip(" \t-–—|:·•\"'")
    return s


# ---------------------------------------------------------------- inputs

def load() -> dict:
    r = lambda p: pd.read_parquet(IN / p)
    D = {"P": r("performers.parquet"), "N": r("performer_names.parquet"), "L": r("performer_links.parquet"),
         "DS": r("performer_descriptions.parquet"), "PE": r("performer_events.parquet"),
         "REG": r("performer_registry.parquet"), "E": r("ledger/entities.parquet"),
         "LO": r("ledger/link_observations.parquet"), "PG": r("fetch/pages.parquet"),
         "BF": r("fetch/bio_features.parquet"), "MB": r("fetch/mb.parquet")}
    ED = pd.read_parquet(DISPLAY / "event_display.parquet")
    D["ED"] = ED[ED.displayable].copy()
    return D


def trusted_set(D) -> pd.DataFrame:
    P, E = D["P"], D["E"]
    rows = [{"performer_id": p.performer_id, "trust_tier": "confirmed", "base_name": p.display_name}
            for p in P.itertuples()]
    conf = set(P.performer_id)
    hc = E[(E.confidence_level == "highly certain") & ~E.performer_id.isin(conf)]
    for pid, g in hc.groupby("performer_id"):
        names = Counter(n for x in g.names_seen for n in jl(x))
        rows.append({"performer_id": pid, "trust_tier": "highly_certain", "base_name": names.most_common(1)[0][0]})
    return pd.DataFrame(rows)


# ---------------------------------------------------------------- names

def page_name(names_json, targets: set[str], link_type: str):
    """the performer's own styling on one page -> (styling, field, name_field) or None.
    Only strings that fold to one of the performer's names count; h1 headings are design text and only count when
    nothing else on the page names the performer and they are not all caps / all lowercase."""
    try:
        names = json.loads(names_json) if isinstance(names_json, str) else []
    except ValueError:
        names = []
    hits = []  # (styling, field)
    for field, val in names:
        if not isinstance(val, str) or not val.strip():
            continue
        val = demojibake(val)
        cands = set()
        for seg in segments(val):
            for s in (seg, TAIL_RX.sub("", seg), HEAD_RX.sub("", seg), TAIL_RX.sub("", HEAD_RX.sub("", seg))):
                s = clean_name(s)
                s2 = clean_name(TAIL_RX.sub("", s))
                for x in (s, s2, clean_name(POSS_RX.sub("", s2))):
                    if x and fold(x) in targets:
                        cands.add(x)
        for x in cands:
            hits.append((x, field.split("/")[0]))
    if not hits:
        return None
    weight = Counter()
    fields = defaultdict(list)
    for s, f in hits:
        is_h1 = f.startswith("h1_")
        if is_h1:
            continue
        w = 1.0 if (link_type != "website" or f not in ("title", "twitter:title")) else 0.8
        weight[s] += w
        fields[s].append(f)
    if not weight:  # only design headings name the performer
        h1 = [s for s, f in hits if case_style(s) == "mixed"]
        if not h1:
            return None
        return h1[0], "h1", False
    best = sorted(weight.items(), key=lambda kv: (-kv[1], case_style(kv[0]) != "mixed", kv[0]))[0][0]
    return best, fields[best][0], True


def profile_main_name(names_json) -> str | None:
    try:
        names = dict((f, v) for f, v in json.loads(names_json)) if isinstance(names_json, str) else {}
    except ValueError:
        return None
    for f in ("og:title", "bandcamp:title", "ld:MusicGroup", "title"):
        if names.get(f):
            seg = segments(names[f])
            return clean_name(seg[1] if len(seg) > 1 and f == "title" else seg[0])
    return None


def choose_name(page_votes: list[dict], listing: Counter, base_name: str):
    """page_votes: [{styling, site, url_norm, field}] one per own-media profile."""
    if page_votes:
        cnt = Counter(v["styling"] for v in page_votes)
        top = max(cnt.values())
        tied = [s for s, n in cnt.items() if n == top]

        def prio(s):
            return min(OWN_PRIORITY.get(v["site"], 9) for v in page_votes if v["styling"] == s)
        tied.sort(key=lambda s: (-listing.get(s, 0), prio(s), case_style(s) != "mixed", s))
        name = tied[0]
        conf = "high" if len(cnt) == 1 else "medium"
        src = [f'{v["site"]}:{v["url_norm"]}' for v in page_votes if v["styling"] == name]
        if len(cnt) == 1:
            reason = f"own media agree ({len(page_votes)} profile(s))"
        elif len(tied) > 1:
            reason = (f"own media differ in styling; tie {dict(cnt)} broken by "
                      + ("listing usage" if listing.get(name, 0) > max(listing.get(t, 0) for t in tied[1:])
                         else "profile type (streaming / Bandcamp before website)"))
        else:
            reason = f"most consistent own-media styling {dict(cnt)}"
        alts = [{"value": s, "source": [f'{v["site"]}:{v["url_norm"]}' for v in page_votes if v["styling"] == s]}
                for s in cnt if s != name]
        alts += [{"value": s, "source": [f"listings x{n}"]} for s, n in listing.items()
                 if s != name and s not in cnt]
        return name, conf, "own_media", src, reason, alts
    if listing:
        name = sorted(listing.items(), key=lambda kv: (-kv[1], case_style(kv[0]) != "mixed", kv[0]))[0][0]
        alts = [{"value": s, "source": [f"listings x{n}"]} for s, n in listing.items() if s != name]
        return name, "low", "listings", [f"listings x{listing[name]}"], "no own-media name; most-used listing name", alts
    return base_name, "low", "dataset", ["performers.display_name"], "no own-media or listing name", []


# ---------------------------------------------------------------- links

def reg_domain(host: str) -> str:
    parts = host.split(".")
    if len(parts) >= 3 and parts[-2] in ("co", "com", "org", "net") and len(parts[-1]) == 2:
        return ".".join(parts[-3:])
    return ".".join(parts[-2:])


def yt_channel(page) -> str | None:
    if page is None:
        return None
    for o in jl(page.get("outbound")):
        m = re.search(r"youtube\.com/channel/(UC[\w-]{22})", (o or {}).get("url", "") if isinstance(o, dict) else "")
        if m:
            return m.group(1)
    return None


def yt_handle_case(handle: str, page, raw_url) -> str:
    for u in [raw_url, page.get("url") if page is not None else None,
              *(jl(page.get("redirects")) if page is not None else []),
              page.get("final_url") if page is not None else None]:
        if isinstance(u, str):
            m = re.search(r"/@([\w.\-]+)", u)
            if m and m.group(1).lower() == handle.lower():
                return m.group(1)
    return handle


def resolve_link(link_type: str, url_norm: str, page, raw_url, name_folds: set[str]) -> dict:
    """-> {identity, display_url, url_norm, ok, problem, note}"""
    out = {"identity": url_norm, "display_url": None, "url_norm": url_norm, "ok": True, "problem": None,
           "note": None, "handle": False}
    if link_type == "website":
        if page is not None and (page.get("outcome") == "dead" or bool(page.get("parked"))):
            out.update(ok=False, problem="website_dead_or_parked")
            return out
        fu = page.get("final_url") if page is not None and page.get("outcome") in OK_OUTCOMES else None
        host = (urlsplit(fu).hostname or "").lower() if isinstance(fu, str) else ""
        if not host:
            raw = raw_url if isinstance(raw_url, str) and raw_url else "https://" + url_norm
            host = (urlsplit(raw if "://" in raw else "https://" + raw).hostname or url_norm).lower()
            out["note"] = "page not loaded at fetch; anchor host kept"
        bare = re.sub(r"^www\d?\.", "", host)
        if reg_domain(bare) != reg_domain(url_norm):
            compact = re.sub(r"[^a-z0-9]", "", bare)
            if any(f and f.replace(" ", "") in compact for f in name_folds) or \
                    any(f and f.split()[0] in compact and len(f.split()[0]) >= 5 for f in name_folds):
                out["note"] = f"{url_norm} redirects to {bare} (carries the performer's name)"
                out["problem"] = f"website_redirects_to_other_domain:{bare}"
            else:
                out.update(ok=False, problem=f"website_redirects_elsewhere:{bare}")
                return out
        out.update(display_url=f"https://{host}/", url_norm=bare, identity=bare)
        return out
    kind = url_norm.split(":", 1)
    if link_type == "spotify":
        i = url_norm.split(":")[-1]
        out["display_url"] = f"https://open.spotify.com/artist/{i}"
    elif link_type == "apple_music":
        i = url_norm.split(":")[-1]
        out["display_url"] = f"https://music.apple.com/us/artist/{i}"
    elif link_type == "tidal":
        out["display_url"] = f"https://tidal.com/artist/{url_norm.split(':')[-1]}"
    elif link_type == "deezer":
        out["display_url"] = f"https://www.deezer.com/artist/{url_norm.split(':')[-1]}"
    elif link_type == "bandcamp":
        sub = kind[1]
        out["display_url"] = f"https://{sub}.bandcamp.com/"
        out["identity"] = f"bandcamp:{sub}"
    elif link_type == "soundcloud":
        out["display_url"] = f"https://soundcloud.com/{url_norm.split('/', 1)[1]}"
    elif link_type == "audiomack":
        out["display_url"] = f"https://audiomack.com/{url_norm.split('/', 1)[1]}"
    elif link_type == "youtube":
        body = kind[1]
        ch = body.split(":", 1)[1] if body.startswith("channel:") else yt_channel(page)
        out["identity"] = f"youtube:channel:{ch}" if ch else url_norm
        if body.startswith("@"):
            h = yt_handle_case(body[1:], page, raw_url)
            out.update(display_url=f"https://www.youtube.com/@{h}", handle=True)
        elif ch:
            out["display_url"] = f"https://www.youtube.com/channel/{ch}"
            if not body.startswith("channel:"):
                out["note"] = f"legacy {body} URL resolved to its channel ID"
        else:
            typ, val = body.split(":", 1)
            out["display_url"] = f"https://www.youtube.com/{typ}/{val}"
            out["note"] = "legacy YouTube URL; channel ID not on a fetched page"
            out["problem"] = "youtube_legacy_form"
        if out["identity"].startswith("youtube:channel:"):
            out["url_norm"] = out["identity"]
    else:
        out.update(ok=False, problem=f"unsupported:{link_type}")
    return out


# ---------------------------------------------------------------- bios

def bio_tier(source: str, ref, website_norms: set[str]) -> int:
    if source == "fetch:anchor" or source == "fetch:hop2":
        return 0 if ref in website_norms else 1
    if isinstance(source, str) and source.startswith("fetch:"):
        return 2
    return 3


def score_feature(b, trust: float) -> float:
    return round(0.35 * trust + 0.25 * min(b.length / 800, 1) + 0.15 * bool(b.mentions_name)
                 + 0.1 * bool(b.first_person_or_bio) - 0.25 * bool(b.cookie_or_nav) - 0.15 * bool(b.truncated)
                 - 0.2 * (b.repeat_keys > 2) - 0.3 * (b.length < 80), 3)


def pick_bios(cands: list[dict]) -> list[dict]:
    """cands: {tier, score, pointer...}. Usable (score >= floor) first, then own site > streaming/Bandcamp >
    platform page > listing, then score."""
    seen, out = set(), []
    cands = [c for c in cands if c["score"] is None or c["score"] >= 0]
    for c in sorted(cands, key=lambda c: (c["score"] is None or c["score"] < BIO_FLOOR, c["tier"],
                                          -(c["score"] or -9))):
        if c["hash"] in seen:
            continue
        seen.add(c["hash"])
        out.append(c)
    return out


# ---------------------------------------------------------------- per performer

def compute(D) -> tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame, pd.DataFrame]:
    T = trusted_set(D)
    P, N, L, DS, E, LO, PG, BF, MB, REG, PE, ED = (D[k] for k in
                                                   ("P", "N", "L", "DS", "E", "LO", "PG", "BF", "MB", "REG", "PE",
                                                    "ED"))
    pages = {r["url_norm"]: r for r in PG.to_dict("records")}
    disp_events = set(ED.event_id)
    ed_date = dict(zip(ED.event_id, ED.date))
    run_at = now()
    fields, flags_by, ids, events = [], {}, [], []

    for t in T.itertuples():
        pid, tier = t.performer_id, t.trust_tier
        flags = []
        ents = E[E.performer_id == pid]
        # ---- known names (variants excluded)
        known = {t.base_name} | set(N[(N.performer_id == pid) & (N.kind != "variant")].name)
        targets = {fold(n) for n in known if fold(n)}
        # ledger names only when they are the same name (variants such as "X and IGS 7" stay out)
        known |= {n for x in ents.names_seen for n in jl(x) if fold(n) in targets}
        # ---- verified links
        if tier == "confirmed":
            ll = L[(L.performer_id == pid) & (L.role == "anchor")]
            links = [{"link_type": r.link_type, "url_norm": r.url_norm, "url": r.url,
                      "source": "performer_links (" + str(r.verified_by) + ")"} for r in ll.itertuples()]
        else:
            links = [{"link_type": r.link_type, "url_norm": r.url_norm, "url": None,
                      "source": f"ledger entity ({r.independent_sightings} independent sightings)"}
                     for r in ents.itertuples()]
        links = [l for l in links if l["link_type"] in SITES]
        # dedupe identical url_norms
        links = list({l["url_norm"]: l for l in links}.values())
        # ---- name votes from own media
        votes, seen_ident = [], set()
        resolved = []
        for l in links:
            pg = pages.get(l["url_norm"])
            raw = l["url"] if isinstance(l["url"], str) else (pg.get("url") if pg else None)
            res = resolve_link(l["link_type"], l["url_norm"], pg, raw, targets)
            res.update(link_type=l["link_type"], anchor=l["url_norm"], source=l["source"])
            usable_page = pg is not None and pg.get("outcome") in OK_OUTCOMES and not bool(pg.get("parked"))
            pn = page_name(pg.get("names"), targets, l["link_type"]) if usable_page else None
            res["page_names_performer"] = pn is not None
            if tier == "highly_certain" and res["ok"] and pn is None:
                res.update(ok=False, problem="link_unverified_no_name_on_page" if usable_page else
                           "link_unverified_page_not_loaded")
            resolved.append(res)
            if pn and pn[2]:
                key = (l["link_type"], res["identity"])
                if key not in seen_ident:
                    seen_ident.add(key)
                    votes.append({"styling": pn[0], "site": l["link_type"], "url_norm": l["url_norm"],
                                  "field": pn[1]})
            elif usable_page and l["link_type"] != "website" and res["ok"]:
                mn = profile_main_name(pg.get("names"))
                if mn and fold(mn) not in targets:
                    flags.append(f"profile_name_differs:{l['link_type']}={mn}")
        # ---- listing names (same link or platform id, folded name equal)
        idset = {l["url_norm"] for l in links} | set(ents.url_norm)
        for x in ents.platform_ids:
            for p in jl(x):
                if isinstance(p, str) and "=" in p:
                    idset.add(p.split("=", 1)[1])
        sl = L[(L.performer_id == pid) & (L.role == "supporting")]
        idset |= set(sl.url_norm)
        lo = LO[LO.url_norm.isin(idset)].copy()
        lo = lo[lo.name_raw.map(lambda s: fold(s) in targets)]
        listing = Counter()
        for (nm, _ev, _src), _ in lo.groupby(["name_raw", "event_id", "source"], dropna=False):
            listing[clean_name(nm)] += 1
        name, nconf, nbasis, nsrc, nreason, nalts = choose_name(votes, listing, t.base_name)
        style = case_style(name)
        if style != "mixed" and nbasis == "own_media":
            supp = [v for v in votes if v["styling"] == name]
            if all(v["site"] == "website" for v in supp):
                flags.append(f"case_style_from_website_only:{style}")
        if nconf == "low":
            flags.append("name_from_listings_only")
        fields.append({"performer_id": pid, "field": "display_name", "value": name, "value_norm": fold(name),
                       "source": json.dumps(nsrc), "alternatives": json.dumps(nalts, ensure_ascii=False),
                       "confidence": nconf, "reason": nreason, "basis": nbasis})
        # ---- links: one per site
        by_site = defaultdict(list)
        for r in resolved:
            by_site[r["link_type"]].append(r)
        shown_any = False
        for site in SITES:
            rs = by_site.get(site, [])
            okr = [r for r in rs if r["ok"]]
            bad = [r for r in rs if not r["ok"]]
            alts = [{"value": r["display_url"] or r["anchor"], "url_norm": r["url_norm"], "source": r["source"],
                     "problem": r["problem"]} for r in rs]
            row = {"performer_id": pid, "field": f"{site}_url", "value": None, "value_norm": None,
                   "source": None, "alternatives": json.dumps(alts), "confidence": None, "reason": None,
                   "basis": None}
            idents = sorted({r["identity"] for r in okr})
            if not rs:
                row["reason"] = "no verified link"
                row["basis"] = "none"
            elif len(idents) > 1:
                row.update(reason=f"two or more different links on this site ({len(idents)}); left blank",
                           basis="blank_two_links")
                flags.append(f"two_links:{site}")
            elif not okr:
                row.update(reason="; ".join(sorted({str(r['problem']) for r in bad})), basis="blank_problem")
                flags.extend(f"{site}:{r['problem']}" for r in bad)
            else:
                grp = [r for r in okr if r["identity"] == idents[0]]
                pick = next((r for r in grp if r["handle"]), None) or \
                    next((r for r in grp if r["problem"] is None), grp[0])
                notes = [r["note"] for r in grp if r["note"]]
                if pick["problem"]:
                    flags.append(f"{site}:{pick['problem']}")
                if len(grp) > 1:
                    notes.append(f"{len(grp)} links resolve to one {site} profile")
                if bad:
                    flags.extend(f"{site}:{r['problem']}" for r in bad)
                conf = 1.0 if tier == "confirmed" else 0.9
                if pick["problem"]:
                    conf -= 0.1
                row.update(value=pick["display_url"], value_norm=pick["url_norm"],
                           source=json.dumps(sorted({r["source"] + " " + r["anchor"] for r in grp})),
                           confidence=str(conf),
                           reason=("verified " + ("identity link" if tier == "confirmed" else
                                                  "link whose page names the performer")
                                   + (" (@handle as the performer links it)" if pick["handle"] else "")
                                   + ("; " + "; ".join(notes) if notes else "")),
                           basis="verified")
                shown_any = True
            fields.append(row)
        if tier == "highly_certain" and not shown_any:
            flags.append("identity_unverified")
        # ---- bios
        website_norms = {r["anchor"] for r in resolved if r["link_type"] == "website"} | \
                        {l["url_norm"] for l in links if l["link_type"] == "website"}
        cands = []
        if tier == "confirmed":
            for b in DS[(DS.performer_id == pid)].itertuples():
                ref = b.url if isinstance(b.url, str) else b.obs_id
                cands.append({"tier": bio_tier(b.source, ref, website_norms),
                              "score": None if pd.isna(b.quality_score) else float(b.quality_score),
                              "source": b.source, "field": b.field, "ref": ref, "hash": b.hash,
                              "length": int(b.length), "private_path": b.private_path})
        else:
            for l in links:
                for b in BF[(BF.origin == "fetched") & (BF.key == l["url_norm"])].itertuples():
                    trust = 1.0 if l["link_type"] == "website" else 0.85
                    cands.append({"tier": 0 if l["link_type"] == "website" else 1, "score": score_feature(b, trust),
                                  "source": b.source, "field": b.field, "ref": l["url_norm"], "hash": b.hash,
                                  "length": int(b.length), "private_path": "Music-Map-private/performers/bios"})
            pk = set(lo.perf_obs_id.astype(str).str.split("#").str[0])
            for b in BF[(BF.origin == "listing") & BF.key.isin(pk)].itertuples():
                cands.append({"tier": 3, "score": score_feature(b, 0.5), "source": b.source, "field": b.field,
                              "ref": b.key, "hash": b.hash, "length": int(b.length),
                              "private_path": "Music-Map-private/events/bios"})
        picked = pick_bios(cands)
        no_bio_basis = "none" if not cands else "filtered"
        for i, fname in enumerate(("bio_best", "bio_second")):
            row = {"performer_id": pid, "field": fname, "value": None, "value_norm": None, "source": None,
                   "alternatives": json.dumps([{k: c[k] for k in ("source", "field", "ref", "hash", "score")}
                                               for j, c in enumerate(picked) if j != i][:5]),
                   "confidence": None,
                   "reason": "no bio candidate" if not cands else "no usable bio (only very short or navigation text)",
                   "basis": no_bio_basis}
            if i < len(picked):
                c = picked[i]
                ptr = {k: c[k] for k in ("source", "field", "ref", "hash", "length", "private_path")}
                weak = c["score"] is None or c["score"] < BIO_FLOOR
                row.update(value=json.dumps(ptr), value_norm=c["hash"], source=c["source"],
                           confidence=None if c["score"] is None else str(c["score"]),
                           reason=["own site", "streaming / Bandcamp / YouTube", "platform artist page",
                                   "listing text"][c["tier"]] + (" (below quality floor)" if weak else ""),
                           basis="pointer")
                if weak and i == 0:
                    flags.append("bio_weak")
            fields.append(row)
        flags_by[pid] = sorted(set(flags))
        # ---- identifiers
        def add(kind, val, src):
            if isinstance(val, str) and val:
                ids.append({"performer_id": pid, "id_type": kind, "id_value": val, "source": src})
        for l in links:
            add("anchor_url_norm", l["url_norm"], l["source"])
        for r in resolved:
            if r["identity"] != r["anchor"]:
                add("resolved_url_norm", r["identity"], f"resolved from {r['anchor']}")
        for r in sl.itertuples():
            add(f"platform:{r.link_type}", r.url_norm, "performer_links supporting")
        for x in ents.platform_ids:
            for p in jl(x):
                if isinstance(p, str) and "=" in p:
                    k, v = p.split("=", 1)
                    add(f"platform:{k}", v, "ledger platform_ids")
        mbids = set()
        for m in MB[(MB["query"] == "url") & MB.found & MB.key.isin({l["url_norm"] for l in links})].itertuples():
            for a in jl(m.artists):
                if isinstance(a, dict) and a.get("mbid"):
                    mbids.add(a["mbid"])
        for m in sorted(mbids):
            add("musicbrainz", m, "MusicBrainz url relation of an anchor")
        if len(mbids) > 1:
            flags_by[pid] = sorted(set(flags_by[pid]) | {"musicbrainz_multiple"})
        for r in ents.itertuples():
            add("entity_key", r.entity_key, "ledger entities")
        for k in set(P[P.performer_id == pid].performer_key) | set(REG[REG.performer_id == pid].performer_key):
            add("performer_key", k, "performers / registry")
        # ---- events
        if tier == "confirmed":
            for e in PE[PE.performer_id == pid].itertuples():
                events.append({"performer_id": pid, "event_id": e.event_id, "date": e.date, "role": e.role,
                               "billing_order": e.billing_order, "basis": e.basis})
        else:
            ev = lo[lo.url_norm.isin(set(ents.url_norm)) & lo.event_id.isin(disp_events)]
            for eid in sorted(set(ev.event_id)):
                events.append({"performer_id": pid, "event_id": eid, "date": ed_date.get(eid), "role": None,
                               "billing_order": None, "basis": "highly_certain_same_name_same_link"})
    F = pd.DataFrame(fields)
    F["chosen_at"] = run_at
    F["stale"] = False
    T["flags"] = T.performer_id.map(lambda p: json.dumps(flags_by.get(p, [])))
    return T, F, pd.DataFrame(ids).drop_duplicates(["performer_id", "id_type", "id_value"]), \
        pd.DataFrame(events).drop_duplicates(["performer_id", "event_id"])


# ---------------------------------------------------------------- incremental merge

def merge(T: pd.DataFrame, F: pd.DataFrame) -> tuple[pd.DataFrame, pd.DataFrame]:
    """stored values vs fresh candidates -> merged fields + new history rows."""
    p = OUT / "display_fields.parquet"
    if not p.exists():
        return F, pd.DataFrame(columns=["performer_id", "field", "old_value", "new_value", "old_source",
                                        "new_source", "reason", "replaced_at"])
    old = pd.read_parquet(p)
    run_at = F.chosen_at.iloc[0]
    o = old.set_index(["performer_id", "field"])
    n = F.set_index(["performer_id", "field"])
    hist, rows = [], []
    for key in o.index.union(n.index):
        if key in n.index:
            new = n.loc[key].to_dict()
            if key in o.index:
                prev = o.loc[key].to_dict()
                pv, nv = nn(prev.get("value")), nn(new.get("value"))
                if nv is None and pv is not None and new.get("basis") == "none":
                    # inputs disappeared: keep the stored value, flag stale
                    prev["stale"] = True
                    rows.append({"performer_id": key[0], "field": key[1], **prev})
                    continue
                if pv != nv:
                    hist.append({"performer_id": key[0], "field": key[1], "old_value": pv, "new_value": nv,
                                 "old_source": prev.get("source"), "new_source": new.get("source"),
                                 "reason": new.get("reason"), "replaced_at": run_at})
                else:
                    new["chosen_at"] = prev.get("chosen_at", run_at)
            rows.append({"performer_id": key[0], "field": key[1], **new})
        else:  # performer left the trusted set or field no longer produced
            prev = o.loc[key].to_dict()
            prev["stale"] = True
            rows.append({"performer_id": key[0], "field": key[1], **prev})
    return pd.DataFrame(rows), pd.DataFrame(hist)


# ---------------------------------------------------------------- outputs

def assemble(T: pd.DataFrame, F: pd.DataFrame, I: pd.DataFrame, D) -> pd.DataFrame:
    piv = F.pivot(index="performer_id", columns="field", values="value")
    upd = F.groupby("performer_id").chosen_at.max()
    stale = F.groupby("performer_id").stale.any()
    conf = F[F.field == "display_name"].set_index("performer_id").confidence
    tiers = T.set_index("performer_id")
    held = set()
    labp = REV / "display_labels.csv"
    if labp.exists():
        lab = pd.read_csv(labp, dtype=str)
        held = set(lab[(lab.field == "performer") & (lab.verdict == "hold")].performer_id)
    rows = []
    for pid in piv.index:
        t = tiers.loc[pid] if pid in tiers.index else None
        flags = jl(t["flags"]) if t is not None else ["stale_not_in_trusted_set"]
        if stale.get(pid):
            flags = sorted(set(flags) | {"stale_values"})
        if pid in held:
            flags = sorted(set(flags) | {"held_in_review"})
        idr = I[I.performer_id == pid]
        plat = {}
        for r in idr[idr.id_type.str.startswith("platform:")].itertuples():
            plat.setdefault(r.id_type.split(":", 1)[1], set()).add(r.id_value)
        mb = sorted(idr[idr.id_type == "musicbrainz"].id_value)
        row = {"performer_id": pid, "trust_tier": t["trust_tier"] if t is not None else None,
               "display_name": piv.loc[pid].get("display_name"), "name_confidence": conf.get(pid)}
        for s in SITES:
            row[f"{s}_url"] = piv.loc[pid].get(f"{s}_url")
        row["bio_best"] = piv.loc[pid].get("bio_best")
        row["bio_second"] = piv.loc[pid].get("bio_second")
        row["display_ok"] = (t is not None and "identity_unverified" not in flags and pid not in held)
        row["flags"] = json.dumps(flags)
        row["anchor_url_norms"] = json.dumps(sorted(set(idr[idr.id_type.isin(["anchor_url_norm",
                                                                               "resolved_url_norm"])].id_value)))
        row["platform_ids"] = json.dumps({k: sorted(v) for k, v in sorted(plat.items())})
        row["musicbrainz_id"] = mb[0] if len(mb) == 1 else None
        row["entity_keys"] = json.dumps(sorted(idr[idr.id_type == "entity_key"].id_value))
        row["performer_keys"] = json.dumps(sorted(idr[idr.id_type == "performer_key"].id_value))
        row["updated_at"] = upd.get(pid)
        rows.append(row)
    out = pd.DataFrame(rows)
    order = {"confirmed": 0, "highly_certain": 1}
    return out.sort_values(["trust_tier", "display_name"], key=lambda s: s.map(order).fillna(s) if s.name ==
                           "trust_tier" else s.str.lower()).reset_index(drop=True)


def write_db(PD, F, I, EV, D):
    p = OUT / "performerdisplay.duckdb"
    if p.exists():
        p.unlink()
    c = duckdb.connect(str(p))
    c.register("pd_", PD)
    c.register("f_", F)
    c.register("i_", I)
    c.register("ev_", EV)
    c.register("ed_", D["ED"])
    c.execute("create table performer_display as select * replace (cast(updated_at as timestamp) as updated_at) from pd_")
    c.execute("create table display_fields as select * replace (cast(chosen_at as timestamp) as chosen_at) from f_")
    c.execute("create table performer_ids as select * from i_")
    c.execute("""create table performer_display_events as select performer_id::varchar performer_id,
                 event_id::varchar event_id, cast(date as date) date, role::varchar role,
                 cast(billing_order as integer) billing_order, basis::varchar basis from ev_""")
    c.execute("""create table event_display as select event_id, name, date, start, venue_name, ticket_url, info_url
                 from ed_""")
    c.execute("""create view performer_schedule as
        select e.performer_id, p.display_name, e.event_id, cast(e.date as date) as date, e.role, e.billing_order,
               e.basis, d.name as event_name, d.venue_name, d.start, d.ticket_url,
               case when cast(e.date as date) < current_date then 'past' else 'upcoming' end as when_
        from performer_display_events e join performer_display p using (performer_id)
        join event_display d using (event_id)""")
    sites = ", ".join(f"p.{s}_url" for s in SITES)
    c.execute(f"""create view performer_card as
        select p.performer_id, p.display_name, p.trust_tier, p.name_confidence, {sites},
               count(s.event_id) filter (where s.when_ = 'upcoming') as upcoming_events,
               min(s.date) filter (where s.when_ = 'upcoming') as next_event_date,
               string_agg(s.event_id, ',' order by s.date) filter (where s.when_ = 'upcoming') as upcoming_event_ids,
               p.updated_at
        from performer_display p left join performer_schedule s using (performer_id)
        where p.display_ok
        group by all""")
    c.close()


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    D = load()
    T, F, I, EV = compute(D)
    F, H = merge(T, F)
    hp = OUT / "display_history.parquet"
    if hp.exists():
        H = pd.concat([pd.read_parquet(hp), H], ignore_index=True) if len(H) else pd.read_parquet(hp)
    PD = assemble(T, F, I, D)
    F = F[["performer_id", "field", "value", "value_norm", "source", "alternatives", "confidence", "reason",
           "basis", "chosen_at", "stale"]].sort_values(["performer_id", "field"]).reset_index(drop=True)
    for name, df in (("performer_display", PD), ("display_fields", F), ("display_history", H),
                     ("performer_ids", I), ("performer_display_events", EV)):
        df = df.astype({c: "string" for c in df.columns if df[c].dtype == object})
        df.to_parquet(OUT / f"{name}.parquet", index=False)
        print(f"{name}: {len(df)}")
    write_db(PD, F, I, EV, D)


if __name__ == "__main__":
    main()
