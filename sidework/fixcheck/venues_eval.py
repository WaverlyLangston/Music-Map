"""Try the fixes on the other January-February events at the title review's venues, and compare with other records.

  python -m sidework.fixcheck.venues_eval --snap <fixcheck-out run>/snap --out <dir>

For every event in pages.json (not one of the sheet's rows), with its saved pages:
  performers  what F1 (page names) + F2 (title, proposed gate) would store, against what the map shows today and the
              performer records other sources hold for the same event
  time        F3's start when it moves the start, against the starts other sources give for the same event
  price       F3's price where the map has none, against other sources' prices
Writes events.csv (one line per event) and summary.json.
"""
from __future__ import annotations

import argparse
import glob
import json
import re
from pathlib import Path

import pandas as pd

from sidework.fixcheck import fixes as F
from sidework.fixcheck.sheet_eval import load_pages

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
OBS = ROOT / "data/events/observations"


def to24(s) -> str | None:
    if not isinstance(s, str):
        return None
    m = re.search(r"T?(\d{2}):(\d{2})", s)
    if m and ("T" in s or re.fullmatch(r"\d{2}:\d{2}(:\d{2})?", s.strip())):
        return f"{m.group(1)}:{m.group(2)}"
    m = re.match(r"(\d{1,2})(?::(\d{2}))?\s*(am|pm)", s.strip(), re.I)
    return F.hhmm(F._mins(*m.groups())) if m else None


def low(p) -> float | None:
    if not isinstance(p, str):
        return None
    if re.search(r"\bfree\b", p, re.I) and "$" not in p:
        return 0.0
    v = [float(x) for x in re.findall(r"\$\s?(\d+(?:\.\d+)?)", p)]
    return min(v) if v else None


def price_agree(a, b) -> str:
    x, y = low(a), low(b)
    if x is None or y is None:
        return ""
    return "same" if abs(x - y) <= 1 else ("within 15%" if abs(x - y) <= 0.15 * max(x, y) else "differs")


