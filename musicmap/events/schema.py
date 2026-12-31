"""Event observation schema (stage 4: event collection) + scope filter, billing roles, writers.

Three public tables, one row per sighting, append-only across runs (`run_id`):
  data/events/observations/events/<source>[__shard].parquet
  data/events/observations/performers/<source>[__shard].parquet
  data/events/observations/venues/<source>[__shard].parquet
Full description / bio text and contact details go to the PRIVATE store
(data/events_private/, gitignored; pushed to WaverlyLangston/Music-Map-private from Actions).
JSON-typed columns are JSON strings (portable to DuckDB / Postgres jsonb).
"""
from __future__ import annotations

import hashlib
import json
import os
import re
from datetime import datetime, timezone, date
from pathlib import Path
from zoneinfo import ZoneInfo

import pandas as pd

from .. import config, window
from ..eventscope import text_tags
from ..collect import schema as cs  # normalizers + evidence regexes shared with the venue collection

TZ = ZoneInfo("America/New_York")
WINDOW = (window.START, window.END)      # config/window.json

EV = config.DATA / "events"
OBS = EV / "observations"
CKPT_DIR = EV / "checkpoints"
STATS_DIR = EV / "stats"
PROBE_DIR = EV / "probes"
GEOCACHE = EV / "geocache"
PRIVATE = Path(os.environ.get("MUSICMAP_PRIVATE", config.ROOT / "data" / "events_private"))
for _p in (OBS / "events", OBS / "performers", OBS / "venues", OBS / "image_extract", CKPT_DIR, STATS_DIR, PROBE_DIR, GEOCACHE,
           PRIVATE / "descriptions", PRIVATE / "bios", PRIVATE / "contacts", PRIVATE / "image_text"):
    _p.mkdir(parents=True, exist_ok=True)

RUN_ID = os.environ.get("COLLECT_RUN_ID") or datetime.now(timezone.utc).strftime("local-%Y%m%dT%H%M%S")
SOURCE_TYPES = {"aggregator", "listing", "ticketing", "api", "editorial", "gov", "venue"}

EVENT_COLS = [
    "event_obs_id", "source", "source_type", "source_event_id", "source_url", "fetch_method", "fetched_at", "run_id",
    "title", "subtitle", "date", "start_local", "doors_local", "end_local", "timezone", "status_raw", "recurrence_raw",
    "description_excerpt", "description_len", "description_hash",
    "genre_raw", "tags_raw", "category_raw", "age_policy",
    "ticket_url", "ticket_platform", "ticket_platform_event_id", "price_min", "price_max", "currency", "price_text", "free",
    "organizer_name", "organizer_source_id", "organizer_url",
    "music_evidence", "dj_evidence", "exclusion_signals", "scope", "borough",
    "extras", "filter_tags",
]
PERF_COLS = [
    "perf_obs_id", "event_obs_id", "source", "run_id", "name_raw", "name_basis", "source_performer_id",
    "performer_url_on_source", "billing_order", "role", "role_basis", "bio_excerpt", "bio_len", "bio_hash",
    "genre_raw", "website", "socials", "musicbrainz_id", "external_ids",
]
VENUE_COLS = [
    "venue_obs_id", "event_obs_id", "source", "run_id", "source_venue_id", "venue_url_on_source", "name_raw", "room_raw",
    "address_raw", "street", "city", "borough", "zip", "lat", "lon", "address_withheld", "address_withheld_note",
    "geo_label", "bin", "bbl", "geo_lat", "geo_lon", "geo_match_type",
    "phone", "website", "socials", "hours_raw", "capacity", "age_policy",
]
FLOATS = {"price_min", "price_max", "lat", "lon", "geo_lat", "geo_lon"}
INTS = {"description_len", "billing_order", "bio_len", "capacity"}
BOOLS = {"free", "address_withheld"}
JSONS = {"filter_tags", "tags_raw", "genre_raw", "music_evidence", "exclusion_signals", "extras", "socials", "external_ids", "hours_raw"}


EMAIL_RX = re.compile(r"[\w.+-]+@[\w-]+\.[\w.-]+")
PHONE_RX = re.compile(r"(?<!\d)(?:\+?1[\s.\-]?)?\(?\d{3}\)?[\s.\-]\d{3}[\s.\-]\d{4}(?!\d)")


# ------------------------------------------------------------------ small helpers --
def h(*parts, n=20) -> str:
    return hashlib.sha1("|".join(str(p) for p in parts).encode()).hexdigest()[:n]


def text_hash(t: str | None) -> str | None:
    return hashlib.sha256(t.encode()).hexdigest()[:32] if t else None


