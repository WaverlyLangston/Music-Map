"""Eventbrite organizer with a per-event music filter read from each event's own text (vet-venue-map-work, 2026-12-21).

For organizers whose listings mix music with comedy, theatre, dance, talks, writing and circus nights under similar
titles (Union Hall, Brooklyn Art Haus), a title filter can't tell them apart. This adapter collects exactly as
`eventbrite_org` does (same items, prices, charges, doors), then for every in-window listing reads:
- the organizer's own category, subcategory, format and tags, from Eventbrite's public listing API
  `/api/v3/destination/events/?event_ids=<up to 50 ids>` (the same call the site's search pages make), and
- the event's own description, from its public structured content
  `/api/v3/events/<id>/structured_content/?purpose=listing` (the "About this event" text modules).
Each listing then gets one decision with a reason code, following docs/events/music-scope.md:
  M2  karaoke, trivia, dueling pianos: out, even with live music
  M3  comedy (title, category, subcategory or organizer tags say comedy): out
  M4/M6  theatre, dance, talks, classes, writing, readings, circus, screenings, markets: out unless the event's own
      text bills live music as the draw (a concert inside a theatre listing is kept and the reason says so)
  M5  DJ or dance party: out unless the text says vinyl or composer/live set, or also bills live music
  M1  kept only with clear live-music evidence in the title, description or tags (band, concert, jam, songwriters,
      a genre, instruments, ...). Eventbrite's "Music" category alone is not enough (DJ parties use it too).
  none  no music evidence: out
  M4  filed by the organizer as Theatre or Dance: out unless the title or tags themselves bill music (v2; songs
      and a singer in a play's credits make a musical, not a concert)
Since 2026-12-30 every listing is returned: the decision is written on it as a filter tag (rule FT4) and the filter
stage (musicmap/eventdisplay/filters.py) acts on it, so all filtering happens in one place. What was decided is in
data/eventdisplay/filter_log.parquet. Descriptions themselves go to the private store only.
config: everything `eventbrite_org` takes, plus
  music_filter: true            (required; off means plain eventbrite_org behaviour)
  filter_keep / filter_drop:    optional {event_id: note} hand decisions checked by a reviewer (none set yet)
"""
from __future__ import annotations

import html as htmlmod
import json
import re

from ...events.eventbrite_tags import classify, tag as eb_tag  # noqa: F401
from . import eventbrite_org as EO

VERSION = 3
DEST_API = "https://www.eventbrite.com/api/v3/destination/events/"
SC_API = "https://www.eventbrite.com/api/v3/events/{eid}/structured_content/"

def _text(html: str | None) -> str:
    t = re.sub(r"<(?:br|/p|/div|/li|/h\d)[^>]*>", "\n", html or "", flags=re.I)
    t = htmlmod.unescape(re.sub(r"<[^>]+>", " ", t))
    return re.sub(r"[ \t\r\f\v]+", " ", re.sub(r"\n\s*\n+", "\n", t)).strip()


def _tags(e: dict) -> dict:
    out = {"organizer": [], "artists": []}
    for t in e.get("tags") or []:
        p, name = t.get("prefix"), (t.get("display_name") or "").strip()
        if p == "EventbriteCategory":
            out["category"] = name
        elif p == "EventbriteSubCategory":
            out["subcategory"] = name
        elif p == "EventbriteFormat":
            out["format"] = name
        elif p == "OrganizerTag":
            out["organizer"].append(name)
        elif p == "EventbriteArtist":
            out["artists"].append(name)
    return out


def collect(ctx, cfg: dict) -> list[dict]:
    items = EO.collect(ctx, cfg)
    if not cfg.get("music_filter"):
        return items
    from ..adapters import in_window_guess
    ids = [str(it["source_event_id"]) for it in items if it.get("source_event_id") and in_window_guess(it)]
    meta = {}
    for i in range(0, len(ids), 50):
        j, _p = ctx.get_json(DEST_API, params={"event_ids": ",".join(ids[i:i + 50]), "page_size": 50,
                                               "include_parent_events": "true"}, max_age_h=12)
        for e in (j or {}).get("events") or []:
            meta[str(e.get("id"))] = e
    keep_ids, drop_ids = cfg.get("filter_keep") or {}, cfg.get("filter_drop") or {}
    for it in items:
        eid = str(it.get("source_event_id") or "")
        if not in_window_guess(it):
            continue                # outside the window: not emitted anyway; left as eventbrite_org gives it
        e = meta.get(eid) or {}
        tg = _tags(e)
        j, _p = ctx.get_json(SC_API.format(eid=eid), params={"purpose": "listing"}, max_age_h=24)
        mods = (j or {}).get("modules") or []
        desc = "\n".join(_text(((m.get("data") or {}).get("body") or {}).get("text")) for m in mods
                         if m.get("type") == "text")
        if not desc:
            desc = (e.get("summary") or it.get("description") or "").strip()
        if eid in keep_ids or eid in drop_ids:
            t = [{"rule": "EB", "tag": "by_hand", "where": "listing", "verdict": "keep" if eid in keep_ids else "drop",
                  "match": str(keep_ids.get(eid) or drop_ids.get(eid))}]
        elif not j and not e:
            t = [{"rule": "EB", "tag": "no_description_fetched", "where": "listing", "verdict": "drop"}]
        else:
            t = eb_tag(it.get("title"), desc, filed=tg)
        it["description"] = desc or it.get("description")
        ex = it.get("extras") or {}
        it["extras"] = {**ex, "filter_tags": (ex.get("filter_tags") or []) + t,
                        **({"eventbrite_category": tg["category"]} if tg.get("category") else {}),
                        **({"eventbrite_subcategory": tg["subcategory"]} if tg.get("subcategory") else {}),
                        **({"eventbrite_artists": tg["artists"]} if tg["artists"] else {})}
    n = [t["verdict"] for it in items for t in (it.get("extras") or {}).get("filter_tags") or [] if t.get("rule") == "EB"]
    ctx.stats["music_filter"] = {"music": n.count("keep"), "tagged not music": n.count("drop")}
    print(ctx.venue_id, "music_filter", json.dumps(ctx.stats["music_filter"]), flush=True)
    return items
