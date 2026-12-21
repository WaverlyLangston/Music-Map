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
Dropped listings are not returned. Every decision, kept or dropped, is written to
data/venuesites/musicfilter/<venue_id>.csv (title, url, Eventbrite category, decision, reason, the matched words with a
few words around them), so a checker can confirm both sides. Descriptions themselves go to the private store only.
config: everything `eventbrite_org` takes, plus
  music_filter: true            (required; off means plain eventbrite_org behaviour)
  filter_keep / filter_drop:    optional {event_id: note} hand decisions checked by a reviewer (none set yet)
"""
from __future__ import annotations

import csv
import html as htmlmod
import json
import re

from . import eventbrite_org as EO

VERSION = 2
DEST_API = "https://www.eventbrite.com/api/v3/destination/events/"
SC_API = "https://www.eventbrite.com/api/v3/events/{eid}/structured_content/"

# ---------------------------------------------------------------- word lists (rule ids: docs/events/music-scope.md)
ALWAYS_OUT = re.compile(r"\b(karaoke|trivia|quiz night|pub quiz|duel(?:l)?ing pianos?)\b", re.I)                  # M2
COMEDY = re.compile(r"\b(comedy|comedic|comedian|comedians|stand[- ]?up|standup|improv|sketch show|sketch comedy|"
                    r"roast|jokes|new material|new hour|hour special|one[- ]hour special|special taping|taping|"
                    r"podcast|live podcast|crowd work|open mic comedy|comedy open mic)\b", re.I)                       # M3
THEATRE = re.compile(r"\b(play|plays|playwright|staged reading|theat(?:er|re)|theatrical|musical|a new musical|"
                     r"one[- ](?:wo)?man show|solo show|monologues?|scene night|short plays|off[- ]broadway|"
                     r"cast of|directed by|drag show|burlesque|cabaret|clown|clowning|puppet\w*|magic show|"
                     r"magician)\b", re.I)                                                                             # M4/M8
DANCE = re.compile(r"\b(dance showcase|dance performance|dance company|dance theat\w+|choreograph\w*|ballet|"
                   r"contemporary dance|modern dance|dancers|movement piece|nutcracker)\b", re.I)                      # M4
OTHER = re.compile(r"\b(class|classes|workshop|lecture|talk|panel|discussion|book (?:launch|release|reading|club)|"
                   r"reading series|readings?|poetry|poets?|writers?|writing|write-in|shut up and write|storytelling|"
                   r"circus|cirkus|aerial|acrobat\w*|screening|film|movie|market|bazaar|networking|meetup|"
                   r"fitness|yoga|meditation|sound bath|therapy|therapist|cemetery|tour|exhibition|art show|"
                   r"gallery|auction|fundraiser gala|game night|bingo)\b", re.I)                                        # M6
DJ = re.compile(r"\b(dj|djs|dj set|dj'?s|deejay|dance party|dance parties|spin|spinning|spins|club night|"
                r"rave|party)\b", re.I)                                                                                 # M5
DJ_OK = re.compile(r"\b(vinyl|all[- ]vinyl|records? (?:only|night|swap)|45s|record collectors?|selector|"
                   r"composer|live set|live pa|modular|hi-?fi listening|listening (?:party|session|room))\b", re.I)  # M5
LIVE = re.compile(r"\b(live music|live band|live bands|band|bands|concert|concerts|gig|jam|jams|jam session|"
                  r"open jam|music open mic|musicians? open mic|open mic for musicians|songwriters?|singer[- ]"
                  r"songwriters?|singers?|sings?|vocalists?|choir|chorus|a cappella|acapella|orchestra|ensemble|"
                  r"quartet|quintet|trio|duo|big band|combo|recital|symphon\w*|chamber music|"
                  r"jazz|blues|folk|bluegrass|americana|country|rock|punk|post[- ]punk|hardcore|metal|indie rock|"
                  r"emo|shoegaze|garage rock|psych(?:edelic)?|grunge|hip[- ]hop|rap|rapper|mcs?|r&b|soul|funk|"
                  r"reggae|ska|dub|salsa|cumbia|afrobeat|highlife|gospel|klezmer|tango|flamenco|fado|samba|bossa|"
                  r"classical|new music|experimental music|noise|ambient|electronic music|synth\w*|"
                  r"acoustic|unplugged|guitar\w*|bass(?:ist)?|drum\w*|piano|pianist|keys|keyboardist|sax\w*|"
                  r"trumpet\w*|violin\w*|cello|cellist|fiddle|banjo|mandolin|harp|percussion\w*|"
                  r"album release|record release|ep release|single release|release show|tour|headlin\w+|"
                  r"opener|opening act|support from|full band|live set|set by|sets by|"
                  r"original music|original songs|songs|music by|musical guests?|live performances? (?:by|from)|"
                  r"performing (?:songs|music|originals)|plays? (?:music|songs|guitar|piano))\b", re.I)            # M1
# performance words: someone plays or sings here (a genre name alone is not this)
ACT = re.compile(r"\b(live music|live band|live bands|band|bands|concert|concerts|gig|jam session|open jam|jazz jam|"
                 r"music jam|jam night|jam band|"
                 r"music open mic|songwriters?|singer[- ]songwriters?|singers?|vocalists?|choir|chorus|a cappella|"
                 r"orchestra|ensemble|quartet|quintet|big band|recital|musicians?|guitar\w*|bassist|drummers?|"
                 r"pianist|keyboardist|sax\w*|trumpet\w*|violin\w*|cellist|fiddle|banjo|mandolin|harp|"
                 r"album release|record release|ep release|release show|full band|live set|original music|"
                 r"original songs|musical guests?|live performances? (?:by|from)|performing (?:songs|music|originals)|"
                 r"plays? (?:music|songs|guitar|piano))\b", re.I)
# words that look like music but are not evidence on these calendars
LIVE_FALSE = re.compile(r"\b(stand[- ]?up set|comedy set|tour of|cemetery tour|walking tour|musical theat\w+|"
                        r"a new musical|the musical|dance music|music charge|music fee|music by dj|"
                        r"trio of comedians|duo of comedians|open mic(?! for musicians))\b", re.I)


def _text(html: str | None) -> str:
    t = re.sub(r"<(?:br|/p|/div|/li|/h\d)[^>]*>", "\n", html or "", flags=re.I)
    t = htmlmod.unescape(re.sub(r"<[^>]+>", " ", t))
    return re.sub(r"[ \t\r\f\v]+", " ", re.sub(r"\n\s*\n+", "\n", t)).strip()


def _hits(rx, txt: str, n: int = 3) -> list[str]:
    out = []
    for m in rx.finditer(txt or ""):
        a, b = max(0, m.start() - 40), min(len(txt), m.end() + 40)
        out.append(re.sub(r"\s+", " ", txt[a:b]).strip())
        if len(out) >= n:
            break
    return out


def _words(rx, txt: str) -> list[str]:
    return sorted({m.group(0).lower() for m in rx.finditer(txt or "")})


def classify(title: str, desc: str, tags: dict) -> tuple[str, str, list[str]]:
    """-> (decision keep|drop, reason code, evidence snippets). tags: category, subcategory, format, organizer (list)."""
    cat, sub, fmt = tags.get("category") or "", tags.get("subcategory") or "", tags.get("format") or ""
    otags = " ".join(tags.get("organizer") or [])
    head = f"{title}\n{sub}\n{otags}"                        # the organizer's own labels for this listing
    body = re.sub(LIVE_FALSE, " ", desc or "")
    head_live = re.sub(LIVE_FALSE, " ", head)
    live_words = _words(LIVE, head_live) + _words(LIVE, body)
    live = sorted(set(live_words))
    strong_live = [w for w in live if w not in {"songs", "sings", "singers", "singer", "tour", "keys", "duo", "trio",
                                                "mc", "mcs", "noise", "ambient", "drum", "drums", "set by", "sets by",
                                                "opener", "headliner", "headlining", "piano", "bass", "rap", "dub"}]
    acts = sorted(set(_words(ACT, head_live) + _words(ACT, body)))
    ev = lambda rx: _hits(rx, title) + _hits(rx, desc)       # noqa: E731
    if ALWAYS_OUT.search(f"{title} {otags} {desc}"):
        return "drop", "M2_karaoke_trivia", ev(ALWAYS_OUT)
    comedy_head = COMEDY.search(head) or re.search(r"\bcomedy\b", sub, re.I)
    if comedy_head:
        return "drop", "M3_comedy", _hits(COMEDY, head) + _hits(COMEDY, desc, 2)
    music_cat = cat.lower() == "music"
    other_head = THEATRE.search(head) or DANCE.search(head) or OTHER.search(head) or \
        re.search(r"\b(theatre|theater|dance|film|literary|spoken word|circus|class)\b", sub, re.I)
    # the event's own text bills live music as the draw: a performance word plus another music word or the Music
    # category; when a DJ or dance party is in the text, genre names don't count (DJs spin genres too)
    dj_any = DJ.search(f"{title} {otags} {desc}")
    if dj_any:
        billed = len(acts) >= 1 and (len(acts) >= 2 or music_cat)
    else:
        billed = bool(acts) and (len(strong_live) >= 2 or music_cat)
    # the organizer filed it as theatre or dance: songs or a singer in the credits make a musical, not a concert (M4);
    # kept only when the title or the organizer's tags themselves bill music
    if re.search(r"\b(theatre|theater|dance|musical|opera)\b", sub, re.I) and not ACT.search(f"{title} {otags}"):
        return "drop", f"M4_filed_as_{sub.lower().replace(' ', '_')}", ev(THEATRE) + ev(DANCE) + ev(ACT)[:2]
    if other_head and not billed:
        return "drop", "M4_M6_not_music:" + (_words(THEATRE, head) + _words(DANCE, head) + _words(OTHER, head)
                                             + ([sub] if sub else []))[0], ev(THEATRE) + ev(DANCE) + ev(OTHER)
    if COMEDY.search(desc) and not billed:
        return "drop", "M3_comedy_in_description", _hits(COMEDY, desc)
    dj = dj_any or DJ_OK.search(title)
    if dj and not DJ_OK.search(f"{title} {otags} {desc}") and not billed:
        return "drop", "M5_dj_not_vinyl_or_composer", ev(DJ)
    if dj and DJ_OK.search(f"{title} {otags} {desc}") and not billed:
        return "keep", "M5_vinyl_or_composer_dj", ev(DJ_OK)
    if billed:
        why = "M1_live_music" + ("_in_mixed_listing" if other_head else "")
        return "keep", why, ev(LIVE)[:4]
    if strong_live or (music_cat and live):
        return "drop", "weak_music_evidence", ev(LIVE)[:3]
    return "drop", "no_music_evidence", []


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
    from ..settings import DATA
    ids = [str(it["source_event_id"]) for it in items if it.get("source_event_id") and in_window_guess(it)]
    meta = {}
    for i in range(0, len(ids), 50):
        j, _p = ctx.get_json(DEST_API, params={"event_ids": ",".join(ids[i:i + 50]), "page_size": 50,
                                               "include_parent_events": "true"}, max_age_h=12)
        for e in (j or {}).get("events") or []:
            meta[str(e.get("id"))] = e
    keep_ids, drop_ids = cfg.get("filter_keep") or {}, cfg.get("filter_drop") or {}
    out, rows = [], []
    for it in items:
        eid = str(it.get("source_event_id") or "")
        if not in_window_guess(it):
            out.append(it)          # outside the window: not emitted anyway; left as eventbrite_org gives it
            continue
        e = meta.get(eid) or {}
        tg = _tags(e)
        j, p = ctx.get_json(SC_API.format(eid=eid), params={"purpose": "listing"}, max_age_h=24)
        mods = (j or {}).get("modules") or []
        desc = "\n".join(_text(((m.get("data") or {}).get("body") or {}).get("text")) for m in mods
                         if m.get("type") == "text")
        if not desc:
            desc = (e.get("summary") or it.get("description") or "").strip()
        got_desc = bool(j)
        if eid in keep_ids:
            dec, why, evid = "keep", "hand_keep: " + str(keep_ids[eid]), []
        elif eid in drop_ids:
            dec, why, evid = "drop", "hand_drop: " + str(drop_ids[eid]), []
        elif not got_desc and not e:
            dec, why, evid = "drop", "no_description_fetched", []
        else:
            dec, why, evid = classify(it.get("title") or "", desc, tg)
        rows.append({"date": it.get("date"), "start": it.get("start"), "title": it.get("title"), "event_id": eid,
                     "event_url": it.get("event_url"), "venue": (it.get("extras") or {}).get("venue"),
                     "category": tg.get("category"), "subcategory": tg.get("subcategory"), "format": tg.get("format"),
                     "organizer_tags": "; ".join(tg["organizer"]), "artist_tags": "; ".join(tg["artists"]),
                     "description_chars": len(desc), "decision": dec, "reason": why,
                     "evidence": " | ".join(evid)[:600]})
        if dec != "keep":
            continue
        it["description"] = desc or it.get("description")
        it["extras"] = {**(it.get("extras") or {}), "music_filter": why,
                        **({"eventbrite_category": tg["category"]} if tg.get("category") else {}),
                        **({"eventbrite_subcategory": tg["subcategory"]} if tg.get("subcategory") else {}),
                        **({"eventbrite_artists": tg["artists"]} if tg["artists"] else {})}
        out.append(it)
    ctx.stats["music_filter"] = {"kept": sum(r["decision"] == "keep" for r in rows),
                                 "dropped": sum(r["decision"] != "keep" for r in rows)}
    d = DATA / "musicfilter"
    d.mkdir(parents=True, exist_ok=True)
    cols = list(rows[0]) if rows else ["date", "title", "decision", "reason"]
    with open(d / f"{ctx.venue_id}.csv", "w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=cols)
        w.writeheader()
        w.writerows(sorted(rows, key=lambda r: (r.get("start") or "", r.get("title") or "")))
    print(ctx.venue_id, "music_filter", json.dumps(ctx.stats["music_filter"]), flush=True)
    return out
