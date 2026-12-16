"""Light monitor of event edits (vet-venue-map-work side work).

Reads only what the Venue App pipelines already commit to main; it never fetches a venue or aggregator site.

Streams
- venuesites: data/venuesites/observations/<venue_id>.parquet (append-only, one block of rows per run_id).
- events:     data/events/observations/events/<source>.parquet (latest run only; performers joined from
              data/events/observations/performers/<source>.parquet, OCR '__img' files skipped).

For each unit (one venue, or one aggregator source) the monitor compares each newly finished run with the previous
run it processed, and appends one row per change to changes/<YYYY-MM>.csv plus one row per comparison to
comparisons.csv (the denominators). State lives in state.json. All of it is written to the data branch, never to main.

Accuracy rules (see README):
- a run is used only once its GitHub Actions run has finished, and finished before main was checked out;
- events are matched by (unit, listing id, date); leftovers are re-paired by a unique listing id, ticket/event link,
  or title+date, so a moved date reads as a date change, not a removal plus an addition;
- listings that vanish or appear are counted only inside the dates both runs covered;
- comparisons where the collector itself changed (venue-site adapter/config version), where one field changed for
  most events at once, where the new run was much shorter, or where the run did not succeed are flagged, and the
  summary leaves flagged rows out of the main counts.
"""
from __future__ import annotations

import argparse
import csv
import io
import json
import os
import re
import subprocess
import sys
import urllib.request
from collections import Counter, defaultdict
from datetime import datetime, timedelta, timezone
from pathlib import Path
from zoneinfo import ZoneInfo

import pandas as pd

NY = ZoneInfo("America/New_York")
VS_DIR = "data/venuesites/observations"
EV_DIR = "data/events/observations/events"
PF_DIR = "data/events/observations/performers"
FIELDS = ["date", "start", "doors", "end", "title", "performers", "price", "free", "status", "ticket_url",
          "description_hash", "age", "room"]
MASS_SHARE, MASS_MIN = 0.5, 10        # a field changing for >50% of >=10 matched events in one comparison
SHORT_SHARE = 0.7                     # new run has <70% of the old run's listings inside the shared dates
CHANGE_COLS = ["detected_at", "stream", "unit", "unit_name", "key", "event_date", "lead_days", "change_type",
               "field", "old", "new", "rekeyed", "flag", "prev_run_id", "run_id", "gap_hours"]
COMP_COLS = ["detected_at", "stream", "unit", "unit_name", "prev_run_id", "run_id", "gap_hours", "n_old", "n_new",
             "matched", "events_changed", "new_listings", "removed", "changes", "flags"]


# ---------------------------------------------------------------- normalising

def _s(v):
    if v is None:
        return None
    try:
        if pd.isna(v):
            return None
    except (TypeError, ValueError):
        pass
    v = str(v).strip()
    return v or None


def norm_text(v):
    v = _s(v)
    return re.sub(r"\s+", " ", v).casefold() if v else None


def norm_time(v):
    v = _s(v)
    if not v:
        return None
    m = re.search(r"(\d{1,2}):(\d{2})", v)
    return f"{int(m.group(1)):02d}:{m.group(2)}" if m else v


def norm_url(v):
    v = _s(v)
    if not v:
        return None
    v = re.sub(r"[?#].*$", "", v).rstrip("/")
    return re.sub(r"^https?://(www\.)?", "", v).casefold()


def norm_price(lo, hi):
    def f(x):
        try:
            x = float(x)
        except (TypeError, ValueError):
            return None
        return None if x != x else round(x, 2)
    lo, hi = f(lo), f(hi)
    if lo is None and hi is None:
        return None
    return f"{lo if lo is not None else ''}-{hi if hi is not None else ''}"


def norm_status(v):
    v = (_s(v) or "").casefold()
    if not v:
        return None
    for word, out in (("cancel", "cancelled"), ("postpon", "postponed"), ("reschedul", "rescheduled"),
                      ("sold", "sold_out"), ("soldout", "sold_out")):
        if word in v.replace(" ", "").replace("_", "") or word in v:
            return out
    if "scheduled" in v or "instock" in v.replace(" ", "") or "available" in v:
        return "scheduled"
    return v


def norm_free(v):
    v = _s(v)
    if v is None:
        return None
    return "true" if v.casefold() in ("true", "1", "yes") else "false" if v.casefold() in ("false", "0", "no") else v


