"""Rules for events whose title or performers are missing (docs/rules.md ES10-ES13).

  ES10  no confident event name, everything else confident and seen repeatedly -> the performers are the name
  ES11  the wording is only genre terms (config/genres.csv) -> a music event named by its genre
  ES12  no confident performer -> an act read from the title, accepted only when it is in our performer records
  ES12c the venue titles its shows with the act's name -> a title that is nothing but names gives the performers
  ES13  group sizes ("Trio", "Quartet") are kept; the same leader at the same room and time with two sizes is listed
        for review, never merged across different times

Whatever is left goes to data/eventdisplay/review/title_review.csv. Answers are read from data/curated/title_acts.csv.
"""
from __future__ import annotations

import csv
import functools
import glob
import html
import json
import re
from pathlib import Path

import pandas as pd

from .text import clean_venue, fold, key

ROOT = Path(__file__).resolve().parents[2]
SIZES = "duo|trio|quartet|quintet|sextet|septet|octet|nonet"
GROUP_RX = re.compile(rf"\s+(?:{SIZES}|(?:organ|string|piano|jazz|acoustic|latin|electric)\s+(?:{SIZES})|band|big band|"
                      r"orchestra|ensemble|group|collective)$", re.I)
ACT_WORD_RX = re.compile(rf"\b(?:{SIZES}|band|big band|orchestra|ensemble|collective|duo)\b", re.I)


def _norm(s: str) -> str:
    s = fold(html.unescape(str(s))).lower().replace("’", "'").replace("‘", "'")
    return re.sub(r"\s+", " ", s).strip()


# ---------------------------------------------------------------- genres ----
@functools.lru_cache(maxsize=1)
def genres():
    """(regex over every genre name and alias, longest first; set of terms that are also ordinary words)."""
    terms, plain = {}, set()
    with open(ROOT / "config/genres.csv", encoding="utf-8") as f:
        for r in csv.DictReader(f):
            names = [r["genre"], *[a for a in (r["aliases"] or "").split("|") if a.strip()]]
            for n in names:
                terms[_norm(n)] = r["genre"]
            if r["also_ordinary_word"] == "yes":
                plain.add(_norm(r["genre"]))
    rx = re.compile(r"(?<![\w'&])(?:" + "|".join(re.escape(t) for t in sorted(terms, key=len, reverse=True)) + r")(?![\w'])")
    return rx, plain, terms


# words that may surround genre terms without naming anything else
FILLER_RX = re.compile(
    r"\b(?:live|music|nights?|evenings?|afternoons?|band|bands|the|a|an|of|and|with|in|to|from|by|best|great|good|all|"
    r"every|weekly|monthly|series|session|sessions|show|concert|classics|hits|sounds?|songs?|tunes|early|late|tonight|dj's|djs?|nites?|"
    r"mondays?|tuesdays?|wednesdays?|thursdays?|fridays?|saturdays?|sundays?|y2k|\d{2,4}'?s|vol|volume|\d+)\b")
# wording that shows the plain word is meant as music ("Rock Night", "House Music")
MUSIC_CUE_RX = re.compile(r"\b(?:live|music|nites?|nights?|band|bands|concert|classics|hits|sessions?|show|\d{2,4}'?s)\b")


def genre_reading(title: str | None, venues=()) -> dict:
    """{'fit': 'full' | 'part' | 'none', 'genres': [...]}; full = nothing but genre terms and filler words."""
    if not isinstance(title, str) or not title.strip():
        return {"fit": "none", "genres": []}
    rx, plain, terms = genres()
    t = _norm(strip_venue(title, venues))
    found = rx.findall(t)
    if not found:
        return {"fit": "none", "genres": []}
    gs = list(dict.fromkeys(terms[x] for x in found))
    rest = re.sub(r"[\W_]+", " ", FILLER_RX.sub(" ", rx.sub(" ", t))).strip()
    only_plain = len(gs) == 1 and all(x in plain for x in found)
    full = not rest and (not only_plain or bool(MUSIC_CUE_RX.search(rx.sub(" ", t))))
    return {"fit": "full" if full else "part", "genres": gs}


@functools.lru_cache(maxsize=1)
def composers() -> set[str]:
    with open(ROOT / "config/composers.csv", encoding="utf-8") as f:
        return {_norm(r["surname"]) for r in csv.DictReader(f)}


def only_composers(name: str | None) -> bool:
    """"Elgar & Britten", "Copland, Mozart": the music played, not the people playing it. One surname alone is not enough."""
    parts = [_norm(x) for x in re.split(r"\s*(?:,|&|\+|/|\band\b)\s*", str(name or "")) if x.strip()]
    return len(parts) >= 2 and all(p in composers() for p in parts)


NOT_A_NAME_RX = re.compile(r"\b(?:conducts|performs?|plays|plays and sings)\s+\S|^(?:the )?music of\b", re.I)