def clean_text(t) -> str | None:
    """HTML or text -> plain text with collapsed whitespace."""
    if t is None:
        return None
    t = str(t)
    if "<" in t and ">" in t:
        from bs4 import BeautifulSoup
        t = BeautifulSoup(t, "lxml").get_text(" ")
    import html
    t = re.sub(r"\s+", " ", html.unescape(t)).strip()
    return t or None


def redact(t: str | None) -> str | None:
    """Public excerpts never carry contact details (they go to the private store)."""
    if not t:
        return t
    t = EMAIL_RX.sub("[email]", t)
    return PHONE_RX.sub("[phone]", t)


def excerpt(t, n=200) -> str | None:
    t = redact(clean_text(t))
    if not t:
        return None
    return t if len(t) <= n else t[: n - 1] + "…"


def _jsonify(v):
    if v is None or (isinstance(v, float) and pd.isna(v)):
        return None
    if isinstance(v, str):
        return v
    if isinstance(v, (set, tuple)):
        v = list(v)
    if isinstance(v, (list, dict)):
        return json.dumps(v, ensure_ascii=False, default=str) if v else None
    return json.dumps(v, default=str)


def parse_dt(v):
    """Any ISO-ish string / epoch -> aware datetime in America/New_York (naive strings are taken as local)."""
    if v is None or v == "":
        return None
    try:
        if isinstance(v, (int, float)):
            x = float(v)
            if x > 1e12:
                x /= 1000
            return datetime.fromtimestamp(x, tz=timezone.utc).astimezone(TZ)
        from dateutil import parser as dp
        d = dp.parse(str(v))
    except (ValueError, OverflowError, TypeError):
        return None
    if d.tzinfo is None:
        d = d.replace(tzinfo=TZ)
    return d.astimezone(TZ)


def local_iso(v) -> str | None:
    if isinstance(v, str) and re.fullmatch(r"\s*\d{4}-\d{2}-\d{2}\s*", v):
        return None  # date only: no clock time given
    d = parse_dt(v)
    if d is None:
        return None
    return d.strftime("%Y-%m-%dT%H:%M:%S")


def date_only(v) -> str | None:
    if isinstance(v, str) and re.fullmatch(r"\d{4}-\d{2}-\d{2}", v.strip()):
        return v.strip()
    d = parse_dt(v)
    return d.date().isoformat() if d else None


def in_window(d: str | None) -> bool | None:
    if not d:
        return None
    try:
        x = date.fromisoformat(d[:10])
    except ValueError:
        return None
    return WINDOW[0] <= x <= WINDOW[1]


# ------------------------------------------------------------------ location --
NON_NYC_RX = re.compile(r"\b(jersey city|hoboken|newark|weehawken|union city|montclair|asbury park|yonkers|"
                        r"white plains|mount vernon|new rochelle|long beach|hempstead|huntington|port chester|"
                        r"nyack|beacon|hudson|philadelphia|nj|new jersey|ct|connecticut|westchester|long island|"
                        r"garden city|mineola|patchogue|bay shore|uniondale|elmont|sayreville|east rutherford|"
                        r"red bank|morristown|princeton|stamford|norwalk|new haven|poughkeepsie|kingston|"
                        r"westbury|glen cove|oyster bay|babylon|amityville|farmingdale|rockville centre|"
                        r"valley stream|freeport|lynbrook|massapequa|riverhead|southampton|bethel)\b", re.I)


def borough_of(v: dict) -> tuple[str | None, str]:
    """(borough, basis) for a venue dict; basis in zip / city / coords / none / outside."""
    z = cs.zip5(v.get("zip")) or cs.zip5(v.get("address_raw"))
    if z:
        b = cs.borough_from_zip(z)
        if b:
            return b, "zip"
        if re.fullmatch(r"0[6-8]\d{3}|1[0-4]\d{3}", z) and not cs.borough_from_zip(z):
            return None, "outside"
    b = cs.norm_borough(v.get("borough"), v.get("city"), None)
    if b:
        return b, "city"
    try:
        la, lo = float(v.get("lat")), float(v.get("lon"))
        if 40.49 <= la <= 40.92 and -74.26 <= lo <= -73.69:
            return borough_from_coords(la, lo), "coords"
        return None, "outside"
    except (TypeError, ValueError):
        pass
    txt = " ".join(str(v.get(k) or "") for k in ("city", "address_raw"))
    if NON_NYC_RX.search(txt) or re.search(r",\s*(NJ|CT|PA)\b", txt):
        return None, "outside"
    m = re.search(r"\b(brooklyn|queens|bronx|staten island|manhattan)\b", txt, re.I)
    if m:
        return cs.norm_borough(m.group(1)), "text"
    return None, "none"


