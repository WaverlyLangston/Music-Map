"""Score venue-site scraper output against hand-checked samples, with no Claude and no network.

  python -m scrapercheck.score                     all samples -> scrapercheck/reports/latest.{md,json}
  python -m scrapercheck.score v_1205f1b20c0b ...  only these collectors
  python -m scrapercheck.score --today 2026-12-20  pretend today is this date (tests, back-scoring)

Inputs (read-only): scrapercheck/samples/<collector>.yaml (see SAMPLE_FORMAT.md) and the committed scraper output
data/venuesites/observations/<collector>.parquet (latest run, in-window rows, check-only second sources dropped).

Per sampled event slot (night + start time) the latest run is searched for the same slot. Each checked field is then
`match`, `mismatch` (both have a value and they differ), `missing` (the page shows it, the scraper left it empty) or
`extra` (the page shows nothing, the scraper filled it). On nights marked complete in the sample, scraper rows that match
no sampled event are reported as extra events. Events whose night is before the scraper run's date or before today are
skipped (sites drop past shows); a sample with no future events left is reported as expired.
"""
from __future__ import annotations

import argparse
import json
import re
import sys
import unicodedata
from dataclasses import dataclass, field
from datetime import date, datetime, timedelta, timezone
from difflib import SequenceMatcher
from pathlib import Path
from urllib.parse import parse_qsl, urlencode, urlsplit, urlunsplit

import pandas as pd
import yaml

try:   # the scrape window (config/window.json unless MUSICMAP_START/_END say otherwise); settings.py needs no extra deps
    from musicmap.venuesite.settings import WINDOW_END, WINDOW_START
except Exception:  # noqa: BLE001
    import json
    _w = json.loads((Path(__file__).resolve().parents[1] / "config/window.json").read_text())
    WINDOW_START, WINDOW_END = date.fromisoformat(_w["start"]), date.fromisoformat(_w["end"])

ROOT = Path(__file__).resolve().parents[1]
SAMPLES = ROOT / "scrapercheck" / "samples"
OBS = ROOT / "data" / "venuesites" / "observations"
REPORTS = ROOT / "scrapercheck" / "reports"
NY_OFFSET = timedelta(hours=-5)          # winter; only used to turn a UTC fetch time into a New York date
STALE_RUN_DAYS = 1                       # a run more than this older than the hand check may miss later site edits
CONFIGS = ROOT / "config" / "venuesites"
IGNORED_LINK_KINDS = {"dice"}            # ticket-seller artist pages are not data-contract link kinds

FIELDS = ["start", "event_name", "title_raw", "performers", "price", "ticket_url", "event_url", "doors", "status",
          "age", "performer_links"]
# fields that decide accuracy; the rest are reported but do not change the headline
CORE = ["start", "event_name", "performers", "price", "ticket_url", "doors", "status"]


# ---------------------------------------------------------------- normalisers
def norm_text(x) -> str:
    if x is None or (isinstance(x, float) and pd.isna(x)):
        return ""
    s = unicodedata.normalize("NFKD", str(x)).encode("ascii", "ignore").decode()
    s = s.replace("&amp;", "&").lower()
    s = re.sub(r"[^a-z0-9&]+", " ", s)
    return re.sub(r"\s+", " ", s).strip()


def norm_name(x) -> str:
    s = norm_text(x)
    s = re.sub(r"^the ", "", s)
    return s


_DROP_Q = re.compile(r"^(utm_|fbclid|gclid|lng$|ref$|aff$|_ga)")


def norm_url(x) -> str:
    if not x or (isinstance(x, float) and pd.isna(x)):
        return ""
    u = urlsplit(str(x).strip())
    host = u.netloc.lower().removeprefix("www.")
    path = re.sub(r"/+$", "", u.path)
    q = urlencode(sorted((k, v) for k, v in parse_qsl(u.query) if not _DROP_Q.match(k)))
    return urlunsplit(("https", host, path, q, ""))


def norm_time(x) -> str:
    if not x or (isinstance(x, float) and pd.isna(x)):
        return ""
    m = re.match(r"^\s*(\d{1,2}):(\d{2})", str(x))
    return f"{int(m.group(1)):02d}:{m.group(2)}" if m else ""


def norm_age(x) -> str:
    s = norm_text(x)
    if not s:
        return ""
    m = re.search(r"(\d{1,2})", s)
    if "all" in s and "age" in s:
        return "all ages"
    return f"{m.group(1)}+" if m else s