def not_an_act(name: str) -> str | None:
    """Why a listed "performer" is not the name of an act, else None."""
    if genre_reading(name)["fit"] == "full":
        return "genre words"
    if only_composers(name):
        return "composers"
    if NOT_A_NAME_RX.search(name):
        return "describes what is played"
    return None


@functools.lru_cache(maxsize=1)
def series_names() -> dict[str, dict]:
    """config/series_names.csv: showcase series and presenters that listing sites give as if they were the artist (ES21)."""
    f = ROOT / "config/series_names.csv"
    if not f.exists():
        return {}
    with open(f, encoding="utf-8") as fh:
        return {key(r["series"]): r for r in csv.DictReader(fh)}


def series_of(titles) -> dict | None:
    """The series a title starts with, if any."""
    return next((r for t in titles if isinstance(t, str) for k, r in series_names().items() if key(t).startswith(k)), None)


def act_after_series(title: str, venues=()) -> str | None:
    """"Winter Jazzfest: Skylar Tang" -> Skylar Tang; only when what follows is one plain name."""
    if not series_of([title]) or not re.search(r":\s", title):
        return None
    names = bare_title(re.split(r":\s+", title, maxsplit=1)[1], venues)
    return names[0] if len(names) == 1 else None


def is_series_billing(name: str, titles) -> bool:
    """"Breaking Sound NYC at Sanger Hall 01/10", or "Breaking" read off its flyer: the series, not an act. A cut-off piece of
    the name counts only when a title of the same show starts with the series."""
    k = key(name)
    if any(k.startswith(s) for s in series_names()):
        return True
    r = series_of(titles)
    return bool(r and len(k) >= 5 and key(r["series"]).startswith(k))


# ---------------------------------------------------------- title cleaning ----
EMOJI_RX = re.compile("[\U0001F000-\U0001FAFF\u2600-\u27BF\uFE0F]")
NOTE_RX = re.compile(r"\((?:[^)]*\b(?:front ?room|free|notaflof|every|sold out|live|album|release|set|show|phish|after-?party|"
                     r"doors|early|late|residency)\b[^)]*)\)|\[(?:live|free)[^\]]*\]|#\s*\d*(?:/\d+)?\s*$", re.I)


def strip_venue(title: str, venues=()) -> str:
    """The title without the venue's own name ("... at BMK", "Cautious Clay At Blue Note")."""
    t = str(title)
    names = set()
    for v in venues or ():
        c = clean_venue(v) if isinstance(v, str) else None
        if not c:
            continue
        names.add(c)
        names.add(re.sub(r"\s+(?:jazz club|club|nyc|new york|brooklyn|bar|lounge|theat(?:er|re)|music hall)$", "", c, flags=re.I))
        initials = "".join(w[0] for w in re.findall(r"[A-Za-z]+", c))
        if len(initials) >= 3:
            names.add(initials.upper())
    for n in sorted((n for n in names if len(n) >= 3), key=len, reverse=True):
        rx = re.escape(n)
        cased = 0 if n.isupper() else re.I
        t2 = re.sub(rf"(?:\s*[-–—|@:]\s*|\s+(?:live\s+)?(?:at|@)\s+(?:the\s+)?){rx}(?:\s+(?:nyc|brooklyn|new york))?\W*$", "", t, flags=cased)
        t2 = re.sub(rf"^(?:the\s+)?{rx}\s*(?:presents?\s*:?|[-–—|:])\s*", "", t2, flags=cased)
        if t2.strip():
            t = t2
    return t.strip()


# the title itself says there is no single named act
NO_ACT_RX = re.compile(
    r"\b(?:open[ -]?mic|studio recital|open recital|composition concert|competition|faculty in concert|winter recital|"
    r"choral concert|student|adult program|school of rock|artists? showcase|inclusion concert|free tues|awards? ceremony|"
    r"interactive concert|breaking sound|jam session|screening|listening (?:experience|party)|sing-?along|come & sing|"
    r"in the heights|on piano in)\b|^\W*tba\b|\bfest(?:ival)?\W*$", re.I)
PRESENTS_RX = re.compile(r"^.{2,60}?\bpresents?\b\s*:?\s*(?:singer/songwriter\s+)?", re.I)
FEATURED_RX = re.compile(r"^(?:featured artist[^:]*|birthday bash|bluesday|gathernyc|.*\bseries|.*\bsundays?|.*\bsessions?|"
                         r".*\bsounds\b[^:]*|.*\bjazz)\s*:\s*", re.I)
TAIL_RX = re.compile(
    r"\s*(?:[-–—|:]\s*)?(?:\blive(?: in (?:nyc|concert|new york))?|\bin concert|\bapap showcase|\bmonthly residency|\bresidency|"
    r"\bbirthday (?:concert|jam|bash)|\b(?:album|lp|ep|record) (?:launch|release)\b.*|"
    r"\+\s*more|& more|and more|\bsolo piano concert season|\bfull venue takeover|!+)\W*$", re.I)
HONOR_RX = re.compile(r"\b(?:music of|tribute to|celebrating|celebration of|songs of|remembering|salute to|"
                      r"memorial concert|works of|honou?ring)\b", re.I)