_ZL = None


def borough_from_coords(la, lo):
    global _ZL
    try:
        if _ZL is None:
            from ..collect.geo import zcta_lookup
            _ZL = zcta_lookup()
        return _ZL(la, lo)[1]
    except Exception:  # offline / no polygons: borough unknown but inside the NYC box
        return None


WITHHELD_RX = re.compile(r"(dm (us )?for (the )?(address|location|addy)|ask a punk|address (sent|revealed|released|"
                         r"provided) (upon|after|with|via)|location (tba|tbd|sent|revealed|disclosed)|secret location|"
                         r"undisclosed location|rsvp for (the )?(address|location)|address in (your )?(ticket|confirmation))", re.I)


# ------------------------------------------------------------------ scope --
LIVE_RX = re.compile(r"\b(live music|live band|band|bands|concert|gig|jazz|blues|orchestra|quartet|trio|quintet|"
                     r"ensemble|choir|chorus|singer|songwriter|recital|symphony|opera|chamber|folk|bluegrass|punk|"
                     r"hardcore|metal|rock|indie|hip[- ]hop|rap|r&b|soul|funk|reggae|salsa|cumbia|bachata|gospel|"
                     r"acoustic|open mic|jam session|showcase|tour|album release|record release|ep release|"
                     r"live set|performs?|performing|performance|musicians?|vocalist|pianist|guitarist|drummer|"
                     r"saxophonist|composer|songs|unplugged|cabaret|piano|strings|brass|percussion|noise|"
                     r"experimental|improvis\w+|new music|classical|tango|klezmer|country|americana|emo|shoegaze|"
                     r"post-punk|ska|afrobeat|highlife|mariachi|flamenco|fado|samba|bossa|bhangra|qawwali|kirtan)\b", re.I)


def scope_tag(text: str, genres: list | None, category: str | None, n_performers: int, source_is_music: bool,
              title: str | None = None, venue: str | None = None, description: str | None = None) -> dict:
    """Evidence and tags. Nothing is dropped here (rule FT1, 2026-12-30): `scope` is keep or borderline, `old_drop` says
    which rule dropped such a listing at collection before, and the filter stage (eventdisplay/filters.py) decides."""
    blob = " ".join([text or "", " ".join(genres or []), category or ""])
    ev = []
    for m in LIVE_RX.finditer(blob):
        a = max(0, m.start() - 60)
        ev.append({"kind": "text", "match": m.group(0).lower(), "excerpt": cs.clip(redact(blob[a:a + 200]))})
        if len(ev) >= 3:
            break
    if genres:
        ev.append({"kind": "genre", "excerpt": cs.clip(", ".join(str(g) for g in genres))})
    if source_is_music:
        ev.append({"kind": "source_category", "excerpt": cs.clip(category or "listed in a music section")})
    if n_performers:
        ev.append({"kind": "performers_listed", "excerpt": f"{n_performers} performer(s) listed"})
    tags = text_tags(title if title is not None else text, " ".join([str(g) for g in genres or []] + [category or ""]),
                     description if title is not None else None, venue)
    excl = [t["tag"] for t in tags]
    old = cs.exclusion_signals(blob)      # the word lists used until 2026-12-30, only to say what they would have done
    old = [x for x in old if not (x == "theatre" and re.search(r"\b(theat(er|re)\b.*\b(music|concert|band|jazz))", blob, re.I))]
    dj = cs.dj_evidence(blob)
    live = bool(LIVE_RX.search(blob)) or bool(genres and any(LIVE_RX.search(str(g)) for g in genres))
    # rule ids: musicmap/eventscope.py and docs/events/music-scope.md
    always = sorted(set(old) & {"karaoke", "trivia", "dueling_pianos"})
    old_drop = None
    if always:                                                                    # M2
        old_drop = "always_out:" + ",".join(always)
    elif old and not live and not source_is_music:                                # M6
        old_drop = "exclusion_signals_without_music"
    elif old and not live and "comedy" in old:                                    # M3
        old_drop = "exclusion_signals_without_live_music"
    elif dj == "generic" and not live:                                            # M5
        old_drop = "generic_dj_without_live_music"
    why = ",".join(excl + ([f"dj_{dj}"] if dj != "none" else []) + ([] if (live or source_is_music) else ["no_music_evidence"]))
    decision = "borderline" if (why or old_drop) else "keep"
    if dj != "none":
        tags.append({"rule": "M5", "tag": f"dj_{dj}", "where": "text"})
    if not (live or source_is_music):
        tags.append({"rule": "M1", "tag": "no_music_evidence", "where": "text"})
    for t in tags:                        # what the filter stage needs beside the word itself
        t["live"] = live
        t["music_source"] = bool(source_is_music)
    return {"music_evidence": ev, "exclusion_signals": excl, "dj_evidence": dj, "scope": decision, "scope_reason": why,
            "tags": tags, "old_drop": old_drop}


