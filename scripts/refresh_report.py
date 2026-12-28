"""Compare a refresh with a snapshot of the live map, and report every collector's health.

    python scripts/refresh_report.py <snapshot dir> <out dir> [--app <app.json of the new run>]

Writes performance.md, collector-health.md and the full tables (shows_changed.csv, venues_changed.csv, health_*.csv).
Shows come from the two app files, over the new run's window. A show is the same when the event id matches, else at the same
venue and night: same start time and a similar bill or name, or a similar bill or name alone.
"""
from __future__ import annotations

import argparse
import glob
import json
import re
import sys
from collections import Counter, defaultdict
from difflib import SequenceMatcher
from pathlib import Path

import pandas as pd
import yaml

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
W = json.loads((ROOT / "config/window.json").read_text())


def words(e):
    return re.sub(r"[^\w ]", " ", " ".join([e["show"].get("name") or "", *e.get("performers", [])]).lower()).strip()


def sim(a, b):
    a, b = words(a), words(b)
    if not a or not b:
        return 0.0
    A, B = set(a.split()), set(b.split())
    return max(SequenceMatcher(None, a, b).ratio(), len(A & B) / max(1, min(len(A), len(B))))


def shows(p):
    d = json.loads(Path(p).read_text())
    return {e["id"]: e for e in d["events"] if W["start"] <= e["date"] <= W["end"]}, {v["id"]: v for v in d["venues"]}


def pair(old, new):
    m = {i: i for i in old if i in new and old[i]["v"] == new[i]["v"] and old[i]["date"] == new[i]["date"] and old[i].get("startAt") == new[i].get("startAt")}
    used = set(m.values())
    slot = defaultdict(list)
    for i, e in new.items():
        if i not in used:
            slot[(e["v"], e["date"])].append(i)
    cand = []
    for i, e in old.items():
        if i not in m:
            for j in slot.get((e["v"], e["date"]), []):
                s, st = sim(e, new[j]), e.get("startAt") == new[j].get("startAt")
                if s >= 0.6 or (st and s >= 0.35):
                    cand.append((s + 0.5 * st + 0.2 * (i == j), i, j))
    for _, i, j in sorted(cand, reverse=True):
        if i not in m and j not in used:
            m[i] = j; used.add(j)
    return m


FIELDS = {"start": lambda e: e.get("startAt"), "name": lambda e: e["show"].get("name"),
          "performers": lambda e: sorted(x.lower() for x in e.get("performers", [])), "price": lambda e: e["show"].get("price"),
          "link": lambda e: (e["show"].get("link") or {}).get("href"), "sold out": lambda e: bool(e.get("soldOut"))}


def md(rows, cols):
    return "\n".join(["| " + " | ".join(cols) + " |", "|" + "---|" * len(cols)] + ["| " + " | ".join(str(x) for x in r) + " |" for r in rows])


def display(root):
    d = pd.read_parquet(Path(root) / "eventdisplay/event_display.parquet", columns=["event_id", "date", "n_sources", "sources", "displayable", "borough", "date_unconfirmed"])
    return d[d.date.isna() | d.date.between(W["start"], W["end"])]      # no confirmed date: date is empty


