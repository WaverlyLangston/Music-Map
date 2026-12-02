"""Stage 4: deterministic links on shared keys, with a shared-key guard.

A key (platform ID, website, phone, email, social handle) links two place records only if
 - the key is not "shared" (used by many distinct locations or names: groups, chains, agents), and
 - the two records are compatible: names similar/alias, and not far apart.
Outputs work/key_stats.parquet (every key with its spread + stop flag) and work/key_edges.parquet.
"""
from __future__ import annotations

import itertools
import math

import duckdb
import pandas as pd

from . import norm as N
from .prep import WORK

INTRINSIC = ("camis:", "sla:", "slaserial:", "ovt:", "osm:", "mb:", "dcwp:", "ein:", "dos:")
STOP_LOC, STOP_NAMES = 3, 4          # >= this many distinct locations / name groups -> shared key


def hav(a_lat, a_lon, b_lat, b_lon) -> float | None:
    if any(x is None or (isinstance(x, float) and math.isnan(x)) for x in (a_lat, a_lon, b_lat, b_lon)):
        return None
    p = math.pi / 180
    d = 0.5 - math.cos((b_lat - a_lat) * p) / 2 + math.cos(a_lat * p) * math.cos(b_lat * p) * \
        (1 - math.cos((b_lon - a_lon) * p)) / 2
    return 12742000 * math.asin(math.sqrt(max(d, 0)))


def name_groups(names: list[str]) -> int:
    reps: list[str] = []
    for n in names:
        if not n:
            continue
        if not any(N.name_sim(n, r) >= 0.75 or N.contains(n, r) for r in reps):
            reps.append(n)
        if len(reps) >= 10:
            break
    return len(reps)


def load_places() -> pd.DataFrame:
    r = pd.read_parquet(WORK / "recs.parquet")
    r = r[r["role"].isin(["place", "civic"])].reset_index(drop=True)
    for c in r.columns:
        if not pd.api.types.is_numeric_dtype(r[c]) and not pd.api.types.is_bool_dtype(r[c]):
            r[c] = r[c].astype(object).where(r[c].notna(), None)
    return r


def key_table(p: pd.DataFrame) -> pd.DataFrame:
    rows = []
    for t in p.itertuples(index=False):
        ks = list(t.ids)
        if t.site:
            ks.append("site:" + t.site)
        if t.phone_n:
            ks.append("phone:" + t.phone_n)
        if t.email_n and t.email_dom and t.email_dom not in FREEMAIL:
            ks.append("email:" + t.email_n)
        ks += list(t.socials_k)
        for k in set(ks):
            rows.append((t.obs_id, k))
    return pd.DataFrame(rows, columns=["obs_id", "key"])


FREEMAIL = {"gmail.com", "yahoo.com", "hotmail.com", "aol.com", "outlook.com", "icloud.com", "msn.com",
            "verizon.net", "optonline.net", "me.com", "live.com", "comcast.net", "protonmail.com"}


def compatible(a, b) -> tuple[bool, str]:
    s = N.name_sim(a.name_n, b.name_n)
    alias = N.contains(a.name_n, b.name_n) or (a.name_base and a.name_base == b.name_base) or \
        any(N.name_sim(x, y) >= 0.85 for x in [a.name_n, a.legal_n] + list(a.alt_n) if x
            for y in [b.name_n, b.legal_n] + list(b.alt_n) if y)
    d = hav(a.lat_n, a.lon_n, b.lat_n, b.lon_n)
    same_bin = bool(a.bin_n and a.bin_n == b.bin_n)
    same_addr = bool(a.addr_key and a.addr_key == b.addr_key)
    if d is not None and d > 300 and not same_bin and not same_addr:
        return False, f"far {d:.0f}m"
    if a.zip_n and b.zip_n and a.zip_n != b.zip_n and d is None and not same_addr:
        return False, "zip differs"
    if s >= 0.6 or alias:
        return True, f"name {s:.2f}{' alias' if alias else ''}"
    return False, f"name {s:.2f}"


