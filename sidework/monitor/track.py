"""Side work (vet-venue-map-work): light change monitor for event listings.

Each run takes the venue-site rows a collect just produced for the panel (sidework/monitor/panel.txt), keeps a compact
snapshot, and compares it with the previous snapshot to count how listings are edited over time: shows added or
dropped before their night, moved to another night, start/doors time edits, title, lineup, price, status (cancelled,
sold out, postponed) and ticket-link changes.

  python -m sidework.monitor.track snapshot --obs DIR --run-id ID --store DIR   # write the snapshot of this run
  python -m sidework.monitor.track diff --store DIR                             # compare newest with previous
  python -m sidework.monitor.track summary --store DIR                          # rebuild summary.md from changes.csv

Store layout (kept on the change-monitor branch, never on main):
  snapshots/<UTC stamp>.csv.gz   one row per listing seen in that run
  changes.csv                    one row per detected change (appended)
  runs.csv                       one row per comparison: venues compared, listings seen, changes by type
  summary.md                     totals and rates, rebuilt each run

A venue whose new snapshot is empty is treated as a failed fetch and left out of that comparison, so a site outage
never counts as every show being dropped. Shows whose night has passed are not counted as dropped.
"""
from __future__ import annotations

import argparse
import json
import re
import sys
import unicodedata
from datetime import datetime, timezone
from difflib import SequenceMatcher
from pathlib import Path

import pandas as pd

COLS = ["venue_id", "key", "source_event_id", "event_url", "date", "start_local", "doors_local", "event_name",
        "performers", "price_min", "price_max", "free", "status", "ticket_url", "fetched_at"]
FIELDS = {  # change type -> snapshot columns compared
    "time_changed": ["start_local"],
    "doors_changed": ["doors_local"],
    "title_changed": ["event_name"],
    "performers_changed": ["performers"],
    "price_changed": ["price_min", "price_max", "free"],
    "status_changed": ["status"],
    "ticket_url_changed": ["ticket_url"],
}
CHANGE_COLS = ["detected_at", "prev_at", "venue_id", "key", "event_date", "days_ahead", "change", "old", "new"]


def norm(x) -> str:
    if x is None or (isinstance(x, float) and pd.isna(x)):
        return ""
    s = unicodedata.normalize("NFKD", str(x)).encode("ascii", "ignore").decode().lower()
    return re.sub(r"[^a-z0-9]+", " ", s).strip()


def performer_names(v) -> str:
    if v is None or (isinstance(v, float) and pd.isna(v)) or v == "":
        return ""
    try:
        ps = json.loads(v) if isinstance(v, str) else list(v)
        return "; ".join(p.get("name", "") for p in sorted(ps, key=lambda p: p.get("order") or 0))
    except (TypeError, ValueError, AttributeError):
        return str(v)


def make_key(r) -> str:
    if r.get("source_event_id") not in (None, "") and not pd.isna(r.get("source_event_id")):
        return f"id:{r['source_event_id']}|{r['date']}|{r.get('start_local') or ''}" if r.get("_series") else f"id:{r['source_event_id']}"
    if r.get("event_url") not in (None, "") and not pd.isna(r.get("event_url")):
        return f"url:{r['event_url']}"
    return f"slot:{r['date']}|{r.get('start_local') or ''}|{norm(r.get('event_name'))[:60]}"


