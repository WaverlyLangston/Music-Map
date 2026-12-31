"""Running orders in a listing's text (config `lineup_slots`): one act a line with its time —
'8:00pm - Seth Benjamin & the Philistines', '7:15 - 7:45 - kid vivid', '9pm Trash Romantics @trashromantics',
'8pm--Sift @ sift.band', '7pm Ritz (instagram.com/itsritzmusic)'. First used for Hart Bar, whose calendar gives the
doors as the event's time and the acts in the description. At least two acts, else nothing is claimed."""
from __future__ import annotations

import re

T = r"\d{1,2}(?::?\d{2})?\s*(?:[ap]\.?m\.?)?"
SLOT_RX = re.compile(rf"^\s*(?P<t>{T})(?:\s*[-–—]\s*(?P<t2>{T})(?=\s*[-–—:]|\s+\D))?\s*(?:[-–—:]+\s*)?(?P<act>\D.*)$", re.I)
DOORS_RX = re.compile(r"\bdoors?\b", re.I)
NOT_ACT = re.compile(r"\b(?:doors?|pending|tb[ad]|tba|will update|closing|intermission|change ?over|soundcheck|music starts?|"
                     r"show(?:time)?s? starts?|starts? at|until|till|adv(?:ance)?|(?:performance|set|hosted|sounds) by|presale|day of show|at the door|cover|"
                     r"donation|dollars?|tickets?|years?|bday)\b|\$|https?://\S+$|^(?:in|at|to|of|and|for|with|on)\b", re.I)
HANDLE_RX = re.compile(r"\(?\s*(?:https?://)?(?:www\.)?instagram\.com/\s*([\w.]+)/?\s*\)?|\(?\s*@\s?([\w.]+)\s*\)?", re.I)


def minutes(t: str) -> int | None:
    """Clock text -> minutes after noon of the night; a bare hour is an evening one; 12-5 am belong to the same night."""
    m = re.fullmatch(r"(\d{1,2}?)(?::?(\d{2}))?\s*(?:([ap])\.?m\.?)?", t.strip(), re.I)
    if not m:
        return None
    h, mi, ap = int(m.group(1)), int(m.group(2) or 0), (m.group(3) or "").lower()
    if not 1 <= h <= 12 or mi > 59:
        return None
    if ap == "a":
        return (h % 12) * 60 + mi + 720
    if h == 12:
        return mi + (0 if ap == "p" else 720)
    return h * 60 + mi


def hhmm(mins: int) -> str:
    return f"{((mins // 60) + 12) % 24:02d}:{mins % 60:02d}"


def timed_lineup(lines: list[str]) -> tuple[list[dict], str | None, str | None]:
    """-> (acts in the listed order, first act's 'HH:MM', doors 'HH:MM')."""
    acts, first, doors, prev = [], None, None, None
    for ln in lines:
        ln = re.sub(r"[\s\xa0]+", " ", ln).strip()
        if DOORS_RX.search(ln):
            m = re.search(T, ln, re.I)
            if m and doors is None and not re.search(r"\$", ln[:m.start()]):
                d = minutes(m.group(0))
                doors = hhmm(d) if d is not None else None
            continue
        m = SLOT_RX.match(ln)
        if not m:
            continue
        mins, act = minutes(m.group("t")), m.group("act").strip()
        if mins is not None and prev is not None and mins < min(prev, 360) and not re.search(r"[ap]\.?m", m.group("t"), re.I):
            mins += 720                       # a bare '1:15' after '11:15' is past midnight
        prev = mins if mins is not None else prev
        h = HANDLE_RX.search(act)
        name = act[:h.start()] if h else act
        name = re.sub(r"\((?:[^)]*)\)?\s*$", "", name).strip(" -–—:;,.*(")
        if mins is None or not name or len(name) > 45 or len(name.split()) > 7 or NOT_ACT.search(name) or NOT_ACT.search(act):
            continue
        if first is None or mins < first:
            first = mins
        if name.lower() in [a["name"].lower() for a in acts]:
            continue
        acts.append({"name": name, "name_basis": "running_order",
                     **({"links": {"instagram": "https://www.instagram.com/" + (h.group(1) or h.group(2)).strip(".") + "/"}} if h else {})})
    if len(acts) < 2:
        return [], None, doors
    return acts, hhmm(first), doors


def bill(acts: list[dict], title: str | None) -> list[dict]:
    """Acts the title names lead, in the title's order; nothing is claimed about the others (a running order usually
    ends with the headliner, but not always)."""
    def at(a):
        m = re.search(r"(?<!\w)" + re.escape(a["name"]) + r"(?!\w)", title or "", re.I)
        return m.start() if m else -1
    named = sorted((a for a in acts if at(a) >= 0), key=at)
    rest = [a for a in acts if at(a) < 0]
    if not named:
        return [{**a, "role": "unknown"} for a in acts]
    return [{**a, "role": "headliner" if i == 0 else "support"} for i, a in enumerate(named)] + \
        [{**a, "role": "support"} for a in rest]