def run():
    p = load_places()
    kt = key_table(p)
    p_idx = p.set_index("obs_id")
    # spread of each key ----------------------------------------------------------
    con = duckdb.connect()
    con.register("kt", kt)
    con.register("p", p[["obs_id", "bin_n", "gh6", "addr_key", "name_n", "zip_n"]])
    con.register("pc", p[["obs_id", "lat_n", "lon_n"]])
    st = con.execute("""
        select key, count(*) n,
               count(distinct coalesce(bin_n, addr_key, gh6)) n_loc,
               list(distinct name_n) names,
               6371000*2*asin(sqrt(pow(sin(radians(max(lat_n)-min(lat_n))/2),2)
                 + cos(radians(min(lat_n)))*cos(radians(max(lat_n)))*pow(sin(radians(max(lon_n)-min(lon_n))/2),2))) spread_m
        from kt join p using(obs_id) join pc using(obs_id) group by key having count(*) > 1""").df()
    st["n_names"] = st["names"].map(lambda ns: name_groups(list(ns)[:60]))
    # iteration 3: a key used at two places more than 300 m apart (2-branch business) is not a link key
    st["stop"] = ((st["n_loc"] >= STOP_LOC) | (st["n_names"] >= STOP_NAMES) |
                  (st["spread_m"].fillna(0) > 300)) & ~st["key"].str.startswith(INTRINSIC)
    st["kind"] = st["key"].str.split(":").str[0]
    st.drop(columns=["names"]).to_parquet(WORK / "key_stats.parquet", index=False)
    print(st.groupby("kind").agg(keys=("key", "size"), stop=("stop", "sum")).to_string())
    stop = set(st.loc[st["stop"], "key"])
    pd.Series(sorted(stop)).to_csv(WORK / "stop_keys.csv", index=False, header=False)

    # pairs within each non-stop key group -------------------------------------------
    live = st[~st["stop"]]
    groups = kt[kt["key"].isin(set(live["key"]))].groupby("key")["obs_id"].apply(list)
    edges, rejects = {}, []
    for key, ids in groups.items():
        ids = sorted(set(ids))
        if len(ids) > 60:                        # very large group of an intrinsic key: star from first
            pairs = [(ids[0], x) for x in ids[1:]]
        else:
            pairs = itertools.combinations(ids, 2)
        kind = key.split(":")[0]
        for x, y in pairs:
            a, b = p_idx.loc[x], p_idx.loc[y]
            a = a.rename(None); b = b.rename(None)
            ok, why = compatible(_T(a, x), _T(b, y))
            if kind == "phone" and ok:
                # spec: same phone links when the building agrees (or very close + name agrees)
                same_bin = a.bin_n and a.bin_n == b.bin_n
                d = hav(a.lat_n, a.lon_n, b.lat_n, b.lon_n)
                ok = bool(same_bin or (d is not None and d <= 100) or (a.addr_key and a.addr_key == b.addr_key))
                why += "" if ok else " phone w/o building agreement"
            pk = (min(x, y), max(x, y))
            if ok:
                if pk not in edges:
                    edges[pk] = [key, why]
                else:
                    edges[pk][0] += "|" + key
            else:
                rejects.append((pk[0], pk[1], key, why))
    e = pd.DataFrame([(a, b, k, w) for (a, b), (k, w) in edges.items()], columns=["l", "r", "keys", "why"])
    rj = pd.DataFrame(rejects, columns=["l", "r", "keys", "why"])
    e.to_parquet(WORK / "key_edges.parquet", index=False)
    rj.to_parquet(WORK / "key_rejects.parquet", index=False)
    print("key edges", len(e), "rejected key pairs", len(rj))
    print(e["keys"].str.split(":").str[0].value_counts().head(15).to_string())
    return e


class _T:
    """attribute view over a pandas row (fast enough for ~1e5 pairs)."""
    __slots__ = ("name_n", "legal_n", "alt_n", "name_base", "lat_n", "lon_n", "bin_n", "addr_key", "zip_n", "obs_id")

    def __init__(self, s, oid):
        for f in self.__slots__[:-1]:
            v = s[f]
            if f not in ("alt_n",) and isinstance(v, float) and math.isnan(v) and f not in ("lat_n", "lon_n"):
                v = None
            setattr(self, f, v)
        self.obs_id = oid
        if self.alt_n is None:
            self.alt_n = []


if __name__ == "__main__":
    run()