def snapshot(obs: Path, run_id: str, store: Path, panel: list[str]) -> Path:
    rows = []
    for vid in panel:
        p = obs / f"{vid}.parquet"
        if not p.exists():
            continue
        O = pd.read_parquet(p)
        O = O[(O.run_id.astype(str) == str(run_id)) & (O.in_window == True)]  # noqa: E712
        if O.empty:
            continue
        O = O.copy()
        O["date"] = O["date"].astype(str).str[:10]
        O["performers"] = O["performers"].map(performer_names)
        O["event_name"] = O["event_name"].where(O["event_name"].notna() & (O["event_name"] != ""), O["title"])
        # one id used for several nights (a residency or series) -> make the key per night
        sid = O["source_event_id"].astype(str)
        O["_series"] = sid.map(sid.value_counts()) > 1
        O["key"] = O.apply(make_key, axis=1)
        O = O.drop_duplicates("key")
        rows.append(O[[c for c in COLS if c in O.columns]])
    S = pd.concat(rows, ignore_index=True) if rows else pd.DataFrame(columns=COLS)
    stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    out = store / "snapshots" / f"{stamp}.csv.gz"
    out.parent.mkdir(parents=True, exist_ok=True)
    S.to_csv(out, index=False)
    print(f"snapshot {out.name}: {len(S)} listings at {S.venue_id.nunique()} venues")
    return out


def val(r, cols) -> str:
    out = []
    for c in cols:
        v = r.get(c)
        if v is None or (isinstance(v, float) and pd.isna(v)):
            v = ""
        if c == "free":
            v = "free" if str(v).lower() in ("true", "1") else ""
        elif c in ("price_min", "price_max") and v != "":
            v = f"{float(v):g}"
        elif c == "status":
            v = str(v) or "scheduled"
        elif c == "event_name":
            v = norm(v)
        out.append(str(v))
    return " / ".join(out)


def diff(store: Path) -> int:
    snaps = sorted((store / "snapshots").glob("*.csv.gz"))
    if len(snaps) < 2:
        print("need two snapshots to compare")
        return 0
    A = pd.read_csv(snaps[-2], dtype=str).fillna("")
    B = pd.read_csv(snaps[-1], dtype=str).fillna("")
    a_at, b_at = snaps[-2].name[:16], snaps[-1].name[:16]
    today = f"{b_at[:4]}-{b_at[4:6]}-{b_at[6:8]}"
    venues = sorted(set(A.venue_id) & set(B.venue_id))          # only venues fetched OK both times
    skipped = sorted(set(A.venue_id) - set(B.venue_id))
    changes = []

    def add(vid, key, d, change, old="", new=""):
        try:
            ahead = (pd.Timestamp(d) - pd.Timestamp(today)).days
        except (ValueError, TypeError):
            ahead = ""
        changes.append([b_at, a_at, vid, key, d, ahead, change, old, new])

    seen = 0
    for vid in venues:
        a = A[A.venue_id == vid].set_index("key")
        b = B[B.venue_id == vid].set_index("key")
        seen += len(b)
        gone = [k for k in a.index if k not in b.index and a.loc[k, "date"] >= today]
        new = [k for k in b.index if k not in a.index]
        # a dropped and an added listing with the same title at the same venue = the show moved
        for k in list(gone):
            t = norm(a.loc[k, "event_name"])
            best, score = None, 0.0
            for j in new:
                s = SequenceMatcher(None, t, norm(b.loc[j, "event_name"])).ratio()
                if s > score:
                    best, score = j, s
            if best is not None and score >= 0.9:
                ra, rb = a.loc[k], b.loc[best]
                if ra["date"] != rb["date"]:
                    add(vid, best, rb["date"], "rescheduled_date", ra["date"], rb["date"])
                elif ra["start_local"] != rb["start_local"]:
                    add(vid, best, rb["date"], "time_changed", ra["start_local"], rb["start_local"])
                else:   # same night and time, keyed by title: a small title edit
                    add(vid, best, rb["date"], "title_changed", ra["event_name"], rb["event_name"])
                gone.remove(k)
                new.remove(best)
        for k in gone:
            add(vid, k, a.loc[k, "date"], "removed", a.loc[k, "event_name"], "")
        for k in new:
            add(vid, k, b.loc[k, "date"], "added", "", b.loc[k, "event_name"])
        for k in a.index.intersection(b.index):
            ra, rb = a.loc[k], b.loc[k]
            if ra["date"] != rb["date"]:
                add(vid, k, rb["date"], "rescheduled_date", ra["date"], rb["date"])
            for change, cols in FIELDS.items():
                va, vb = val(ra, cols), val(rb, cols)
                if va != vb:
                    if change == "status_changed":
                        change = f"status_changed:{vb.split(' / ')[0]}"
                    add(vid, k, rb["date"], change, va, vb)
    C = pd.DataFrame(changes, columns=CHANGE_COLS)
    cp = store / "changes.csv"
    C.to_csv(cp, mode="a", header=not cp.exists(), index=False)
    counts = C.change.str.split(":").str[0].value_counts().to_dict() if len(C) else {}
    hours = (pd.Timestamp(b_at) - pd.Timestamp(a_at)).total_seconds() / 3600
    run = {"detected_at": b_at, "prev_at": a_at, "hours_between": round(hours, 1), "venues_compared": len(venues),
           "venues_skipped_empty": len(skipped), "listings_seen": seen, "changes": len(C),
           **{k: counts.get(k, 0) for k in ["added", "removed", "rescheduled_date", *FIELDS]}}
    rp = store / "runs.csv"
    pd.DataFrame([run]).to_csv(rp, mode="a", header=not rp.exists(), index=False)
    print(json.dumps(run))
    return len(C)


