"""Observation schema for the citywide venue collection + normalizers + writer.

One row = one sighting of a place in one source. Nothing is deduplicated here.
JSON-typed columns are stored as JSON strings so the parquet files stay portable
(DuckDB / Postgres `jsonb`).
"""
from __future__ import annotations

import hashlib
import json
import os
import re
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import urlsplit, urlunsplit

import pandas as pd

from .. import config

COLLECT = config.DATA / "collect"
OBS_DIR = COLLECT / "observations"
STATS_DIR = COLLECT / "stats"
CKPT_DIR = COLLECT / "checkpoints"
for _p in (OBS_DIR, STATS_DIR, CKPT_DIR):
    _p.mkdir(parents=True, exist_ok=True)

RUN_ID = os.environ.get("COLLECT_RUN_ID") or datetime.now(timezone.utc).strftime("local-%Y%m%dT%H%M%S")

COLUMNS = [
    # provenance
    "obs_id", "source", "source_type", "source_record_id", "source_url", "fetched_at", "run_id",
    # names
    "name", "alt_names", "legal_name", "dba",
    # category / status
    "category_raw", "status_raw",
    # address as given
    "address_raw", "street", "city", "borough", "zip", "lat", "lon",
    # geocode
    "geo_label", "bin", "bbl", "geo_lat", "geo_lon", "geo_match_type",
    # contacts
    "phone", "email", "booking_email", "website", "contact_url", "socials",
    # event finding
    "calendar_url", "ical_url", "rss_url", "ticketing", "jsonld_events",
    # venue attributes
    "capacity", "occupancy_group", "rooms", "age_policy", "hours",
    # licences / permits
    "licenses", "permits",
    # evidence
    "music_evidence", "dj_evidence", "exclusion_signals",
    # recency / extras
    "last_event_seen", "extras",
]
JSON_COLS = {"alt_names", "socials", "ticketing", "rooms", "licenses", "permits", "music_evidence",
             "exclusion_signals", "extras", "hours"}
FLOAT_COLS = {"lat", "lon", "geo_lat", "geo_lon"}
SOURCE_TYPES = {"gov", "open_data", "listing", "directory", "venue_site", "reference"}

# ------------------------------------------------------------------ normalizers --
def norm_phone(s) -> str | None:
    if s is None or (isinstance(s, float) and pd.isna(s)):
        return None
    d = re.sub(r"\D", "", str(s))
    if len(d) == 11 and d.startswith("1"):
        d = d[1:]
    if len(d) != 10 or d[0] in "01" or d[3] in "01" or d in ("0000000000",) or len(set(d)) == 1:
        return None
    return f"+1{d}"


SOCIAL_RX = re.compile(r"(instagram\.com|facebook\.com|fb\.com|tiktok\.com|twitter\.com|x\.com|youtube\.com|"
                       r"bandcamp\.com|soundcloud\.com|linktr\.ee|threads\.net|spotify\.com|mixcloud\.com)", re.I)


def norm_url(u) -> str | None:
    if not isinstance(u, str):
        return None
    u = u.strip().strip("<>\"' ")
    if not u or " " in u or u.lower().startswith(("mailto:", "tel:", "javascript:")):
        return None
    if "://" not in u:
        u = "https://" + u.lstrip("/")
    try:
        sp = urlsplit(u)
    except ValueError:
        return None
    if not sp.netloc or "." not in sp.netloc:
        return None
    host = sp.netloc.lower()
    path = sp.path or "/"
    q = "&".join(x for x in sp.query.split("&") if x and not x.lower().startswith(("utm_", "fbclid", "gclid")))
    return urlunsplit((sp.scheme.lower() if sp.scheme in ("http", "https") else "https", host, path, q, ""))


BORO_ALIASES = {
    "manhattan": "Manhattan", "new york": "Manhattan", "new york city": "Manhattan", "ny": None, "nyc": None,
    "mn": "Manhattan", "1": "Manhattan", "brooklyn": "Brooklyn", "bk": "Brooklyn", "kings": "Brooklyn", "3": "Brooklyn",
    "queens": "Queens", "qn": "Queens", "4": "Queens", "bronx": "Bronx", "the bronx": "Bronx", "bx": "Bronx", "2": "Bronx",
    "staten island": "Staten Island", "richmond": "Staten Island", "si": "Staten Island", "5": "Staten Island",
}
QUEENS_TOWNS = {"astoria", "long island city", "flushing", "jamaica", "jackson heights", "elmhurst", "corona", "woodside",
                "sunnyside", "ridgewood", "forest hills", "rego park", "bayside", "far rockaway", "rockaway park",
                "kew gardens", "richmond hill", "ozone park", "south ozone park", "howard beach", "maspeth",
                "middle village", "glendale", "whitestone", "college point", "fresh meadows", "hollis", "st albans",
                "saint albans", "queens village", "cambria heights", "springfield gardens", "rosedale", "laurelton",
                "east elmhurst", "little neck", "douglaston", "oakland gardens", "bellerose", "floral park",
                "glen oaks", "arverne", "breezy point", "woodhaven", "briarwood", "jamaica estates", "auburndale",
                "lic", "east new york"}