# leftovers of a split title that name nobody
PIECE_RX = re.compile(r"^(?:more|music|live in .*|vol\.? .*|.*\b(?:season|showcase|festival|celebration|hall of fame|practice|"
                      r"instruction by .*)|(?:cello|viola|violin|piano|composer|bass|drums|guitar|voice)(?: (?:&|and) .*)?|big band|"
                      r"wednesdays at one|young people's concert|brand new day|\d+/\d+)$", re.I)
SPLIT_RX = re.compile(r"\s*(?:•|\||//|,|\s\+\s|\sw/\s|\swith\s|\sft\.?\s|\sfeat\.?\s|\sfeaturing\s|\s[-–—]\s)\s*", re.I)


def title_acts(title: str | None, venues=()) -> dict:
    """Names in a title that may be the act: {'suspect': 'likely'|'possible'|'no', 'acts': [...], 'why': str}."""
    if not isinstance(title, str) or not title.strip():
        return {"suspect": "no", "acts": [], "why": "no title"}
    t = NOTE_RX.sub(" ", EMOJI_RX.sub(" ", html.unescape(title)))
    t = re.sub(r"\(\s*\)", " ", t)
    t = re.sub(r"\s+", " ", strip_venue(t, venues)).strip(" -–—|:")
    if NO_ACT_RX.search(t):
        return {"suspect": "no", "acts": [], "why": "the title names a kind of event, not an act"}
    why = ""
    t2 = PRESENTS_RX.sub("", t)
    if t2 != t and t2.strip():
        t, why = t2, "after 'presents'"
    t2 = FEATURED_RX.sub("", t)
    if t2 != t and t2.strip():
        t, why = t2, "after a series name"
    pieces = []
    if re.search(r":\s", t):
        left, right = re.split(r":\s+", t, maxsplit=1)
        pieces = [left]                         # "Walter Blanding Quartet: Moonlight Melodies"
        if PIECE_RX.match(left.strip()) or NO_ACT_RX.search(left) or re.search(r"\blive\W*$", right, re.I):
            pieces = [right]                    # "Dance Practice: Caín Lima, ...", "Where Worlds Collide: A & B LIVE"
        why = why or "before a colon"
    else:
        pieces = [t]
    acts = []
    for p in pieces:
        m = re.match(r"(.+?)\s+(?:conducts|performs?|plays(?: and sings)?)\s+\S", p, re.I)
        if m:
            p, why = m.group(1), "before 'plays' / 'performs'"
        if HONOR_RX.search(p):
            continue                            # the person named is being honoured, not playing
        for x in SPLIT_RX.split(p):
            while True:
                y = TAIL_RX.sub("", x).strip(" -–—|:,")
                if y == x or not y:
                    break
                x = y
            x = re.sub(r"^(?:and|with)\s+", "", x.strip(), flags=re.I)
            if len(key(x)) >= 3 and not PIECE_RX.match(x) and not GROUP_RX.fullmatch(" " + x) and not not_an_act(x) and not HONOR_RX.search(x):
                acts.append(x)
                if re.search(r"\s(?:&|and)\s", x) and not re.search(r"\s(?:&|and)\s+(?:the|his|her|their|friends|band)\b", x, re.I):
                    two = [y.strip() for y in re.split(r"\s(?:&|and)\s", x)]
                    if all(len(y.split()) >= 2 for y in two):
                        acts += two
    acts = list(dict.fromkeys(acts))
    if not acts:
        return {"suspect": "no", "acts": [], "why": "no name left after cleaning"}
    lead = acts[0]
    words = re.findall(r"[^\W\d_][\w.'’\-]*", re.sub(r"[\"“”]", "", lead))
    person = 2 <= len(words) <= 4 and all(w[0].isupper() for w in words)
    if ACT_WORD_RX.search(lead) or why or person or (len(words) <= 5 and lead == strip_venue(title, venues)):
        return {"suspect": "likely", "acts": acts, "why": why or ("band word" if ACT_WORD_RX.search(lead) else "the title is a name")}
    return {"suspect": "possible", "acts": acts, "why": "wording left after cleaning"}


# --------------------------------------------------------- known performers ----
@functools.lru_cache(maxsize=1)
def known_performers() -> dict[str, dict]:
    """Folded name -> {id, name, level}: our confirmed performers (every window), plus link-ledger names that are at least
    'very likely' (rule F3). This is the list that will be authoritative for performer details."""
    out: dict[str, dict] = {}

    def add(name, pid, level):
        k = key(name)
        if len(k) >= 3 and k not in out:
            out[k] = {"id": pid, "name": name, "level": level}
    for f in sorted(glob.glob(str(ROOT / "data/performers/confirmed/*/performers.parquet")), reverse=True):
        for r in pd.read_parquet(f, columns=["performer_id", "display_name"]).itertuples():
            add(r.display_name, r.performer_id, "confirmed")
        n = Path(f).with_name("performer_names.parquet")
        if n.exists():
            for r in pd.read_parquet(n, columns=["performer_id", "name"]).itertuples():
                add(r.name, r.performer_id, "confirmed")
    led = ROOT / "data/performers/ledger/entities.parquet"
    if led.exists():
        e = pd.read_parquet(led)
        for r in e[e.confirmed | e.confidence_level.isin(["very likely", "highly certain"])].itertuples():
            for nm in r.names_seen:
                add(nm, r.performer_id, r.confidence_level)
    return out