def norm_status(x) -> str:
    s = norm_text(x).replace(" ", "_")
    return s or "scheduled"


def empty(v) -> bool:
    return v is None or (isinstance(v, float) and pd.isna(v)) or (isinstance(v, (str, list, dict)) and len(v) == 0)


def num(v):
    try:
        f = float(v)
        return None if pd.isna(f) else round(f, 2)
    except (TypeError, ValueError):
        return None


# ---------------------------------------------------------------- scraper side
def load_run(cid: str) -> tuple[pd.DataFrame, dict]:
    p = OBS / f"{cid}.parquet"
    if not p.exists():
        return pd.DataFrame(), {"error": "no observations file"}
    O = pd.read_parquet(p)
    O = O[(O.in_window == True) & O.date.astype(str).str[:10].between(WINDOW_START.isoformat(), WINDOW_END.isoformat())]  # noqa: E712
    if O.empty:
        return O, {"error": "no in-window observations"}
    O = O[~O.extras.fillna("").astype(str).str.contains('"check_only": true')]
    from musicmap.venuesite.tagging import untagged
    if (~O.extras.fillna("").astype(str).str.contains('"filter_tags"')).any():
        O = untagged(O)                   # listings tagged "not music" are not shows (rule FT3)
    last = O.sort_values("fetched_at").run_id.iloc[-1]
    L = O[O.run_id == last].copy()
    L["date"] = L["date"].astype(str).str[:10]
    fetched = str(L.fetched_at.max())
    return L, {"run_id": str(last), "fetched_at": fetched}


def run_ny_date(fetched_at: str) -> str:
    try:
        t = datetime.fromisoformat(fetched_at.replace("Z", "+00:00"))
        if t.tzinfo is None:
            t = t.replace(tzinfo=timezone.utc)
        return (t.astimezone(timezone.utc) + NY_OFFSET).date().isoformat()
    except ValueError:
        return fetched_at[:10]


def performers_of(row) -> list[dict]:
    v = row.get("performers")
    if empty(v):
        return []
    try:
        out = json.loads(v) if isinstance(v, str) else list(v)
    except (TypeError, ValueError):
        return []
    return sorted(out, key=lambda p: (p.get("order") is None, p.get("order") or 0))


# ---------------------------------------------------------------- comparison
@dataclass
class Result:
    field: str
    outcome: str                    # match / mismatch / missing / extra / unsure / by_design (not counted)
    truth: object = None
    got: object = None
    note: str = ""


def cmp_simple(f, truth, got, norm) -> Result:
    t, g = norm(truth), norm(got)
    if not t and not g:
        return Result(f, "match", truth, got)
    if t and not g:
        return Result(f, "missing", truth, got)
    if g and not t:
        return Result(f, "extra", truth, got)
    return Result(f, "match" if t == g else "mismatch", truth, got)


def cmp_event_name(truth, got) -> Result:
    r = cmp_simple("event_name", truth, got, norm_text)
    if r.outcome == "mismatch":
        ratio = SequenceMatcher(None, norm_text(truth), norm_text(got)).ratio()
        r.note = f"similarity {ratio:.2f}"
    return r


def cmp_performers(ev: dict, row) -> Result:
    truth = ev.get("performers")
    got = [p.get("name", "") for p in performers_of(row)]
    tn = [norm_name(x) for x in (truth or [])]
    gn = [norm_name(x) for x in got]
    if not tn and not gn:
        return Result("performers", "match", truth, got)
    if not gn:
        if ev.get("performers_from") == "title":
            # data contract: names are never split out of a title alone, only through a checked per-venue pattern
            return Result("performers", "by_design", truth, got,
                          "names only in the title; the contract leaves performers empty without a title pattern")
        return Result("performers", "missing", truth, got)
    if not tn:
        return Result("performers", "extra", truth, got)
    miss = [t for t in tn if t not in gn]
    extra = [g for g in gn if g not in tn]
    if not miss and not extra:
        note = "" if tn == gn else "same names, different order"
        return Result("performers", "match", truth, got, note)
    return Result("performers", "mismatch", truth, got,
                  "; ".join(x for x in [f"not captured: {', '.join(miss)}" if miss else "",
                                       f"not on page: {', '.join(extra)}" if extra else ""] if x))


