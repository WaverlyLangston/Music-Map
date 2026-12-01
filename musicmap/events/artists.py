"""Artists table: split billing, normalize, resolve to MusicBrainz (+ official site / socials URLs)."""
from __future__ import annotations

import hashlib
import json
import re

import pandas as pd

from .. import config
from ..fetch import Fetcher
from ..match.normalize import norm_name

SPLIT_RX = re.compile(r"\s+(?:w/|with|feat\.?|ft\.?|featuring|\+|/|&|and|x)\s+|,\s*|\s+\|\s+|\s+-\s+", re.I)
NOISE_RX = re.compile(r"\b(live|presents?|tour|album release|record release|show|concert|night|party|"
                      r"tickets?|sold out|early show|late show|free|tribute|dj set|in concert)\b", re.I)
NON_ARTIST = re.compile(r"\b(open mic|jam session|karaoke|trivia|brunch|comedy|bingo|happy hour|private event|closed)\b", re.I)
MB = "https://musicbrainz.org/ws/2/artist"
MB_MAX_LOOKUPS = 400


from ..quality import EVENTY, STOP_ARTISTS


def clean_list(names) -> list[str]:
    out = []
    for n in names or []:
        n = re.sub(r"\s+", " ", str(n)).strip(" ,;:-–")
        if n and n.lower() not in STOP_ARTISTS and n not in out and len(norm_name(n)) >= 2:
            out.append(n)
    return out


def split_title(title: str) -> list[str]:
    """Best-effort artists from a billing line. Conservative: event-like fragments are not artists."""
    if not title or NON_ARTIST.search(title):
        return []
    if ":" in title:  # "Series Name: Headliner" -> the part after the colon is the act
        left, right = title.split(":", 1)
        if EVENTY.search(left) or len(left.split()) >= 3:
            title = right
    t = re.sub(r"^[^:]{2,40}\bpresents?\s*:?\s*", "", title, flags=re.I)  # "Promoter presents: X"
    t = re.sub(r"[\(\[].*?[\)\]]", " ", t)
    parts = [NOISE_RX.sub(" ", p).strip(" :-–") for p in SPLIT_RX.split(t)]
    parts = [re.sub(r"\s+", " ", p) for p in parts if p and len(p.strip()) > 1]
    parts = [p for p in parts if not EVENTY.search(p) and p.lower() not in STOP_ARTISTS and not re.search(r"\d{4}|\$\d", p)]
    return parts[:8]


def mb_eligible(name: str, structured: bool) -> bool:
    """MusicBrainz exact-name links are only trusted for performer lists, or for distinctive title-derived names."""
    n = norm_name(name)
    if EVENTY.search(name) or name.lower().strip() in STOP_ARTISTS:
        return False
    if structured:
        return len(n) >= 3
    return len(n) >= 6 and len(n.split()) >= 2


def aid(name: str) -> str:
    return "a_" + hashlib.sha1(norm_name(name).encode()).hexdigest()[:12]


def musicbrainz(f: Fetcher, name: str) -> dict:
    p = f.get(MB, params={"query": f'artist:"{name}"', "fmt": "json", "limit": 3}, max_age_h=24 * 30, check_robots=False)
    if not p.ok:
        return {}
    arts = p.json().get("artists", [])
    exact = [a for a in arts if norm_name(a["name"]) == norm_name(name) and a.get("score", 0) >= 95]
    if len(exact) != 1:  # ambiguous or absent: don't guess
        return {"mb_candidates": len(exact)}
    a = exact[0]
    d = f.get(f"{MB}/{a['id']}", params={"inc": "url-rels", "fmt": "json"}, max_age_h=24 * 30, check_robots=False)
    site, socials = None, {}
    if d.ok:
        for rel in d.json().get("relations", []):
            url = (rel.get("url") or {}).get("resource")
            if not url:
                continue
            if rel.get("type") == "official homepage" and not site:
                site = url
            elif rel.get("type") in ("social network", "bandcamp", "soundcloud", "youtube", "streaming"):
                host = re.sub(r"^https?://(www\.)?", "", url).split("/")[0].split(".")[0]
                socials.setdefault(host, url)
    return {"mbid": a["id"], "mb_score": a.get("score"), "website": site,
            "socials": json.dumps(socials) if socials else None, "mb_candidates": 1}


def build(E: pd.DataFrame) -> tuple[pd.DataFrame, pd.DataFrame]:
    prev = pd.read_parquet(config.DATA / "artists.parquet") if (config.DATA / "artists.parquet").exists() else pd.DataFrame()
    known = {r["artist_id"]: r for r in prev.to_dict("records")} if len(prev) else {}
    rows, links = {}, []
    structured = {}
    for ev in E.itertuples():
        for k, name in enumerate(ev.artists or [], 1):
            if getattr(ev, "artists_from", "structured") == "structured":
                structured[aid(str(name).strip())] = True
            name = str(name).strip()
            if not name or len(norm_name(name)) < 2:
                continue
            a = aid(name)
            rows.setdefault(a, known.get(a) or {"artist_id": a, "name": name, "name_norm": norm_name(name),
                                                "mbid": None, "website": None, "socials": None, "mb_score": None,
                                                "mb_checked": False})
            links.append({"event_id": ev.event_id, "artist_id": a, "billing_order": k})
    f = Fetcher("musicbrainz", min_interval=1.1)
    cleared = 0
    for a in rows.values():
        a["mb_eligible"] = mb_eligible(a["name"], structured.get(a["artist_id"], False))
        if not a["mb_eligible"] and a.get("mbid"):
            a.update(mbid=None, website=None, socials=None, mb_score=None); cleared += 1
    todo = [a for a in rows.values() if a["mb_eligible"] and not a.get("mb_checked")][:MB_MAX_LOOKUPS]
    for a in todo:
        a.update(musicbrainz(f, a["name"]))
        a["mb_checked"] = True
    print(f"artists: {len(rows)} · MB-eligible {sum(a['mb_eligible'] for a in rows.values())} · links cleared {cleared}")
    A = pd.DataFrame(list(rows.values()))
    cols = ["artist_id", "name", "name_norm", "mbid", "website", "socials", "mb_score", "mb_checked", "mb_eligible"]
    A = A.reindex(columns=cols) if len(A) else pd.DataFrame(columns=cols)
    EA = pd.DataFrame(links, columns=["event_id", "artist_id", "billing_order"]).drop_duplicates(["event_id", "artist_id"])
    return A, EA