def borough_from_zip(z) -> str | None:
    z = str(z or "")[:5]
    if not re.fullmatch(r"\d{5}", z):
        return None
    n = int(z)
    if 10001 <= n <= 10282 or n in (10285, 10286):
        return "Manhattan"
    if 10301 <= n <= 10314:
        return "Staten Island"
    if 10451 <= n <= 10475:
        return "Bronx"
    if 11201 <= n <= 11256:
        return "Brooklyn"
    if 11004 <= n <= 11005 or 11101 <= n <= 11120 or 11351 <= n <= 11697:
        return "Queens"
    return None


def norm_borough(b=None, city=None, zip_=None) -> str | None:
    for v in (b, city):
        if isinstance(v, str) and v.strip():
            k = re.sub(r"\s+", " ", v.strip().lower().replace(",", "")).replace("(nyc)", "").strip()
            if k in BORO_ALIASES and BORO_ALIASES[k]:
                return BORO_ALIASES[k]
            if k in QUEENS_TOWNS:
                return "Queens" if k != "east new york" else "Brooklyn"
            if k.startswith("brooklyn"):
                return "Brooklyn"
    return borough_from_zip(zip_)


def zip5(s) -> str | None:
    m = re.search(r"\b(1[01]\d{3})(?:-\d{4})?\b", str(s or ""))
    return m.group(1) if m else None


def is_nyc(borough=None, zip_=None, lat=None, lon=None) -> bool:
    if borough in ("Manhattan", "Brooklyn", "Queens", "Bronx", "Staten Island"):
        return True
    if borough_from_zip(zip_):
        return True
    try:
        la, lo = float(lat), float(lon)
        return 40.49 <= la <= 40.92 and -74.27 <= lo <= -73.68
    except (TypeError, ValueError):
        return False


def clip(s, n=200) -> str | None:
    if not isinstance(s, str):
        return None
    s = re.sub(r"\s+", " ", s).strip()
    return s[:n] if s else None


# ------------------------------------------------------------------ evidence --
MUSIC_RX = re.compile(
    r"\b(live music|live band|live jazz|jazz|blues|concerts?|gigs?|open mic|singer-songwriter|bands?|"
    r"orchestra|chamber music|symphony|recital|choir|gospel|salsa|bachata|cumbia|reggae|dancehall|soca|"
    r"afrobeats?|hip[- ]hop|punk|hardcore|indie|rock|metal|folk|bluegrass|country music|americana|"
    r"experimental music|noise|new music|classical|opera|cabaret|piano bar|music venue|showcase|"
    r"performances?|acoustic|DJ sets?|vinyl|record store|listening (bar|room)|soundsystem|sound system|"
    r"music|musicians?|bandshell|amphitheat(er|re)|performing arts|concert hall)\b", re.I)
EXCLUDE_RX = {
    "comedy": re.compile(r"\b(comedy|stand[- ]?up|comedian|improv)\b", re.I),
    "karaoke": re.compile(r"\bkaraoke\b", re.I),
    "trivia": re.compile(r"\b(trivia|quiz night|pub quiz)\b", re.I),
    "theatre": re.compile(r"\b(broadway|off-broadway|theat(er|re)|plays?|musical theat|drama)\b", re.I),
    "dueling_pianos": re.compile(r"\bduel(l)?ing pianos?\b", re.I),
    "drag": re.compile(r"\bdrag (show|brunch)\b", re.I),
}
DJ_VINYL = re.compile(r"\b(vinyl|all[- ]vinyl|record (bar|selector)|selector|hi-?fi|listening (bar|room))\b", re.I)
DJ_COMPOSER = re.compile(r"\b(composer|producer set|live set|modular|electronic composer|live pa)\b", re.I)
DJ_ANY = re.compile(r"\bdj\b|\bdjs\b|\bdj set", re.I)


def music_evidence(text, url=None, kind="text", max_items=3) -> list[dict]:
    if not isinstance(text, str) or not text:
        return []
    out = []
    for m in MUSIC_RX.finditer(text):
        a = max(0, m.start() - 80)
        out.append({"kind": kind, "match": m.group(0).lower(), "excerpt": clip(text[a:a + 200]), "url": url})
        if len(out) >= max_items:
            break
    return out


def exclusion_signals(text) -> list[str]:
    if not isinstance(text, str):
        return []
    return [k for k, rx in EXCLUDE_RX.items() if rx.search(text)]


def dj_evidence(text) -> str:
    if not isinstance(text, str) or not DJ_ANY.search(text):
        return "none"
    if DJ_VINYL.search(text):
        return "vinyl"
    if DJ_COMPOSER.search(text):
        return "composer"
    return "generic"


# ------------------------------------------------------------------ rows --
def _jsonify(v):
    if v is None or (isinstance(v, float) and pd.isna(v)):
        return None
    if isinstance(v, str):
        return v
    if isinstance(v, (list, dict, tuple, set)):
        v = list(v) if isinstance(v, (set, tuple)) else v
        return json.dumps(v, ensure_ascii=False, default=str) if v else None
    return json.dumps(v, default=str)


