"""Running orders in a listing's text (config `lineup_slots`): one act a line with its time —
'8:00pm - Seth Benjamin & the Philistines', '7:15 - 7:45 - kid vivid', '9pm Trash Romantics @trashromantics',
'8pm--Sift @ sift.band', '7pm Ritz (instagram.com/itsritzmusic)'. First used for Hart Bar, whose calendar gives the
doors as the event's time and the acts in the description. At least two acts, else nothing is claimed."""
from __future__ import annotations

import re

T = r"\d{1,2}(?::?\d{2})?(?!\d)\s*(?:[ap]\.?m\.?)?"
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
        em = re.search(rf"\bdoors\s*(?:open\s*)?(?:at|@|:|-)?\s*(midnight|{T})", ln, re.I)       # 'Doors at Midnight', also beside a price
        if em and doors is None and re.search(r"midnight|[ap]\.?m|\bat\b|@", em.group(0), re.I):
            d = minutes(re.sub("midnight", "12am", em.group(1), flags=re.I))
            doors = hhmm(d) if d is not None else None
            continue
        if re.search(r"\$|\bpresale\b|\badv|\bat (?:the )?doors?\b|/\s*\d+\s*doors?\b|\bday of\b", ln, re.I):      # a price line, never a time
            continue
        if DOORS_RX.search(ln):
            ln = re.sub(r"\bmidnight\b", "12am", ln, flags=re.I)
            m = re.search(T, ln, re.I)
            if m and doors is None and not re.search(r"\$", ln[:m.start()]):
                d = minutes(m.group(0))
                doors = hhmm(d) if d is not None else None
            continue
        m = SLOT_RX.match(ln)
        if not m:
            continue
        mins, act = minutes(m.group("t")), re.sub(r"^(?:live|dj)\s+set\s+by\s+", "", m.group("act").strip(), flags=re.I)
        if mins is not None and prev is not None and mins < min(prev, 360) and not re.search(r"[ap]\.?m", m.group("t"), re.I):
            mins += 720                       # a bare '1:15' after '11:15' is past midnight
        prev = mins if mins is not None else prev
        h = HANDLE_RX.search(act)
        name = act[:h.start()] if h else act
        name = re.sub(r"\((?:[^)]*)\)?\s*$", "", name).strip(" -–—:;,.*(")
        if mins is not None and re.search(r"\b(?:performance|set) by\b", act, re.I) and (first is None or mins < first):
            first = mins                      # a timed set that isn't an act line still starts the night
        if mins is None or not name or len(name) > 45 or len(name.split()) > 7 or NOT_ACT.search(name) or NOT_ACT.search(act):
            continue
        if first is None or mins < first:
            first = mins
        if name.lower() in [a["name"].lower() for a in acts]:
            continue
        acts.append({"name": name, "name_basis": "running_order",
                     **({"links": {"instagram": "https://www.instagram.com/" + (h.group(1) or h.group(2)).strip(".") + "/"}} if h else {})})
    if len(acts) < 2:
        return [], (hhmm(first) if first is not None else None), doors
    return acts, hhmm(first), doors


def named_block(lines: list[str], title: str | None) -> list[dict]:
    """Acts listed one a line without times: after 'Sounds by:' / 'Music by:' / 'Live Music Featuring:'; or lines that
    carry an @handle ('Paint Horse: @paint.horse', 'Golder @golder_nyc') with any bare name between them; or a block that
    repeats the title's act and goes on ('Old Table', 'Hoca', 'Christ Devil'). At least two, else nothing."""
    L = [re.sub(r"[\s\xa0]+", " ", x).strip() for x in lines]
    L = [x for x in L if x]

    def act(x):
        h = HANDLE_RX.search(x)
        n = re.sub(r"\([^)]*\)?\s*$", "", x[:h.start()] if h else x).strip(" -–—:;,.*(!")
        n = re.sub(r"^[^\w\"“'(]+", "", n)      # a leading emoji
        if not n or len(n) > 40 or len(n.split()) > 6 or re.search(r"\d{1,2}\s*(?::\d\d|[ap]m)|\$|https?:|[?]|\.\s", x) or NOT_ACT.search(n) or not re.search(r"\w", n):
            return None
        return {"name": n, "name_basis": "lineup_block",
                **({"links": {"instagram": "https://www.instagram.com/" + (h.group(1) or h.group(2)).strip(".") + "/"}} if h else {})}

    def block(start):
        out = []
        for x in L[start:]:
            a = act(x)
            if not a:
                break
            if a["name"].lower() not in [o["name"].lower() for o in out]:
                out.append(a)
        return out if len(out) >= 2 else []
    for i, x in enumerate(L):
        if re.fullmatch(r"(?:sounds|music)\s+by\s*:?|(?:live music\s+)?featuring\s*:?", x, re.I):
            got = block(i + 1)
            if got:
                return got
    hs = [i for i, x in enumerate(L) if HANDLE_RX.search(x) and act(x)]
    if len(hs) >= 2:
        got = [act(x) for x in L[hs[0]:hs[-1] + 1]]
        if all(got):
            return got
    t = (title or "").strip().lower()
    if t and L and re.match(re.escape(t) + r"\s+(?:is\s+)?spinning\b", L[0], re.I):       # 'Ethical Drift spinning 10-3AM': the title is the act
        return [{"name": title.strip(), "name_basis": "lineup_block"}]
    for i, x in enumerate(L):
        if i and t and x.lower() == t:
            got = block(i)
            if len(got) >= 3:
                return got
    return []


def text_price(lines: list[str]) -> str | None:
    """Prices written without a dollar sign ('10 presale / 15 at the door', '10 dollars') or as 'Donation'."""
    for ln in lines:
        ln = ln.strip()
        if re.fullmatch(r"(?:suggested\s+)?donation", ln, re.I):
            return ln
        if re.fullmatch(r"\d{1,3}\s*dollars?", ln, re.I):
            return "$" + re.match(r"\d+", ln).group(0)
        if re.fullmatch(r"\d{1,3}\s*(?:presale|adv(?:ance)?)\s*/?\s*\d{1,3}\s*(?:at\s+(?:the\s+)?)?doors?", ln, re.I):
            return re.sub(r"\d+", lambda m: "$" + m.group(0), ln)
    return None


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
