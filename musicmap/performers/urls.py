"""Performer link normalisation and classification.

classify(url) -> (link_type, url_norm, role) where role is 'anchor' (identity evidence), 'supporting'
(corroborates only), 'other' (kept, never evidence) or 'generic' (blacklisted: homepages, track/playlist URLs,
search pages, link-in-bio roots).
"""
from __future__ import annotations

import re
from urllib.parse import unquote, urlsplit

from musicmap.eventdedupe.norm import canon_url

ANCHOR_TYPES = ("instagram", "website", "spotify", "apple_music", "bandcamp", "soundcloud", "youtube", "tidal",
                "deezer", "audiomack")
SUPPORT_TYPES = ("songkick", "resident_advisor", "dice", "ticketmaster", "eventbrite", "bandsintown", "musicbrainz",
                 "donyc", "jambase")

IG_RESERVED = {"p", "reel", "reels", "explore", "stories", "tv", "accounts", "about", "developer", "legal", "direct",
               "web", "s", "tags"}
SC_RESERVED = {"discover", "search", "stream", "upload", "you", "charts", "pages", "mobile", "signin", "terms-of-use",
               "people", "tags", "stations"}
AM_RESERVED = {"search", "trending", "playlist", "song", "album", "podcast", "world", "about", "premium", "dashboard"}

# hosts that are never a performer's own website (platforms, socials, venues seen as performer links, hosting roots)
NOT_WEBSITE = re.compile(
    r"(^|\.)(facebook\.com|fb\.me|fb\.com|myspace\.com|twitter\.com|x\.com|tiktok\.com|threads\.net|linkedin\.com|"
    r"linktr\.ee|linkin\.bio|beacons\.ai|lnk\.to|lnk\.bio|ffm\.to|smarturl\.it|hypeddit\.com|bit\.ly|tinyurl\.com|"
    r"google\.com|goo\.gl|wikipedia\.org|imdb\.com|allmusic\.com|discogs\.com|last\.fm|genius\.com|"
    r"smallslive\.com|mezzrow\.com|cafewha\.com|bluenotejazz\.com|birdlandjazz\.com|jazzstandard\.com|"
    r"wix\.com|wixsite\.com|squarespace\.com|godaddy\.com|wordpress\.com|blogspot\.com|tumblr\.com|"
    r"patreon\.com|venmo\.com|paypal\.com|cash\.app|gofundme\.com|reverbnation\.com|sonicbids\.com|"
    r"music\.amazon\.com|amazon\.com|pandora\.com|napster\.com|iheart\.com|shazam\.com|vimeo\.com|"
    r"eventbrite\.[a-z.]+|ticketmaster\.com|livenation\.com|dice\.fm|ra\.co|songkick\.com|bandsintown\.com|"
    r"seetickets\.us|axs\.com|tixr\.com|donyc\.com|jambase\.com|ohmyrockness\.com|nycjazzrecord\.com|"
    r"musicbrainz\.org|terrablues\.com|nebulanewyork\.com|apple\.com|spotify\.com|soundcloud\.com|"
    r"bandcamp\.com|youtube\.com|youtu\.be|instagram\.com|tidal\.com|deezer\.com|audiomack\.com)$", re.I)


def _segs(path: str) -> list[str]:
    return [unquote(s) for s in path.split("/") if s]