_SEQ = 0


def obs(source: str, source_type: str, source_record_id, **kw) -> dict:
    """Build one observation row with normalization applied."""
    assert source_type in SOURCE_TYPES, source_type
    r = {c: None for c in COLUMNS}
    r.update({k: v for k, v in kw.items() if k in r})
    extra_keys = {k: v for k, v in kw.items() if k not in r}
    if extra_keys:
        ex = r.get("extras") if isinstance(r.get("extras"), dict) else {}
        ex.update(extra_keys)
        r["extras"] = ex
    r["source"], r["source_type"] = source, source_type
    r["source_record_id"] = None if source_record_id is None else str(source_record_id)
    r["run_id"] = RUN_ID
    r["fetched_at"] = r.get("fetched_at") or datetime.now(timezone.utc).isoformat(timespec="seconds")
    for c in ("name", "legal_name", "dba", "address_raw", "street", "city", "category_raw", "status_raw"):
        if isinstance(r[c], str):
            r[c] = re.sub(r"\s+", " ", r[c]).strip() or None
    r["zip"] = zip5(r["zip"]) or zip5(r["address_raw"])
    r["borough"] = norm_borough(r["borough"], r["city"], r["zip"])
    r["phone"] = norm_phone(r["phone"])
    for c in ("website", "contact_url", "calendar_url", "ical_url", "rss_url", "source_url"):
        r[c] = norm_url(r[c])
    if r["website"] and SOCIAL_RX.search(urlsplit(r["website"]).netloc):
        soc = r["socials"] if isinstance(r["socials"], list) else []
        soc.append(r["website"]); r["socials"] = soc; r["website"] = None
    if isinstance(r["socials"], list):
        r["socials"] = sorted({u for u in (norm_url(x) for x in r["socials"]) if u})
    for c in ("email", "booking_email"):
        if isinstance(r[c], str):
            r[c] = r[c].strip().lower().removeprefix("mailto:") or None
    for c in FLOAT_COLS:
        try:
            r[c] = float(r[c]) if r[c] not in (None, "") else None
            if r[c] == 0:
                r[c] = None
        except (TypeError, ValueError):
            r[c] = None
    if r["dj_evidence"] is None:
        r["dj_evidence"] = "none"
    for c in ("capacity",):
        try:
            r[c] = int(float(r[c])) if r[c] not in (None, "") else None
        except (TypeError, ValueError):
            r[c] = None
    if r["jsonld_events"] is not None:
        r["jsonld_events"] = bool(r["jsonld_events"])
    for c in JSON_COLS:
        r[c] = _jsonify(r[c])
    for c in ("bin", "bbl"):
        if r[c] is not None:
            v = re.sub(r"\.0$", "", str(r[c]).strip())
            r[c] = v if v and v not in ("0", "1000000", "2000000", "3000000", "4000000", "5000000") else None
    global _SEQ
    _SEQ += 1
    h = hashlib.sha1(f"{source}|{r['source_record_id']}|{RUN_ID}|{r['name']}|{r['address_raw']}|{_SEQ}|{os.getpid()}".encode()).hexdigest()
    r["obs_id"] = h[:20]
    return r


def frame(rows: list[dict]) -> pd.DataFrame:
    df = pd.DataFrame(rows, columns=COLUMNS)
    for c in COLUMNS:
        if c in FLOAT_COLS:
            df[c] = pd.to_numeric(df[c], errors="coerce").astype("float64")
        elif c == "capacity":
            df[c] = pd.to_numeric(df[c], errors="coerce").astype("Int64")
        elif c == "jsonld_events":
            df[c] = df[c].astype("boolean")
        else:
            df[c] = df[c].astype("string")
    return df


def obs_path(source: str, shard: str | None = None) -> Path:
    return OBS_DIR / (f"{source}__{shard}.parquet" if shard else f"{source}.parquet")


def write(source: str, rows: list[dict], shard: str | None = None) -> int:
    """Append rows to observations/<source>[__shard].parquet (append-only across runs).
    Files that would exceed ~45 MB are rolled over to <name>.<n>.parquet."""
    if not rows:
        return 0
    from .geo import apply_cache
    new = apply_cache(frame(rows))
    p = obs_path(source, shard)
    if p.exists():
        old = pd.read_parquet(p)
        if p.stat().st_size > 40e6:
            n = 1
            while p.with_suffix(f".{n}.parquet").exists():
                n += 1
            p.rename(p.with_suffix(f".{n}.parquet"))
            out = new
        else:
            out = pd.concat([old, new], ignore_index=True)
    else:
        out = new
    out = frame(out.to_dict("records"))
    out.to_parquet(p, index=False, compression="zstd")
    return len(rows)


def read_all() -> pd.DataFrame:
    fs = sorted(OBS_DIR.glob("*.parquet"))
    if not fs:
        return frame([])
    return pd.concat([pd.read_parquet(f) for f in fs], ignore_index=True)