def cmp_price(truth, row) -> Result:
    if truth is None:   # page shows no price
        got_any = any(not empty(row.get(c)) and row.get(c) is not False
                      for c in ("price_min", "price_max", "price_raw")) or row.get("free") is True
        return Result("price", "extra" if got_any else "match", None, row.get("price_raw"))
    t_free = truth.get("free")
    t_min, t_max = num(truth.get("min")), num(truth.get("max"))
    g_free = row.get("free") is True or row.get("free") == "True"
    g_min, g_max = num(row.get("price_min")), num(row.get("price_max"))
    got = {"free": g_free, "min": g_min, "max": g_max, "text": row.get("price_raw")}
    if t_free:
        if g_free or (g_min == 0 and (g_max in (None, 0))):
            return Result("price", "match", truth, got)
        if g_min is None and not g_free:
            return Result("price", "missing", truth, got, "page says free / no cover")
        return Result("price", "mismatch", truth, got)
    if t_min is None and t_max is None:
        return Result("price", "unsure", truth, got, "sample has price text but no numbers")
    if g_min is None and g_max is None and not g_free:
        return Result("price", "missing", truth, got)
    lo_ok = t_min is None or (g_min is not None and abs(g_min - t_min) < 0.01)
    t_hi = t_max if t_max is not None else t_min
    g_hi = g_max if g_max is not None else g_min
    hi_ok = t_hi is None or (g_hi is not None and abs(g_hi - t_hi) < 0.01)
    return Result("price", "match" if lo_ok and hi_ok else "mismatch", truth, got)


def cmp_links(truth: dict, row) -> Result:
    got = {norm_name(p.get("name")): {k: norm_url(v) for k, v in (p.get("links") or {}).items()}
           for p in performers_of(row)}
    problems, n = [], 0
    for name, links in (truth or {}).items():
        g = got.get(norm_name(name), {})
        if isinstance(links, str):
            links = {"link": links}
        for kind, url in (links or {}).items():
            if kind in IGNORED_LINK_KINDS:
                continue
            n += 1
            if norm_url(url) not in g.values():
                problems.append(f"{name} {kind}")
    if n == 0:
        return Result("performer_links", "match", truth, None)
    if not problems:
        return Result("performer_links", "match", truth, None)
    allmiss = all(not got.get(norm_name(nm)) for nm in truth)
    return Result("performer_links", "missing" if allmiss else "mismatch", truth, None,
                  "not captured: " + ", ".join(problems))


def compare(ev: dict, start: str, row) -> list[Result]:
    unsure = set(ev.get("unsure") or [])
    res: list[Result] = []
    if start:
        res.append(cmp_simple("start", start, row.get("start_local"), norm_time))
    if "event_name" in ev:
        res.append(cmp_event_name(ev["event_name"], row.get("event_name") if not empty(row.get("event_name"))
                                  else row.get("title")))
    if "title_raw" in ev:
        r = cmp_simple("title_raw", ev["title_raw"], row.get("title_raw"), norm_text)
        res.append(r)
    if "performers" in ev:
        res.append(cmp_performers(ev, row))
    if "price" in ev:
        res.append(cmp_price(ev["price"], row))
    if "ticket_url" in ev:
        res.append(cmp_simple("ticket_url", ev["ticket_url"], row.get("ticket_url"), norm_url))
    if "event_url" in ev:
        res.append(cmp_simple("event_url", ev["event_url"], row.get("event_url"), norm_url))
    if "doors" in ev:
        res.append(cmp_simple("doors", ev["doors"], row.get("doors_local"), norm_time))
    if "status" in ev:
        t, g = norm_status(ev["status"]), norm_status(row.get("status"))
        res.append(Result("status", "match" if t == g else "mismatch", ev["status"], row.get("status")))
    if "age" in ev:
        res.append(cmp_simple("age", ev["age"], row.get("age_restriction"), norm_age))
    if ev.get("performer_links"):
        res.append(cmp_links(ev["performer_links"], row))
    for r in res:
        if r.field in unsure or (r.field == "start" and "starts" in unsure):
            r.note = (r.note + "; " if r.note else "") + f"sample unsure ({r.outcome})"
            r.outcome = "unsure"
    return res


# ---------------------------------------------------------------- matching
def read_short(ev: dict) -> dict:
    """Samples since 2026-12-20 use the check agents' short field names (start, title, price_min / price_max / free)."""
    if "starts" in ev or not ({"start", "title"} & set(ev)):
        return ev
    e = dict(ev)
    e["starts"] = [e.pop("start")] if e.get("start") else []
    e.setdefault("title_raw", e.pop("title", None))
    if "price" not in e and {"price_min", "price_max", "free"} & set(e):
        free = bool(e.get("free")) or (e.get("price_min") == 0 and not e.get("price_max"))
        e["price"] = {"free": free, "min": None if free else e.get("price_min"), "max": None if free else e.get("price_max", e.get("price_min"))}
    e["unsure"] = ["starts" if u == "start" else "price" if str(u).startswith("price") else u for u in (e.get("unsure") or [])]
    return e