def summary(store: Path) -> None:
    rp, cp = store / "runs.csv", store / "changes.csv"
    if not rp.exists():
        (store / "summary.md").write_text("# Event change monitor\n\nNo comparisons yet.\n")
        return
    R = pd.read_csv(rp)
    C = pd.read_csv(cp, dtype=str) if cp.exists() else pd.DataFrame(columns=CHANGE_COLS)
    listing_days = float((R.listings_seen * R.hours_between / 24).sum()) or 1.0
    lines = ["# Event change monitor", "",
             f"{len(R)} comparisons from {R.prev_at.min()} to {R.detected_at.max()}; "
             f"{int(R.listings_seen.mean()) if len(R) else 0} listings per run on average; "
             f"{int(listing_days)} listing-days observed.", "",
             "Rate = changes per 1,000 listing-days (one listing watched for one day).", "",
             "| change | count | per 1,000 listing-days | median days before the night |", "|---|---|---|---|"]
    if len(C):
        C["type"] = C.change.str.split(":").str[0]
        C["days_ahead"] = pd.to_numeric(C.days_ahead, errors="coerce")
        for t, g in C.groupby("type"):
            lines.append(f"| {t} | {len(g)} | {1000 * len(g) / listing_days:.2f} | {g.days_ahead.median():.0f} |")
        st = C[C.type == "status_changed"].change.str.split(":").str[1].value_counts()
        if len(st):
            lines += ["", "Status changes by new status: " + ", ".join(f"{k} {v}" for k, v in st.items())]
        lines += ["", "## By venue (changes, excluding added/removed)", "", "| venue | edits |", "|---|---|"]
        for v, n in C[~C.type.isin(["added", "removed"])].venue_id.value_counts().head(20).items():
            lines.append(f"| {v} | {n} |")
    lines += ["", "Caveats: an edit is counted when two runs differ, so a change undone between runs is missed, and a "
              "collector change between runs can show up as edits (check runs.csv around such dates)."]
    (store / "summary.md").write_text("\n".join(lines) + "\n")


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("cmd", choices=["snapshot", "diff", "summary"])
    ap.add_argument("--obs", default="data/venuesites/observations")
    ap.add_argument("--run-id")
    ap.add_argument("--store", default="monitor_store")
    ap.add_argument("--panel", default=str(Path(__file__).with_name("panel.txt")))
    a = ap.parse_args(argv)
    store = Path(a.store)
    store.mkdir(parents=True, exist_ok=True)
    if a.cmd == "snapshot":
        panel = [ln.split()[0] for ln in Path(a.panel).read_text().splitlines() if ln.strip() and not ln.startswith("#")]
        snapshot(Path(a.obs), a.run_id, store, panel)
    elif a.cmd == "diff":
        diff(store)
        summary(store)
    else:
        summary(store)
    return 0


if __name__ == "__main__":
    sys.exit(main())