# ------------------------------------------------------------------ performers --
NOT_PERFORMER_RX = re.compile(r"^(tba|tbd|tbc|special guests?|\+? ?more|and more|& more|more tba|guests?|"
                              r"friends|surprise guests?|many more|others|lineup tba|to be announced|"
                              r"\d+ more|and friends|& friends|support tba|djs? tba|sold out|free|"
                              r"doors|all ages|21\+|18\+)$", re.I)
ROLE_WORDS = [("headliner", re.compile(r"\b(headlin\w*)\b", re.I)), ("support", re.compile(r"\b(support|special guest)\b", re.I)),
              ("opener", re.compile(r"\bopen(er|ing)\b", re.I)), ("dj", re.compile(r"\bdj\b", re.I)),
              ("host", re.compile(r"\b(host(ed)?( by)?|mc)\b", re.I))]


def clean_performer(n) -> str | None:
    n = clean_text(n)
    if not n:
        return None
    n = re.sub(r"^(?:with\s+)?(?:very\s+)?special guests?\s*:?\s+(?=\S)", "", n.strip(" ,;:-–—|·•"), flags=re.I)
    if not n or len(n) > 120 or NOT_PERFORMER_RX.match(n):
        return None
    return n


def split_lineup(title: str | None) -> tuple[list[str], list[str]]:
    """Conservative split of a lineup-style title. Returns (names, non_performer_bits).
    Only splits on ' w/ ', ' with ', ' + ', ' / ', ', '; never on '&' or 'and' (band names)."""
    if not title:
        return [], []
    t = re.sub(r"\s+", " ", title).strip()
    t = re.sub(r"^(presents?:?|.*? presents:?)\s+", "", t, flags=re.I) if re.match(r"^[^,]{0,60}\bpresents?\b:?\s", t, re.I) else t
    t = re.sub(r"\s*[\(\[].*?(tour|release|anniversary|show|party|night|edition|live|tickets|sold out|18\+|21\+|all ages).*?[\)\]]\s*", " ", t, flags=re.I)
    if ":" in t and not re.search(r"\b(w/|with|\+|,)\b", t.split(":", 1)[0]):  # "Tour Name: A, B"
        head, tail = t.split(":", 1)
        if re.search(r"\b(tour|fest|festival|series|night|presents|showcase|residency|party|celebration|edition|"
                     r"tribute|benefit|vol\.?)\b", head, re.I):
            t = tail.strip()
    parts = re.split(r"\s+(?:w/|with|feat\.?|ft\.?|featuring|\+|/|//|\|)\s+|,\s+|\s+&\s+(?=special guests?)", t, flags=re.I)
    names, other = [], []
    for p in parts:
        p = p.strip(" -–—")
        c = clean_performer(p)
        if c and len(c.split()) <= 8 and not re.search(r"\b(tour|night|festival|fest|series|party|presents|"
                                                        r"celebration|benefit|showcase|edition|residency|tribute)\b", c, re.I):
            names.append(c)
        elif p:
            other.append(p)
    return names, other


LINEUP_HEAD_RX = re.compile(r"(?:^|\n)\s*(?:line[\s-]?up|lineup|featuring|performers?|artists?|with performances by|"
                            r"music by|djs?|live)\s*[:\-–]\s*(.+?)(?:\n\s*\n|$)", re.I | re.S)


ROLE_LINE_RX = re.compile(r"(?:^|\n)\W*(?:(?:featured|lead|guest|special guest)\s+)?(?:vocalists?|vocals?|singers?|pian(?:ist|o)|keys|keyboards?|"
                          r"guitar(?:ist)?|bass(?:ist)?|drum(?:mer|s)|percussion(?:ist)?|sax(?:ophone|ophonist)?|trumpet(?:er)?|trombon(?:e|ist)|"
                          r"violin(?:ist)?|viola|cello|cellist|flut(?:e|ist)|clarinet(?:ist)?|harp(?:ist)?|band\s?leader)"
                          r"(?:\s*(?:&|/|and)\s*\w+)?\s*:\s*([^\n:]{3,60})(?=\n|$)", re.I)