def perf_list(names):
    out = sorted({n for n in (norm_text(x) for x in names) if n})
    return json.dumps(out) if out else None


def perf_from_json(v):
    v = _s(v)
    if not v:
        return None
    try:
        items = json.loads(v)
    except ValueError:
        return None
    return perf_list([i.get("name") if isinstance(i, dict) else i for i in items or []])


# ---------------------------------------------------------------- snapshots

def ny_date(ts):
    t = pd.Timestamp(ts)
    if t.tzinfo is None:
        t = t.tz_localize("UTC")
    return t.tz_convert(NY).date()


def venuesite_rows(df: pd.DataFrame) -> pd.DataFrame:
    out = pd.DataFrame({
        "run_id": df["run_id"].astype(str),
        "fetched_at": df["fetched_at"].astype(str),
        "base": [(_s(a) or _s(b) or norm_text(c)) for a, b, c in zip(df["source_event_id"], df["event_url"], df["title"])],
        "date": df["date"].map(_s),
        "start": df["start_local"].map(norm_time),
        "doors": df["doors_local"].map(norm_time),
        "end": df["end_local"].map(norm_time),
        "title": df["title"].map(norm_text),
        "performers": df["performers"].map(perf_from_json),
        "price": [norm_price(a, b) for a, b in zip(df["price_min"], df["price_max"])],
        "free": df["free"].map(norm_free),
        "status": df["status"].map(norm_status),
        "ticket_url": df["ticket_url"].map(norm_url),
        "event_url": df["event_url"].map(norm_url),
        "description_hash": df["description_hash"].map(_s),
        "age": df["age_restriction"].map(norm_text),
        "room": df["room"].map(norm_text),
        "in_window": df["in_window"].fillna(False).astype(bool),
        "version": df["adapter"].astype(str) + ":" + df["adapter_version"].astype(str) + ":" + df["config_version"].astype(str),
    })
    return out


def events_rows(ev: pd.DataFrame, pf: pd.DataFrame | None) -> pd.DataFrame:
    perf = {}
    if pf is not None and len(pf):
        for oid, g in pf.groupby("event_obs_id"):
            perf[oid] = perf_list(g["name_raw"].tolist())
    out = pd.DataFrame({
        "run_id": ev["run_id"].astype(str),
        "fetched_at": ev["fetched_at"].astype(str),
        "base": ev["source_event_id"].map(_s),
        "date": ev["date"].map(_s),
        "start": ev["start_local"].map(norm_time),
        "doors": ev["doors_local"].map(norm_time),
        "end": ev["end_local"].map(norm_time),
        "title": ev["title"].map(norm_text),
        "performers": ev["event_obs_id"].map(lambda o: perf.get(o)),
        "price": [norm_price(a, b) for a, b in zip(ev["price_min"], ev["price_max"])],
        "free": ev["free"].map(norm_free),
        "status": ev["status_raw"].map(norm_status),
        "ticket_url": ev["ticket_url"].map(norm_url),
        "event_url": ev["source_url"].map(norm_url),
        "description_hash": ev["description_hash"].map(_s),
        "age": ev["age_policy"].map(norm_text),
        "room": None,
        "in_window": True,
        "version": "",
    })
    return out


def prepare(snap: pd.DataFrame) -> tuple[pd.DataFrame, datetime, int]:
    """Upcoming rows only (event date >= the run's own fetch date in New York), one row per key.

    Returns the rows, the run's fetch time, and how many keys were dropped as ambiguous (same key, different values).
    """
    fetched = pd.to_datetime(snap["fetched_at"], utc=True, format="ISO8601").min().to_pydatetime()
    today = fetched.astimezone(NY).date().isoformat()
    snap = snap[snap["date"].notna() & (snap["date"] >= today) & snap["base"].notna()].copy()
    snap = snap.drop_duplicates(subset=["base", "date"] + FIELDS)
    snap["key"] = snap["base"] + "|" + snap["date"]
    dup = snap["key"].duplicated(keep=False)
    if dup.any():                                    # same listing twice on one night: add time, then room
        snap.loc[dup, "key"] = snap.loc[dup, "key"] + "|" + snap.loc[dup, "start"].fillna("")
        dup = snap["key"].duplicated(keep=False)
        snap.loc[dup, "key"] = snap.loc[dup, "key"] + "|" + snap.loc[dup, "room"].fillna("")
        dup = snap["key"].duplicated(keep=False)
    ambiguous = int(snap.loc[dup, "key"].nunique())
    snap = snap[~dup]
    return snap.set_index("key", drop=False), fetched, ambiguous