def performance(snap, app, out):
    old, ov = shows(snap / "app_public/app/app.json"); new, nv = shows(app)
    m = pair(old, new); back = {j: i for i, j in m.items()}
    do, dn = display(snap).set_index("event_id"), display(ROOT / "data").set_index("event_id")
    name = lambda v: (nv.get(v) or ov.get(v) or {}).get("name", v)
    boro = lambda V, E: Counter((V.get(e["v"]) or {}).get("borough") or "?" for e in E.values())
    if not any(v.get("borough") for v in nv.values()):       # the app file may not carry boroughs: take the listing's
        boro = lambda V, E: Counter((do if E is old else dn).borough.reindex(list(E)).fillna("?"))
    multi = lambda D, E: int((D.n_sources.reindex(list(E)).fillna(0) >= 2).sum())
    link = lambda E: sum(1 for e in E.values() if FIELDS["link"](e))
    val = lambda E, f, no: sum(1 for e in E.values() if e["show"].get(f) and e["show"][f] != no)
    def dead(E, checks):
        if not Path(checks).exists():
            return "not checked"
        from musicmap.eventdedupe.norm import canon_url
        from musicmap.eventdisplay import linkinfo as LI
        c = pd.concat([pd.read_parquet(f) for f in glob.glob(str(checks) + "/part_*.parquet")], ignore_index=True)
        bad = {r["canon"] for r in c.to_dict("records") if (r["outcome"] == "dead" and (pd.isna(r.get("status")) or int(r["status"]) in (200, 404, 410))) or LI.soft_dead(r)}
        return sum(1 for e in E.values() if FIELDS["link"](e) and (canon_url(FIELDS["link"](e)) in bad or LI.WHITE_LABEL_RX.match(FIELDS["link"](e))))
    conf = lambda D: int(D.date_unconfirmed.fillna(False).sum())
    jan = lambda E: sum(e["date"] >= "2027-01-01" for e in E.values())
    rows = [("Shows on the map", len(old), len(new)), ("… of those January–February", jan(old), jan(new)),
            ("Venues with a show", len({e["v"] for e in old.values()}), len({e["v"] for e in new.values()})),
            ("Shows with 2+ agreeing sources", multi(do, old), multi(dn, new)),
            ("Shows with a link", link(old), link(new)),
            ("Shows whose link is known dead", dead(old, snap / "eventdisplay/link_checks"), dead(new, ROOT / "data/eventdisplay/link_checks")),
            ("Shows with a start time", val(old, "time", "time not listed"), val(new, "time", "time not listed")),
            ("Shows with a price", val(old, "price", "price not listed"), val(new, "price", "price not listed")),
            ("Events held back: date not confirmed", conf(do), conf(dn))]
    ch, fc = [], Counter()
    for i, j in m.items():
        diff = {k: (f(old[i]), f(new[j])) for k, f in FIELDS.items() if f(old[i]) != f(new[j])}
        fc.update(list(diff))
        if diff:
            ch.append(("changed", i, j, new[j], "; ".join(f"{k}: {a} -> {b}" for k, (a, b) in diff.items())))
    ad = [("added", None, j, e, "") for j, e in new.items() if j not in back]
    dr = [("dropped", i, None, e, "") for i, e in old.items() if i not in m]
    T = pd.DataFrame([dict(change=k, venue=name(e["v"]), venue_id=e["v"], date=e["date"], time=e["show"].get("time"), label=e["show"].get("label"),
                           old_id=i, new_id=j, detail=d) for k, i, j, e, d in ad + dr + ch],
                     columns=["change", "venue", "venue_id", "date", "time", "label", "old_id", "new_id", "detail"])
    T.sort_values(["venue", "date", "change"]).to_csv(out / "shows_changed.csv", index=False)
    co, cn = Counter(e["v"] for e in old.values()), Counter(e["v"] for e in new.values())
    a_, d_, c_ = (Counter(T.venue_id[T.change == k]) for k in ("added", "dropped", "changed"))
    V = pd.DataFrame([dict(venue=name(v), venue_id=v, archive=co[v], new=cn[v], added=a_[v], dropped=d_[v], changed=c_[v]) for v in set(co) | set(cn)],
                     columns=["venue", "venue_id", "archive", "new", "added", "dropped", "changed"])
    V["net"] = V.new - V.archive
    V.sort_values("net").to_csv(out / "venues_changed.csv", index=False)
    half = V[(V.archive >= 4) & (V.new <= V.archive / 2)].sort_values("net")
    bo, bn = boro(ov, old), boro(nv, new)
    t = [f"# {out.name}: new run vs live map ({W['start']} – {W['end']})", "", md(rows, ["", "Live map (archive)", "New run"]), "",
         f"Same show in both: {len(m)} · added {len(ad)} · dropped {len(dr)} · changed in at least one field {len(ch)} "
         f"({', '.join(f'{k} {n}' for k, n in fc.most_common())}).", "", "## Boroughs", "", md([(b, bo[b], bn[b]) for b in sorted(set(bo) | set(bn))], ["Borough", "Archive", "New"]),
         "", f"## Venues that lost half or more ({len(half)}, of those with 4+ shows before)", "", md(half[["venue", "archive", "new"]].values.tolist(), ["Venue", "Archive", "New"]),
         "", "## Biggest gains", "", md(V.sort_values("net", ascending=False).head(25)[["venue", "archive", "new", "added", "dropped"]].values.tolist(), ["Venue", "Archive", "New", "Added", "Dropped"]),
         "", "Every show: `shows_changed.csv`. Every venue: `venues_changed.csv`.", ""]
    (out / "performance.md").write_text("\n".join(t))
    return dict(rows=rows, same=len(m), added=len(ad), dropped=len(dr), changed=len(ch), fields=dict(fc), half=len(half))