def match_known(act: str) -> dict | None:
    """Exact name, or the leader of a named group ("Walter Blanding Quartet" -> Walter Blanding). The size is never dropped
    from what is shown; the leader only proves the act is real."""
    K = known_performers()
    hit = K.get(key(act)) or K.get(key(re.sub(r"^the\s+", "", act, flags=re.I)))
    if hit:
        return {**hit, "how": "same name"}
    core = GROUP_RX.sub("", act)
    if core != act and len(core.split()) >= 2 and key(core) in K:
        return {**K[key(core)], "how": "leader of the group"}
    return None


# -------------------------------------------------------- Waverly's answers ----
def series_key(title: str | None) -> str:
    """One key for every night of a run ("..., #2/7", "Day #2/2", "(Night 1)")."""
    return key(re.sub(r"[\s,]*(?:\(?(?:day|night)\s*#?\s*\d*(?:/\d+)?\)?|#\s*\d*(?:/\d+)?)\s*$", "", str(title or ""), flags=re.I)) or key(title)


@functools.lru_cache(maxsize=1)
def answers() -> dict[str, dict]:
    """data/curated/title_acts.csv: title -> decision (act | genre | hold) and the performers to show, '; ' separated."""
    f = ROOT / "data/curated/title_acts.csv"
    if not f.exists():
        return {}
    with open(f, encoding="utf-8") as fh:
        return {series_key(r["title"]) + ("@" + r["date"] if r.get("date") else ""): r for r in csv.DictReader(fh) if r.get("decision")}


def answer_for(titles, night: str | None = None) -> dict | None:
    """The answer for any of these titles; one given for this night only ("Breaking Sound NYC", a new bill each time) comes first."""
    ks = [series_key(t) for t in titles if isinstance(t, str) and t]
    return next((a for k in ks for a in [answers().get(f"{k}@{night}")] if a), None) or \
        next((a for k in ks for a in [answers().get(k)] if a), None)


# ------------------------------------------------------- performers as name ----
def clean_billing(name: str) -> str | None:
    n = re.sub(r"^(?:and |plus |with )?(?:very )?special guests?:?\s+(?=\w)", "", name.strip(), flags=re.I)
    return None if re.fullmatch(r"(?:and |& |\+ ?)?more!*|special guests?", n, re.I) else n


def times_seen(act: str, obs: pd.DataFrame, pf: pd.DataFrame, independent) -> int:
    """Independent sources that give this act for this event, in the lineup or in the title."""
    k = key(act)
    s = {r.source for r in pf.itertuples() if k and k in key(r.name_raw)}
    s |= {r.source for r in obs.itertuples() if k and k in key(r.title)}
    return len(independent(s))


# ----------------------------------------------------------- whole-set steps ----
SIZE_RX = re.compile(rf"((?:[^\s@:|(,]+\s+){{1,3}})((?:organ |string |piano )?)({SIZES})\b", re.I)


def _leader_size(title) -> tuple[str, str] | None:
    m = SIZE_RX.search(str(title or ""))
    return (key(m.group(1)), m.group(3).lower()) if m else None


def _same_venue(a: str, b: str) -> bool:
    a, b = key(a), key(b)
    return bool(a and b) and (a in b or b in a)


def group_sizes(obs: pd.DataFrame, ed: pd.DataFrame) -> pd.DataFrame:
    """ES13: same leader, same venue, same night, different group sizes."""
    disp = ed.set_index("event_id").displayable.to_dict()
    rows = []
    for r in obs.itertuples():
        x = _leader_size(r.title)
        if x and isinstance(r.date, str):
            t = r.start_local[11:16] if isinstance(r.start_local, str) else ""
            rows.append(dict(date=r.date, venue=clean_venue(r.venue_raw) or "", leader=x[0], size=x[1], time=t,
                             title=r.title, source=r.source, event_id=r.event_id))
    out = []
    R = pd.DataFrame(rows)
    if not len(R):
        return R
    for (d, ld), g in R.groupby(["date", "leader"]):
        g = g[[_same_venue(v, g.venue.iloc[0]) for v in g.venue]]
        if g["size"].nunique() < 2:
            continue
        own = g[g.source == "venue_site"]
        for r in g[~g["size"].isin(own["size"])].itertuples() if len(own) else g.itertuples():
            same = own[(own.time == r.time)] if r.time else own
            verdict = ("the venue's own site lists this time with another size: listing error" if len(same) and r.time else
                       "no time given; the venue's own site lists only the other size" if len(same) else
                       "different time: kept as its own show" if r.time else "undecided")
            out.append(dict(date=d, venue=r.venue, listed=r.title, time=r.time, source=r.source,
                            venue_site="; ".join(f"{a} {b}".strip() for a, b in own[["title", "time"]].itertuples(index=False)),
                            finding=verdict, event_id=r.event_id, on_map=disp.get(r.event_id, False)))
    return pd.DataFrame(out).drop_duplicates(["date", "venue", "listed", "time", "source"]) if out else pd.DataFrame()