def overlap(a: list[str], b: list[str]) -> str:
    if not a or not b:
        return "n/a"
    hit = [x for x in a if any(F.same_name(x, y) for y in b)]
    if len(hit) == len(a):
        return "all agree"
    return "some agree" if hit else "none agree"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--snap", required=True)
    ap.add_argument("--out", required=True)
    a = ap.parse_args()
    snap, out = Path(a.snap), Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    pages = json.loads((HERE / "pages.json").read_text())
    ed = pd.read_parquet(ROOT / "data/eventdisplay/event_display.parquet").set_index("event_id")
    L = pd.read_parquet(ROOT / "data/eventdedupe/links.parquet")
    L = L[L.event_id.isin([p["row"] for p in pages])]
    O = pd.concat([pd.read_parquet(f, columns=["event_obs_id", "source", "start_local", "price_min", "price_max", "free"])
                   for f in glob.glob(str(OBS / "events/*.parquet"))]).merge(L[["event_obs_id", "event_id"]], on="event_obs_id")
    P = pd.concat([pd.read_parquet(f, columns=["event_obs_id", "source", "name_raw"])
                   for f in glob.glob(str(OBS / "performers/*.parquet")) if "__img" not in f]).merge(
        L[["event_obs_id", "event_id"]], on="event_obs_id")
    rows = []
    for p in pages:
        eid = p["row"]
        if eid not in ed.index or not (snap / eid).exists():
            continue
        e = ed.loc[eid]
        pg = load_pages(snap, eid, p["urls"], p["title"])
        if not pg:
            continue
        title, venue = str(e["name"] or p["title"]), str(e["venue_name"])
        names = []
        for x in pg:
            for n in F.f1_names(x, venue, title)["names"]:
                if not any(F.same_name(n, o) for o in names):
                    names.append(n)
        names_s = []
        for x in pg:
            names_s += [n for n in F.f1_names(x, venue, title, prose=False)["names"] if not any(F.same_name(n, o) for o in names_s)]
        t2 = F.f2_title(title, venue)
        fixed = F.gate_proposed(t2["fixed"], names, title)
        fixed_s = F.gate_proposed(t2["fixed"], names_s, title)
        shown = [x for x in str(e["performers"] or "").split(" · ") if x and x not in ("None", "nan")]
        on_map = bool(e["displayable"])
        others = P[P.event_id == eid]
        other_names = list(dict.fromkeys(n for n in others.name_raw.dropna().astype(str)))
        # F3 time
        st = to24(e["start"])
        tnew, twhy = None, ""
        for x in pg:
            r = F.f3_time(x, "T" + st if st else None)
            if r["changed"]:
                tnew, twhy = r["start"], f"{x['plat']}: {r['why']}"
                break
        o = O[O.event_id == eid]
        starts = {s: to24(v) for s, v in zip(o.source, o.start_local) if to24(v)}
        t_verdict = ""
        if tnew:
            others_t = {s: v for s, v in starts.items() if s not in ("dice", "eventbrite", "eventbrite_api")}
            if not others_t:
                t_verdict = "no other record"
            elif tnew in others_t.values() and st not in others_t.values():
                t_verdict = "others agree with the new time"
            elif st in others_t.values() and tnew not in others_t.values():
                t_verdict = "others agree with the old time"
            else:
                t_verdict = "others split"
        # F3 price
        pr_now = e["price"] if isinstance(e["price"], str) else ""
        pnew, pwhy, pany = None, "", None
        for x in pg:
            if pany is None:
                pany = F.f3_price(x, x["plat"])["price"]
            r = F.f3_price(x, x["plat"])
            if r["price"]:
                pnew, pwhy = r["price"], f"{x['plat']}: {r['why']}"
                break
        oprices = sorted({f"${v:g}" for v in o.price_min.dropna()} | ({"Free"} if o.free.fillna(False).any() else set()))
        rows.append(dict(
            event_id=eid, title=title, venue=venue, date=e["date"], on_map=on_map, pages=len(pg),
            shown=" · ".join(shown), f1_names="; ".join(names), fix_performers="; ".join(fixed),
            fix_vs_shown=overlap(fixed, shown) if shown else ("adds names" if fixed else "none either way"),
            fix_structured="; ".join(fixed_s),
            structured_vs_shown=overlap(fixed_s, shown) if shown else ("adds names" if fixed_s else "none either way"),
            other_records="; ".join(other_names[:12]), fix_vs_other_records=overlap(fixed, other_names),
            structured_vs_other_records=overlap(fixed_s, other_names),
            start_now=st, f3_start=tnew, f3_why=twhy, other_starts=json.dumps(starts), time_check=t_verdict,
            price_now=pr_now, f3_price=pnew if not pr_now else "", f3_price_why=pwhy if not pr_now else "",
            other_prices="; ".join(oprices), f3_price_where_map_has_one=pany if pr_now else "",
            price_agrees=price_agree(pany, pr_now) if pr_now and pany else ""))
    R = pd.DataFrame(rows)
    R.to_csv(out / "events.csv", index=False)
    summ = {
        "events": len(R), "on_map": int(R.on_map.sum()),
        "performers_on_map_events": R[R.shown != ""].fix_vs_shown.value_counts().to_dict(),
        "performers_without_names_now": R[R.shown == ""].fix_vs_shown.value_counts().to_dict(),
        "fix_vs_other_records": R.fix_vs_other_records.value_counts().to_dict(),
        "structured_on_map_events": R[R.shown != ""].structured_vs_shown.value_counts().to_dict(),
        "structured_without_names_now": R[R.shown == ""].structured_vs_shown.value_counts().to_dict(),
        "structured_vs_other_records": R.structured_vs_other_records.value_counts().to_dict(),
        "time_changes": R.time_check.replace("", pd.NA).dropna().value_counts().to_dict(),
        "prices_added": int((R.f3_price.fillna("") != "").sum()),
        "prices_added_vs_other_records": R[(R.f3_price.fillna("") != "")].apply(
            lambda r: price_agree(r.f3_price, r.other_prices) or "no other price", axis=1).value_counts().to_dict(),
        "price_where_map_already_has_one": R.price_agrees.replace("", pd.NA).dropna().value_counts().to_dict(),
    }
    (out / "summary.json").write_text(json.dumps(summ, indent=1))
    print(json.dumps(summ, indent=1))


if __name__ == "__main__":
    main()
