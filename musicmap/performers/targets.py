"""Step 1-2: performer observations -> classified links -> candidate groups and fetch targets.

  python -m musicmap.performers.targets

Writes
  data/performers/work/obs_links.parquet     every link of every raw performer observation (classified)
  data/performers/work/key_obs.parquet       performer_key -> raw observations (unsplit mentions only carry links)
  data/performers/fetch_targets.parquet      committed: what the Actions job fetches (no text)
"""
from __future__ import annotations

import pandas as pd

from .common import DEDUPE, DISPLAY, FAMILY, OUT, WORK, displayable_performers, obs_links, perf_obs

PLATFORM_PAGE_TYPES = {"dice": "dice_artist", "songkick": "songkick_artist", "jambase": "jambase_band"}


def platform_url(link_type: str, url_norm: str, url) -> str | None:
    url = url if isinstance(url, str) else None
    if link_type == "songkick" and url_norm.startswith("songkick:artist:"):
        return url if url and "songkick.com/artists/" in url else \
            f"https://www.songkick.com/artists/{url_norm.rsplit(':', 1)[1]}"
    if link_type == "dice" and url:
        return url.split("?")[0]
    if link_type == "jambase" and url:
        return url.split("?")[0]
    return None


def build():
    WORK.mkdir(parents=True, exist_ok=True)
    po = perf_obs()
    rows = []
    for r in po.to_dict("records"):
        for l in obs_links(r):
            l.update(perf_obs_id=r["perf_obs_id"], event_obs_id=r["event_obs_id"], source=r["source"],
                     family=FAMILY.get(r["source"], r["source"]), name_raw=r["name_raw"],
                     name_basis=r["name_basis"])
            rows.append(l)
    L = pd.DataFrame(rows)
    L.to_parquet(WORK / "obs_links.parquet", index=False)

    pk = pd.read_parquet(DEDUPE / "performer_keys.parquet")
    pk["base"] = pk.perf_obs_id.str.split("#").str[0]
    split_bases = set(pk.loc[pk.perf_obs_id.str.contains("#"), "base"])
    pk["split"] = pk.base.isin(split_bases)
    pk.to_parquet(WORK / "key_obs.parquet", index=False)

    dp = displayable_performers()
    dkeys = set(dp.performer_key.dropna())
    ko = pk[pk.performer_key.isin(dkeys) & ~pk.split][["performer_key", "base"]]
    kl = ko.merge(L, left_on="base", right_on="perf_obs_id")
    kl = kl[kl.name_basis.isin(["performer_field", "artists_field"]) | kl.role.eq("supporting")]

    t = []
    for r in kl[kl.role == "anchor"].itertuples(index=False):
        t.append(dict(url=r.url, url_norm=r.url_norm, link_type=r.link_type, kind="anchor",
                      performer_key=r.performer_key))
    for r in kl[kl.role == "supporting"].itertuples(index=False):
        u = platform_url(r.link_type, r.url_norm, r.url)
        if u and r.link_type in PLATFORM_PAGE_TYPES:
            t.append(dict(url=u, url_norm=r.url_norm, link_type=r.link_type, kind=PLATFORM_PAGE_TYPES[r.link_type],
                          performer_key=r.performer_key))
    T = pd.DataFrame(t)
    T = (T.groupby(["url_norm", "link_type", "kind"], as_index=False)
         .agg(url=("url", "first"), performer_keys=("performer_key", lambda s: sorted(set(s)))))
    # venue names of every event each performer key plays (for venue / NYC mentions on fetched pages)
    import duckdb
    ev = duckdb.connect().execute(f"""
        select v.value_norm performer_key, e.venue_name from '{DEDUPE}/event_values_performers.parquet' v
        join '{DISPLAY}/event_display.parquet' e using(event_id) where e.venue_name is not null""").df()
    vk = ev.groupby("performer_key").venue_name.apply(lambda s: sorted(set(s))).to_dict()
    T["venues"] = T.performer_keys.apply(lambda ks: "|".join(sorted({v for k in ks for v in vk.get(k, [])}))[:2000])
    T["performer_keys"] = T.performer_keys.apply(lambda x: ",".join(x))
    OUT.mkdir(parents=True, exist_ok=True)
    T.to_parquet(OUT / "fetch_targets.parquet", index=False)
    keys = set(",".join(T.performer_keys).split(","))
    nm = sorted(set(dp[dp.performer_key.isin(keys)].name.dropna()) |
                set(kl[kl.performer_key.isin(keys)].name_raw.dropna()))
    pd.DataFrame({"name": nm}).to_parquet(OUT / "mb_names.parquet", index=False)
    print("mb names", len(nm))
    kn = pd.concat([dp[["performer_key", "name"]], kl[["performer_key", "name_raw"]].rename(columns={"name_raw": "name"})])
    kn.dropna().drop_duplicates().to_parquet(OUT / "key_names.parquet", index=False)
    print(T.groupby("kind").size().to_string())
    print(f"targets {len(T)} for {len(dkeys)} displayable performer keys")


if __name__ == "__main__":
    build()
