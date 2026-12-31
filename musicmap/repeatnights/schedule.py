"""Repeat music nights: standing schedules a venue states on its own page, expanded to dated nights.

One row of data/repeatnights/schedules.csv is one slot: a venue, the weekdays (and which weeks of the month) it
runs, a start time, and the evidence (page, quote, date seen). See docs/repeatnights/README.md.

The rules, in the order they are applied:
  RN1  Music only: kind must be live, jam, session or dj. open_mic and singalong are kept in the file but not
       published unless config/repeatnights.json lists the kind (Waverly decides).
  RN2  Trusted source: source_kind venue_site with page_is_venue = yes (the venue's own page, checked to be
       the right venue: name and address on the page, domain not redirected or parked). Other source kinds
       are kept for reference and never published.
  RN3  Fresh evidence: a night is published only if it falls within `max_age_days` (60) of `last_confirmed`,
       or of the most recent page check that still found the quote (data/repeatnights/checks.csv).
  RN4  Exact schedule: weekday and start time stated on the page. `weeks = unclear` or a blank start is not
       published.
  RN5  Season and exceptions: nights before starts_on, after ends_on, or inside an `off` period are dropped.
  RN6  Named show wins: if any listing we already publish is at the same venue on the same date and starts
       within `named_window_min` (120) minutes of the slot, the repeat night is hidden for that date.
  RN7  One per slot: two schedule rows that produce the same venue, date and start time collapse to one.
  RN9  Venue calendar wins: if we already publish dated listings at the venue on most of the slot's nights (at
       least half of the slot's dates up to the venue's last listed date have a listing), we take that calendar to
       be complete, and a repeat night on a covered date with no named show inside the window is hidden (The
       Django, 2027-01-05). Where our listings are sparse (11th St. Bar, Nublu's 7 pm room) the slot stays.
  RN10 Holidays: no projected night on Dec 24, Dec 25, Dec 31 or Jan 1 (config "holidays"); venues change
       hours and programs then (Roxy Bar and The Club Room calendars, 2026-12-31). Dated listings cover those.
  RN11 Labels (Waverly 2026-12-31): every night this process lets through carries the label `repeat_night`; piano
       sing-alongs, open mics, jams and trad sessions also carry `singalong_openmic_jam`, so the app or a filter
       can show or hide them separately. config "extra_kinds" lets open_mic and singalong through (RN1).
  RN8  DJ nights are marked dj; how they show follows the DJ rule (Venue App project), not this module.
"""
from __future__ import annotations

import csv
import hashlib
import json
from dataclasses import dataclass, field
from datetime import date, datetime, timedelta
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SCHEDULES = ROOT / "data/repeatnights/schedules.csv"
CONFIG = ROOT / "config/repeatnights.json"
DAYS = ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"]
PUBLISH_KINDS = {"live", "jam", "session", "dj"}
PARTICIPATORY = {"jam", "session", "open_mic", "singalong"}
LABEL_REPEAT = "repeat_night"
LABEL_PARTICIPATORY = "singalong_openmic_jam"


def labels(kind: str) -> list[str]:
    return [LABEL_REPEAT] + ([LABEL_PARTICIPATORY] if kind in PARTICIPATORY else [])
ORD = {"1st": 1, "2nd": 2, "3rd": 3, "4th": 4, "5th": 5}


def load_config() -> dict:
    cfg = {"max_age_days": 60, "named_window_min": 120, "extra_kinds": [], "window": None,
           "holidays": ["12-24", "12-25", "12-31", "01-01"]}
    if CONFIG.exists():
        cfg.update(json.loads(CONFIG.read_text()))
    return cfg


@dataclass
class Slot:
    row: dict
    problems: list[str] = field(default_factory=list)

    def __getattr__(self, k):
        try:
            return self.row[k]
        except KeyError as e:
            raise AttributeError(k) from e

    @property
    def slot_id(self) -> str:
        key = "|".join([self.row["venue_id"] or self.row["venue_name"], self.row["days"], self.row["weeks"],
                        self.row["start"], self.row["kind"]])
        return "rn_" + hashlib.sha1(key.encode()).hexdigest()[:10]


