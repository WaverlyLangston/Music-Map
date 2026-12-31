"""What Eventbrite's own filing and an event's text say about it, as filter tags (rule FT4).

`classify` reads one Eventbrite listing: title, full description and the organizer's own category, subcategory, format
and tags. It came from the Union Hall / Brooklyn Art Haus reader (2026-12-21), where it dropped listings; since
2026-12-30 every Eventbrite reader only records its answer and the filter stage (eventdisplay/filters.py) decides.
"""
from __future__ import annotations

import re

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
    if ALWAYS_OUT.search(f"{title} {otags}"):           # not the description: "karaoke after the set" (FT5)
        return "drop", "M2_karaoke_trivia", ev(ALWAYS_OUT)
    comedy_head = COMEDY.search(head) or re.search(r"\bcomedy\b", sub, re.I)
    if comedy_head:
        return "drop", "M3_comedy", _hits(COMEDY, head) + _hits(COMEDY, desc, 2)
    music_cat = cat.lower() == "music"
    other_head = THEATRE.search(head) or DANCE.search(head) or OTHER.search(head) or \
        re.search(r"\b(theatre|theater|(?<!DJ/)dance|film|literary|spoken word|circus|class)\b", sub, re.I)
    # the event's own text bills live music as the draw: a performance word plus another music word or the Music
    # category; when a DJ or dance party is in the text, genre names don't count (DJs spin genres too)
    dj_any = DJ.search(f"{title} {otags} {desc}")
    if dj_any:
        billed = len(acts) >= 1 and (len(acts) >= 2 or music_cat)
    else:
        billed = bool(acts) and (len(strong_live) >= 2 or music_cat)
    # the organizer filed it as theatre or dance: songs or a singer in the credits make a musical, not a concert (M4);
    # kept only when the title or the organizer's tags themselves bill music
    # (not "Music / DJ/Dance", which is Eventbrite's name for club nights)
    if not music_cat and re.search(r"\b(theatre|theater|dance|musical|opera)\b", sub, re.I) and not ACT.search(f"{title} {otags}"):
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


def of_category(category: str | None) -> dict:
    """'Performing & Visual Arts / Comedy / Performance' -> {category, subcategory, format} (the API reader's text)."""
    p = [x.strip() for x in (category or "").split(" / ") if x.strip()]
    return {"category": p[0] if p else "", "subcategory": p[1] if len(p) >= 3 else "",
            "format": p[-1] if len(p) >= 2 else ""}


def tag(title, desc, category=None, tags=None, filed: dict | None = None) -> list[dict]:
    """One tag with the verdict: rule EB, tag = the reason, match = the words it rests on."""
    from .schema import redact
    dec, why, ev = classify(title or "", desc or "", filed or {**of_category(category), "organizer": list(tags or [])})
    return [{"rule": "EB", "tag": why, "where": "listing", "verdict": dec, "match": redact(" | ".join(ev)[:200]) or None}]