def room_ok(ev_room, row) -> bool:
    if not ev_room:
        return True
    rr = norm_text(row.get("room"))
    er = norm_text(ev_room)
    return not rr or er in rr or rr in er


def find_row(cands: pd.DataFrame, ev: dict, start: str, used: set):
    """Best scraper row for one sampled slot: same night, same room, same start (if known), closest title."""
    best, best_score = None, -1.0
    for idx, row in cands.iterrows():
        if idx in used:
            continue
        name = row.get("event_name") if not empty(row.get("event_name")) else row.get("title")
        sim = max(SequenceMatcher(None, norm_text(ev.get("event_name") or ev.get("title_raw")), norm_text(name)).ratio(),
                  SequenceMatcher(None, norm_text(ev.get("title_raw")), norm_text(row.get("title_raw"))).ratio())
        same_start = bool(start) and norm_time(row.get("start_local")) == start
        score = sim + (1.0 if same_start else 0.0) + (0.2 if ev.get("room") and room_ok(ev.get("room"), row) else 0.0)
        if ev.get("event_url") and norm_url(ev["event_url"]) == norm_url(row.get("event_url")):
            score += 0.5
        if not same_start and sim < 0.6:
            continue        # a different show that night
        if score > best_score:
            best, best_score = idx, score
    return best


# ---------------------------------------------------------------- per collector
@dataclass
class VenueReport:
    collector: str
    name: str = ""
    checked_at: str = ""
    run_id: str = ""
    fetched_at: str = ""
    status: str = "ok"               # ok / expired / no_output / no_sample / empty_sample
    warnings: list = field(default_factory=list)
    slots: list = field(default_factory=list)     # one dict per sampled slot
    extra_events: list = field(default_factory=list)
    skipped_past: int = 0
    lag_days: int = 0                # how many days the scraper run is older than the hand check
    config_status: str = ""          # the collector config's own status (building / built / accepted / deferred)
    skipped_window: int = 0          # sampled nights outside the scrape window
    skipped_excluded: list = field(default_factory=list)   # sampled titles the collector config drops on purpose

    def counts(self) -> dict:
        c = {"slots": 0, "found": 0, "fields": {}}
        for s in self.slots:
            c["slots"] += 1
            c["found"] += int(s["found"])
            for r in s["results"]:
                d = c["fields"].setdefault(r["field"], {"match": 0, "mismatch": 0, "missing": 0, "extra": 0,
                                                        "unsure": 0, "by_design": 0})
                d[r["outcome"]] += 1
        return c

    def accuracy(self, fields=CORE) -> tuple[int, int]:
        ok = n = 0
        for s in self.slots:
            for r in s["results"]:
                if r["field"] in fields and r["outcome"] not in ("unsure", "by_design"):
                    n += 1
                    ok += r["outcome"] == "match"
        return ok, n


def config_filters(cid: str) -> list[tuple]:
    """The collector config's own title filters (collect.py drops these nights on purpose, e.g. comedy or karaoke)."""
    p = CONFIGS / f"{cid}.yaml"
    if not p.exists():
        return []
    cfg = yaml.safe_load(p.read_text()) or {}
    return [(s.get("exclude_title_all"), s.get("exclude_keep_text"), s.get("exclude_title"),
             s.get("include_title"), bool(s.get("include_category") or s.get("include_in_description")))
            for s in cfg.get("sources") or []]


def excluded_by_config(ev: dict, filters: list[tuple]) -> bool:
    """True when every source of the collector would drop this sampled title by its configured exclude filter."""
    # each title the sample records is tried on its own (the filters may be anchored, e.g. "\\(music\\)\\s*$")
    titles = [str(ev.get(k)) for k in ("title_raw", "event_name") if ev.get(k) and str(ev.get(k)).strip()]
    if not filters or not titles:
        return False
    for title in titles:
        for ex_all, keep, ex, inc, inc_other in filters:
            dropped = (ex_all and re.search(ex_all, title, re.I) and not (keep and re.search(keep, title, re.I))) \
                or (ex and re.search(ex, title, re.I))
            # a music filter on titles only: a title with no music word is dropped on purpose. When the filter can
            # also pass a night by its description or site category the sample cannot tell, so the night stays scored.
            if inc and not inc_other and not re.search(inc, title, re.I):
                dropped = True
            if not dropped:
                return False
    return True