def role_lines(t: str) -> list[str]:
    """'Pianist: A' / 'Vocalist: B' lines (Waverly's note on "Caribbean Currents", 2026-12-17); at least two, and never the
    label itself as part of the name. Directors and producers have other labels and are not performers."""
    out = []
    for x in ROLE_LINE_RX.findall(t):
        for n in re.split(r"\s*(?:,|&|\band\b)\s*(?=[A-ZÀ-Þ])", x.strip()):
            c = clean_performer(n)
            if c and len(c.split()) <= 5 and c not in out:
                out.append(c)
    return out if len(out) >= 2 else []


def title_list_confirmed(title, text) -> list[str]:
    """"2/14, Live You & Computer" with "featuring 2/14, Live You, and Computer" in the text: the title is a list of acts only
    when the text repeats the same list after 'featuring' / 'with performances by' (Waverly's note, 2026-12-17)."""
    t = re.sub(r"\s+(?:at|@)\s+[^,&]+$", "", str(title or ""), flags=re.I)
    names = [x.strip() for x in re.split(r"\s*(?:,|\s&\s|\sand\s|\s\+\s)\s*", t) if x.strip()]
    if len(names) < 3:
        return []
    body = re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", str(text or "")))
    rx = r"(?:featuring|performances by|live music from|music by):?\s+" + r"\s*,?\s*(?:and|&|,)\s*".join(re.escape(n) for n in names)
    return names if re.search(rx, body, re.I) else []


def lineup_from_text(raw) -> list[str]:
    """Free text tier: performers from an explicit 'Line-up:' / 'Featuring:' block in a description or lineup field."""
    if not raw:
        return []
    t = str(raw)
    if "<" in t and ">" in t:
        t = re.sub(r"(?i)<br\s*/?>|</p>|</li>|</div>", "\n", t)
        t = re.sub(r"<[^>]+>", " ", t)
    import html
    t = html.unescape(t)
    if roles := role_lines(t):
        return roles
    m = LINEUP_HEAD_RX.search(t)
    block = m.group(1) if m else (t if len(t) < 300 and t.count("\n") >= 1 and not re.search(r"[.!?]\s", t) else "")
    names = []
    for part in re.split(r"\n|,|•|·|\||\s/\s|\s\+\s", block)[:20]:
        c = clean_performer(re.sub(r"^\s*[-*–]\s*", "", part))
        if c and len(c.split()) <= 6 and not re.search(r"[.!?]$|\b(tickets?|doors?|\$\d|am|pm)\b", c, re.I) \
                and c.lower() not in {n.lower() for n in names}:
            names.append(c)
    return names


def assign_roles(perfs: list[dict]) -> list[dict]:
    """perfs: [{name, role_stated?, is_headline?}] in source order -> adds billing_order, role, role_basis.
    Stated roles win; else first = headliner, last = opener, middle = support (inferred_from_order)."""
    n = len(perfs)
    for i, p in enumerate(perfs, 1):
        p["billing_order"] = i
        rs = (p.get("role_stated") or "").strip()
        role = None
        for r, rx in ROLE_WORDS:
            if rs and rx.search(rs):
                role = r
                break
        if role:
            p["role"], p["role_basis"] = role, "stated"
        elif re.search(r"equal billing", rs, re.I):   # rule E-NJR3: listed as equals, no headliner
            p["role"], p["role_basis"] = "performer", "stated_equal"
        elif p.get("is_headline") is True:
            p["role"], p["role_basis"] = "headliner", "headline_field"
        elif p.get("is_headline") is False and any(q.get("is_headline") for q in perfs):
            p["role"], p["role_basis"] = ("opener" if i == n and n > 2 else "support"), "headline_field"
        elif n == 1:
            p["role"], p["role_basis"] = "headliner", "single_performer"
        elif i == 1:
            p["role"], p["role_basis"] = "headliner", "inferred_from_order"
        elif i == n:
            p["role"], p["role_basis"] = "opener", "inferred_from_order"
        else:
            p["role"], p["role_basis"] = "support", "inferred_from_order"
    return perfs


# ------------------------------------------------------------------ frames / writers --
def _frame(rows, cols):
    df = pd.DataFrame(rows, columns=cols)
    for c in cols:
        if c in FLOATS:
            df[c] = pd.to_numeric(df[c], errors="coerce").astype("float64")
        elif c in INTS:
            df[c] = pd.to_numeric(df[c], errors="coerce").astype("Int64")
        elif c in BOOLS:
            df[c] = df[c].astype("boolean")
        else:
            df[c] = df[c].astype("string")
    return df


def _path(table, source, shard=None) -> Path:
    return OBS / table / (f"{source}__{shard}.parquet" if shard else f"{source}.parquet")


