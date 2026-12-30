"""Curated venue corrections — part of the venue dedupe and display stages, applied on top of their outputs.

    python -m musicmap.venuefix apply      # idempotent; runs at the end of scripts/dedupe_all.sh, after every
                                           # display build and first in scripts/run_linking.sh

data/curated/venues.csv holds one reviewed decision per row (who, when, why, evidence); Waverly's rows (by=waverly)
are the most authoritative values in the venue data:
  merge       venue_id is the same business as target_id (duplicate record, a move, a rename, a room record):
              its observations move to target_id; the record stays with status 'merged' and merged_into
  relink_obs  the listed observations (';'-separated) were clustered into venue_id but belong to target_id
  successor   venue_id closed and target_id now occupies its place (sets successor/predecessor ids)
  set_status  outcome of a closed-venue review (docs/linking/closed-venue-review.md): target_id is `open` or
              `closed`; `open` also clears the display stage's possibly_closed flag
  set_field   target_id is a display field (name, address, phone, website, coords) and `value` the value to show
              (coords as "lat,lon"); shown with confidence 1.0, method `curated`
  add         a venue no collected source has as a venue record: venue_id is a new id, `value` its JSON fields
  vetted      a person checked this venue's shown values; sets `vetted` in venue_display (used by data/core/)

Venue ids never change: merged records keep their id with merged_into, so anything that referenced them still
resolves. Writes data/venuefix/venue_id_crosswalk.parquet (old id -> kept id) and data/venuefix/applied.parquet.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
VF = ROOT / "data/venuefix"                      # outputs: crosswalk, applied log
CURATED = ROOT / "data/curated/venues.csv"       # input: the reviewed decisions
DD = ROOT / "data/dedupe"
DSP = ROOT / "data/display"


def _lst(x):
    return list(x) if isinstance(x, (list, np.ndarray)) else []


def _regroup_values(vv: pd.DataFrame, vids: set) -> pd.DataFrame:
    """combine rows of the given venues that now share (venue_id, field, value_norm)."""
    sel = vv.venue_id.isin(vids)
    keep, todo = vv[~sel], vv[sel]
    rows = []
    for _, g in todo.groupby(["venue_id", "field", todo.value_norm.fillna(todo.value.astype(str))], sort=False):
        r = g.iloc[0].copy()
        if len(g) > 1:
            src = sorted({s for x in g.sources for s in _lst(x)})
            obs = sorted({s for x in g.obs_ids for s in _lst(x)})
            r["sources"], r["obs_ids"] = src, obs
            r["n_sources"], r["n_obs"] = len(src), len(obs)
            r["first_seen"], r["last_seen"] = g.first_seen.min(), g.last_seen.max()
            r["is_best"] = bool(g.is_best.any())
        rows.append(r)
    return pd.concat([keep, pd.DataFrame(rows)], ignore_index=True)


def apply():
    C = pd.read_csv(CURATED, dtype=str).fillna("")
    if "value" not in C:
        C["value"] = ""
    L = pd.read_parquet(DD / "links.parquet")
    V = pd.read_parquet(DD / "venues.parquet")
    VV = pd.read_parquet(DD / "venue_values.parquet")
    D = pd.read_parquet(DSP / "venue_display.parquet")
    F = pd.read_parquet(DSP / "display_fields.parquet")
    if "merged_into" not in V:
        V["merged_into"] = pd.Series([None] * len(V), dtype="object")
    D["vetted"] = False
    if "merged_into" not in D:
        D["merged_into"] = pd.Series([None] * len(D), dtype="object")
    log, xw, touched = [], [], set()
    for c in C.itertuples(index=False):
        if c.action == "merge":
            moved = L.venue_id == c.venue_id
            n = int(moved.sum())
            L.loc[moved, "venue_id"] = c.target_id
            L.loc[moved, "key_or_reason"] = f"venuefix {c.id}: " + c.reason[:120]
            mv = VV.venue_id == c.venue_id
            VV.loc[mv, "venue_id"] = c.target_id
            VV.loc[mv, "is_best"] = False
            i = V.venue_id == c.venue_id
            V.loc[i, ["status", "merged_into", "music_candidate"]] = ["merged", c.target_id, False]
            j = D.venue_id == c.venue_id
            D.loc[j, ["name", "address", "phone", "website", "lat", "lon"]] = None
            D.loc[j, ["status", "merged_into", "possibly_closed"]] = ["merged", c.target_id, False]
            k = F.venue_id == c.venue_id
            F.loc[k, "show"] = False
            F.loc[k, "reason"] = f"merged into {c.target_id} ({c.id})"
            touched |= {c.venue_id, c.target_id}
            xw.append(dict(old_id=c.venue_id, new_id=c.target_id, action="merge", correction=c.id, reason=c.reason))
            log.append(dict(id=c.id, action=c.action, obs_moved=n, venue_rows=int(i.sum()), display_rows=int(j.sum())))
        elif c.action == "relink_obs":
            obs = set(c.obs_ids.split(";"))
            m = L.obs_id.isin(obs) & (L.venue_id.isin([c.venue_id, c.target_id]))
            L.loc[m, "venue_id"] = c.target_id
            L.loc[m, "key_or_reason"] = f"venuefix {c.id}: " + c.reason[:120]
            # move or split venue_values rows carried by those observations
            src = VV[VV.venue_id == c.venue_id]
            new_rows, drop = [], []
            for idx, r in src.iterrows():
                o = set(_lst(r.obs_ids))
                if not o & obs:
                    continue
                stay, go = o - obs, o & obs
                r2 = r.copy()
                r2["venue_id"], r2["obs_ids"], r2["n_obs"], r2["is_best"] = c.target_id, sorted(go), len(go), False
                new_rows.append(r2)
                if stay:
                    VV.at[idx, "obs_ids"], VV.at[idx, "n_obs"] = sorted(stay), len(stay)
                else:
                    drop.append(idx)
            VV = pd.concat([VV.drop(index=drop), pd.DataFrame(new_rows)], ignore_index=True)
            touched |= {c.venue_id, c.target_id}
            xw.append(dict(old_id=c.venue_id, new_id=c.target_id, action="relink_obs", correction=c.id,
                           reason=c.reason))
            log.append(dict(id=c.id, action=c.action, obs_moved=int(m.sum()), venue_rows=len(new_rows),
                            display_rows=0))
        elif c.action == "add":                       # a venue no collected source has as a venue record; value = JSON
            a = json.loads(c.value)
            now = dict(venue_id=c.venue_id, entity_kind="business", status="open", name=a["name"], address=a["address"],
                       borough=a["borough"], lat=a["lat"], lon=a["lon"])
            V = pd.concat([V[V.venue_id != c.venue_id], pd.DataFrame([{**now, "zip": a.get("zip"), "bin": a.get("bin"),
                "music_evidence_n": 1, "n_obs": 0, "n_members": 0, "n_sources": 0, "music_candidate": True,
                "review": "curated"}])], ignore_index=True)
            V = V.astype({"music_candidate": bool, "music_evidence_n": int, "n_obs": int, "n_members": int, "n_sources": int})
            row = {k: None for k in D.columns} | now | dict(possibly_closed=False, address_withheld=False, needs_review=False,
                person_named=False, flags=[], name_confidence=1.0, address_confidence=1.0, vetted=False)
            D = pd.concat([D[D.venue_id != c.venue_id], pd.DataFrame([row])[list(D.columns)]], ignore_index=True)
            D = D.astype({k: bool for k in ("possibly_closed", "address_withheld", "needs_review", "person_named", "vetted")})
            F = pd.concat([F[F.venue_id != c.venue_id], pd.DataFrame([dict(venue_id=c.venue_id, field=f, value=v, display_value=v,
                confidence=1.0, show=True, method="curated", reason=f"curated {c.id} ({c.by}): {c.reason}"[:200], alternatives_n=0)
                for f, v in (("name", a["name"]), ("address", a["address"]), ("coords", f"{a['lat']},{a['lon']}"))])], ignore_index=True)
            log.append(dict(id=c.id, action=c.action, obs_moved=0, venue_rows=1, display_rows=1))
        elif c.action == "set_status":                # outcome of a closed-venue review: target_id holds open|closed
            st = c.target_id.strip().lower()
            V.loc[V.venue_id == c.venue_id, "status"] = st
            j = D.venue_id == c.venue_id
            D.loc[j, "status"] = st
            if st == "open":
                D.loc[j, "possibly_closed"] = False
            log.append(dict(id=c.id, action=c.action, obs_moved=0, venue_rows=int((V.venue_id == c.venue_id).sum()),
                            display_rows=int(j.sum())))
        elif c.action == "set_field":                 # target_id = field, value = what to show
            fld, val = c.target_id.strip(), c.value.strip()
            j = D.venue_id == c.venue_id
            if fld == "coords":
                lat, lon = (float(x) for x in val.split(","))
                D.loc[j, ["lat", "lon"]] = [lat, lon]
            elif fld in ("name", "address", "phone", "website"):
                D.loc[j, fld] = val
                if f"{fld}_confidence" in D:
                    D.loc[j, f"{fld}_confidence"] = 1.0
            else:
                raise ValueError(f"{c.id}: set_field on unknown field {fld!r}")
            k = (F.venue_id == c.venue_id) & (F.field == fld)
            row = dict(venue_id=c.venue_id, field=fld, value=val, display_value=val, confidence=1.0, show=True,
                       method="curated", reason=f"curated {c.id} ({c.by}): {c.reason}"[:200], alternatives_n=0)
            if k.any():
                for col, v in row.items():
                    F.loc[k, col] = v
            else:
                F = pd.concat([F, pd.DataFrame([row])], ignore_index=True)
            log.append(dict(id=c.id, action=c.action, obs_moved=0, venue_rows=0, display_rows=int(j.sum())))
        elif c.action == "vetted":
            j = D.venue_id == c.venue_id
            D.loc[j, "vetted"] = True
            log.append(dict(id=c.id, action=c.action, obs_moved=0, venue_rows=0, display_rows=int(j.sum())))
        elif c.action == "successor":
            V.loc[V.venue_id == c.venue_id, "successor_id"] = c.target_id
            V.loc[V.venue_id == c.target_id, "predecessor_id"] = c.venue_id
            V.loc[V.venue_id == c.venue_id, "status"] = "closed"
            log.append(dict(id=c.id, action=c.action, obs_moved=0, venue_rows=1, display_rows=0))
    VV = _regroup_values(VV, touched)
    L.to_parquet(DD / "links.parquet", index=False, compression="zstd")
    V.to_parquet(DD / "venues.parquet", index=False, compression="zstd")
    VV.to_parquet(DD / "venue_values.parquet", index=False, compression="zstd")
    D.to_parquet(DSP / "venue_display.parquet", index=False)
    F.to_parquet(DSP / "display_fields.parquet", index=False)
    pd.DataFrame(xw).to_parquet(VF / "venue_id_crosswalk.parquet", index=False)
    A = pd.DataFrame(log)
    A.to_parquet(VF / "applied.parquet", index=False)
    print(A.to_string(index=False))


if __name__ == "__main__":
    {"apply": apply}[(sys.argv[1:] or ["apply"])[0]]()
