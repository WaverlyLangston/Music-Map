"""Stage 9: merge clusters into venues + keep every value (venue_values) + final links/pair tables."""
from __future__ import annotations

import json
import re
from collections import Counter, defaultdict

import duckdb
import numpy as np
import pandas as pd

from . import norm as N
from .prep import OBS_GLOB, OUT, WORK

CONTACT_PREF = {"venue_site": 0, "listing": 1, "directory": 1}
NAME_PREF = {"listing": 0, "directory": 0, "venue_site": 1}
ADDR_PREF = {"gov": 0, "open_data": 1, "listing": 2, "directory": 2, "reference": 3, "venue_site": 4}
FIELDS_CONTACT = {"phone", "email", "booking_email", "website", "social", "calendar_url", "ical_url", "rss_url",
                  "ticketing", "contact_url"}
CLIP = 300


def _j(s):
    return N.jload(s) or []


def obs_values(o: dict, rec: dict) -> list[tuple[str, str, str]]:
    """(field, value, value_norm) for one observation."""
    out = []

    def add(f, v, vn=None):
        if v is None or (isinstance(v, float) and np.isnan(v)):
            return
        v = str(v).strip()
        if not v or v.lower() in ("none", "null", "nan"):
            return
        out.append((f, v[:CLIP], (vn if vn is not None else v.lower())[:CLIP]))

    add("name", o["name"], N.norm_name(o["name"]))
    add("dba", o["dba"], N.norm_name(o["dba"]))
    add("legal_name", o["legal_name"], N.norm_name(o["legal_name"]))
    for a in _j(o["alt_names"]):
        if isinstance(a, str):
            add("alt_name", a, N.norm_name(a))
    if rec.get("room"):
        add("room", rec["room"])
    withheld = "street withheld" in (o["extras"] or "") or '"private_or_dm_address": true' in (o["extras"] or "")
    if not withheld:
        add("address", o["address_raw"], rec.get("addr_key") or N.norm_street(o["address_raw"]))
        add("geo_label", o["geo_label"] if rec.get("geo_ok") else None)
    if rec.get("unit"):
        add("unit", rec["unit"])
    add("borough", o["borough"])
    add("zip", rec.get("zip_n"))
    if rec.get("lat_n") is not None and rec.get("lat_n") == rec.get("lat_n"):
        add("coords", f"{rec['lat_n']:.6f},{rec['lon_n']:.6f}", f"{rec['lat_n']:.4f},{rec['lon_n']:.4f}")
    if rec.get("bin_n"):
        add("bin", rec["bin_n"])
    if rec.get("bbl_n"):
        add("bbl", rec["bbl_n"])
    add("phone", o["phone"], N.norm_phone(o["phone"]) or o["phone"])
    add("email", o["email"])
    add("booking_email", o["booking_email"])
    add("website", o["website"], N.host_of(o["website"]))
    add("contact_url", o["contact_url"])
    for s_ in _j(o["socials"]):
        if isinstance(s_, str):
            ks = N.social_keys(json.dumps([s_]))
            add("social", s_, ks[0] if ks else s_.lower())
    add("calendar_url", o["calendar_url"])
    add("ical_url", o["ical_url"])
    add("rss_url", o["rss_url"])
    for t in _j(o["ticketing"]):
        if isinstance(t, dict):
            add("ticketing", json.dumps({k: t.get(k) for k in ("platform", "account_or_venue_id", "url")}),
                f"{t.get('platform')}:{t.get('account_or_venue_id') or t.get('url')}")
    add("capacity", o["capacity"])
    add("occupancy_group", o["occupancy_group"])
    for rm in _j(o["rooms"]):
        add("rooms", json.dumps(rm) if not isinstance(rm, str) else rm)
    add("age_policy", o["age_policy"])
    if o["hours"]:
        add("hours", o["hours"])
    add("category", o["category_raw"])
    add("status_raw", o["status_raw"])
    for l in _j(o["licenses"]):
        if isinstance(l, dict):
            add("license", json.dumps(l), f"{l.get('type')}|{l.get('id')}")
    for p in _j(o["permits"]):
        if isinstance(p, dict):
            add("permit", json.dumps({k: p.get(k) for k in ("type", "id", "event_type", "event_name", "dates")}
                                     )[:CLIP], f"{p.get('type')}|{p.get('id')}")
    for i in (list(rec["ids"]) if rec.get("ids") is not None else []):
        add("platform_id", i)
    for me in _j(o["music_evidence"]):
        if isinstance(me, dict):
            add("music_evidence", json.dumps(me)[:CLIP], f"{me.get('kind')}:{me.get('match')}")
    if o["dj_evidence"] and o["dj_evidence"] != "none":
        add("dj_evidence", o["dj_evidence"])
    for e in _j(o["exclusion_signals"]):
        add("exclusion_signal", e)
    add("last_event_seen", o["last_event_seen"])
    return out