def other_sets(ed: pd.DataFrame) -> list[tuple[int, int]]:
    """ES14: (row of a held set, row of the shown set it follows): the venue's own site lists the same show twice in a night
    and only one set had enough outside evidence. Same venue, night and title; the held one lacks only fit or performers."""
    ok, out = {}, []
    for r in ed[ed.displayable].itertuples():
        ok.setdefault((r.date, key(r.name or "")), []).append(r)
    for r in ed[~ed.displayable].itertuples():
        why = set(json.loads(r.not_displayable_reasons))
        if not why or why - {"missing:performers", "fit:borderline"} or "venue_site" not in r.sources or not isinstance(r.start, str):
            continue
        for o in ok.get((r.date, key(r.name or "")), []) if key(r.name or "") else []:
            if o.start != r.start and "venue_site" in o.sources and _same_venue(o.venue_name, r.venue_name):
                out.append((r.Index, o.Index))
                break
    return out


# shows whose players are not announced by name: open mics, open jams, student and studio recitals (ES18)
OPEN_STAGE_RX = re.compile(r"\bopen[- ]?(?:mic|mike|jam|stage)s?\b|\brecitals?\b", re.I)


def _start_order(s) -> int:
    """'7:30 pm' -> minutes; no time last."""
    m = re.match(r"(\d{1,2})(?::(\d\d))?\s*([ap])m", str(s))
    return (int(m[1]) % 12 + (12 if m[3] == "p" else 0)) * 60 + int(m[2] or 0) if m else 9999


def hold_duplicates(ed: pd.DataFrame) -> dict[str, str]:
    """Events let in by ES10-ES12 and ES16 that repeat a show already there: same venue, night, start and leader."""
    base = ed[ed.displayable & (ed.name_basis == "title") & (ed.performers_basis == "listed")]
    by = {}
    for r in base.itertuples():
        by.setdefault(r.date, []).append(r)

    def core(s):
        return {key(GROUP_RX.sub("", x.strip())) for x in str(s or "").split(" · ")} - {""}
    out, let = {}, {}
    for r in ed[ed.displayable & ~ed.index.isin(base.index)].sort_values("start", key=lambda s: s.map(_start_order)).itertuples():
        if r.name_basis == "run":       # two listings of one act, venue and night, both let in by the run: the first stays
            k = (r.date, key(r.venue_name), key(str(r.performers).split(" · ")[0]))
            if let.setdefault(k, r.event_id) != r.event_id:
                out[r.event_id] = let[k]
                continue
        mine = core(r.performers) | {key(GROUP_RX.sub("", str(r.name or "")))}
        for o in by.get(r.date, []):
            theirs = core(o.performers) | {key(GROUP_RX.sub("", str(o.name or "")))}
            # a night let in by its run (ES16) gives way to any listing of the same act there that night
            if (o.start == r.start or r.name_basis == "run") and _same_venue(o.venue_name, r.venue_name) and mine & theirs:
                out[r.event_id] = o.event_id
    # ES20: the same show twice in one slot: same venue, night, start, and the same title or leader. The better-sourced one stays
    slot: dict[tuple, list] = {}
    for r in ed[ed.displayable & ed.start.notna()].sort_values("n_sources", ascending=False, kind="stable").itertuples():
        if r.event_id in out:
            continue
        for o in slot.setdefault((r.date, r.start), []):
            a, b = key(str(r.name or "")), key(str(o.name or ""))
            p, q = (key(GROUP_RX.sub("", str(x.performers or "").split(" · ")[0])) for x in (r, o))
            if _same_venue(o.venue_name, r.venue_name) and ((a and a == b) or (p and p == q and p != "nan")):
                out[r.event_id] = o.event_id
                break
        else:
            slot[(r.date, r.start)].append(r)
    return out


def _billed_elsewhere() -> dict[str, str]:
    """Act -> months in which it was on the map as a listed performer (evidence for a person, not a match)."""
    out: dict[str, set] = {}
    for f in glob.glob(str(ROOT / "data/archive/*/linking/event_points.parquet")) + [str(ROOT / "data/linking/event_points.parquet")]:
        if Path(f).exists():
            for r in pd.read_parquet(f, columns=["date", "performers"]).itertuples():
                for a in str(r.performers or "").split(" · "):
                    out.setdefault(key(GROUP_RX.sub("", a)), set()).add(str(r.date)[:7])
    return {k: ", ".join(sorted(v)) for k, v in out.items() if k}