def read(path: Path = SCHEDULES) -> list[Slot]:
    with open(path, newline="") as f:
        return [Slot({k: (v or "").strip() for k, v in r.items()}) for r in csv.DictReader(f)]


def check(s: Slot, cfg: dict) -> list[str]:
    """Reasons this slot can't be published (empty = publishable)."""
    p = []
    kinds = PUBLISH_KINDS | set(cfg.get("extra_kinds", []))
    if s.kind not in kinds:
        p.append(f"RN1 kind {s.kind or 'blank'}")
    if s.row.get("source_kind", "venue_site") != "venue_site":
        p.append(f"RN2 source {s.row.get('source_kind')}")
    if s.page_is_venue != "yes":
        p.append(f"RN2 page_is_venue {s.page_is_venue or 'blank'}")
    if not s.venue_id:
        p.append("no venue_id (venue not in our data)")
    days = [d for d in s.days.split(";") if d]
    if not days or any(d not in DAYS for d in days):
        p.append(f"RN4 days {s.days or 'blank'}")
    if s.weeks in ("", "unclear"):
        p.append("RN4 weeks unclear")
    if not s.start:
        p.append("RN4 no start time")
    if not s.row.get("last_confirmed"):
        p.append("RN3 no last_confirmed")
    if s.row.get("status", "active") != "active":
        p.append(f"status {s.row.get('status')}")
    return p


def _week_ok(d: date, weeks: str) -> bool:
    if weeks == "all":
        return True
    n = (d.day - 1) // 7 + 1
    last = (d + timedelta(days=7)).month != d.month
    for w in weeks.split(";"):
        if w == "last" and last:
            return True
        if ORD.get(w) == n:
            return True
    return False


def _off(d: date, off: str) -> bool:
    """off: 'YYYY-MM-DD' or 'YYYY-MM-DD..YYYY-MM-DD', several joined by ';'."""
    for part in filter(None, (x.strip() for x in off.split(";"))):
        a, _, b = part.partition("..")
        try:
            lo, hi = date.fromisoformat(a), date.fromisoformat(b or a)
        except ValueError:
            continue
        if lo <= d <= hi:
            return True
    return False


def expand(s: Slot, start: date, end: date, cfg: dict, confirmed: date | None = None) -> list[dict]:
    """Dated nights for one publishable slot (RN3-RN5)."""
    days = {DAYS.index(d) for d in s.days.split(";") if d}
    seen = confirmed or date.fromisoformat(s.last_confirmed)
    horizon = seen + timedelta(days=cfg["max_age_days"])
    lo = max(start, date.fromisoformat(s.starts_on)) if s.row.get("starts_on") else start
    hi = min(end, date.fromisoformat(s.ends_on)) if s.row.get("ends_on") else end
    hi = min(hi, horizon)
    out, d = [], lo
    while d <= hi:
        if (d.weekday() in days and _week_ok(d, s.weeks) and not _off(d, s.row.get("off", ""))
                and d.strftime("%m-%d") not in cfg.get("holidays", [])):
            # a start after midnight belongs to the night before (data contract); keep the date as the night
            out.append({
                "id": f"{s.slot_id}_{d.isoformat()}", "slot_id": s.slot_id, "v": s.venue_id,
                "venue_name": s.venue_name, "date": d.isoformat(), "start": s.start, "end": s.row.get("end", ""),
                "title": s.title, "act": s.row.get("act", ""), "genre": s.genre, "kind": s.kind,
                "price": s.row.get("price", ""), "source_url": s.source_url,
                "last_confirmed": seen.isoformat(), "labels": ";".join(labels(s.kind)),
            })
        d += timedelta(days=1)
    return out