def write_table(table, cols, key, rows, source, shard=None) -> int:
    if not rows:
        return 0
    new = _frame(rows, cols)
    p = _path(table, source, shard)
    if p.exists():
        old = pd.read_parquet(p)
        if p.stat().st_size > 40e6:
            k = 1
            while p.with_suffix(f".{k}.parquet").exists():
                k += 1
            p.rename(p.with_suffix(f".{k}.parquet"))
            out = new
        else:
            out = pd.concat([old, new], ignore_index=True)
    else:
        out = new
    out = out.drop_duplicates(key, keep="last")
    _frame(out.to_dict("records"), cols).to_parquet(p, index=False, compression="zstd")
    return len(rows)


def write_private(kind: str, rows: list[dict], source: str, shard=None) -> int:
    if not rows:
        return 0
    p = PRIVATE / kind / (f"{source}__{shard}__{RUN_ID}.parquet" if shard else f"{source}__{RUN_ID}.parquet")
    new = pd.DataFrame(rows).astype("string")
    if p.exists():
        new = pd.concat([pd.read_parquet(p), new], ignore_index=True).drop_duplicates()
    new.to_parquet(p, index=False, compression="zstd")
    return len(rows)


def read_table(table) -> pd.DataFrame:
    fs = sorted((OBS / table).glob("*.parquet"))
    cols = {"events": EVENT_COLS, "performers": PERF_COLS, "venues": VENUE_COLS}[table]
    if not fs:
        return _frame([], cols)
    return pd.concat([pd.read_parquet(f) for f in fs], ignore_index=True)


# ------------------------------------------------------------------ one observation --


