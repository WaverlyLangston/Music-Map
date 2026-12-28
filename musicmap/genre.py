"""Genre of a show: the event's own words, then its performers, then the venue's usual music (rules GN1-GN7).

    python -m musicmap.genre evidence [--window-label L]   # what this window's listings say (after linking)
    python -m musicmap.genre assign                        # performer, venue and event genres over every window on file

Nothing here is shown in the app yet: Waverly compares a sample first (2026-12-20).

Writes data/genre/
  evidence/<window>.parquet     one row per genre sighting: event, listing, source, where it was read, terms
  events/<window>.parquet       the shows of that window with their venue and performers (what the sightings attach to)
  performer_sightings.parquet   GN4: one row per performer name + link + listing that carries a genre, with a stable id
  performer_genres.csv          one row per performer: genre, sightings, confidence, vetted
  venue_genres.csv              one row per venue: usual genre (broad family), shares behind it, vetted
  event_genres.parquet          the genre chosen for every show, its level (event / performer / venue / none) and why
Corrections: data/curated/genres.csv (kind event|performer|venue, id, genre) outranks everything.
"""
from __future__ import annotations

import csv
import functools
import hashlib
import json
import re
import sys
from collections import Counter, defaultdict
from pathlib import Path

import pandas as pd

from . import window
from .eventdisplay import title_rules as TR
from .eventdisplay.text import fold, key

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "data/genre"
CUR = ROOT / "data/curated/genres.csv"

# how a sighting ranks inside the event level (GN2): the venue's page first, title before description
RANK = {"venue title": 0, "venue description": 1, "listing genre tag": 2, "listing title": 3, "listing description": 4}
# a genre word inside the name of a place, label or organisation says nothing about tonight's show
NAME_RX = re.compile(r"\b(?:jazz|blues|rock|folk|opera|soul|punk|latin|country|funk|r&b|hip[- ]hop)\s+"
                     r"(?:clubs?|gallery|standard|at lincoln center|foundation|records?|museum|hall of fame|house|academy|"
                     r"center|centre|messengers|journalists|awards?|magazine|times|mobile|stage|charts?|radio)\b|"
                     r"\bwinter jazz ?fest\b|\bjazz ?fest\b|\bjazz forum\b|\bnational jazz\b", re.I)
JOIN_RX = re.compile(r"^\s*(?:,|/|&|\+|-|–|and|,\s*and|or)\s*$", re.I)


@functools.lru_cache(maxsize=1)
def vocab() -> tuple[dict, dict]:
    """(genre -> family from config/genres.csv, source tag -> (genre, family) from config/genre_tags.csv)"""
    with open(ROOT / "config/genres.csv", encoding="utf-8") as f:
        fam = {r["genre"]: r["family"] for r in csv.DictReader(f)}
    tags = {g: (g, x) for g, x in fam.items()}
    with open(ROOT / "config/genre_tags.csv", encoding="utf-8") as f:
        for r in csv.DictReader(f):
            tags[r["tag"]] = (r["genre"], r["family"])
    return fam, tags


def read_terms(text: str | None, venues=(), title: bool = False) -> Counter:
    """Genre words in a title or a description -> Counter of genres. Everyday words that are also genres ("house",
    "soul") count in a title only beside a music word, in a description only listed next to a clear genre."""
    if not isinstance(text, str) or not text.strip():
        return Counter()
    rx, plain, terms = TR.genres()
    t = TR._norm(TR.strip_venue(text, venues) if title else text)
    for v in venues:
        if isinstance(v, str) and len(v) > 3:
            t = t.replace(TR._norm(v), " ")
    t = NAME_RX.sub(" ", t)
    ms = list(rx.finditer(t))
    out = Counter()
    for i, m in enumerate(ms):
        w = m.group(0)
        if w in plain:
            if title:
                # the whole title is the cue's place: "Soul Night", "House Music All Night"; never "house band"
                near = t[m.end():m.end() + 8]
                if not re.match(r"\s+(?:music|nights?|nites?|party|classics|dj|djs)\b", near):
                    continue
            else:
                beside = [x for x in (i - 1, i + 1) if 0 <= x < len(ms) and ms[x].group(0) not in plain]
                if not any(JOIN_RX.match(t[min(m.end(), ms[x].end()):max(m.start(), ms[x].start())]) for x in beside):
                    continue
        out[terms[w]] += 1
    return out


