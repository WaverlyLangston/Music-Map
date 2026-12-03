"""Steps 2-4: candidate groups, fetched evidence, admission checks -> proposals (for Claude's review) + candidates.

  python -m musicmap.performers.gate

Reads work/obs_links + key_obs (targets.py), fetch/pages + fetch/mb (Actions). Writes work/proposals.parquet,
work/gate.parquet (every candidate with every check) and work/event_basis.parquet.
"""
from __future__ import annotations

import json
from collections import Counter, defaultdict

import duckdb
import pandas as pd

from .common import DEDUPE, DISPLAY, FAMILY, OUT, WORK, displayable_performers
from .names import fold, name_on_page, page_main_name
from .urls import ANCHOR_TYPES

FETCH = OUT / "fetch"
PLATFORM_FAMILY = {"dice_artist": "dice_ra", "songkick_artist": "songkick", "jambase_band": "jambase"}
OK = ("live", "redirected")
SUPPORT_PREFIX = ("songkick:artist:", "ra:", "dice:artist:", "donyc:artist:", "jambase:band:", "bit:artist:",
                  "tm:artist:", "mbid:")
SELLER_SOURCES = {"dice": "dice.fm", "eventbrite": "eventbrite.", "eventbrite_api": "eventbrite.",
                  "resident_advisor": "ra.co"}
COMMON_WORDS = set("""luna echo star stars sun moon rain fire water ice gold silver black white red blue green
love soul jazz blues rock funk house trance bass drum drums piano voice voices dream dreams night day light dark
shadow shadows ghost ghosts angel angels wolf wolves bear bears lion tiger fox birds bird horse horses crow
river ocean sea wave waves storm thunder lightning wind sky cloud clouds snow summer winter spring autumn fall
heart hearts mind body spirit ghost magic mirror mirrors glass stone stones iron steel paper honey sugar salt
smoke dust ash ashes bloom rose roses lily violet ruby pearl diamond crystal echoes kings queens king queen
prince princess saint saints angel vision visions future past present home city town street road highway
train trains plane radio tv television signal static noise silence sound sounds tone tones harmony melody
rhythm groove motion pulse loop loops chorus verse bridge band group trio quartet quintet sextet septet
octet ensemble orchestra choir collective project unit crew family friends brothers sisters sons daughters
nova vega orion atlas titan apollo zeus juno""".split())


def jl(x):
    try:
        v = json.loads(x) if isinstance(x, str) else (x if isinstance(x, list) else [])
    except ValueError:
        v = []
    return v if isinstance(v, list) else []


def load_pages() -> pd.DataFrame:
    p = pd.read_parquet(FETCH / "pages.parquet")
    p["outbound_l"] = p.outbound.apply(jl) if "outbound" in p else [[]] * len(p)
    # re-normalise with the current classifier (fixes made after the fetch, e.g. YouTube subscription_center)
    from .urls import classify

    def renorm(u, old):
        c = classify(u) if isinstance(u, str) else None
        return c[1] if c and c[2] in ("anchor", "supporting") else old
    hop2 = p.kind == "hop2"
    p.loc[hop2, "url_norm"] = [renorm(u, o) for u, o in zip(p.loc[hop2, "url"], p.loc[hop2, "url_norm"])]
    p["outbound_l"] = [[{**o, "url_norm": renorm(o.get("url"), o["url_norm"])} for o in ol] for ol in p.outbound_l]
    return p


def short_or_common(name: str) -> bool:
    f = fold(name)
    toks = f.split()
    return len(f.replace(" ", "")) <= 4 or (len(toks) == 1 and toks[0] in COMMON_WORDS) or \
        (len(toks) == 2 and toks[0] in ("dj", "mc") and len(toks[1]) <= 5)


