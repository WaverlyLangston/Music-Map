"""Score the five fixes against the 127 rows of the title review sheet, using the event pages saved on Dec 18.

  python -m sidework.fixcheck.sheet_eval --snap <titlecheck-out run>/snap --out <dir>

truth.csv holds each row's answer from the sheet: Waverly's own rows and the "Claude's version" tab (page-checked).
Writes rows.csv (one line per row: what main shows today, what each fix gives, and the verdict) and summary.json.
"""
from __future__ import annotations

import argparse
import json
import re
from pathlib import Path

import pandas as pd

from sidework.fixcheck import fixes as F

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]


def split(s) -> list[str]:
    return [x.strip() for x in str(s or "").split(";") if x.strip() and str(s) != "nan"]


def verdict(got: list[str], truth: list[str]) -> str:
    """right: every act named and nothing wrong; partial: some acts, nothing wrong; wrong: a name that is not an act;
    none: nothing shown. With no acts in the truth, nothing shown is right."""
    if not truth:
        return "right" if not got else "wrong"
    if not got:
        return "none"
    hit = [t for t in truth if any(F.same_name(g, t) for g in got)]
    extra = [g for g in got if not any(F.same_name(g, t) for t in truth)]
    if extra and all(g.startswith("@") for g in extra):
        return "handles"        # acts given as Instagram handles that still need a name
    if extra:
        return "wrong"
    return "right" if len(hit) == len(truth) else "partial"


def load_pages(snap: Path, row: str, urls: list[str], title: str = "") -> list[dict]:
    idx = {}
    for line in open(snap / "index.tsv", encoding="utf-8"):
        f = line.rstrip("\n").split("\t")
        if f and f[0] == row and len(f) >= 7:
            idx[f[1]] = f
    pages, seen = [], set()
    for i, u in enumerate(urls):
        f = idx.get(str(i))
        p = snap / row / f"{i}.txt"
        if not f or f[4] != "200" or f[6] == "1" or not p.exists():
            continue
        final = re.sub(r"^https?://(www\.)?", "", f[3]).split("#")[0].split("?")[0].rstrip("/")
        if final in seen:
            continue
        seen.add(final)
        pg = F.read_page(p)
        pg.update(url=u, final=f[3], plat=F.platform(f[3]), title=title)
        pages.append(pg)
    return pages


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--snap", required=True)
    ap.add_argument("--out", required=True)
    a = ap.parse_args()
    snap, out = Path(a.snap), Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    T = pd.read_csv(HERE / "truth.csv")
    ed = pd.read_parquet(ROOT / "data/eventdisplay/event_display.parquet").set_index("event_id")
    res = []
    for r in T.itertuples():
        urls = json.loads(r.urls)
        pages = load_pages(snap, r.row, urls, r.title)
        truth = split(r.performers)
        eids = split(r.event_ids)
        shown = [x for e in eids if e in ed.index and ed.loc[e, "displayable"]
                 for x in str(ed.loc[e, "performers"] or "").split(" · ") if x and x != "None" and x != "nan"]
        main_now = list(dict.fromkeys(shown))
        # F1 over every saved page of the row; event platforms first
        order = {"dice.fm": 0, "eventbrite": 0, "viewcy": 1, "other": 1, "jazz.org": 1, "juilliard": 1, "donyc": 2,
                 "nyc-noise": 2, "songkick": 3, "ohmyrockness": 3, "allevents": 4}
        f1, where = [], []
        for pg in sorted(pages, key=lambda p: order.get(p["plat"], 2)):
            got = F.f1_names(pg, r.venue, r.title)
            new = [n for n in got["names"] if not any(F.same_name(n, o) for o in f1)]
            f1 += new
            where += [w for w in got["where"] if new and w not in where]
        f1s = []                                   # structured only: Lineup block and the page's performer field
        for pg in sorted(pages, key=lambda p: order.get(p["plat"], 2)):
            f1s += [n for n in F.f1_names(pg, r.venue, r.title, prose=False)["names"] if not any(F.same_name(n, o) for o in f1s)]
        t2 = F.f2_title(r.title, r.venue)
        base_acts, fixed_acts = t2["base"]["acts"], t2["fixed"]["acts"]
        main_gate = F.gate_main(base_acts)            # what ES12 lets through today (title act already known)
        proposed = F.gate_proposed(t2["fixed"], f1, r.title)
        f2_only = F.gate_proposed(t2["fixed"], [], r.title)
        structured = F.gate_proposed(t2["fixed"], f1s, r.title)
        # F3 on the row's event pages: the stored start and price of the single event the row stands for
        one = eids[0] if len(eids) == 1 and eids[0] in ed.index else None
        st = ed.loc[one, "start"] if one else None
        st24 = None
        if isinstance(st, str):
            m = re.match(r"(\d{1,2})(?::(\d{2}))?\s*(am|pm)", st)
            st24 = F.hhmm(F._mins(*m.groups())) if m else None
        tch, pr = None, None
        for pg in pages:
            if st24 and not tch:
                x = F.f3_time(pg, "T" + st24)
                if x["changed"]:
                    tch = f"{st24} -> {x['start']} ({pg['plat']}: {x['why']})"
            y = F.f3_price(pg, pg["plat"])
            if y["price"] and not pr:
                pr = f"{y['price']} ({pg['plat']}: {y['why']})"
        price_now = ed.loc[one, "price"] if one else None
        res.append(dict(time_now=st, f3_time=tch, price_now=price_now if isinstance(price_now, str) else "",
                        f3_price=pr if not isinstance(price_now, str) else "", fields_wrong=r.fields_wrong,
            row=r.row, title=r.title, venue=r.venue, tag=r.tag, truth="; ".join(truth), pages=len(pages),
            main_now="; ".join(main_now), v_main_now=verdict(main_now, truth),
            main_title_gate="; ".join(main_gate), v_main_title_gate=verdict(main_gate, truth),
            f1_names="; ".join(f1), f1_where=", ".join(where), v_f1=verdict(f1, truth),
            title_acts_main="; ".join(base_acts), title_acts_fixed="; ".join(fixed_acts),
            f2_alone="; ".join(f2_only), v_f2_alone=verdict(f2_only, truth),
            f1_f2="; ".join(proposed), v_f1_f2=verdict(proposed, truth),
            f1s_f2="; ".join(structured), v_f1s_f2=verdict(structured, truth)))
    R = pd.DataFrame(res)
    R.to_csv(out / "rows.csv", index=False)
    summ = {c: R[c].value_counts().to_dict() for c in R.columns if c.startswith("v_")}
    summ["by_tag"] = {t: {c: g[c].value_counts().to_dict() for c in ("v_main_now", "v_f1_f2")} for t, g in R.groupby("tag")}
    (out / "summary.json").write_text(json.dumps(summ, indent=1))
    print(json.dumps({k: v for k, v in summ.items() if k != "by_tag"}, indent=1))


if __name__ == "__main__":
    main()