def pick_best(rows: list[dict], field: str):
    """rows: dicts with value, value_norm, n_obs, source_types, last_seen, pref."""
    if not rows:
        return None
    if field in FIELDS_CONTACT:
        key = lambda r: (r["pref_contact"], -r["n_obs"], r["last_seen"] and -pd.Timestamp(r["last_seen"]).value)
    elif field == "name":
        key = lambda r: (r["pref_name"], -r["n_obs"], r["last_seen"] and -pd.Timestamp(r["last_seen"]).value)
    elif field in ("address", "bin", "bbl", "coords", "zip", "borough"):
        key = lambda r: (r["pref_geo"], -r["n_obs"], r["last_seen"] and -pd.Timestamp(r["last_seen"]).value)
    else:
        key = lambda r: (-r["n_obs"], r["last_seen"] and -pd.Timestamp(r["last_seen"]).value)
    return min(rows, key=key)


def status_of(obs_rows: list[dict]) -> tuple[str, str]:
    open_ev, closed_ev = [], []
    lic_inactive = lic_any = 0
    for o in obs_rows:
        s, st, ex = o["source"], (o["status_raw"] or ""), (o["extras"] or "")
        if s in ("nysla_active", "nysla_pending"):
            open_ev.append(f"{s} licence")
        if s.startswith("nysla") or s.startswith("dcwp") or s == "sidewalk_cafe_hist":
            lic_any += 1
            lic_inactive += int(s == "nysla_inactive" or bool(re.search(r"inactive|expired|failed|repealed|"
                                                                        r"surrender|revoked|cancel", st, re.I)))
        m = re.search(r"last inspection (\d{4}-\d{2})", st)
        if s == "dohmh" and m and m.group(1) >= "2025-06":
            open_ev.append(f"DOHMH inspection {m.group(1)}")
        if o["source_type"] == "listing" and re.search(r'"(events_listed|upcoming_on_venue_page)": [1-9]', ex):
            open_ev.append(f"{s} lists events")
        if "Currently open" in st:
            open_ev.append(f"{s}: currently open")
        if re.search(r"\bRIP\b|permanently closed|\bclosed\b", ex + " " + st, re.I) and s != "dohmh":
            closed_ev.append(f"{s}: closed/RIP note")
        if s == "musicbrainz" and re.search(r'"end": "\d', ex):
            closed_ev.append("MusicBrainz end date")
        if s == "wikipedia" and "Former" in (o["category_raw"] or ""):
            closed_ev.append("Wikipedia: former venue")
    if open_ev:
        return "open", "; ".join(sorted(set(open_ev)))[:200]
    if closed_ev:
        return "closed", "; ".join(sorted(set(closed_ev)))[:200]
    if lic_any and lic_inactive == lic_any and not any(o["source"] in ("overture", "osm") for o in obs_rows):
        return "closed", "all licences inactive/expired; not in current POI data"
    return "unknown", ""


OBS_COLS = ["obs_id", "source", "source_type", "fetched_at", "name", "alt_names", "legal_name", "dba",
            "category_raw", "status_raw", "address_raw", "borough", "geo_label", "phone", "email", "booking_email",
            "website", "contact_url", "socials", "calendar_url", "ical_url", "rss_url", "ticketing", "capacity",
            "occupancy_group", "rooms", "age_policy", "hours", "licenses", "permits", "music_evidence",
            "dj_evidence", "exclusion_signals", "last_event_seen", "extras"]
REC_COLS = ["obs_id", "role", "room", "addr_key", "geo_ok", "unit", "zip_n", "lat_n", "lon_n", "bin_n", "bbl_n",
            "ids", "music", "excl", "lic_start", "lic_end"]


def _obj(df):
    for c in df.columns:
        if not pd.api.types.is_numeric_dtype(df[c]) and not pd.api.types.is_bool_dtype(df[c]):
            df[c] = df[c].astype(object).where(df[c].notna(), None)
    return df


