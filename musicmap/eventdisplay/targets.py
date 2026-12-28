"""Link-check targets: every candidate ticket URL and information URL of every event (one row per URL)."""
from __future__ import annotations

import re
import zlib

import pandas as pd

from musicmap.eventdedupe.norm import canon_url, unwrap
from musicmap.eventdisplay import linkinfo as LI
from musicmap.eventdisplay.common import OUT, ROOT, con

SKIP_RX = re.compile(r"\.(pdf|jpe?g|png|gif|webp)(\?|$)|^mailto:|^tel:", re.I)
SKIP_HOST = re.compile(r"(^|\.)(instagram\.com|facebook\.com|fb\.me|twitter\.com|x\.com|linktr\.ee|tiktok\.com|"
                       r"youtube\.com|youtu\.be|google\.com|goo\.gl|forms\.gle|maps\.app\.goo\.gl)$", re.I)


def host(u: str) -> str:
    m = re.match(r"https?://([^/?#]+)", u, re.I)
    return re.sub(r"^www\d?\.", "", m.group(1).lower()) if m else ""


def shard_of(h: str, n: int) -> int:
    return zlib.crc32(h.encode()) % n


def build(n_shards: int = 12, obs: bool = False) -> pd.DataFrame:
    """obs=False: links of the deduplicated events (before display). obs=True: links of every collected listing, right
    after collection and before matching (LS1)."""
    c = con() if not obs else None
    if obs:
        import duckdb
        ev = str(ROOT / "data/events/observations/events/*.parquet")
        df = duckdb.connect().execute(f"""
            select event_obs_id event_id, 'ticket_url' field, ticket_url as value, [source] sources
              from read_parquet('{ev}', union_by_name=true) where ticket_url ilike 'http%'
            union all
            select event_obs_id, 'source_url', source_url, [source]
              from read_parquet('{ev}', union_by_name=true) where source_url ilike 'http%'""").df()
    else:
        df = c.execute("""select event_id, field, value, sources from v_links
                          where field in ('ticket_url','source_url') and value ilike 'http%'""").df()
    rows = {}
    for r in df.itertuples():
        u = LI.rewrite_link(unwrap(r.value.strip()))     # LK1: check the www.eventim.us page, not the white label
        if SKIP_RX.search(u):
            continue
        h = host(u)
        if not h or SKIP_HOST.search(h):
            continue
        k = canon_url(u)
        if not k:
            continue
        d = rows.setdefault(k, {"url": u, "canon": k, "host": h, "kinds": set(), "event_ids": set(), "sources": set()})
        d["kinds"].add("ticket" if r.field == "ticket_url" else "source")
        d["event_ids"].add(r.event_id)
        d["sources"].update(list(r.sources))
    out = pd.DataFrame([{**d, "kinds": ",".join(sorted(d["kinds"])), "event_ids": ",".join(sorted(d["event_ids"])),
                         "sources": ",".join(sorted(d["sources"]))} for d in rows.values()])
    # balance shards: biggest hosts get their own shard index by greedy packing
    sizes = out.groupby("host").size().sort_values(ascending=False)
    load = [0] * n_shards
    assign = {}
    for h, s in sizes.items():
        i = min(range(n_shards), key=lambda j: load[j])
        assign[h] = i
        load[i] += s
    out["shard"] = out["host"].map(assign)
    OUT.mkdir(parents=True, exist_ok=True)
    out.to_parquet(OUT / "link_targets.parquet", index=False)
    print(len(out), "URLs;", out.host.nunique(), "hosts; shard loads", load)
    print(sizes.head(15).to_string())
    return out


def refresh(roots: list[str], since: str, shard: int = 12) -> pd.DataFrame:
    """Links of shows on display from `since` on, plus links never opened, as one extra shard: opened again for their
    current sale status. roots: working copies (this one first) whose event display has been built."""
    from musicmap.eventdisplay.linkinfo import load_checks
    old = pd.read_parquet(OUT / "link_targets.parquet")
    old = old[old["shard"] != shard]
    c0 = load_checks()
    blocked = {h for h, g in c0.groupby("host") if len(g) >= 10 and g.outcome.str.contains("blocked").mean() > 0.9}
    rows = {}
    for r in roots:
        ed = pd.read_parquet(f"{r}/data/eventdisplay/event_display.parquet")
        ids = set(ed.event_id[ed.displayable & (ed.date >= since)])
        v = pd.read_parquet(f"{r}/data/eventdedupe/event_values_links.parquet")
        for x in v[v.event_id.isin(ids) & v.field.isin(["ticket_url", "source_url"])].itertuples():
            u = LI.rewrite_link(unwrap(str(x.value).strip()))   # LK1
            k, h = canon_url(u), host(u)
            if u.startswith("http") and k and h and not SKIP_RX.search(u) and not SKIP_HOST.search(h) and h not in blocked:
                d = rows.setdefault(k, {"url": u, "canon": k, "host": h, "kinds": set(), "event_ids": set(), "sources": set()})
                d["kinds"].add("ticket" if x.field == "ticket_url" else "source")
                d["event_ids"].add(x.event_id)
    new = pd.DataFrame([{**d, "kinds": ",".join(sorted(d["kinds"])), "event_ids": ",".join(sorted(d["event_ids"])),
                         "sources": "", "shard": shard} for d in rows.values()])
    out = pd.concat([old, new], ignore_index=True)
    out.to_parquet(OUT / "link_targets.parquet", index=False)
    print(len(new), "URLs to open again;", len(blocked), "hosts that always refuse left out"); print(new.host.value_counts().head(12).to_string())
    return out


if __name__ == "__main__":
    import sys
    if len(sys.argv) > 2 and sys.argv[1] == "refresh":      # refresh <since> [other working copy ...]
        refresh([".", *sys.argv[3:]], sys.argv[2])
    else:
        build(obs="obs" in sys.argv[1:])