def title_review(ed: pd.DataFrame, fd: pd.DataFrame, obs: pd.DataFrame) -> pd.DataFrame:
    """Music events with a confident date, time, venue and name, but no confirmed act and no genre reading: one row per title."""
    q = ed[~ed.displayable & (ed.not_displayable_reasons == '["missing:performers"]') & ed.start.notna()]
    seen = _billed_elsewhere()
    rows = []
    for (_, v), g in q.groupby([q.name.map(series_key), "venue_name"]):
        n = g.name.iloc[0]
        if all(answer_for([n], d) for d in set(g.date)):
            continue
        a = title_acts(n, [v])
        gr = genre_reading(n, [v])
        ev = [f"{x} ({seen[key(GROUP_RX.sub('', x))]})" for x in a["acts"] if key(GROUP_RX.sub("", x)) in seen]
        rows.append(dict(title=n, venue=v, nights=g.date.nunique(), shows=len(g), dates="; ".join(sorted(set(g.date))),
                         price=next(iter(g.price.dropna()), ""), names_an_act=a["suspect"], acts_in_title="; ".join(a["acts"]),
                         why=a["why"], on_map_before="; ".join(ev), genres_in_title="; ".join(gr["genres"]),
                         event_ids="; ".join(g.event_id)))
    R = pd.DataFrame(rows)
    if len(R):
        R["_o"] = R.names_an_act.map({"likely": 0, "possible": 1, "no": 2})
        R = R.sort_values(["_o", "venue", "title"]).drop(columns="_o")
    return R


# ------------------------------------------------- ES12b: strict title reading ----
# Waverly 2026-12-20: when no source names the performers confidently, a title may still stand in for them if the reading is
# one we can trust. Measured on the title review sheet (hand-checked rows) and on other Jan-Feb events at the same venues
# whose acts were already listed: 97 readings, none wrong (sidework/fixcheck/confidence.py, branch fixcheck).
STRICT_EVENT_WORDS = re.compile(
    r"\b(?:jam|session|recital|show|concert|festival|holiday|anniversary|presents?|series|night|party|tour|happy hour|"
    r"showcase|celebrat\w*|tribute|evening|matinee|brunch|spectacular|edition|experience|weekender|christmas|new year|"
    r"nyd|nye|class|launch|birthday|vol\.?|volume|listening|meets|playhouse|records|disk|postponed|cancel\w*|sold out|"
    r"tues|fest)\b|\d", re.I)
STRICT_PRESENTS = re.compile(r"^(?:.{2,60}?\bpresents?\b\s*:?\s*(?:singer/songwriter\s+)?|where worlds collide\s*:\s*|"
                             r"amster yard sounds\.\s*\w+\s*:\s*)", re.I)
STRICT_TAIL = re.compile(r"\s*(?:[-–—|:]\s*)?(?:&|and)\s+(?:his\s+)?band$|\s+&\s+friends$|\s+at\s+(?:bmk|the\s+\w+)$|"
                         r"\s+(?:jazz|live)$|\s+lp release show\b.*$|\s*:\s*the birthday jam$|\s+album release party\b.*$|"
                         r"\s*,?\s*day\s*#?\s*\d*(?:/\d+)?$", re.I)
PROGRAM_RX = re.compile(r"\b(?:recital|competition|winners'? concert|faculty|showcase|open mic|for kids|kids|young people'?s|"
                        r"choral|chorus|school of|tribute|celebrating|hall of fame|awards?|festival|fest\b|in concert$)", re.I)


def billed_index(perf: pd.DataFrame, obs: pd.DataFrame) -> dict[str, set]:
    """Performer name -> events where a source lists it as a performer (lineups, not names a source read from a title)."""
    p = perf[~perf.name_basis.fillna("").astype(str).str.contains("title")]
    ev_of = dict(zip(obs.obs_id, obs.event_id))
    out: dict[str, set] = {}
    for n, o in zip(p.name_raw.astype(str), p.obs_id):
        k = key(GROUP_RX.sub("", n))
        if len(k) >= 3 and o in ev_of:
            out.setdefault(k, set()).add(ev_of[o])
    return out


def strict_title_act(title: str | None, venues, billed: dict[str, set], own_events: set) -> dict | None:
    """ES12b: the one act a title names, when the reading can be trusted, else None. Trusted means: exactly one act, no event
    words in it ("show", "tour", "presents", "celebration", a number...), not a kind of event or a program, and either
    (a) a band word ("Trio", "Quartet", "Band", "Orchestra", "Ensemble"...) with no colon, dash or bar splitting the title,
    or (b) another source lists that exact name as a performer at another event."""
    if not isinstance(title, str) or not title.strip() or NO_ACT_RX.search(title):
        return None
    t = html.unescape(title)
    t = re.sub(r",\s*(?:cello|piano|violin|viola|bass|guitar|voice|soprano|tenor|viola\s*&\s*composer|composer)\b", "", t, flags=re.I)
    t = STRICT_PRESENTS.sub("", t)
    prev = None
    while prev != t:
        prev, t = t, STRICT_TAIL.sub("", t).strip()
    r = title_acts(t, venues)
    if r["suspect"] != "likely":
        return None
    acts = [a for a in (STRICT_TAIL.sub("", x).strip() for x in r["acts"]) if a and not PROGRAM_RX.search(a)]
    if len(acts) != 1 or STRICT_EVENT_WORDS.search(acts[0]):
        return None
    act = acts[0]
    split = bool(re.search(r":\s|\s[-–—]\s|\|", title))
    if ACT_WORD_RX.search(act) and not split:
        return {"act": act, "how": "band word in a title with no split"}
    elsewhere = billed.get(key(GROUP_RX.sub("", act)), set()) - set(own_events)
    if elsewhere:
        return {"act": act, "how": f"billed as a performer at {len(elsewhere)} other event(s)"}
    return None