def coverage(snap: pd.DataFrame, fetched: datetime) -> tuple[str, str] | None:
    """Dates this run looked at for this unit: from its fetch day to its latest in-window listing."""
    d = snap.loc[snap["in_window"], "date"]
    if d.empty:
        return None
    return fetched.astimezone(NY).date().isoformat(), d.max()


# ---------------------------------------------------------------- comparing

def _pair_leftovers(old, new, gone, added):
    """Re-pair unmatched listings: unique listing id, then link, then title+date. Returns [(old_key, new_key)]."""
    pairs = []
    gone, added = list(gone), list(added)
    id_old = old["base"].value_counts()
    id_new = new["base"].value_counts()

    def match(field, ok_old, ok_new, same_date=False):
        nonlocal gone, added
        o = defaultdict(list)
        for k in gone:
            v = old.at[k, field]
            if v and ok_old(k):
                o[(v, old.at[k, "date"]) if same_date else v].append(k)
        n = defaultdict(list)
        for k in added:
            v = new.at[k, field]
            if v and ok_new(k):
                n[(v, new.at[k, "date"]) if same_date else v].append(k)
        for v, ks in o.items():
            if len(ks) == 1 and len(n.get(v, [])) == 1:
                pairs.append((ks[0], n[v][0]))
        used_o = {a for a, _ in pairs}
        used_n = {b for _, b in pairs}
        gone = [k for k in gone if k not in used_o]
        added = [k for k in added if k not in used_n]

    # a listing id that appears once in each full snapshot (not a series id shared by many nights)
    match("base", lambda k: id_old.get(old.at[k, "base"], 0) == 1, lambda k: id_new.get(new.at[k, "base"], 0) == 1)
    match("ticket_url", lambda k: True, lambda k: True)
    match("event_url", lambda k: True, lambda k: True)
    match("title", lambda k: True, lambda k: True, same_date=True)
    return pairs, gone, added


def _field_changes(o, n):
    out = []
    for f in FIELDS:
        a, b = _s(o[f]), _s(n[f])
        if a == b:
            continue
        if f == "performers":
            sa, sb = set(json.loads(a)) if a else set(), set(json.loads(b)) if b else set()
            for x in sorted(sb - sa):
                out.append(("performer_added", f, None, x))
            for x in sorted(sa - sb):
                out.append(("performer_removed", f, x, None))
            continue
        if f in ("date", "status", "title", "description_hash", "free", "room"):
            if f == "status":
                kind = f"status_{a or 'none'}_to_{b or 'none'}"
            else:
                kind = f"{f}_changed" if a and b else f"{f}_added" if b else f"{f}_removed"
        else:
            kind = f"{f}_changed" if a and b else f"{f}_added" if b else f"{f}_removed"
        out.append((kind, f, a, b))
    return out