def health(snap, out):
    lo = W["start"]
    def per_source(root):
        c = Counter()
        for f in glob.glob(str(root) + "/events/*.parquet"):
            x = pd.read_parquet(f, columns=["source", "date"])
            c.update(x.source[x.date.between("2027-01-01", W["end"])])
        return c
    a, n = per_source(snap / "events/observations"), per_source(ROOT / "data/events/observations")
    rows = []
    stats = {Path(f).stem: json.loads(Path(f).read_text()) for f in glob.glob(str(ROOT / "data/events/stats/*.json"))}
    for s in sorted(set(a) | set(n) | {k.split("__")[0] for k in stats}):
        if s in ("geocode", "summary", "venue_site", "_keys"):
            continue
        st = stats.get(s) or next((v for k, v in stats.items() if k.startswith(s + "__")), {})
        status, note = st.get("status") or "not run", str(st.get("notes") or "")[:160]
        if s == "eventbrite_api" and status == "partial":
            note = "all but the last few of about 950 organizers read before the job's time limit"
        state = "not working" if status in ("blocked", "error", "needs_key", "not run") or (n[s] == 0 and a[s] > 0) else \
            "limited" if status == "partial" or re.search(r"only|first page|cut|30 pages|-> 4\d\d|429", note) or (a[s] and n[s] <= a[s] / 2) else \
            "no shows listed" if n[s] == 0 else "working"
        rows.append(dict(source=s, state=state, archive=a[s], new=n[s], status=status, note=note))
    S = pd.DataFrame(rows); S.to_csv(out / "health_sources.csv", index=False)
    vr = []
    for f in sorted((ROOT / "config/venuesites").glob("v_*.yaml")):
        cfg = yaml.safe_load(f.read_text()); vid = f.stem
        cnt = lambda root: (lambda p: 0 if not p.exists() else (lambda d: int(((d.run_id == d.sort_values("fetched_at").run_id.iloc[-1]) & d.date.astype(str).between("2027-01-01", W["end"])).sum()) if len(d) else 0)(pd.read_parquet(p)))(Path(root) / f"{vid}.parquet")
        rj = sorted((ROOT / "data/venuesites/runs").glob(f"*/{vid}.json"), key=lambda p: int(p.parent.name) if p.parent.name.isdigit() else 0)
        r = json.loads(rj[-1].read_text()) if rj else {}
        fresh = bool(r) and str(r.get("finished_at", ""))[:10] >= "2026-12-28"
        err = "; ".join(r.get("errors") or []); o, c = cnt(snap / "venuesites/observations"), cnt(ROOT / "data/venuesites/observations")
        blocked = re.search(r"\b(403|429|401)\b|verification page", err)
        state = "not read" if not fresh else "not working" if c == 0 and (blocked or o > 0 or err) else "limited" if re.search(r"list cut|verification|\b(?:401|403|429)\b|\b5\d\d\b", err) or (o and c <= o / 2) else \
            "no shows listed" if c == 0 else "working"
        vr.append(dict(venue=cfg.get("name"), venue_id=vid, reader=", ".join(dict.fromkeys(s["adapter"] if s["adapter"] != "bespoke" else s.get("bespoke", "bespoke") for s in cfg.get("sources") or [])),
                       verdict=cfg.get("status"), state=state, archive=o, new=c, note=err[:200]))
    V = pd.DataFrame(vr); V.to_csv(out / "health_venues.csv", index=False)
    R = V.assign(reader=V.reader.str.split(", ")).explode("reader").groupby("reader").agg(
        venues=("venue_id", "size"), working=("state", lambda x: int((x == "working").sum())), limited=("state", lambda x: int((x == "limited").sum())),
        not_working=("state", lambda x: int(x.isin(["not working", "not read"]).sum())), nothing_listed=("state", lambda x: int((x == "no shows listed").sum())),
        archive=("archive", "sum"), new=("new", "sum")).reset_index().sort_values("new", ascending=False)
    R.to_csv(out / "health_readers.csv", index=False)
    M = pd.read_parquet(ROOT / "data/events/sources.parquet")
    M = M[M.status.isin(["blocked", "skipped", "empty"]) & ~M.source.isin(S.source)].sort_values(["status", "source"])
    retest = out / "retest.md"
    other = ["", "## Sites not collected", "", retest.read_text().strip() if retest.exists() else "", "",
             md([(r.source, r.status, str(r.notes or "")[:200]) for r in M.itertuples()], ["Site", "State", "Why"])]
    t = [f"# {out.name}: collector health", "", "Counts are January–February listings read (the live map's reads had no December in this window).", "",
         "## Sources", "", md(S.sort_values(["state", "source"]).fillna("").values.tolist(), list(S.columns)), *other, "", "## Readers", "", md(R.values.tolist(), list(R.columns)),
         "", "## Venues", "", ", ".join(f"{k}: {v}" for k, v in V.state.value_counts().items()), "",
         md(V.sort_values(["state", "venue"])[["venue", "reader", "state", "archive", "new", "note"]].fillna("").values.tolist(), ["Venue", "Reader", "State", "Archive", "New", "Note"]), ""]
    (out / "collector-health.md").write_text("\n".join(t))
    return dict(sources=S.state.value_counts().to_dict(), venues=V.state.value_counts().to_dict())


if __name__ == "__main__":
    g = argparse.ArgumentParser(); g.add_argument("snapshot", type=Path); g.add_argument("out", type=Path); g.add_argument("--app", type=Path, default=ROOT / "app/public/data/app/app.json")
    x = g.parse_args(); x.out.mkdir(parents=True, exist_ok=True)
    print(json.dumps(performance(x.snapshot, x.app, x.out), indent=1, default=str)); print(json.dumps(health(x.snapshot, x.out), indent=1))