def build():
    L = pd.read_parquet(WORK / "obs_links.parquet")
    ko = pd.read_parquet(WORK / "key_obs.parquet")
    dp = displayable_performers()
    dkeys = set(dp.performer_key.dropna())
    pages = load_pages()
    T = pd.read_parquet(OUT / "fetch_targets.parquet")
    mb = pd.read_parquet(FETCH / "mb.parquet") if (FETCH / "mb.parquet").exists() else pd.DataFrame(
        columns=["query", "key", "found", "artists"])

    # ---- whole-data link profiling: names and events per anchor link (all observations, every source)
    LA = L[L.role == "anchor"].merge(ko[["base", "performer_key", "split"]], left_on="perf_obs_id", right_on="base",
                                     how="left")
    link_names = LA.groupby("url_norm").name_raw.apply(lambda s: sorted({fold(x) for x in s if isinstance(x, str)}))
    lk = pd.read_parquet(DEDUPE / "links.parquet")[["event_obs_id", "event_id"]]
    link_events = LA.merge(lk, on="event_obs_id").groupby("url_norm").event_id.nunique()

    # ---- per displayable key: names, source-attached anchors, platform-attached anchors
    kn = pd.read_parquet(OUT / "key_names.parquet")
    names_of = kn.groupby("performer_key").name.apply(lambda s: sorted(set(s))).to_dict()
    kobs = ko[ko.performer_key.isin(dkeys)]
    KL = kobs[["performer_key", "base", "split"]].merge(L, left_on="base", right_on="perf_obs_id")
    attach = defaultdict(lambda: defaultdict(set))       # key -> url_norm -> {families}
    attach_src = defaultdict(lambda: defaultdict(set))   # key -> url_norm -> {source labels}
    ltype = {}
    for r in KL[(KL.role == "anchor") & ~KL.split & KL.name_basis.isin(["performer_field", "artists_field"])] \
            .itertuples(index=False):
        attach[r.performer_key][r.url_norm].add(r.family)
        attach_src[r.performer_key][r.url_norm].add(r.source)
        ltype[r.url_norm] = r.link_type
    supp = defaultdict(set)   # key -> supporting url_norms (platform IDs) carried by its observations
    for r in KL[KL.role == "supporting"].itertuples(index=False):
        supp[r.performer_key].add(r.url_norm)

    page_by_norm = {}
    for r in pages.itertuples(index=False):
        if r.url_norm not in page_by_norm or (r.outcome in OK and page_by_norm[r.url_norm].outcome not in OK):
            page_by_norm[r.url_norm] = r
    # platform chrome: a link on >= 5 pages of the same platform kind is the platform's own
    chrome = Counter()
    for r in pages.itertuples(index=False):
        for o in {o["url_norm"] for o in r.outbound_l}:
            chrome[(r.kind, o)] += 1
    plat_links = defaultdict(set)  # platform url_norm -> anchor url_norms it lists (chrome removed)
    for r in pages[pages.kind.isin(PLATFORM_FAMILY)].itertuples(index=False):
        if r.outcome not in OK:
            continue
        for o in r.outbound_l:
            # Dice / Songkick / JamBase artist pages carry no artist-profile link section in the December fetch:
            # their outbound links are venue sites of listed shows and platform chrome. Only streaming / social
            # profiles whose name matches are kept, and only as supporting context (not attached), see METHODS.
            if o["link_type"] in ANCHOR_TYPES and o["link_type"] != "website" \
                    and chrome[(r.kind, o["url_norm"])] < 5:
                plat_links[r.url_norm].add(o["url_norm"])
                ltype[o["url_norm"]] = o["link_type"]
    plat_kind = dict(zip(pages.url_norm, pages.kind))
    ATTACH_PLATFORM_LINKS = False   # off: no platform artist page lists artist profiles (measured, METHODS.md)
    for k in dkeys if ATTACH_PLATFORM_LINKS else ():
        for s in supp.get(k, ()):
            for a in plat_links.get(s, ()):
                fam = PLATFORM_FAMILY[plat_kind[s]]
                attach[k][a].add(fam)
                attach_src[k][a].add("fetch:" + plat_kind[s])

    # MusicBrainz: url -> artists; name -> exact-name hits
    mb_url = {r.key: jl(r.artists) for r in mb[mb["query"] == "url"].itertuples()} if len(mb) else {}
    mb_name = {}
    for r in (mb[(mb["query"] == "name") & (mb["found"] == True)].itertuples() if len(mb) else []):  # noqa: E712
        mb_name.setdefault(fold(r.key), []).extend(jl(r.artists))
    mb_art = {r.key: r for r in mb[mb["query"] == "artist"].itertuples()} if len(mb) else {}

    def out_of(norm):
        p = page_by_norm.get(norm)
        if p is None or p.outcome not in OK:
            return set()
        return {o["url_norm"] for o in p.outbound_l}

    rows = []
    for k in sorted(dkeys):
        if k not in attach:
            continue
        names = names_of.get(k, [])
        A = attach[k]
        # links reachable from this key's anchors (hop 2 pages fetched for them)
        rec = {}
        for x in A:
            px = out_of(x)
            partners = []
            for y in A:
                if y != x and (y in px or x in out_of(y)):
                    partners.append(("attached", y))
            for z in px:
                if z not in A and x in out_of(z):
                    partners.append(("mutual", z))
            rec[x] = partners
        checks = []
        best = None
        for x, fams in A.items():
            p = page_by_norm.get(x)
            typ = ltype.get(x, "?")
            st = p.outcome if p is not None else "not_fetched"
            login = bool(getattr(p, "login_wall", False)) if p is not None else False
            parked = bool(getattr(p, "parked", False)) if p is not None and st in OK else False
            nk, nstyle, nfield = name_on_page(p.names, names) if p is not None and st in OK else (None, None, None)
            main = page_main_name(p.names) if p is not None and st in OK else None
            shared = [n for n in link_names.get(x, []) if not any(fold(m) == n for m in names)]
            n_ev = int(link_events.get(x, 0))
            partners = rec.get(x, [])
            # name check on partner pages (reciprocity counts only if the partner page names the performer too,
            # or the partner is an unreadable Instagram/Spotify-type page attached by a source)
            good_partners = []
            for kind, y in partners:
                py = page_by_norm.get(y)
                ny = name_on_page(py.names, names)[0] if py is not None and py.outcome in OK else None
                if ny or (kind == "attached" and (py is None or py.outcome not in OK)):
                    good_partners.append({"kind": kind, "link": y, "type": ltype.get(y) or (
                        py.link_type if py is not None else "?"), "name_on_page": ny,
                        "status": py.outcome if py is not None else "not_fetched"})
            mbx = mb_url.get(x, [])
            c = {"performer_key": k, "url_norm": x, "link_type": typ, "families": sorted(fams),
                 "sources": sorted(attach_src[k][x]), "n_families": len(fams), "fetch_status": st,
                 "final_url": getattr(p, "final_url", None) if p is not None else None,
                 "login_wall": login, "parked": parked, "name_match": nk, "name_on_page": nstyle,
                 "name_field": nfield, "page_main_name": main, "shared_with_names": shared, "link_events": n_ev,
                 "reciprocal_partners": good_partners, "reciprocal": bool(good_partners),
                 "mb_artists": mbx, "home_base": getattr(p, "home_base", None) if p is not None else None,
                 "nyc_words": getattr(p, "nyc_words", None) if p is not None else None,
                 "venue_hits": getattr(p, "venue_hits", None) if p is not None else None,
                 "tour_venue_hits": getattr(p, "tour_venue_hits", None) if p is not None else None,
                 "tour_nyc_words": getattr(p, "tour_nyc_words", None) if p is not None else None}
            c["identity_ok"] = (c["n_families"] >= 2 or c["reciprocal"])
            c["name_ok"] = nk is not None
            checks.append(c)
        # ---- disqualifiers at performer level
        fails = []
        types = defaultdict(set)
        for c in checks:
            if c["link_type"] in ("spotify", "instagram", "apple_music", "bandcamp", "soundcloud", "youtube"):
                types[c["link_type"]].add(c["url_norm"])
        dup_types = [t for t, v in types.items() if len(v) >= 2]
        good = [c for c in checks if c["identity_ok"] and c["name_ok"] and not c["parked"]
                and c["fetch_status"] in OK and not c["shared_with_names"]]
        if not checks:
            continue
        if not any(c["identity_ok"] for c in checks):
            fails.append("no_identity_match:" + ("single_source_no_reciprocity"))
        if not any(c["name_ok"] for c in checks):
            fails.append("name_not_on_page")
        if any(c["shared_with_names"] for c in checks if c in good or c["identity_ok"]):
            fails.append("link_shared_by_other_names")
        if dup_types:
            fails.append("two_links_same_type:" + ",".join(dup_types))
        if any(c["fetch_status"] in OK and c["parked"] for c in checks if c["identity_ok"]):
            fails.append("anchor_parked")
        if any(c["fetch_status"] in ("dead",) for c in checks if c["identity_ok"]):
            fails.append("anchor_dead")
        disp_names = [n for n in names]
        soc = any(short_or_common(n) for n in disp_names)
        if soc and not any(c["reciprocal"] for c in good):
            fails.append("short_or_common_name_without_reciprocity")
        # name collisions in MusicBrainz (exact-name artists) unless the matched link maps to one MB artist
        coll = 0
        mb_ids = {a["mbid"] for c in good for a in c["mb_artists"]}
        for n in disp_names:
            hits = [a for a in mb_name.get(fold(n), []) if a.get("score", 0) >= 95 and fold(a.get("name")) == fold(n)]
            coll = max(coll, len({a["mbid"] for a in hits}))
        if not mb_ids and any(fold(n) not in mb_name for n in disp_names if fold(n)):
            fails.append("collision_check_incomplete")
        if coll >= 2 and not mb_ids:
            fails.append(f"name_collision_mb:{coll}")
        if not good:
            if "no_identity_match:single_source_no_reciprocity" not in fails and "name_not_on_page" not in fails:
                fails.append("no_link_passing_all_checks")
        score = (sum(c["identity_ok"] for c in checks) > 0) + (sum(c["name_ok"] for c in checks) > 0) + \
            (sum(c["fetch_status"] in OK for c in checks) > 0) + (not dup_types) + 0.5 * (not soc)
        rows.append({"performer_key": k, "names": names, "checks": checks, "good_links": [c["url_norm"] for c in good],
                     "failed_checks": fails, "mb_collision": coll, "short_or_common": soc,
                     "closest_to_admission": round(score / 4.5, 3), "mb_ids": sorted(mb_ids)})
    G = pd.DataFrame(rows)
    WORK.mkdir(parents=True, exist_ok=True)
    G["checks_json"] = G.checks.apply(lambda c: json.dumps(c, default=str))
    G.drop(columns=["checks"]).to_parquet(WORK / "gate.parquet", index=False)

    # ---- performance confirmation: per (key, displayable event) the billing basis
    ev = event_basis(dkeys, G, attach, plat_links, supp, kobs)
    ev.to_parquet(WORK / "event_basis.parquet", index=False)
    okn = {}
    for r in G.itertuples():
        okn[r.performer_key] = {fold(c["name_on_page"]) for c in r.checks if c["name_on_page"]}
    same_name = [fold(n) in okn.get(k, set()) for k, n in zip(ev.performer_key, ev.name_raw)]
    conf = ev[ev.basis.isin(["anchor_link", "platform_id", "supporting_id", "seller_lineup"]).values & pd.Series(same_name, dtype=bool).values] \
        .groupby("performer_key").size()
    G["n_confirmed_events"] = G.performer_key.map(conf).fillna(0).astype(int)
    G.loc[G.n_confirmed_events == 0, "failed_checks"] = G.loc[G.n_confirmed_events == 0, "failed_checks"].apply(
        lambda f: f + ["performance_not_confirmed"])
    G["proposed"] = G.failed_checks.apply(len) == 0
    G.drop(columns=["checks"]).to_parquet(WORK / "gate.parquet", index=False)
    P = G[G.proposed]
    P.drop(columns=["checks"]).to_parquet(WORK / "proposals.parquet", index=False)
    fc = Counter(f.split(":")[0] for fs in G.failed_checks for f in fs)
    print(f"candidates {len(G)}  proposed {len(P)}")
    print("failed checks:", fc.most_common())
    return G