def compare(old_raw, new_raw, stream, unit, unit_name, run_ok=True, code_check=None):
    """Compare two snapshots of one unit. Returns (change rows, comparison row)."""
    old, t_old, _ = prepare(old_raw)
    new, t_new, amb = prepare(new_raw)
    det = t_new.astimezone(timezone.utc).isoformat(timespec="seconds")
    det_day = t_new.astimezone(NY).date()
    gap = round((t_new - t_old).total_seconds() / 3600, 2)
    prev_run, run = str(old_raw["run_id"].iloc[0]), str(new_raw["run_id"].iloc[0])
    flags = set()
    if stream == "venuesites" and set(old["version"]) != set(new["version"]):
        flags.add("collector_changed")
    if not run_ok:
        flags.add("incomplete_run")
    if code_check is not None:
        cc = code_check(t_old, t_new)
        if cc:
            flags.add("collector_changed")
        elif cc is None:
            flags.add("code_unchecked")

    both = old.index.intersection(new.index)
    gone = old.index.difference(new.index)
    added = new.index.difference(old.index)
    pairs, gone, added = _pair_leftovers(old, new, gone, added)
    matched = [(k, k, False) for k in both] + [(a, b, True) for a, b in pairs]

    cov_o, cov_n = coverage(old, t_old), coverage(new, t_new)
    rows = []

    def row(key, date, kind, field, a, b, rekeyed, flag=""):
        lead = (pd.Timestamp(date).date() - det_day).days if date else None
        rows.append({"detected_at": det, "stream": stream, "unit": unit, "unit_name": unit_name, "key": key,
                     "event_date": date, "lead_days": lead, "change_type": kind, "field": field, "old": a, "new": b,
                     "rekeyed": rekeyed, "flag": flag, "prev_run_id": prev_run, "run_id": run, "gap_hours": gap})

    per_field = Counter()
    changed_events = 0
    field_rows = []
    for ko, kn, rk in matched:
        ch = _field_changes(old.loc[ko], new.loc[kn])
        if ch:
            changed_events += 1
        for kind, f, a, b in ch:
            per_field[f] += 1
            field_rows.append((kn, new.at[kn, "date"], kind, f, a, b, rk))
    mass = {f for f, c in per_field.items() if len(matched) >= MASS_MIN and c / len(matched) > MASS_SHARE}

    # listings that vanished / appeared, only inside dates both runs covered
    shared = None
    if cov_o and cov_n:
        lo, hi = max(cov_o[0], cov_n[0]), min(cov_o[1], cov_n[1])
        if lo <= hi:
            shared = (lo, hi)
    n_old_in = n_new_in = 0
    if shared:
        n_old_in = int(((old["date"] >= shared[0]) & (old["date"] <= shared[1]) & old["in_window"]).sum())
        n_new_in = int(((new["date"] >= shared[0]) & (new["date"] <= shared[1]) & new["in_window"]).sum())
        if n_old_in >= 5 and n_new_in < SHORT_SHARE * n_old_in:
            flags.add("short_run")
    base_flag = ",".join(sorted(flags))

    for kn, date, kind, f, a, b, rk in field_rows:
        fl = ",".join(sorted(flags | ({"mass_change"} if f in mass else set())))
        row(kn, date, kind, f, a, b, rk, fl)
    removed = new_n = 0
    if shared:
        for k in gone:
            d = old.at[k, "date"]
            if shared[0] <= d <= shared[1] and old.at[k, "in_window"]:
                removed += 1
                kind = "listing_removed_show_day" if d == det_day.isoformat() else "listing_removed"
                row(k, d, kind, "", old.at[k, "title"], None, False, base_flag)
        for k in added:
            d = new.at[k, "date"]
            if not new.at[k, "in_window"] or d < shared[0]:
                continue
            new_n += 1
            kind = "new_listing" if d <= shared[1] else "new_listing_beyond_prev_range"
            row(k, d, kind, "", None, new.at[k, "title"], False, base_flag)
    comp = {"detected_at": det, "stream": stream, "unit": unit, "unit_name": unit_name, "prev_run_id": prev_run,
            "run_id": run, "gap_hours": gap, "n_old": len(old), "n_new": len(new), "matched": len(matched),
            "events_changed": changed_events, "new_listings": new_n, "removed": removed, "changes": len(rows),
            "flags": ",".join(sorted(flags | ({"mass_change:" + "+".join(sorted(mass))} if mass else set())
                                     | ({f"ambiguous_keys:{amb}"} if amb else set())))}
    return rows, comp


# ---------------------------------------------------------------- GitHub access