def score_collector(path: Path, today: str) -> VenueReport:
    S = yaml.safe_load(path.read_text()) or {}
    cid = S.get("collector") or path.stem
    vr = VenueReport(cid, S.get("name", ""), str(S.get("checked_at", "")))
    events = [read_short(e) for e in S.get("events") or []]
    if not events:
        vr.status = "empty_sample"
        vr.warnings.append(S.get("notes", "sample has no events"))
        return vr
    L, meta = load_run(cid)
    if "error" in meta:
        vr.status = "no_output"
        vr.warnings.append(meta["error"])
        return vr
    vr.run_id, vr.fetched_at = meta["run_id"], meta["fetched_at"]
    cfgp = CONFIGS / f"{cid}.yaml"
    if cfgp.exists():
        vr.config_status = str((yaml.safe_load(cfgp.read_text()) or {}).get("status") or "")
    run_day = run_ny_date(vr.fetched_at)
    cutoff = max(today, run_day)
    try:
        lag = (datetime.fromisoformat(vr.checked_at.replace("Z", "+00:00")).date()
               - date.fromisoformat(run_day)).days
        vr.lag_days = lag
        if lag > STALE_RUN_DAYS:
            vr.warnings.append(f"scraper run is {lag} days older than the hand check; site edits since the run "
                               "show up as mismatches — rerun the collector")
        if lag < -STALE_RUN_DAYS:
            vr.warnings.append(f"hand check is {-lag} days older than the scraper run; refresh the sample")
    except ValueError:
        pass
    used: set = set()
    filters = config_filters(cid)
    wend = WINDOW_END.isoformat()
    for ev in events:
        night = str(ev.get("date"))[:10]
        if night < cutoff:
            vr.skipped_past += 1
            continue
        if night > wend or night < WINDOW_START.isoformat():
            vr.skipped_window += 1
            continue
        if ev.get("music") is False or excluded_by_config(ev, filters):
            vr.skipped_excluded.append(f"{night} {ev.get('event_name') or ev.get('title_raw')}")
            continue
        cands = L[L.date == night]
        starts = [norm_time(s) for s in (ev.get("starts") or [])] or [""]
        if "starts" in (ev.get("unsure") or []):
            starts = [starts[0]]     # unsure set times: one slot, matched by night and title
        for st in starts:
            idx = find_row(cands, ev, st, used)
            slot = {"date": night, "start": st, "room": ev.get("room"), "event_name": ev.get("event_name"),
                    "found": idx is not None, "results": []}
            if idx is not None:
                used.add(idx)
                slot["results"] = [r.__dict__ for r in compare(ev, st, L.loc[idx].to_dict())]
                slot["scraper_title"] = L.loc[idx].get("title_raw")
            vr.slots.append(slot)
    if not vr.slots and vr.skipped_past == 0:
        vr.status = "nothing_to_score"
        vr.warnings.append("no sampled event falls inside the scrape window or passes the config filters")
        return vr
    if not vr.slots:
        vr.status = "expired"
        vr.warnings.append("every sampled event has passed; refresh this sample")
        return vr
    for n in S.get("nights") or []:
        night, room = str(n.get("date"))[:10], n.get("room")
        if night < cutoff or night > wend:
            continue
        rows = L[L.date == night]
        if room and any(room_ok(room, r) for _, r in rows.iterrows()):
            rows = rows[[room_ok(room, r) for _, r in rows.iterrows()]]
        matched_titles = {norm_text(L.loc[i].get("title_raw")) for i in used if L.loc[i].get("date") == night}
        for idx, row in rows.iterrows():
            if idx not in used and norm_text(row.get("title_raw")) not in matched_titles:
                vr.extra_events.append({"date": night, "start": row.get("start_local"), "room": row.get("room"),
                                        "title": row.get("title_raw")})
    future = [str(e.get("date"))[:10] for e in events if today <= str(e.get("date"))[:10] <= wend]
    if future and min(future) > (date.fromisoformat(today) + timedelta(days=21)).isoformat():
        vr.warnings.append("sample events are far ahead; fine, but check it still reflects the page")
    if len(future) < len(events) and len(future) <= 1:
        vr.warnings.append(f"only {len(future)} sampled event(s) left in the future; refresh this sample soon")
    return vr


