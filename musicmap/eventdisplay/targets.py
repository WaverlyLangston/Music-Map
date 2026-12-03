"""Link-check targets: every candidate ticket URL and information URL of every event (one row per URL)."""
from __future__ import annotations

import re
import zlib

import pandas as pd

from musicmap.eventdedupe.norm import canon_url, unwrap
from musicmap.eventdisplay.common import OUT, con

SKIP_RX = re.compile(r"\.(pdf|jpe?g|png|gif|webp)(\?|$)|^mailto:|^tel:", re.I)
SKIP_HOST = re.compile(r"(^|\.)(instagram\.com|facebook\.com|fb\.me|twitter\.com|x\.com|linktr\.ee|tiktok\.com|"
                       r"youtube\.com|youtu\.be|google\.com|goo\.gl|forms\.gle|maps\.app\.goo\.gl)$", re.I)


def host(u: str) -> str:
    m = re.match(r"https?://([^/?#]+)", u, re.I)
    return re.sub(r"^www\d?\.", "", m.group(1).lower()) if m else ""


def shard_of(h: str, n: int) -> int:
    return zlib.crc32(h.encode()) % n


def build(n_shards: int = 12) -> pd.DataFrame:
    c = con()
    df = c.execute("""select event_id, field, value, sources from v_links
                      where field in ('ticket_url','source_url') and value ilike 'http%'""").df()
    rows = {}
    for r in df.itertuples():
        u = unwrap(r.value.strip())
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


if __name__ == "__main__":
    build()