def settle(c: Counter) -> dict | None:
    """Terms -> {'genre', 'family'}; None when nothing or when the words point in too many directions (4+ families)."""
    if not c:
        return None
    fam, _ = vocab()
    fs = Counter()
    for g, n in c.items():
        fs[fam.get(g, "other")] += n
    if len(fs) >= 4:
        return None
    top = [f for f, n in fs.most_common() if n >= 0.6 * fs.most_common(1)[0][1]][:2]
    gs = []
    for f in top:       # the most specific wording of each family: a plain family name gives way to a named style
        mine = [g for g, _ in c.most_common() if fam.get(g, "other") == f]
        named = [g for g in mine if g != f and g not in ("jazz", "blues", "rock", "pop", "classical", "electronic")]
        plain = [g for g in mine if g not in named]
        # several styles and the plain family word too ("vocal jazz, jazz, big band"): the family word is the fair summary
        gs.append(plain[0] if plain and len(named) > 1 and c[named[0]] == c[named[1]] else (named or mine)[0])
    return {"genre": ", ".join(gs), "family": ", ".join(top)}


def read_tags(raw) -> dict | None:
    """A listing's own genre tags -> {'genre', 'family'} (first two families named)."""
    if not isinstance(raw, str) or raw in ("", "[]", "null"):
        return None
    try:
        xs = json.loads(raw) if raw.startswith("[") else [raw]
    except ValueError:
        xs = [raw]
    _, tags = vocab()
    got = [tags[k] for x in xs if (k := str(x).strip().lower()) in tags]
    if not got or len({f for _, f in got}) >= 4:
        return None
    fams = list(dict.fromkeys(f for _, f in got))[:2]
    gs = [next(g for g, f in got if f == x) for x in fams]
    return {"genre": ", ".join(gs), "family": ", ".join(fams)}


def eventbrite_tag(cat) -> str | None:
    """'Music / Jazz / Concert or Performance' -> '["jazz"]'."""
    if not isinstance(cat, str) or not cat.startswith("Music / "):
        return None
    return json.dumps([" / ".join(cat.split(" / ")[1:-1])])