class Repo:
    def __init__(self, root: Path, repo: str, token: str | None):
        self.root, self.repo, self.token = root, repo, token
        self._runs = {}
        self._commits = {}

    def _get(self, url, raw=False):
        req = urllib.request.Request(url, headers={"Accept": "application/vnd.github.raw" if raw else
                                                   "application/vnd.github+json", "User-Agent": "musicmap-eventchanges"})
        if self.token:
            req.add_header("Authorization", f"Bearer {self.token}")
        with urllib.request.urlopen(req, timeout=60) as r:
            return r.read()

    def read_at(self, sha: str, path: str) -> pd.DataFrame | None:
        """A parquet file as it was in commit sha (local git if the blob is there, else the contents API)."""
        try:
            data = subprocess.run(["git", "-C", str(self.root), "show", f"{sha}:{path}"], capture_output=True,
                                  check=True).stdout
        except subprocess.CalledProcessError:
            try:
                data = self._get(f"https://api.github.com/repos/{self.repo}/contents/{path}?ref={sha}", raw=True)
            except Exception as e:  # noqa: BLE001 - a missing old file just means no comparison
                print(f"  cannot read {path}@{sha[:8]}: {e}")
                return None
        return pd.read_parquet(io.BytesIO(data))

    def commit_times(self, path: str, since: datetime) -> list[datetime] | None:
        """Times of commits on main that touched path since a date (None if GitHub could not be asked)."""
        day = since.date().isoformat()
        got = self._commits.get(path)
        if got and got[0] <= day:
            return got[1]
        out, page = [], 1
        try:
            while True:
                j = json.loads(self._get(f"https://api.github.com/repos/{self.repo}/commits?sha=main&path={path}"
                                         f"&since={day}T00:00:00Z&per_page=100&page={page}"))
                out += [datetime.fromisoformat(c["commit"]["committer"]["date"].replace("Z", "+00:00")) for c in j]
                if len(j) < 100:
                    break
                page += 1
        except Exception as e:  # noqa: BLE001
            print(f"  commit list for {path} failed: {e}")
            return None
        self._commits[path] = (day, out)
        return out

    def code_changed(self, paths, t_old: datetime, t_new: datetime) -> bool | None:
        """Did any collector code or config for this unit change between the two runs?"""
        hit = False
        for p in paths:
            ts = self.commit_times(p, t_old - timedelta(days=1))
            if ts is None:
                return None
            hit |= any(t_old < t <= t_new for t in ts)
        return hit

    def run_state(self, run_id: str, checked_out: datetime, fetched: datetime):
        """('done'|'failed'|'pending'). Finished = the Actions run completed before main was checked out."""
        if run_id in self._runs:
            return self._runs[run_id]
        st = None
        try:
            j = json.loads(self._get(f"https://api.github.com/repos/{self.repo}/actions/runs/{run_id}"))
            if j.get("status") == "completed":
                done_at = datetime.fromisoformat(j["updated_at"].replace("Z", "+00:00"))
                if done_at <= checked_out:
                    st = "done" if j.get("conclusion") == "success" else "failed"
                else:
                    st = "pending"
            else:
                st = "pending"
        except Exception as e:  # noqa: BLE001
            # API unavailable: fall back to age (an Actions job is capped at 6 h)
            st = "done" if checked_out - fetched > timedelta(hours=7) else "pending"
            print(f"  run {run_id}: API check failed ({e}); by age -> {st}")
        self._runs[run_id] = st
        return st


# ---------------------------------------------------------------- driver

def venue_names(root: Path) -> dict:
    out = {}
    for p in (root / "config/venuesites").glob("v_*.yaml"):
        m = re.search(r"^name:\s*(.+)$", p.read_text(errors="ignore"), re.M)
        if m:
            out[p.stem] = m.group(1).strip().strip("'\"")
    return out


def load_units(root: Path):
    """{unit_id: (stream, unit, paths, loader)} for what is on main now."""
    units = {}
    for p in sorted((root / VS_DIR).glob("v_*.parquet")):
        units[f"venuesites/{p.stem}"] = ("venuesites", p.stem, [f"{VS_DIR}/{p.name}"])
    srcs = defaultdict(list)
    for p in sorted((root / EV_DIR).glob("*.parquet")):
        srcs[p.stem.split("__")[0]].append(f"{EV_DIR}/{p.name}")
    for s, paths in srcs.items():
        units[f"events/{s}"] = ("events", s, paths)
    return units


def perf_paths(root: Path, source: str):
    return [f"{PF_DIR}/{p.name}" for p in sorted((root / PF_DIR).glob(f"{source}*.parquet"))
            if p.stem.split("__")[0] == source and not p.stem.endswith("__img")]


def read_unit(repo: Repo, stream, unit, paths, sha=None) -> pd.DataFrame | None:
    def rd(path):
        if sha is None:
            f = repo.root / path
            return pd.read_parquet(f) if f.exists() else None
        return repo.read_at(sha, path)
    frames = [x for x in (rd(p) for p in paths) if x is not None and len(x)]
    if not frames:
        return None
    df = pd.concat(frames, ignore_index=True)
    if stream == "venuesites":
        return venuesite_rows(df)
    pfs = [x for x in (rd(p) for p in perf_paths(repo.root, unit)) if x is not None and len(x)]
    snap = events_rows(df, pd.concat(pfs, ignore_index=True) if pfs else None)
    return snap


VS_SHARED = ["musicmap/venuesite/adapters.py", "musicmap/venuesite/extract.py", "musicmap/venuesite/collect.py",
             "musicmap/venuesite/snap.py", "musicmap/venuesite/plat/_util.py", "musicmap/fetch.py"]