def _mins(hhmm: str) -> int:
    h, m = hhmm[:5].split(":")
    v = int(h) * 60 + int(m)
    return v + 24 * 60 if v < 5 * 60 else v  # 1 am belongs to the night before


def dedupe(nights: list[dict], named: list[dict], window_min: int) -> tuple[list[dict], list[dict]]:
    """RN6 and RN7. named: published listings with v, date, startAt. Returns (kept, hidden with reason)."""
    by_vd: dict[tuple, list[tuple[int, str]]] = {}
    for e in named:
        if e.get("startAt") and "T" in e["startAt"]:
            t = e["startAt"].split("T")[1][:5]
            # data contract: a set after midnight keeps the night's date (2027-01-02T00:15 = late on Jan 2)
            by_vd.setdefault((e["v"], e["date"]), []).append((_mins(t), e["id"]))
    horizon: dict[str, str] = {}
    for (v, d) in by_vd:
        horizon[v] = max(horizon.get(v, d), d)
    by_slot: dict[str, list[str]] = {}
    for n in nights:
        by_slot.setdefault(n["slot_id"], []).append(n["date"])
    dense = set()
    for sid, ds in by_slot.items():
        v = next(n["v"] for n in nights if n["slot_id"] == sid)
        covered = [d for d in ds if d <= horizon.get(v, "")]
        if covered and sum(1 for d in covered if (v, d) in by_vd) / len(covered) >= 0.5:
            dense.add(sid)
    kept, hidden, seen = [], [], set()
    for n in sorted(nights, key=lambda n: (n["v"], n["date"], n["start"])):
        key = (n["v"], n["date"], n["start"])
        if key in seen:
            hidden.append({**n, "hidden": "RN7 same venue, date and start"})
            continue
        seen.add(key)
        hits = [eid for t, eid in by_vd.get((n["v"], n["date"]), []) if abs(t - _mins(n["start"])) <= window_min]
        if hits:
            hidden.append({**n, "hidden": "RN6 named show " + hits[0]})
        elif n["slot_id"] in dense and n["date"] <= horizon.get(n["v"], ""):
            hidden.append({**n, "hidden": "RN9 venue calendar covers this date"})
        else:
            kept.append(n)
    return kept, hidden


def build(start: date, end: date, named: list[dict], cfg: dict | None = None,
          path: Path = SCHEDULES) -> dict:
    cfg = cfg or load_config()
    slots = read(path)
    nights, held = [], []
    for s in slots:
        s.problems = check(s, cfg)
        if s.problems:
            held.append(s)
            continue
        nights += expand(s, start, end, cfg)
    kept, hidden = dedupe(nights, named, cfg["named_window_min"])
    return {"slots": slots, "held_slots": held, "nights": nights, "kept": kept, "hidden": hidden}


def to_app_event(n: dict) -> dict:
    """The shape of an app.json event, marked repeat so the app can show it differently."""
    t = datetime.strptime(n["start"], "%H:%M")
    time = t.strftime("%I:%M %p").lstrip("0")
    d = date.fromisoformat(n["date"])
    day = d.strftime("%a %b ") + str(d.day)
    name = n["title"]
    return {
        "id": "e_" + n["id"], "v": n["v"], "date": n["date"], "startAt": f"{n['date']}T{n['start']}",
        "performers": [n["act"]] if n["act"] else [], "pids": [None] if n["act"] else [], "soldOut": False,
        "labels": n["labels"].split(";"),
        "repeat": {"slot": n["slot_id"], "kind": n["kind"], "confirmed": n["last_confirmed"], "source": n["source_url"]},
        "show": {"name": name, "performers": n["act"] or None, "card": name, "cardTime": time, "day": day,
                 "time": time, "when": f"{day} \u00b7 {time}", "price": n["price"] or None,
                 "link": {"href": n["source_url"], "label": "venue"},
                 "label": f"{name} at {n['venue_name']}", "search": f"{n['venue_name']} {name} {n['act']}".lower()},
    }