# --------------------------------------------------------------------------------------------- evidence (per window) --
def evidence(label: str | None = None):
    from .eventdisplay import build as B
    label = label or window.label()
    _, obs, perf, _, _ = B.load()
    pts = pd.read_parquet(ROOT / "data/linking/event_points.parquet")
    ed = pd.read_parquet(ROOT / "data/eventdisplay/event_display.parquet").set_index("event_id")
    venue = dict(zip(pts.event_id, zip(pts.venue_id, pts.venue_name)))
    keep = set(ed.index[ed.displayable]) | set(venue)
    feats = {}
    p = ROOT / "data/eventdisplay/desc_features.parquet"
    if p.exists():
        f = pd.read_parquet(p)
        if "genres" in f:
            feats = {r.event_obs_id: r.genres for r in f[f.field == "description"].itertuples() if isinstance(r.genres, str)}
    p = ROOT / "data/eventdisplay/venue_site_genres.parquet"
    vsg = dict(pd.read_parquet(p)[["venue_site_obs_id", "genres"]].values) if p.exists() else {}
    for r in obs[obs.source == "venue_site"].itertuples():      # the venue page's full text, where it was kept
        vid = (json.loads(r.extras) if isinstance(r.extras, str) else {}).get("venue_site_obs_id")
        if vid in vsg:
            feats[r.obs_id] = vsg[vid]
    rows = []

    def add(r, where, res, words):
        if res:
            rows.append(dict(window=label, event_id=r.event_id, event_obs_id=r.obs_id, source=r.source, where=where,
                             genre=res["genre"], family=res["family"], words=words, url=r.source_url,
                             seen_at=(r.fetched_at or "")[:10]))
    for r in obs[obs.event_id.isin(keep)].itertuples():
        vs = [x for x in {r.venue_raw, venue.get(r.event_id, (None, None))[1]} if isinstance(x, str)]
        side = "venue" if r.source == "venue_site" else "listing"
        c = read_terms(r.title, vs, title=True) + read_terms(r.subtitle, vs, title=True)
        add(r, f"{side} title", settle(c), ", ".join(c))
        d = Counter(json.loads(feats[r.obs_id])) if r.obs_id in feats else read_terms(r.description_excerpt, vs)
        add(r, f"{side} description", settle(d), ", ".join(d))
        tag = r.genre_raw if isinstance(r.genre_raw, str) else eventbrite_tag(r.category_raw)
        add(r, "listing genre tag", read_tags(tag), str(tag)[:120])
    E = pd.DataFrame(rows)
    # performers of every show, with the identity the performer pipeline knows them by
    ents = pd.read_parquet(ROOT / "data/performers/ledger/link_observations.parquet")
    ents = ents[(ents.role == "anchor")].drop_duplicates(["event_obs_id", "name_norm"])
    anchor = {(a, b): u for a, b, u in zip(ents.event_obs_id, ents.name_norm, ents.url_norm)}
    import glob
    sk = pd.concat([pd.read_parquet(x) for x in glob.glob(str(ROOT / "data/events/observations/performers/songkick.parquet"))])
    sk = {(a, key(b)): g for a, b, g in zip(sk.event_obs_id, sk.name_raw, sk.genre_raw) if isinstance(g, str)}
    from .performers.names import fold as pfold
    by_ev = defaultdict(list)
    for r in perf[perf.obs_id.isin(set(obs.obs_id))].itertuples():
        by_ev[r.obs_id].append(r)
    ob_ev = dict(zip(obs.obs_id, obs.event_id))
    ob_by_ev = defaultdict(list)
    for o, e in ob_ev.items():
        ob_by_ev[e].append(o)
    evs = []
    for e in sorted(keep):
        d = ed.loc[e]
        acts = [x for x in str(d.performers or "").split(" · ") if x and x != "nan"]
        info = []
        for a in acts:
            hit = [(o, x) for o in ob_by_ev[e] for x in by_ev[o] if key(x.name_raw) == key(a)]
            link = next((anchor[(o, pfold(x.name_raw))] for o, x in hit if (o, pfold(x.name_raw)) in anchor), None)
            plat = next((x.performer_key for _, x in hit if isinstance(x.performer_key, str)), None)
            tag = next(((o, sk[(o, key(a))]) for o, _ in hit if (o, key(a)) in sk), (None, None))
            info.append(dict(name=a, link=link, performer_key=plat, linked=any(x.link_basis == "link" for _, x in hit),
                             tag=tag[1], tag_obs=tag[0], obs=hit[0][0] if hit else None))
        vid, vn = venue.get(e, (None, d.venue_name))
        evs.append(dict(window=label, event_id=e, date=d.date, start=d.start, venue_id=vid, venue_name=vn, name=d["name"],
                        performers=json.dumps(info), on_map=e in venue, name_basis=d.get("name_basis"),
                        link=d.ticket_url if isinstance(d.ticket_url, str) else d.info_url))
    for n, x in (("evidence", E), ("events", pd.DataFrame(evs))):
        (OUT / n).mkdir(parents=True, exist_ok=True)
        x.to_parquet(OUT / n / f"{label}.parquet", index=False)
    print(f"genre evidence {label}: {len(E)} sightings on {E.event_id.nunique()} of {len(evs)} shows; "
          f"{E.groupby('where').event_id.nunique().to_dict()}")


# ------------------------------------------------------------------------------------------------- assign (all) --
def curated() -> dict:
    if not CUR.exists():
        return {}
    d = pd.read_csv(CUR, dtype=str).fillna("")
    return {(r.kind.strip(), r.id.strip()): r.genre.strip() for r in d.itertuples() if r.genre.strip()}


def family_of(genre: str) -> str:
    _, tags = vocab()
    return ", ".join(dict.fromkeys(tags.get(g.strip().lower(), (g, "other"))[1] for g in genre.split(",")))


def level(n: int) -> str:
    return "single" if n <= 1 else "probable" if n == 2 else "very likely" if n == 3 else "highly certain"


def pid(p: dict) -> str:
    """One id per performer identity: name + own link where there is one, else the dedupe's performer key or the name."""
    return "gp_" + hashlib.sha1(f"{key(p['name'])}|{p.get('link') or p.get('performer_key') or ''}".encode()).hexdigest()[:12]


def event_level(g: pd.DataFrame) -> dict | None:
    """GN2: best-ranked sighting. Listings of the same rank that name different families without a majority settle
    nothing: the next rank is asked."""
    r = g.assign(k=g["where"].map(RANK)).sort_values("k")
    for _, best in r.groupby("k", sort=True):
        fs = Counter(f for x in best.family for f in x.split(", "))
        fam, n = fs.most_common(1)[0]
        if n * 2 > len(best) or len(best) == 1:
            break
    else:
        return None
    b = best[[fam in x.split(", ") for x in best.family]].iloc[0]
    others = sorted(set(r.family) - {b.family})
    return dict(genre=b.genre, family=b.family, where=b["where"], source=b.source, words=b.words, url=b.url,
                also=", ".join(others))


