"""Performer name folding, stylisation equality, and reading the performer's name off a fetched page."""
from __future__ import annotations

import json
import re
import unicodedata

SEP_RX = re.compile(r"\s+[|–—\-:·•»/~]\s+|\s*\|\s*")
SUFFIX_RX = re.compile(r"\b(official( web)?( site| website| page| store| music)?|home( page)?|homepage|welcome( to)?|"
                       r"music|website|site|bandcamp|soundcloud|spotify|youtube|instagram photos and videos|"
                       r"instagram|listen and stream free music, albums, new releases, photos, videos|"
                       r"stream .* on soundcloud|discography|songs|albums|tour dates|bio|biography)\s*$", re.I)
GENERIC_PAGE = {"home", "welcome", "index", "music", "official site", "official website", "untitled", "about",
                "spotify", "soundcloud", "bandcamp", "youtube", "instagram", "login", "log in", "page not found",
                "404", "access denied", "just a moment", "attention required"}


def fold(s) -> str:
    if not isinstance(s, str):
        return ""
    s = unicodedata.normalize("NFKD", s).encode("ascii", "ignore").decode().lower()
    s = s.replace("&", " and ").replace("+", " and ")
    s = re.sub(r"[’'`]", "", s)
    s = re.sub(r"[^a-z0-9]+", " ", s).strip()
    s = re.sub(r"^the ", "", s)
    return s


def segments(text: str) -> list[str]:
    """candidate names inside a page title: 'Julien Baker | Official Site' -> ['Julien Baker | Official Site',
    'Julien Baker', 'Official Site']; Instagram 'Name (@h) • Instagram photos and videos' -> 'Name'."""
    if not isinstance(text, str):
        return []
    t = text.strip()
    t = re.sub(r"\s*\(@[\w.]+\)", "", t)
    t = re.sub(r"\s*on (Instagram|SoundCloud|Spotify|Apple Music|YouTube|Bandcamp).*$", "", t, flags=re.I)
    t = re.sub(r"^(Listen to|Stream|Music by)\s+", "", t, flags=re.I)
    t = re.sub(r"\s*\|\s*Spotify$|\s*- YouTube$|\s*on Apple Music$", "", t, flags=re.I)
    out = [t]
    parts = [p.strip() for p in SEP_RX.split(t) if p and p.strip()]
    out += parts
    for p in list(out):
        q = SUFFIX_RX.sub("", p).strip(" -|:")
        if q and q != p:
            out.append(q)
    seen, res = set(), []
    for o in out:
        if o and o not in seen:
            seen.add(o)
            res.append(o)
    return res


FIELD_RANK = {"og:title": 0, "bandcamp:title": 0, "ld:MusicGroup": 0, "ld:Person": 0, "ld:PerformingGroup": 0,
              "og:site_name": 1, "twitter:title": 1, "h1_0": 2, "title": 2, "ld:Organization": 2, "ld:WebSite": 3,
              "ld:ProfilePage": 2, "h1_1": 3, "h1_2": 3, "author": 4}


def name_on_page(names_json, perf_names: list[str]) -> tuple[str | None, str | None, str | None]:
    """-> (match kind 'exact'|'stylisation'|None, the page's own styling, the field it was read from)."""
    try:
        names = json.loads(names_json) if isinstance(names_json, str) else []
    except ValueError:
        names = []
    targets = {}
    for n in perf_names:
        if isinstance(n, str) and n.strip():
            targets[n.strip()] = fold(n)
    best = None
    for field, val in names:
        for seg in segments(val):
            for orig, f in targets.items():
                if not f:
                    continue
                kind = None
                if seg.strip() == orig:
                    kind = "exact"
                elif fold(seg) == f:
                    kind = "stylisation"
                if kind:
                    rank = (0 if kind == "exact" else 1, FIELD_RANK.get(field.split("/")[0], 3), len(seg))
                    if best is None or rank < best[0]:
                        best = (rank, kind, seg.strip(), field)
    if best:
        return best[1], best[2], best[3]
    return None, None, None


def page_main_name(names_json) -> str | None:
    """the page's most prominent name (for 'names someone else' checks)."""
    try:
        names = json.loads(names_json) if isinstance(names_json, str) else []
    except ValueError:
        return None
    names = sorted(names, key=lambda x: FIELD_RANK.get(x[0].split("/")[0], 3))
    for field, val in names:
        segs = segments(val)
        cand = [s for s in segs[1:] if fold(s) not in GENERIC_PAGE] or segs
        if cand and fold(cand[0]) not in GENERIC_PAGE:
            return cand[0]
    return None


def stylisation_only(a: str, b: str) -> bool:
    return fold(a) == fold(b)
