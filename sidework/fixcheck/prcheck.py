"""Check the draft fixes on branch title-rule-and-fixes before review.

  python -m sidework.fixcheck.prcheck --base BASE_DIR --pr PR_DIR --out DIR [--collect]

1. Map build: event_display.parquet built from main's code (BASE_DIR) and from the branch (PR_DIR), on the same data.
   Lists every event whose performers, ticket link, start or display status changed, and the ES12b title readings.
2. --collect: the branch's DICE collector on the DICE event pages behind the title review (start, doors, lineup), and the
   DoNYC "Tickets:" heading on DoNYC event pages, fetched now with the project's User-Agent.
"""
from __future__ import annotations

import argparse
import json
import sys
import time
from pathlib import Path

import pandas as pd

HERE = Path(__file__).resolve().parent


def build_diff(base: Path, pr: Path, out: Path) -> dict:
    a = pd.read_parquet(base / "data/eventdisplay/event_display.parquet").set_index("event_id")
    b = pd.read_parquet(pr / "data/eventdisplay/event_display.parquet").set_index("event_id")
    ids = a.index.intersection(b.index)
    rows = []
    for e in ids:
        x, y = a.loc[e], b.loc[e]
        ch = [f for f in ("performers", "ticket_url", "start", "doors", "price", "displayable")
              if str(x[f]) != str(y[f])]
        if ch:
            rows.append(dict(event_id=e, name=y["name"], venue=y["venue_name"], date=y["date"], changed=", ".join(ch),
                             performers_before=x["performers"], performers_after=y["performers"],
                             basis_after=y["performers_basis"], ticket_before=x["ticket_url"], ticket_after=y["ticket_url"],
                             shown_before=bool(x["displayable"]), shown_after=bool(y["displayable"]),
                             why_not_after=y["not_displayable_reasons"]))
    D = pd.DataFrame(rows)
    D.to_csv(out / "build_changes.csv", index=False)
    strict = b[b.performers_basis == "strict title reading"]
    strict[["name", "venue_name", "date", "performers", "displayable"]].to_csv(out / "strict_title_readings.csv")
    tb = lambda p: pd.read_csv(p / "data/eventdisplay/review/title_review.csv") if (p / "data/eventdisplay/review/title_review.csv").exists() else pd.DataFrame()
    ra, rb = tb(base), tb(pr)
    return {
        "events_in_both": len(ids), "events_changed": len(D),
        "changed_fields": D.changed.str.split(", ").explode().value_counts().to_dict() if len(D) else {},
        "newly_on_map": int((~D.shown_before & D.shown_after).sum()) if len(D) else 0,
        "off_the_map_now": int((D.shown_before & ~D.shown_after).sum()) if len(D) else 0,
        "strict_title_readings": len(strict), "strict_on_map": int(strict.displayable.sum()),
        "title_review_rows": {"main": len(ra), "branch": len(rb)},
        "tickets_gained_on_map": int(((D.ticket_before.isna()) & D.ticket_after.notna() & D.shown_after).sum()) if len(D) else 0,
    }


class _Page:
    def __init__(self, r):
        self.body, self.status, self.ok = r.text, r.status_code, r.ok


class _Ctx:
    def __init__(self, session, ua):
        self.s, self.ua, self.added = session, ua, []

    def get(self, url, **_):
        return _Page(self.s.get(url, headers={"User-Agent": self.ua}, timeout=30))

    def add(self, ev, perfs, venue):
        self.added.append((ev, perfs, venue))

    def bump(self, *_):
        pass


def collect_check(pr: Path, out: Path) -> dict:
    sys.path.insert(0, str(pr))
    import requests
    from musicmap.config import USER_AGENT
    from musicmap.events import collectors as C
    from bs4 import BeautifulSoup
    pages = json.loads((HERE / "pages.json").read_text())
    T = pd.read_csv(HERE / "truth.csv")
    urls = [u for p in pages for u in p["urls"]] + [u for x in T.urls for u in json.loads(x)]
    dice = list(dict.fromkeys(u.split("?")[0] for u in urls if "dice.fm/event/" in u and not u.rstrip("/").split("/")[-1].isalnum()))
    donyc = list(dict.fromkeys(u for u in urls if "donyc.com/events/" in u))[:80]
    obs = pd.read_parquet(pr / "data/events/observations/events/dice.parquet")
    old = {o.source_url.split("?")[0].replace("www.", ""): (o.start_local, o.doors_local) for o in obs.itertuples() if isinstance(o.source_url, str)}
    s = requests.Session()
    rows = []
    for u in dice:
        ctx = _Ctx(s, USER_AGENT)
        try:
            C._dice_event(ctx, u)
        except Exception as e:  # noqa: BLE001
            rows.append(dict(kind="dice", url=u, error=f"{type(e).__name__}: {e}"[:200]))
            continue
        if ctx.added:
            ev, perfs, _ = ctx.added[0]
            st, dr = old.get(u.replace("www.", ""), (None, None))
            rows.append(dict(kind="dice", url=u, title=ev.get("title"), start_now=st, doors_now=dr, start_new=ev.get("start"),
                             doors_new=ev.get("doors"), moved=bool((ev.get("extras") or {}).get("start_from")),
                             lineup=json.dumps((ev.get("extras") or {}).get("lineup_details"))[:300],
                             names="; ".join(p.get("name", "") for p in perfs)))
        time.sleep(2)
    for u in donyc:
        r = s.get(u, headers={"User-Agent": USER_AGENT}, timeout=30)
        h = BeautifulSoup(r.text, "lxml").select_one("#event-tickets")
        rows.append(dict(kind="donyc", url=u, title=None, tickets_heading=h.get_text(" ", strip=True) if h else None))
        time.sleep(2)
    R = pd.DataFrame(rows)
    R.to_csv(out / "collector_check.csv", index=False)
    d = R[R.kind == "dice"]
    n = R[R.kind == "donyc"]
    return {"dice_pages": len(d), "dice_errors": int(d.get("error", pd.Series(dtype=str)).notna().sum()),
            "dice_start_moved_to_first_set": int(d.get("moved", pd.Series(dtype=bool)).fillna(False).sum()),
            "dice_with_lineup_names": int((d.get("names", pd.Series(dtype=str)).fillna("") != "").sum()),
            "donyc_pages": len(n), "donyc_with_tickets_heading": int(n.tickets_heading.notna().sum())}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--base", required=True)
    ap.add_argument("--pr", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--collect", action="store_true")
    a = ap.parse_args()
    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    res = {"build": build_diff(Path(a.base), Path(a.pr), out)}
    if a.collect and (Path(a.pr) / "musicmap").exists():
        res["collect"] = collect_check(Path(a.pr), out)
    (out / "summary.json").write_text(json.dumps(res, indent=1, default=str))
    print(json.dumps(res, indent=1, default=str))


if __name__ == "__main__":
    main()