def every_window(out: Path, label: str | None = None) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Evidence and shows over every window on file. An earlier window that overlaps the current one gives only its
    nights outside it, so a show is never counted from two runs (2026-12-28: a refresh of the same months)."""
    label = label or window.label()
    es, vs = [], []
    for f in sorted((out / "events").glob("*.parquet")):
        v, e = pd.read_parquet(f), pd.read_parquet(out / "evidence" / f.name)
        if f.stem != label:
            d = v.date.astype(str).str[:10]
            v = v[(d < window.START.isoformat()) | (d > window.END.isoformat())]
            e = e[e.event_id.isin(v.event_id)]
        vs.append(v); es.append(e)
    V = pd.concat(vs, ignore_index=True).drop_duplicates("event_id", keep="last")   # one id in two old windows: the later file
    return pd.concat(es, ignore_index=True), V


def assign():
    E, V = every_window(OUT)
    cur = curated()
    ev_g = {e: x for e, g in E.groupby("event_id") if (x := event_level(g))}
    # GN4: performer sightings. An event's explicit genre is evidence for its headliner only.
    sight = []
    for r in V.itertuples():
        ps = json.loads(r.performers)
        for i, p in enumerate(ps):
            t = read_tags(json.dumps(json.loads(p["tag"])[:1])) if p["tag"] and p["tag"].startswith("[") else None  # first = main
            if t:
                sight.append(dict(p=p, how="performer tag (Songkick)", obs=p["tag_obs"], event_id=r.event_id, date=r.date, **t))
        if ps and r.event_id in ev_g:
            x = ev_g[r.event_id]
            sight.append(dict(p=ps[0], how=f"headlined a show: {x['where']}", obs=ps[0]["obs"], event_id=r.event_id, date=r.date,
                              genre=x["genre"], family=x["family"]))
    S = pd.DataFrame([dict(sighting_id="gs_" + hashlib.sha1(f"{pid(s['p'])}|{s['obs']}|{s['event_id']}|{s['how']}".encode()).hexdigest()[:12],
                           performer_gid=pid(s["p"]), name=s["p"]["name"], link=s["p"]["link"], linked=s["p"]["linked"],
                           **{k: v for k, v in s.items() if k not in ("p",)}) for s in sight])
    S = S.drop_duplicates("sighting_id")
    vetted = {k[1] for k in cur if k[0] == "performer"}
    P = []
    for g, d in S.groupby("performer_gid"):
        # a run of nights is one sighting: the same show said once
        votes = d.assign(show=d.event_id.map(V.set_index("event_id").venue_id) .fillna(d.event_id) + d.how).drop_duplicates(["show", "family"])
        fs = Counter(f for x in votes.family for f in x.split(", "))
        top, n = fs.most_common(1)[0]
        share = n / len(votes)
        gs = Counter(x.genre for x in votes.itertuples() if top in x.family.split(", "))
        genre = gs.most_common(1)[0][0]
        c = cur.get(("performer", g))
        P.append(dict(performer_gid=g, name=d.name.iloc[0], link=d.link.iloc[0], linked=bool(d.linked.any()), genre=c or genre,
                      family=family_of(c) if c else top, sightings=int(n), of=len(votes), share=round(share, 2),
                      confidence="vetted" if c else level(n), events=d.event_id.nunique(), basis="; ".join(sorted(set(d.how)))[:200],
                      vetted=bool(c)))
    P = pd.DataFrame(P).sort_values(["sightings", "name"], ascending=[False, True])
    pg = P.set_index("performer_gid").to_dict("index")

    def performer_level(ps):
        for i, p in enumerate(ps[:2]):      # the headliner, else the second name on the bill
            x = pg.get(pid(p))
            if x and (x["vetted"] or (x["share"] >= 0.6 and (x["sightings"] >= 2 or x["linked"]))):
                return dict(genre=x["genre"], family=x["family"], who=p["name"], confidence=x["confidence"], basis=x["basis"])
        return None
    # GN5: the venue's usual music, broad families only, from shows with their own or their performers' genre
    vf, vn = defaultdict(Counter), {}
    for r in V[V.venue_id.notna()].itertuples():
        vn[r.venue_id] = r.venue_name
        x = ev_g.get(r.event_id) or performer_level(json.loads(r.performers))
        if x:
            for f in x["family"].split(", "):
                vf[r.venue_id][(f, r.event_id)] = 1
    W = []
    titles = V[V.venue_id.notna()].groupby("venue_id").name.nunique()
    tot = V[V.venue_id.notna()].groupby("venue_id").event_id.nunique()
    for v, name in vn.items():
        fams = Counter(f for f, _ in vf[v])
        n = len({e for _, e in vf[v]})
        word = settle(read_terms(re.sub(r"[^\w&' ]", " ", str(name)) + " "))
        in_name = next((x for x in ("jazz", "blues", "opera") if re.search(rf"\b{x}", str(name), re.I)), None)
        g, why = None, ""
        if n >= 5 and fams and titles[v] >= 3:
            top = [(f, k / n) for f, k in fams.most_common(2)]
            if top[0][1] >= 0.6:
                g, why = top[0][0], f"{top[0][1]:.0%} of {n} shows with a known genre"
            elif len(top) > 1 and min(top[0][1], top[1][1]) >= 0.25 and len({e for f, e in vf[v] if f in (top[0][0], top[1][0])}) / n >= 0.75:
                g, why = f"{top[0][0]}, {top[1][0]}", f"{top[0][1]:.0%} and {top[1][1]:.0%} of {n} shows with a known genre"
        if g is None and in_name and (n < 5 or fams[in_name] / n >= 0.4):
            g, why = {"opera": "classical"}.get(in_name, in_name), "in the venue's name"
        c = cur.get(("venue", v))
        W.append(dict(venue_id=v, venue_name=name, usual_genre=c or g, basis="vetted" if c else why or
                      (f"no clear majority in {n} shows" if n >= 5 else f"only {n} shows with a known genre"),
                      shows=int(tot.get(v, 0)), shows_with_genre=n,
                      shares="; ".join(f"{f} {k}" for f, k in fams.most_common(5)), vetted=bool(c)))
    W = pd.DataFrame(W).sort_values("shows", ascending=False)
    ug = W[W.usual_genre.notna()].set_index("venue_id")
    rows = []
    for r in V.itertuples():
        ps = json.loads(r.performers)
        x, o = ev_g.get(r.event_id), dict(window=r.window, event_id=r.event_id, date=r.date, venue_id=r.venue_id, venue_name=r.venue_name,
                                          name=r.name, performers=", ".join(p["name"] for p in ps), link=r.link, on_map=r.on_map)
        c, p = cur.get(("event", r.event_id)), performer_level(ps)
        if c:
            o.update(level="event", genre=c, family=family_of(c), why="vetted", detail="")
        elif x:
            o.update(level="event", genre=x["genre"], family=x["family"], why=x["where"], detail=f"{x['source']}: {x['words']}"[:160])
        elif p:
            o.update(level="performer", genre=p["genre"], family=p["family"], why=f"{p['who']} ({p['confidence']})", detail=p["basis"])
        elif r.venue_id in ug.index:
            o.update(level="venue", genre=ug.usual_genre[r.venue_id], family=ug.usual_genre[r.venue_id], why=ug.basis[r.venue_id], detail="")
        else:
            o.update(level="none", genre=None, family=None, why="no genre words, no known performer genre, no clear usual genre", detail="")
        rows.append(o)
    G = pd.DataFrame(rows)
    S.drop(columns=["obs"]).assign(event_obs_id=S.obs).to_parquet(OUT / "performer_sightings.parquet", index=False)
    P.to_csv(OUT / "performer_genres.csv", index=False)
    W.to_csv(OUT / "venue_genres.csv", index=False)
    G.to_parquet(OUT / "event_genres.parquet", index=False)
    m = G[G.on_map]
    print(f"shows {len(m)}: {m.level.value_counts().to_dict()}; performers {len(P)}; venues with a usual genre {len(ug)} of {len(W)}")
    print(m.groupby("window")["level"].value_counts().unstack().to_string())
    return G


if __name__ == "__main__":
    a = sys.argv[1:]
    if "evidence" in a:
        evidence(a[a.index("--window-label") + 1] if "--window-label" in a else None)
    if "assign" in a:
        assign()