def run(iteration: int = 1, chunk: int = 15000):
    import pyarrow as pa
    import pyarrow.parquet as pq
    con = duckdb.connect()
    cols = ", ".join(f"left(\"{c}\", 600) as \"{c}\"" if c in ("extras", "music_evidence", "permits", "licenses",
                                                                "ticketing", "hours", "rooms") else f'"{c}"'
                     for c in OBS_COLS)
    obs = _obj(con.execute(f"select {cols} from read_parquet('{OBS_GLOB}', union_by_name=true)").df())
    recs = _obj(pd.read_parquet(WORK / "recs.parquet", columns=REC_COLS)).rename(columns={"role": "rec_role"})
    L = pd.read_parquet(WORK / "links_raw.parquet")
    meta = json.load(open(WORK / "venue_meta.json"))
    linked = L[L["venue_id"].notna()][["obs_id", "venue_id", "role"]]
    J = linked.merge(obs, on="obs_id").merge(recs, on="obs_id")
    del obs
    J = J.sort_values("venue_id").reset_index(drop=True)
    venues_all = J["venue_id"].unique()
    pr = pd.read_parquet(WORK / "pairs_final.parquet")
    vid_of = dict(zip(linked["obs_id"], linked["venue_id"]))
    pr["vl"] = pr["obs_l"].map(vid_of)
    pr["vr"] = pr["obs_r"].map(vid_of)
    diff = pr["vl"] != pr["vr"]
    unsure_v = set(pr.loc[(pr["decision"] == "unsure") & diff, "vl"]) | set(pr.loc[(pr["decision"] == "unsure") & diff, "vr"])
    claude_v = set(pr.loc[pr["party"] == "claude", "vl"]) | set(pr.loc[pr["party"] == "claude", "vr"])
    member_prob = L[L["role"] == "member"].groupby("venue_id")["prob"].min().to_dict()
    span = {}
    ls = J[J["lic_start"].notna()].groupby("venue_id").agg(s=("lic_start", "min"),
                                                           e=("lic_end", lambda x: max(v or "9999" for v in x)))
    span = {v: (r.s, r.e) for v, r in ls.iterrows()}
    succ_pairs = pr[(pr["decision"] == "successor") & diff][["vl", "vr"]].dropna()
    pred, succ = {}, {}
    for a, b in set(map(tuple, succ_pairs.values)):
        if a in span and b in span:
            if span[a][1] <= span[b][0]:
                x, y = a, b
            elif span[b][1] <= span[a][0]:
                x, y = b, a
            else:
                continue
            if y not in pred or span[x][1] > span[pred[y]][1]:
                pred[y] = x
            if x not in succ or span[y][0] < span[succ[x]][0]:
                succ[x] = y
    OUT.mkdir(parents=True, exist_ok=True)
    writer = None
    rows = []
    n_vals = 0
    starts = np.searchsorted(J["venue_id"].values, venues_all)
    ends = np.append(starts[1:], len(J))
    recs_list = J.to_dict("records")
    del J
    for ci in range(0, len(venues_all), chunk):
        vals = []
        for vi in range(ci, min(ci + chunk, len(venues_all))):
            v = venues_all[vi]
            grp = recs_list[starts[vi]:ends[vi]]
            acc = {}
            for o in grp:
                if o["rec_role"] == "private":
                    continue
                for f, val, vn in obs_values(o, o):
                    a = acc.get((f, vn))
                    if a is None:
                        a = acc[(f, vn)] = {"value": val, "sources": set(), "obs": set(), "st": set(),
                                            "fs": None, "ls": None}
                    elif o["source_type"] in ("listing", "directory", "venue_site"):
                        a["value"] = val
                    a["sources"].add(o["source"])
                    a["obs"].add(o["obs_id"])
                    a["st"].add(o["source_type"])
                    t = (o["fetched_at"] or "")[:19]
                    a["fs"] = min(a["fs"], t) if a["fs"] else t
                    a["ls"] = max(a["ls"], t) if a["ls"] else t
            vrows = []
            for (f, vn), a in acc.items():
                st = a["st"]
                vrows.append(dict(venue_id=v, field=f, value=a["value"], value_norm=vn,
                                  sources=sorted(a["sources"]), obs_ids=sorted(a["obs"]),
                                  n_sources=len(a["sources"]), n_obs=len(a["obs"]), first_seen=a["fs"] or None,
                                  last_seen=a["ls"] or None, is_best=False,
                                  pref_contact=min(CONTACT_PREF.get(x, 5) for x in st),
                                  pref_name=min(NAME_PREF.get(x, 5) for x in st),
                                  pref_geo=min(ADDR_PREF.get(x, 5) for x in st)))
            byf = defaultdict(list)
            for r in vrows:
                byf[r["field"]].append(r)
            best = {}
            for f, rs in byf.items():
                b = pick_best(rs, f)
                b["is_best"] = True
                best[f] = b["value"]
            socials = sorted({r["value_norm"] for r in byf.get("social", [])})
            vals += vrows
            # venue row
            mus = [o for o in grp if o["music"]]
            dj = sorted({o["dj_evidence"] for o in grp if o["dj_evidence"] not in (None, "none")})
            exc = sorted({e for o in grp for e in (list(o["excl"]) if o["excl"] is not None else [])})
            status, sev = status_of(grp)
            coords = best.get("coords")
            lat, lon = (float(coords.split(",")[0]), float(coords.split(",")[1])) if coords else (None, None)
            srcs = sorted({o["source"] for o in grp})
            rows.append(dict(
                venue_id=v, entity_kind=meta["kind"].get(v, "business"),
                name=best.get("name") or best.get("dba") or best.get("legal_name"),
                address=best.get("address"), borough=best.get("borough"), zip=best.get("zip"), lat=lat, lon=lon,
                bin=best.get("bin"), bbl=best.get("bbl"), phone=best.get("phone"), email=best.get("email"),
                booking_email=best.get("booking_email"), website=best.get("website"),
                socials=json.dumps(socials) if socials else None, calendar_url=best.get("calendar_url"),
                ical_url=best.get("ical_url"), ticketing=best.get("ticketing"), capacity=best.get("capacity"),
                rooms=best.get("rooms") or best.get("room"), hours=best.get("hours"),
                music_evidence_n=len(mus), music_sources=json.dumps(sorted({m["source"] for m in mus})),
                dj_evidence=json.dumps(dj), exclusion_signals=json.dumps(exc), status=status,
                status_evidence=sev or None, predecessor_id=pred.get(v), successor_id=succ.get(v),
                n_obs=len(grp), n_members=sum(o["role"] == "member" for o in grp), n_sources=len(srcs),
                sources=json.dumps(srcs), source_types=json.dumps(sorted({o["source_type"] for o in grp})),
                min_link_prob=member_prob.get(v),
                review="unsure" if v in unsure_v else ("claude" if v in claude_v else "auto"),
                founding_obs_id=meta["founding"].get(v)))
        df = pd.DataFrame(vals).drop(columns=["pref_contact", "pref_name", "pref_geo"])
        t = pa.Table.from_pandas(df, preserve_index=False)
        if writer is None:
            writer = pq.ParquetWriter(OUT / "venue_values.parquet", t.schema, compression="zstd")
        writer.write_table(t.cast(writer.schema))
        n_vals += len(df)
        print("chunk", ci, "values so far", n_vals, flush=True)
    writer.close()
    V = pd.DataFrame(rows)
    V["music_candidate"] = (V["music_evidence_n"] > 0) | (V["dj_evidence"] != "[]")
    V.to_parquet(OUT / "venues.parquet", index=False, compression="zstd")
    L.to_parquet(OUT / "links.parquet", index=False, compression="zstd")
    keep = ["obs_l", "obs_r", "dist", "same_bin", "same_addr", "same_bbl", "ns", "idf_j", "idf_c", "p",
            "calib_prob", "same_phone", "same_site", "lic_overlap", "alias", "key", "decision", "party", "reason",
            "iteration"]
    PD = pr[[c for c in keep if c in pr.columns]].copy()
    ref = pd.read_parquet(WORK / "refused_edges.parquet")
    PD = pd.concat([PD, pd.DataFrame({"obs_l": ref["l"], "obs_r": ref["r"], "decision": "split",
                                      "party": "rule", "reason": ("cluster split: " + ref["why"]).str[:200],
                                      "iteration": iteration})], ignore_index=True)
    PD["reason"] = PD["reason"].astype(str).str[:200]
    PD.to_parquet(OUT / "pair_decisions.parquet", index=False, compression="zstd")
    print(V["entity_kind"].value_counts().to_string())
    print("venues", len(V), "multi-record", int((V["n_members"] > 1).sum()), "values", n_vals)
    return V


if __name__ == "__main__":
    run()