def code_paths(stream, unit, versions):
    """Code and config files whose change could alter this unit's output."""
    if stream == "events":
        return ["musicmap/events", "musicmap/fetch.py"]
    out = list(VS_SHARED) + [f"config/venuesites/{unit}.yaml"]
    for v in versions:
        a = str(v).split(":")[0]
        if a == "bespoke":
            out.append(f"musicmap/venuesite/bespoke/{str(v).split(':')[1]}.py")
        else:
            out.append(f"musicmap/venuesite/plat/{a}.py")      # built-ins live in adapters.py; a missing file is harmless
    return sorted(set(out))


def runs_in_order(snap: pd.DataFrame):
    g = snap.groupby("run_id")["fetched_at"].min().sort_values()
    return list(g.index)


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--main", default=".", help="checkout of main")
    ap.add_argument("--data", required=True, help="checkout of the data branch")
    ap.add_argument("--repo", default=os.environ.get("GITHUB_REPOSITORY", "WaverlyLangston/music-map"))
    ap.add_argument("--checked-out", default=None, help="UTC time main was checked out (ISO)")
    ap.add_argument("--sha", default=None)
    args = ap.parse_args(argv)
    root, data = Path(args.main).resolve(), Path(args.data).resolve()
    sha = args.sha or subprocess.run(["git", "-C", str(root), "rev-parse", "HEAD"], capture_output=True, text=True,
                                     check=True).stdout.strip()
    checked_out = (datetime.fromisoformat(args.checked_out.replace("Z", "+00:00")) if args.checked_out
                   else datetime.now(timezone.utc))
    repo = Repo(root, args.repo, os.environ.get("GITHUB_TOKEN") or os.environ.get("GH_TOKEN"))
    state_f = data / "state.json"
    state = json.loads(state_f.read_text()) if state_f.exists() else {"units": {}}
    names = venue_names(root)
    before = json.loads(json.dumps(state["units"]))
    all_rows, all_comps = [], []

    for uid, (stream, unit, paths) in load_units(root).items():
        cur = read_unit(repo, stream, unit, paths)
        if cur is None or cur.empty:
            continue
        name = names.get(unit, unit) if stream == "venuesites" else unit
        st = state["units"].get(uid)
        order = runs_in_order(cur)
        # newer runs not yet processed, oldest first; stop at the first unfinished one
        if st:
            todo = order[order.index(st["run_id"]) + 1:] if st["run_id"] in order else \
                [r for r in order if cur.loc[cur.run_id == r, "fetched_at"].min() > st["fetched_at"]]
        else:
            todo = order          # first sight: venue sites replay their whole stored history; events start a baseline
        ready = []
        for r in todo:
            fetched = pd.to_datetime(cur.loc[cur.run_id == r, "fetched_at"], utc=True, format="ISO8601").min()
            s = repo.run_state(r, checked_out, fetched.to_pydatetime())
            if s == "pending":
                break
            ready.append((r, s))
        if not ready:
            continue
        prev = None
        if st:
            if st["run_id"] in order:
                prev = cur[cur.run_id == st["run_id"]]
            else:
                old = read_unit(repo, stream, unit, st["paths"], sha=st["sha"])
                prev = old[old.run_id == st["run_id"]] if old is not None else None
                if prev is not None and prev.empty:
                    prev = None
        for r, s in ready:
            snap = cur[cur.run_id == r]
            if prev is not None and len(prev):
                code = code_paths(stream, unit, set(prev["version"]) | set(snap["version"]))
                rows, comp = compare(prev, snap, stream, unit, name, run_ok=(s == "done"),
                                     code_check=lambda a, b, c=code: repo.code_changed(c, a, b))
                all_rows += rows
                all_comps.append(comp)
            prev = snap
        last = ready[-1][0]
        state["units"][uid] = {"run_id": last, "sha": sha, "paths": paths,
                               "fetched_at": cur.loc[cur.run_id == last, "fetched_at"].min()}
        print(f"{uid}: {len(ready)} run(s) processed, last {last}")

    if not all_comps and state["units"] == before:
        print("nothing new; data branch left as it is")
        return 0
    write(data, all_rows, all_comps)
    state["main_sha"] = sha
    state["checked_at"] = checked_out.isoformat(timespec="seconds")
    state_f.write_text(json.dumps(state, indent=1, sort_keys=True) + "\n")
    summarize(data)
    print(f"{len(all_comps)} comparisons, {len(all_rows)} change rows")
    return 0