# ----------------------------------------------- ES12c: the title is the act ----
# Waverly 2026-12-31: when the event name, venue, date and time are all trusted, the performers may be read from the event name,
# if we are also confident that this is how the venue writes its titles. Two separate questions, both must be yes:
#   1. the venue's format: its titles are normally the act or the bill (measured on its own shows whose performers are listed
#      elsewhere, or read by hand and recorded in config/title_formats.csv)
#   2. this title: nothing but names, with no event, series, tribute or program wording
FORMAT_MIN_N, FORMAT_MIN_SHARE = 5, 0.95
PRIMARY = {"venue_site", "dice", "eventbrite_api", "eventbrite", "ticketweb_events", "humanitix_events"}   # the venue or the seller
FORMAT_EVENT_WORDS = re.compile(
    r"\b(?:jams?|hosted|bash|reading|meet(?:up)?|takeover|variety|solo piano|music|grooves|sounds|house band|friday|saturday|sunday|"
    r"monday|tuesday|wednesday|thursday|january|february|march|april|may \d+|new york|nyc|brooklyn|manhattan|queens|bronx|benefit|"
    r"fundraiser|social|market|dance|disco|rave|karaoke|trivia|closed|private|film|movie|workshop|lesson|lecture|memorial|service|"
    r"vespers|mass|classics|favorites|hits|karaoke|vs|versus|conversation|with special|open|weekly|monthly|every|residency|club|school|students?|vip|package|upgrade|subscription|event|scholarship|release|"
    r"edition|after ?-?party|cafe|café|brunch|dinner|songs?|play(?:s|ed|ing)?|sings?|marathon|kick ?-?off|holiday|winter|spring|summer)\b|"
    r"[?…]|\.\.\.|[\"“”]", re.I)
BILL_RX = re.compile(r"\s*(?:•|\||//|/|,\s*(?:and\s+|&\s*)?|\s\+\s|\sw/\s*|\sft\.?\s|\sfeat\.?\s|\sfeaturing\s|\swith\s|\s[xX]\s)\s*", re.I)


def bare_title(title: str | None, venues=()) -> list[str]:
    """The names, when a title is nothing but names; else []."""
    if not isinstance(title, str) or not title.strip() or NO_ACT_RX.search(title) or HONOR_RX.search(title):
        return []
    t = NOTE_RX.sub(" ", EMOJI_RX.sub(" ", html.unescape(title)))
    t = re.sub(r"\s+", " ", strip_venue(re.sub(r"\(\s*\)", " ", t), venues)).strip(" -–—|:")
    t = STRICT_PRESENTS.sub("", t)
    t = re.sub(r"^(?:singer/songwriter|singer-songwriter|musician|singer|rapper)\s*(?=[A-Z])|\s*/\s*single release\W*$", "", t, flags=re.I)
    t = strip_venue(t, venues)
    prev = None
    while prev != t and t:
        prev, t = t, re.sub(r"\s*\+\s*more\W*$|\s*(?:[-–—|:]\s*)?\blive\W*$", "", t, flags=re.I).strip(" -–—|:,")
    if not t or re.search(r":\s|\s[-–—]\s|\(", t):       # a second part: which side is the act is a guess
        return []
    pieces = [x.strip() for x in re.split(r",\s*(?:&|and\s)?|\s(?:&|and)\s", t) if x.strip()]
    if len(pieces) >= 3 and all(len(x.split()) == 1 for x in pieces) and re.search(r"[^,\s]\s+(?:&|and)\s+\S+$", t):
        return [t]                                      # "Allison, Cardenas, Nash & Mednard": one group named by surnames
    names = [x.strip(" ,") for x in BILL_RX.split(t) if x and x.strip(" ,")]
    for n in names:
        if (len(key(n)) < 2 or not key(GROUP_RX.sub("", " " + n)) or len(n.split()) > 7 or STRICT_EVENT_WORDS.search(n) or FORMAT_EVENT_WORDS.search(n) or PROGRAM_RX.search(n)
                or PIECE_RX.match(n) or not_an_act(n) or genre_reading(GROUP_RX.sub("", " " + n))["fit"] == "full"
                or genre_reading(n)["fit"] != "none" and not ACT_WORD_RX.search(n)
                or re.fullmatch(r"(?:very )?special guests?|friends|guests?|tba|tbd|more", n, re.I)):
            return []
    return list(dict.fromkeys(names))


