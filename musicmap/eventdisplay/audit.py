"""Self-audit: fresh stratified sample, Claude's judgements, Wilson rates.

  python -m musicmap.eventdisplay.audit sample <k>          # work/audit_<k>.csv (events not in earlier reviews)
  python -m musicmap.eventdisplay.audit show <k> <i0> <i1>
  python -m musicmap.eventdisplay.audit rates <k>           # review/audit_<k>.csv -> docs table
Label format per event (review/audit_<k>.csv): fit = in/out/borderline; fields = "start:w;venue_name:u" (shown
fields not listed are judged correct); date_unconf_ok = y/n for date_unconfirmed events.
"""
from __future__ import annotations

import json
import sys

import pandas as pd

from musicmap.eventdisplay.common import OUT, REVIEW, con, wilson

SHOWN = ["name", "performers", "date", "start", "doors", "venue_name", "ticket_url", "info_url", "price", "age_policy",
         "status"]


def sample(k: int, n_disp=170, n_other=150, seed=None):
    if k >= 2:
        n_disp, n_other = 160, 70
    seed = seed or 100 + k
    e = pd.read_parquet(OUT / "event_display.parquet")
    used = set()
    for f in ("fit_labels.csv", "field_labels.csv"):
        if (REVIEW / f).exists():
            used |= set(pd.read_csv(REVIEW / f)["event_id"])
    for j in range(1, k):
        p = REVIEW / f"audit_{j}.csv"
        if p.exists():
            used |= set(pd.read_csv(p)["event_id"])
    e = e[~e.event_id.isin(used) & (e.event_kind != "parent_series")]
    e["multi"] = (e.n_sources > 1).map({True: "multi", False: "single"})
    e["week"] = pd.to_datetime(e["date"], errors="coerce").dt.isocalendar().week.astype("Int64").astype(str)
    d = e[e.displayable]
    o = e[~e.displayable]
    sd = d.groupby(["multi", "first_source"], group_keys=False).apply(
        lambda x: x.sample(max(1, round(n_disp * len(x) / len(d))), random_state=seed))
    so = o.groupby(["fit_class"], group_keys=False).apply(
        lambda x: x.sample(min(len(x), max(8, round(n_other * len(x) / len(o)))), random_state=seed))
    s = pd.concat([sd, so]).sample(frac=1, random_state=seed)
    (OUT / "work").mkdir(exist_ok=True, parents=True)
    s[["event_id", "displayable", "fit_class", "multi", "first_source", "event_kind", "borough", "week"]].to_csv(
        OUT / "work" / f"audit_{k}.csv", index=False)
    print(len(s), "sampled;", s.displayable.value_counts().to_dict())


def show(k, i0, i1):
    c = con()
    s = pd.read_csv(OUT / "work" / f"audit_{k}.csv").iloc[int(i0):int(i1)]
    fd = pd.read_parquet(OUT / "display_fields.parquet")
    e = pd.read_parquet(OUT / "event_display.parquet").set_index("event_id")
    for j, r in enumerate(s.itertuples(), int(i0)):
        x = e.loc[r.event_id]
        f = fd[fd.event_id == r.event_id].set_index("field")
        sh = [f"{fld}={str(f.loc[fld, 'display_value'])[:60]!r}" for fld in SHOWN if fld in f.index and f.loc[fld, "show"]]
        hid = [f"{fld}~{str(f.loc[fld, 'display_value'])[:30]!r}({f.loc[fld, 'confidence']:.2f})" for fld in SHOWN
               if fld in f.index and not f.loc[fld, "show"]]
        raw = c.execute("""select o.source, o.title, substr(o.start_local,12,5), v.name_raw, coalesce(o.price_text,
                             o.price_min::varchar), o.age_policy, o.status_raw
                           from lk l join o using(event_obs_id) left join ov v using(event_obs_id)
                           where l.event_id=?""", [r.event_id]).fetchall()
        print(f"[{j}] {r.event_id} disp={x.displayable} fit={x.fit_class}({x.fit_confidence:.2f}) d_unconf="
              f"{x.date_unconfirmed} | {x.fit_reasons[:110]}")
        print("   SHOWN " + " ".join(sh)[:420])
        if hid:
            print("   hidden " + " ".join(hid)[:200])
        for a in raw[:4]:
            print("   · " + " | ".join(str(v)[:60] for v in a))


def rates(k):
    lab = pd.read_csv(REVIEW / f"audit_{k}.csv")
    e = pd.read_parquet(OUT / "event_display.parquet")
    fd = pd.read_parquet(OUT / "display_fields.parquet")
    m = lab.merge(e[["event_id", "displayable", "fit_class", "date_unconfirmed"]], on="event_id")
    out = []
    for fld in SHOWN:
        n = k_ok = 0
        for r in m.itertuples():
            row = fd[(fd.event_id == r.event_id) & (fd.field == fld)]
            if not len(row) or not row.iloc[0]["show"]:
                continue
            n += 1
            marks = dict(x.split(":") for x in str(r.fields).split(";") if ":" in x) if isinstance(r.fields, str) else {}
            k_ok += int(fld not in marks)
        p, lo, hi = wilson(k_ok, n)
        out.append({"field": fld, "shown_judged": n, "correct": k_ok, "rate": round(p, 4) if n else None,
                    "lo95": round(lo, 4) if n else None, "hi95": round(hi, 4) if n else None})
    df = pd.DataFrame(out)
    disp = m[m.fit_class.isin(["fit", "likely_fit"])]
    kin = (disp.fit == "in").sum()
    fitrow = {"field": "map fit (fit+likely_fit truly in)", "shown_judged": len(disp), "correct": int(kin),
              **dict(zip(["rate", "lo95", "hi95"], [round(v, 4) for v in wilson(kin, len(disp))]))}
    outs = m[m.fit_class == "out"]
    kout = (outs.fit == "out").sum()
    outrow = {"field": "map fit (out truly out)", "shown_judged": len(outs), "correct": int(kout),
              **dict(zip(["rate", "lo95", "hi95"], [round(v, 4) for v in wilson(kout, len(outs))]))}
    missed = m[m.fit_class.isin(["unlikely_fit", "out"]) & (m.fit == "in")]
    du = m[m.date_unconfirmed]
    duok = (du.date_unconf_ok == "y").sum() if "date_unconf_ok" in du else 0
    df = pd.concat([df, pd.DataFrame([fitrow, outrow])], ignore_index=True)
    print(df.to_string(index=False))
    print(f"in-scope events classed unlikely/out (missed): {len(missed)} of {(m.fit == 'in').sum()} judged in;"
          f" date_unconfirmed checked: {duok}/{len(du)} really lack a confirmable date")
    df.to_csv(REVIEW / f"audit_{k}_rates.csv", index=False)
    return df


if __name__ == "__main__":
    a = sys.argv[1:]
    {"sample": lambda: sample(int(a[1])), "show": lambda: show(*a[1:4]), "rates": lambda: rates(int(a[1]))}[a[0]]()