def _append_csv(path: Path, rows, cols):
    new = not path.exists()
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("a", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=cols, extrasaction="ignore")
        if new:
            w.writeheader()
        w.writerows(rows)


def write(data: Path, rows, comps):
    by_month = defaultdict(list)
    for r in rows:
        by_month[r["detected_at"][:7]].append(r)
    for m, rs in sorted(by_month.items()):
        _append_csv(data / "changes" / f"{m}.csv", rs, CHANGE_COLS)
    if comps:
        _append_csv(data / "comparisons.csv", comps, COMP_COLS)


def summarize(data: Path):
    files = sorted((data / "changes").glob("*.csv"))
    ch = pd.concat([pd.read_csv(f, dtype=str, keep_default_na=False) for f in files]) if files else \
        pd.DataFrame(columns=CHANGE_COLS)
    cp = pd.read_csv(data / "comparisons.csv", dtype=str, keep_default_na=False) if (data / "comparisons.csv").exists() \
        else pd.DataFrame(columns=COMP_COLS)
    clean = ch[ch["flag"] == ""]
    cpc = cp[cp["flags"].str.replace(r"(^|,)ambiguous_keys:\d+", "", regex=True).str.strip(",") == ""]
    lines = ["# Event change monitor: summary", "",
             f"Updated {datetime.now(timezone.utc).isoformat(timespec='minutes')}. Built by `sidework/eventchanges` "
             "from data already committed to main; nothing is fetched from venue or ticket sites.", "",
             f"- Comparisons: {len(cp)} ({len(cpc)} unflagged) across {cp['unit'].nunique()} venues/sources.",
             f"- Change rows: {len(ch)} ({len(clean)} unflagged; flagged rows are left out of the tables below).", ""]
    if len(cpc):
        m = cpc[["matched", "events_changed"]].astype(int).sum()
        lines += [f"- Unflagged comparisons matched {m['matched']} listing pairs; {m['events_changed']} of them "
                  f"({m['events_changed'] / max(m['matched'], 1):.1%}) had at least one field edit.", ""]

    def table(df, title):
        if df.empty:
            return [f"## {title}", "", "None yet.", ""]
        t = df.groupby(["change_type", "stream"]).size().unstack(fill_value=0)
        t["total"] = t.sum(axis=1)
        t = t.sort_values("total", ascending=False)
        out = [f"## {title}", "", "| change type | " + " | ".join(t.columns) + " |",
               "|---|" + "---|" * len(t.columns)]
        out += ["| " + str(i) + " | " + " | ".join(str(v) for v in r) + " |" for i, r in t.iterrows()]
        return out + [""]

    lines += table(clean, "Changes by type (unflagged)")
    if len(clean):
        ld = pd.to_numeric(clean["lead_days"], errors="coerce")
        b = pd.cut(ld, [-1, 1, 7, 30, 10_000], labels=["0-1 days", "2-7 days", "8-30 days", "31+ days"])
        t = pd.crosstab(clean["change_type"], b)
        lines += ["## Days before the show when the change was seen (unflagged)", "",
                  "| change type | " + " | ".join(map(str, t.columns)) + " |", "|---|" + "---|" * len(t.columns)]
        lines += ["| " + i + " | " + " | ".join(str(v) for v in r) + " |" for i, r in t.iterrows()] + [""]
        top = clean.groupby(["stream", "unit_name"]).size().sort_values(ascending=False).head(15)
        lines += ["## Most changes by venue or source (unflagged)", "", "| stream | venue/source | changes |",
                  "|---|---|---|"] + [f"| {s} | {u} | {n} |" for (s, u), n in top.items()] + [""]
    fl = ch[ch["flag"] != ""]
    if len(fl):
        lines += ["## Flagged rows (left out above)", "", "| flag | rows |", "|---|---|"]
        lines += [f"| {k} | {v} |" for k, v in fl["flag"].value_counts().items()] + [""]
    (data / "SUMMARY.md").write_text("\n".join(lines) + "\n")
    if len(clean):
        clean.groupby(["stream", "unit", "unit_name", "change_type"]).size().rename("n").reset_index() \
            .to_csv(data / "summary_counts.csv", index=False)


if __name__ == "__main__":
    sys.exit(main())