def classify(url) -> tuple[str, str, str] | None:
    if not isinstance(url, str) or not url.strip():
        return None
    raw = url.strip()
    if raw.startswith("//"):
        raw = "https:" + raw
    if "://" not in raw:
        raw = "https://" + raw
    try:
        sp = urlsplit(raw)
    except ValueError:
        return None
    h = re.sub(r"^(www\d?|m|mobile|open|play)\.", "", (sp.hostname or "").lower())
    if h == "spotify.com":
        h = "open.spotify.com"
    segs = _segs(sp.path)
    low = [s.lower() for s in segs]
    # locale prefixes
    if low and re.fullmatch(r"intl-[a-z]{2}|[a-z]{2}(-[a-z]{2})?", low[0]) and h in (
            "open.spotify.com", "deezer.com", "tidal.com"):
        segs, low = segs[1:], low[1:]

    if h in ("instagram.com", "instagr.am"):
        if len(segs) >= 1 and low[0] not in IG_RESERVED and re.fullmatch(r"[a-z0-9._]{1,30}", low[0]):
            return "instagram", f"instagram.com/{low[0]}", "anchor"
        return "instagram", f"instagram.com/{'/'.join(low)}", "generic"
    if h == "open.spotify.com":
        if len(low) >= 2 and low[0] == "artist" and re.fullmatch(r"[0-9a-z]{22}", low[1], re.I):
            return "spotify", f"spotify:artist:{segs[1]}", "anchor"
        return "spotify", f"spotify:{'/'.join(segs)}", "generic"
    if h in ("music.apple.com", "itunes.apple.com"):
        m = re.search(r"/artist/(?:[^/]+/)?(?:id)?(\d{5,})", sp.path)
        if m:
            return "apple_music", f"apple:artist:{m.group(1)}", "anchor"
        return "apple_music", f"apple:{sp.path}", "generic"
    if h.endswith(".bandcamp.com") and h != "bandcamp.com":
        sub = h[: -len(".bandcamp.com")]
        if sub in ("daily", "blog", "get", "f4", "s4", "t4"):
            return "bandcamp", f"bandcamp:{sub}", "generic"
        return "bandcamp", f"bandcamp:{sub}", "anchor"
    if h == "bandcamp.com":
        return "bandcamp", "bandcamp.com/" + "/".join(low), "generic"
    if h == "soundcloud.com":
        if len(low) == 1 and low[0] not in SC_RESERVED:
            return "soundcloud", f"soundcloud.com/{low[0]}", "anchor"
        return "soundcloud", "soundcloud.com/" + "/".join(low), "generic"
    if h in ("youtube.com", "youtu.be", "music.youtube.com"):
        if low and low[0] == "subscription_center":
            m = re.search(r"add_user=([\w.-]+)", sp.query or "", re.I)
            return ("youtube", f"youtube:user:{m.group(1).lower()}", "anchor") if m else ("youtube",
                                                                                          "youtube:subscription_center",
                                                                                          "generic")
        if len(segs) >= 2 and low[0] == "channel" and re.fullmatch(r"uc[\w-]{22}", low[1]):
            return "youtube", f"youtube:channel:{segs[1]}", "anchor"
        if len(segs) >= 1 and segs[0].startswith("@"):
            return "youtube", f"youtube:@{low[0][1:]}", "anchor"
        if len(segs) >= 2 and low[0] in ("c", "user"):
            return "youtube", f"youtube:{low[0]}:{low[1]}", "anchor"
        if len(segs) == 1 and low[0] not in ("watch", "playlist", "results", "shorts", "embed", "feed", "live") \
                and h == "youtube.com":
            return "youtube", f"youtube:c:{low[0]}", "anchor"
        return "youtube", "youtube:" + "/".join(low), "generic"
    if h in ("tidal.com", "listen.tidal.com"):
        if "artist" in low and low.index("artist") + 1 < len(low) and low[low.index("artist") + 1].isdigit():
            return "tidal", f"tidal:artist:{low[low.index('artist') + 1]}", "anchor"
        return "tidal", "tidal:" + "/".join(low), "generic"
    if h == "deezer.com":
        if len(low) >= 2 and low[0] == "artist" and low[1].isdigit():
            return "deezer", f"deezer:artist:{low[1]}", "anchor"
        return "deezer", "deezer:" + "/".join(low), "generic"
    if h == "audiomack.com":
        if len(low) >= 1 and low[0] not in AM_RESERVED and (len(low) == 1 or low[1] in ("songs", "albums")):
            return "audiomack", f"audiomack.com/{low[0]}", "anchor"
        return "audiomack", "audiomack.com/" + "/".join(low), "generic"
    # supporting platform artist pages
    if h == "songkick.com":
        m = re.match(r"/artists/(\d+)", sp.path)
        return ("songkick", f"songkick:artist:{m.group(1)}", "supporting") if m else ("songkick", h, "generic")
    if h == "ra.co":
        m = re.match(r"/dj/([\w-]+)", sp.path, re.I)
        return ("resident_advisor", f"ra:dj:{m.group(1).lower()}", "supporting") if m else ("resident_advisor", h,
                                                                                              "generic")
    if h == "dice.fm":
        m = re.match(r"/artist/([\w-]+)", sp.path, re.I)
        return ("dice", f"dice:artist:{m.group(1).lower()}", "supporting") if m else ("dice", h, "generic")
    if h == "bandsintown.com":
        m = re.search(r"/a/(\d+)", sp.path)
        return ("bandsintown", f"bit:artist:{m.group(1)}", "supporting") if m else ("bandsintown", h, "generic")
    if h == "ticketmaster.com":
        m = re.search(r"/artist/(\d+)", sp.path)
        return ("ticketmaster", f"tm:artist:{m.group(1)}", "supporting") if m else ("ticketmaster", h, "generic")
    if h == "musicbrainz.org":
        m = re.search(r"/artist/([0-9a-f-]{36})", sp.path)
        return ("musicbrainz", f"mbid:{m.group(1)}", "supporting") if m else ("musicbrainz", h, "generic")
    if h == "donyc.com":
        m = re.match(r"/artists/([\w-]+)", sp.path)
        return ("donyc", f"donyc:artist:{m.group(1).lower().strip('-')}", "supporting") if m else ("donyc", h,
                                                                                                    "generic")
    if h == "jambase.com":
        m = re.match(r"/band/([\w-]+)", sp.path)
        return ("jambase", f"jambase:band:{m.group(1).lower()}", "supporting") if m else ("jambase", h, "generic")
    # social / link-in-bio / everything else that is not a website
    if NOT_WEBSITE.search(h):
        kind = "facebook" if "facebook" in h or h == "fb.me" else ("myspace" if "myspace" in h else
                                                                   ("linkinbio" if h in ("linktr.ee", "linkin.bio",
                                                                                         "beacons.ai", "lnk.bio")
                                                                    else "other"))
        return kind, canon_url(raw) or h, "other"
    # official website: the site root (or one short language/home segment); deeper pages are not identity
    cu = canon_url(raw)
    if not cu or "." not in h:
        return None
    if not segs or (len(segs) == 1 and low[0] in ("home", "index.html", "index.php", "en", "music", "about",
                                                       "bio", "home.html")):
        return "website", h, "anchor"
    return "website_page", cu, "other"