# ---------------------------------------------------------------- report
def fmt_val(v) -> str:
    if isinstance(v, dict):
        v = {k: x for k, x in v.items() if not empty(x)}
    s = json.dumps(v, ensure_ascii=False, default=str) if not isinstance(v, str) else v
    return (s[:90] + "…") if len(s) > 90 else s


def render(reports: list[VenueReport], today: str) -> str:
    out = [f"# Venue scraper check — {today}", ""]
    scored = [r for r in reports if r.status == "ok"]
    ok = sum(r.accuracy()[0] for r in scored)
    n = sum(r.accuracy()[1] for r in scored)
    slots = sum(r.counts()["slots"] for r in scored)
    found = sum(r.counts()["found"] for r in scored)
    out.append(f"{len(scored)} of {len(reports)} samples scored. Sampled shows found: {found}/{slots}. "
               f"Core fields correct: {ok}/{n}" + (f" ({ok / n:.0%})." if n else "."))
    out.append("Core fields: " + ", ".join(CORE) + ". Unsure sample values are not counted.")
    out += ["", "| collector | venue | shows found | core fields correct | core errors | extra shows | note |",
            "|---|---|---|---|---|---|---|"]
    for r in sorted(reports, key=lambda r: (r.status != "ok", r.accuracy()[0] / max(r.accuracy()[1], 1), r.name)):
        c = r.counts()
        a, b = r.accuracy()
        errs = sum(1 for s in r.slots for x in s["results"]
                   if x["field"] in CORE and x["outcome"] in ("mismatch", "missing", "extra"))
        errs += sum(1 for s in r.slots if not s["found"])
        note = r.status if r.status != "ok" else (f"run {r.lag_days}d older than check" if r.lag_days > 0 else "")
        if r.config_status not in ("", "accepted"):
            note = (note + "; " if note else "") + f"collector {r.config_status}"
        out.append(f"| {r.collector} | {r.name} | {c['found']}/{c['slots']} | {a}/{b} | {errs} | "
                   f"{len(r.extra_events)} | {note} |")
    out += ["", "## Errors by venue", ""]
    for r in reports:
        lines = []
        for s in r.slots:
            tag = f"{s['date']} {s['start'] or ''} {s['event_name'] or ''}".strip()
            if not s["found"]:
                lines.append(f"- {tag}: **show not in scraper output**")
                continue
            for x in s["results"]:
                if x["outcome"] in ("mismatch", "missing", "extra"):
                    lines.append(f"- {tag}: {x['field']} {x['outcome']} — page {fmt_val(x['truth'])!s} / "
                                 f"scraper {fmt_val(x['got'])!s}" + (f" ({x['note']})" if x["note"] else ""))
        for e in r.extra_events:
            lines.append(f"- {e['date']} {e['start'] or ''}: scraper show not on the page that night: {e['title']}")
        for w in r.warnings if r.status == "ok" else []:
            lines.append(f"- warning: {w}")
        if lines and r.skipped_excluded:
            lines.append(f"- not scored (the collector config drops these on purpose): {'; '.join(r.skipped_excluded)}")
        if lines:
            out += [f"### {r.name} ({r.collector})", *lines, ""]
    return "\n".join(out) + "\n"


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("collectors", nargs="*")
    ap.add_argument("--today", default=(datetime.now(timezone.utc) + NY_OFFSET).date().isoformat())
    ap.add_argument("--out", default=str(REPORTS))
    ap.add_argument("--fail-below", type=float, default=None,
                    help="exit 1 if any scored venue's core-field accuracy is below this share (e.g. 0.97)")
    a = ap.parse_args(argv)
    paths = sorted(SAMPLES.glob("v_*.yaml"))
    if a.collectors:
        paths = [p for p in paths if p.stem in a.collectors]
    reports = [score_collector(p, a.today) for p in paths]
    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    md = render(reports, a.today)
    (out / "latest.md").write_text(md)
    (out / "latest.json").write_text(json.dumps(
        [{**r.__dict__, "accuracy": r.accuracy()} for r in reports], indent=1, default=str))
    print(md)
    if a.fail_below is not None:
        bad = [r for r in reports if r.status == "ok" and r.accuracy()[1]
               and r.accuracy()[0] / r.accuracy()[1] < a.fail_below]
        if bad:
            print("Below threshold: " + ", ".join(f"{r.name} ({r.collector})" for r in bad), file=sys.stderr)
            return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
