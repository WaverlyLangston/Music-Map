"""What each venue usually hosts, for map fit: (music listings, all listings) and (DJ listings, all listings) by venue name.

A venue's own listing history is the best evidence of whether its shows are live music, and curated sources list a new
month late. So finished windows keep their counts in data/eventdisplay/venue_history/<window>.json and are added to the
current window's (2026-12-16). Events that only the venue's own site or its ticket page lists are left out of the music
share: they say nothing about whether curated music sources list the place (TicketWeb added 2026-12-30: its copies of
Birdland's and Mezzrow's own calendars had pulled rooms full of music below the bar).

  python -m musicmap.eventdisplay.venue_history     # write the counts of the window being built (run when it is final)
"""
from __future__ import annotations

import json
from collections import defaultdict
from pathlib import Path

OWN_LISTING = {"venue_site", "ticketweb_events"}      # the venue's own calendar, or the same calendar on its ticket seller
DIR = Path(__file__).resolve().parents[2] / "data/eventdisplay/venue_history"


def counts(obs) -> dict:
    """obs: one row per observation with event_id, source, title, venue_raw."""
    from musicmap.eventdisplay import fit as FIT
    from musicmap.eventdisplay.common import MUSIC_ONLY
    from musicmap.eventdisplay.text import clean_venue, key
    music, dj = defaultdict(lambda: [0, 0]), defaultdict(lambda: [0, 0])
    for _, gg in obs.groupby("event_id"):
        srcs = set(gg["source"])
        mus = bool(srcs & (MUSIC_ONLY - {"resident_advisor"}))
        djish = "resident_advisor" in srcs or bool(FIT.DJ_WORD.search(" ".join(gg["title"].dropna())))
        for vk in {key(clean_venue(v) or "") for v in gg["venue_raw"].dropna()} - {""}:
            if not srcs <= OWN_LISTING:
                music[vk][1] += 1
                music[vk][0] += int(mus)
            dj[vk][1] += 1
            dj[vk][0] += int(djish)
    return {"music": dict(music), "dj": dict(dj)}


def with_history(obs) -> tuple[dict, dict]:
    """This window's counts plus every other window's on file -> (music, dj) as {venue key: (k, n)}."""
    from musicmap import window
    out = counts(obs)
    for f in sorted(DIR.glob("*.json")):
        if f.stem == window.label():
            continue
        for kind, d in json.loads(f.read_text()).items():
            for k, (a, n) in d.items():
                c = out[kind].setdefault(k, [0, 0])
                out[kind][k] = [c[0] + a, c[1] + n]
    return tuple({k: tuple(v) for k, v in out[kind].items()} for kind in ("music", "dj"))


if __name__ == "__main__":
    from musicmap import window
    from musicmap.eventdisplay.build import load
    DIR.mkdir(parents=True, exist_ok=True)
    fn = DIR / f"{window.label()}.json"
    fn.write_text(json.dumps(counts(load()[1]), separators=(",", ":")))
    print("written", fn)