def _same_act(a: str, listed: list[str]) -> bool:
    k = key(GROUP_RX.sub("", re.sub(r"^the\s+", "", a, flags=re.I)))
    return any(k and x and (k == x or (len(k) >= 5 and k in x) or (len(x) >= 5 and x in k)) for x in
               (key(GROUP_RX.sub("", re.sub(r"^the\s+", "", n, flags=re.I))) for n in listed))


@functools.lru_cache(maxsize=1)
def format_register() -> dict[str, dict]:
    """config/title_formats.csv: venues whose titles a person (or Claude, noted) read: act = the title is the act, no = it is not."""
    f = ROOT / "config/title_formats.csv"
    if not f.exists():
        return {}
    with open(f, encoding="utf-8") as fh:
        return {key(clean_venue(r["venue"]) or r["venue"]): r for r in csv.DictReader(fh)}


def measure_formats(obs: pd.DataFrame, perf: pd.DataFrame) -> dict[str, dict]:
    """Per venue: of the different titles that read as names and whose performers a source lists separately, how many agree."""
    p = perf[~perf.name_basis.fillna("").astype(str).str.contains("title|image_ocr")]
    listed = p.assign(event_id=p.obs_id.map(dict(zip(obs.obs_id, obs.event_id)))).groupby("event_id").name_raw.agg(list)
    seen, out = set(), {}
    for r in obs[obs.event_id.isin(listed.index)].itertuples():
        v = key(clean_venue(r.venue_raw) or "")
        k = (v, series_key(r.title))
        if not v or k in seen:
            continue
        a = bare_title(r.title, [r.venue_raw])
        if not a:
            continue
        seen.add(k)
        s = out.setdefault(v, {"tested": 0, "right": 0, "wrong": []})
        s["tested"] += 1
        if all(_same_act(x, listed[r.event_id]) for x in a):
            s["right"] += 1
        else:
            s["wrong"].append(str(r.title))
    return out


def venue_format(venue: str | None, measured: dict[str, dict]) -> str | None:
    """Why this venue's titles may be read as the act, else None. A line in the register beats the measurement."""
    k = key(clean_venue(venue) or "") if isinstance(venue, str) else ""
    if not k:
        return None
    r = format_register().get(k)
    if r:
        return f"titles read by hand {r['decided']}" if r["verdict"] == "act" else None
    m = measured.get(k)
    if m and m["tested"] >= FORMAT_MIN_N and m["right"] / m["tested"] >= FORMAT_MIN_SHARE:
        return f"{m['right']} of {m['tested']} of its titles matched the listed performers"
    return None


def title_is_act(title: str | None, venue: str | None, venues, sources, measured: dict[str, dict], independent) -> dict | None:
    """ES12c: {'acts': [...], 'how': why} or None. The caller has already checked name, venue, date, start and fit."""
    if not (set(sources) & PRIMARY) and len(independent(set(sources))) < 2:
        return None
    acts = bare_title(title, venues)
    r = format_register().get(key(clean_venue(venue) or "")) if isinstance(venue, str) else None
    fmt = venue_format(venue, measured)
    if not fmt and len(acts) >= 3 and not (r and r["verdict"] == "no") and len(re.findall(r",|/|•|\|", title)) >= 2:
        fmt = "a bill of three or more names"             # the punctuation itself is the format
    acts = acts if fmt else []
    return {"acts": acts, "how": fmt} if acts else None


def format_watch(ed: pd.DataFrame, measured: dict[str, dict]) -> pd.DataFrame:
    """Every venue ES12c could use or was measured for: how its titles compare with listed performers, and what to look at.
    look = 'check' when a venue we rely on now has titles that disagree with the lineups other sources give."""
    reg, names = format_register(), {}
    for v in ed.venue_name.dropna().unique():
        names.setdefault(key(clean_venue(v) or ""), v)
    used = ed[ed.displayable & ed.performers_basis.eq("title is the act")].venue_name.map(lambda v: key(clean_venue(v) or "")).value_counts()
    rows = []
    for k in sorted((set(reg) | set(measured) | set(used.index)) - {""}):
        m, r = measured.get(k, {"tested": 0, "right": 0, "wrong": []}), reg.get(k)
        share = m["right"] / m["tested"] if m["tested"] else None
        relied = venue_format(names.get(k, k), measured) is not None
        rows.append(dict(venue=(r or {}).get("venue") or names.get(k, k), register=(r or {}).get("verdict", ""), tested=m["tested"], right=m["right"],
                         share=None if share is None else round(share, 3), relied_on=relied, shows_from_titles=int(used.get(k, 0)),
                         look="check" if relied and m["tested"] >= 3 and share < 0.9 else "", titles_that_differ="; ".join(m["wrong"][:8])))
    return pd.DataFrame(rows).sort_values(["look", "shows_from_titles", "tested"], ascending=False)