def event_basis(dkeys, G, attach, plat_links, supp, kobs) -> pd.DataFrame:
    """for every displayable event where a key is billed (any observation): which basis backs the billing."""
    con = duckdb.connect()
    disp = con.execute(f"select event_id, date, ticket_url from '{DISPLAY}/event_display.parquet' "
                       "where displayable").df()
    lk = pd.read_parquet(DEDUPE / "links.parquet")[["event_obs_id", "event_id"]]
    obs = kobs.merge(lk, on="event_obs_id").merge(disp, on="event_id")
    L = pd.read_parquet(WORK / "obs_links.parquet")
    lmap = L.groupby("perf_obs_id").url_norm.apply(set).to_dict()
    dp = displayable_performers()
    pos = {(r.event_id, r.performer_key): r.position for r in dp.itertuples()}
    good = dict(zip(G.performer_key, G.good_links))
    # supporting IDs tied to the matched anchor: carried on the same observation as the anchor, or a platform
    # artist page that lists the anchor
    tied = defaultdict(set)
    for r in obs.drop_duplicates("base").itertuples(index=False):
        k = r.performer_key
        if k not in good:
            continue
        gl = set(good[k]) or set(attach.get(k, {}))
        carried = lmap.get(r.base, set())
        if not r.split and carried & gl:
            tied[k] |= {c for c in carried if c.startswith(SUPPORT_PREFIX)} - gl
    for k in good:
        gl = set(good[k]) or set(attach.get(k, {}))
        for s_ in supp.get(k, set()):
            if gl & plat_links.get(s_, set()):
                tied[k].add(s_)
    rows = []
    for r in obs.itertuples(index=False):
        k = r.performer_key
        if k not in good:
            continue
        gl = set(good[k]) or set(attach.get(k, {}))
        carried = lmap.get(r.base, set())
        basis = "name_only"
        if not r.split and carried & gl:
            basis = "anchor_link"
        elif carried & tied[k]:
            basis = "platform_id" if any(gl & plat_links.get(s_, set()) for s_ in carried) else "supporting_id"
        elif r.source in SELLER_SOURCES and isinstance(r.ticket_url, str) and SELLER_SOURCES[r.source] in \
                r.ticket_url and r.role_basis != "title_split" and not r.split:
            basis = "seller_lineup"
        rows.append({"performer_key": k, "event_id": r.event_id, "date": r.date, "source": r.source,
                     "perf_obs_id": r.perf_obs_id, "role": r.role, "basis": basis,
                     "display_position": pos.get((r.event_id, k)), "tied_ids": ",".join(sorted(tied[k])),
                     "name_raw": r.name_raw})
    return pd.DataFrame(rows)


if __name__ == "__main__":
    build()