def build(source: str, source_type: str, ev: dict, performers: list[dict], venue: dict, *, source_is_music=True,
          loc_required=False):
    """Normalise one sighting into (event_row, perf_rows, venue_row, private dict) or (None, reason).

    ev keys: source_event_id, source_url, fetch_method, title, subtitle, start, doors, end, date, status, recurrence,
             description (full), genres (list), tags (list), category, age, ticket_url, ticket_platform,
             ticket_platform_event_id, price_min, price_max, currency, price_text, free, organizer_name,
             organizer_id, organizer_url, contacts [{kind,value,label}], extras {}
    performers: [{name, id, url, role_stated, is_headline, bio, genre, website, socials, musicbrainz_id, external_ids, name_basis}]
    venue: {id, url, name, room, address_raw, street, city, borough, zip, lat, lon, phone, website, socials,
            hours, capacity, age, withheld_note, contacts}
    """
    assert source_type in SOURCE_TYPES, source_type
    start = local_iso(ev.get("start"))
    d = ev.get("date") or (start[:10] if start else (date_only(ev.get("start")) if ev.get("start") else None))
    d = date_only(d) if d else None
    ok = in_window(d)
    if ok is False:
        return None, "date_outside_window"
    if ok is None:
        return None, "no_date"
    venue = dict(venue or {})
    boro, basis = borough_of(venue)
    if basis == "outside":                                                        # M7
        return None, "outside_nyc"
    from ..eventscope import away_from_nyc
    if away_from_nyc(venue.get("city"), venue.get("lat"), venue.get("lon"), ev.get("description"), source):   # M7
        return None, "outside_nyc"
    tags = list((ev.get("extras") or {}).get("filter_tags") or [])    # set by a venue's own reader (FT3)
    if basis == "none" and loc_required:      # FT2: kept; matching or linking may still place it by venue name or id
        tags.append({"rule": "M7", "tag": "location_unknown", "where": "venue"})
    if boro:
        venue["borough"] = boro
    desc = clean_text(ev.get("description"))
    # performers: clean, keep order, drop non-performers into extras
    extras = dict(ev.get("extras") or {})
    extras.pop("filter_tags", None)
    plist, dropped = [], []
    for p in performers or []:
        nm = clean_performer(p.get("name"))
        if nm and nm.lower() not in {x["name"].lower() for x in plist}:
            plist.append({**p, "name": nm})
        elif p.get("name"):
            dropped.append(str(p.get("name"))[:120])
    if dropped:
        extras["non_performer_names"] = dropped
    if not plist:  # free text tier before any image work: an explicit line-up block in the listing text
        for raw, basis in ((ev.get("lineup_text"), "lineup_field"), (ev.get("description"), "description_lineup")):
            got = lineup_from_text(raw)
            if got:
                plist = [{"name": n, "name_basis": basis} for n in got]
                break
    if not plist:
        got = title_list_confirmed(ev.get("title"), " ".join(str(ev.get(k) or "") for k in ("subtitle", "description")))
        plist = [{"name": n, "name_basis": "lineup_field"} for n in got]
    assign_roles(plist)
    blob = " ".join(x for x in [ev.get("title"), ev.get("subtitle"), desc, ev.get("category"),
                                " ".join(ev.get("tags") or [])] if x)
    cat = " ".join([ev.get("category") or ""] + [str(x) for x in ev.get("tags") or []]).strip() or None
    sc = scope_tag(blob, ev.get("genres"), cat, len(plist), source_is_music,
                   title=ev.get("title") or "", venue=clean_text(venue.get("name")),
                   description=" ".join(x for x in (clean_text(ev.get("subtitle")), desc) if x))
    if source.startswith("eventbrite"):       # Eventbrite files its events well: read them with its own rules (FT4)
        from .eventbrite_tags import tag as _eb_tag
        tags += _eb_tag(ev.get("title"), desc, ev.get("category"), ev.get("tags"))
    tags += sc["tags"]
    if sc["old_drop"]:                        # kept for comparison only: collection dropped such listings until 2026-12-30
        tags.append({"rule": "old", "tag": "dropped_before", "match": sc["old_drop"]})
    sid = str(ev.get("source_event_id") or ev.get("source_url") or ev.get("title"))
    eid = h(source, sid, RUN_ID)
    withheld_note = venue.get("withheld_note")
    if not withheld_note:
        m = WITHHELD_RX.search(" ".join(str(venue.get(k) or "") for k in ("name", "address_raw")) + " " + (desc or "")[:2000])
        withheld_note = m.group(0) if m and not venue.get("street") else None
    if sc["scope_reason"]:
        extras["scope_reason"] = sc["scope_reason"]
    if basis in ("none",):
        extras["location_basis"] = "unknown" if loc_required else "source_scope_only"
    pt = ev.get("price_text")
    # price text -> numbers at collection (rule P1, docs/rules.md), so later stages never drop a text-only price
    from .price import fill as _price_fill
    ev["price_min"], ev["price_max"], ev["free"] = _price_fill(ev.get("price_min"), ev.get("price_max"),
                                                               ev.get("free"), pt, source)
    erow = {
        "event_obs_id": eid, "source": source, "source_type": source_type, "source_event_id": sid,
        "source_url": cs.norm_url(ev.get("source_url")), "fetch_method": ev.get("fetch_method"),
        "fetched_at": ev.get("fetched_at") or datetime.now(timezone.utc).isoformat(timespec="seconds"), "run_id": RUN_ID,
        "title": clean_text(ev.get("title")), "subtitle": clean_text(ev.get("subtitle")), "date": d, "start_local": start,
        "doors_local": local_iso(ev.get("doors")) if ev.get("doors") and re.search(r"\d{4}-\d\d-\d\d", str(ev.get("doors"))) else (clean_text(ev.get("doors")) if ev.get("doors") else None),
        "end_local": local_iso(ev.get("end")), "timezone": "America/New_York",
        "status_raw": clean_text(ev.get("status")), "recurrence_raw": clean_text(ev.get("recurrence")),
        "description_excerpt": excerpt(desc), "description_len": len(desc) if desc else None, "description_hash": text_hash(desc),
        "genre_raw": _jsonify(ev.get("genres")), "tags_raw": _jsonify(ev.get("tags")), "category_raw": clean_text(ev.get("category")),
        "age_policy": clean_text(ev.get("age")),
        "ticket_url": cs.norm_url(ev.get("ticket_url")), "ticket_platform": ev.get("ticket_platform"),
        "ticket_platform_event_id": None if ev.get("ticket_platform_event_id") is None else str(ev.get("ticket_platform_event_id")),
        "price_min": ev.get("price_min"), "price_max": ev.get("price_max"), "currency": ev.get("currency") or ("USD" if ev.get("price_min") is not None else None),
        "price_text": clean_text(pt), "free": ev.get("free"),
        "organizer_name": clean_text(ev.get("organizer_name")), "organizer_source_id": None if ev.get("organizer_id") is None else str(ev.get("organizer_id")),
        "organizer_url": cs.norm_url(ev.get("organizer_url")),
        "music_evidence": _jsonify(sc["music_evidence"]), "dj_evidence": sc["dj_evidence"],
        "exclusion_signals": _jsonify(sc["exclusion_signals"]), "scope": sc["scope"], "borough": boro,
        "extras": _jsonify(extras), "filter_tags": _jsonify(tags),
    }
    if erow["ticket_url"] and not erow["ticket_platform"]:
        from ..collect.common import ticketing_of
        t = ticketing_of(erow["ticket_url"])
        if t:
            erow["ticket_platform"] = t["platform"]
    prows, bios = [], []
    for p in plist:
        pid = h(eid, p["billing_order"], p["name"])
        bio = clean_text(p.get("bio"))
        prows.append({"perf_obs_id": pid, "event_obs_id": eid, "source": source, "run_id": RUN_ID, "name_raw": p["name"],
                      "name_basis": p.get("name_basis") or "performer_field",
                      "source_performer_id": None if p.get("id") is None else str(p.get("id")),
                      "performer_url_on_source": cs.norm_url(p.get("url")), "billing_order": p["billing_order"],
                      "role": p["role"], "role_basis": p["role_basis"], "bio_excerpt": excerpt(bio),
                      "bio_len": len(bio) if bio else None, "bio_hash": text_hash(bio),
                      "genre_raw": _jsonify(p.get("genre")), "website": cs.norm_url(p.get("website")),
                      "socials": _jsonify(sorted({u for u in (cs.norm_url(x) for x in (p.get("socials") or [])) if u})),
                      "musicbrainz_id": p.get("musicbrainz_id"), "external_ids": _jsonify(p.get("external_ids"))})
        if bio:
            bios.append({"perf_obs_id": pid, "event_obs_id": eid, "source": source, "run_id": RUN_ID, "text": bio})
    vid = h(eid, "venue")
    vrow = {"venue_obs_id": vid, "event_obs_id": eid, "source": source, "run_id": RUN_ID,
            "source_venue_id": None if venue.get("id") is None else str(venue.get("id")),
            "venue_url_on_source": cs.norm_url(venue.get("url")), "name_raw": clean_text(venue.get("name")),
            "room_raw": clean_text(venue.get("room")), "address_raw": clean_text(venue.get("address_raw")),
            "street": clean_text(venue.get("street")), "city": clean_text(venue.get("city")), "borough": boro,
            "zip": cs.zip5(venue.get("zip")) or cs.zip5(venue.get("address_raw")), "lat": venue.get("lat"), "lon": venue.get("lon"),
            "address_withheld": bool(withheld_note), "address_withheld_note": cs.clip(withheld_note),
            "phone": cs.norm_phone(venue.get("phone")), "website": cs.norm_url(venue.get("website")),
            "socials": _jsonify(sorted({u for u in (cs.norm_url(x) for x in (venue.get("socials") or [])) if u})),
            "hours_raw": _jsonify(venue.get("hours")), "capacity": venue.get("capacity"), "age_policy": clean_text(venue.get("age"))}
    try:
        vrow["capacity"] = int(float(vrow["capacity"])) if vrow["capacity"] not in (None, "") else None
    except (TypeError, ValueError):
        vrow["capacity"] = None
    for k in ("lat", "lon"):
        try:
            vrow[k] = float(vrow[k]) if vrow[k] not in (None, "") else None
        except (TypeError, ValueError):
            vrow[k] = None
    for k in ("price_min", "price_max"):
        try:
            erow[k] = float(erow[k]) if erow[k] not in (None, "") else None
        except (TypeError, ValueError):
            erow[k] = None
    if erow["free"] is None and erow["price_max"] == 0:
        erow["free"] = True
    contacts = []
    for c in ev.get("contacts") or []:
        if c.get("value"):
            contacts.append({"event_obs_id": eid, "venue_obs_id": None, "source": source, "run_id": RUN_ID,
                             "kind": c.get("kind"), "value": str(c["value"]).strip(), "label": c.get("label")})
    for c in venue.get("contacts") or []:
        if c.get("value"):
            contacts.append({"event_obs_id": eid, "venue_obs_id": vid, "source": source, "run_id": RUN_ID,
                             "kind": c.get("kind"), "value": str(c["value"]).strip(), "label": c.get("label")})
    if desc:  # contact details quoted in the description (private store only)
        for m in set(EMAIL_RX.findall(desc)):
            contacts.append({"event_obs_id": eid, "venue_obs_id": None, "source": source, "run_id": RUN_ID,
                             "kind": "email", "value": m.strip("."), "label": "in description"})
        for m in set(PHONE_RX.findall(desc)):
            contacts.append({"event_obs_id": eid, "venue_obs_id": None, "source": source, "run_id": RUN_ID,
                             "kind": "phone", "value": m.strip(), "label": "in description"})
    priv = {"descriptions": [{"event_obs_id": eid, "source": source, "run_id": RUN_ID, "text": desc}] if desc else [],
            "bios": bios, "contacts": contacts}
    return (erow, prows, vrow, priv), None
