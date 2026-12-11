"""Platform fingerprints: from a URL (cheap, registry seeding) and from page HTML (discovery, health checks)."""
from __future__ import annotations

import re
from urllib.parse import urlsplit

# host suffix -> platform (ticketing / listing / calendar vendors)
HOST_PLATFORM = {
    "dice.fm": "dice", "link.dice.fm": "dice", "ticketweb.com": "ticketweb", "seetickets.us": "seetickets",
    "wl.seetickets.us": "seetickets", "etix.com": "etix", "prekindle.com": "prekindle", "tixr.com": "tixr",
    "opendate.io": "opendate", "venuepilot.co": "venuepilot", "venuepilot.com": "venuepilot",
    "eventbrite.com": "eventbrite", "ticketmaster.com": "ticketmaster", "livenation.com": "livenation",
    "axs.com": "axs", "showclix.com": "showclix", "ticketfly.com": "ticketfly", "universe.com": "universe",
    "eventim.us": "eventim", "songkick.com": "songkick", "bandsintown.com": "bandsintown", "ra.co": "resident_advisor",
    "residentadvisor.net": "resident_advisor", "donyc.com": "donyc", "ohmyrockness.com": "ohmyrockness",
    "posh.vip": "posh", "partiful.com": "partiful", "humanitix.com": "humanitix", "shotgun.live": "shotgun",
    "ticketleap.com": "ticketleap", "ticketleap.events": "ticketleap", "brownpapertickets.com": "brownpapertickets",
    "squadup.com": "squadup", "holdmyticket.com": "holdmyticket", "ovationtix.com": "ovationtix",
    "tix.com": "tix", "simpletix.com": "simpletix", "tock.com": "tock", "resy.com": "resy", "opentable.com": "opentable",
    "smallslive.com": "smallslive", "calendar.google.com": "google_calendar", "instagram.com": "instagram",
    "facebook.com": "facebook", "linktr.ee": "linktree", "withfriends.co": "withfriends", "ticketspice.com": "ticketspice",
    "freshtix.com": "freshtix", "stubwire.com": "stubwire", "yapsody.com": "yapsody", "audienceview.com": "audienceview",
    "showpass.com": "showpass", "fever.up": "fever", "feverup.com": "fever", "mixily.com": "mixily",
}
SOCIAL = {"instagram", "facebook", "linktree"}
TICKETING = {p for p in HOST_PLATFORM.values()} - SOCIAL - {"songkick", "bandsintown", "donyc", "ohmyrockness",
                                                            "resident_advisor", "google_calendar", "resy", "opentable",
                                                            "tock"}

# HTML fingerprints: (platform, regex). Ordered: embeds/widgets first, then site builders.
HTML_FP = [
    ("tribe_events", r"tribe-events|/wp-json/tribe/events|the-events-calendar"),
    ("wp_rockhouse", r"rhp-events|rockhouse-partners|rhpSingleEvent"),
    ("wp_tw_ticketing", r"class=\"tw-|tw-section|tw-name"),
    ("eventon", r"eventon|ajde_evcal"),
    ("dice_widget", r"widgets\.dice\.fm|dice-event-list|DiceEventListWidget"),
    ("seetickets_widget", r"seetickets\.us/(?:event|wafform)|seetickets-list"),
    ("ticketweb_widget", r"ticketweb\.com/(?:event|venue)"),
    ("etix_widget", r"etix\.com/ticket"),
    ("prekindle_widget", r"prekindle\.com/(?:events|promo|embed)"),
    ("tixr_widget", r"tixr\.com/(?:groups|e/)"),
    ("opendate_widget", r"opendate\.io"),
    ("venuepilot_widget", r"venuepilot\.(?:co|com)|vp-widget"),
    ("eventbrite_widget", r"eventbrite\.com/(?:e|o)/|eventbrite-widget"),
    ("google_calendar", r"calendar\.google\.com/calendar/(?:embed|ical)"),
    ("squarespace_events", r"eventlist-event|sqs-block-calendar|eventitem-title"),
    ("squarespace", r"static1\.squarespace\.com|Squarespace"),
    ("inffuse_calendar", r"plugin\.eventscalendar\.co|inffuse"),
    ("viewcy_widget", r"viewcy(?:embed)?\.com"),
    ("turntable", r"turntabletickets\.com|turntable"),
    ("wix_events", r"wix-events|events-widget|wixstatic.*events"),
    ("wix", r"static\.wixstatic\.com|wix\.com"),
    ("wordpress", r"wp-content|wp-json"),
    ("webflow", r"webflow\.(?:js|com)"),
    ("shopify", r"cdn\.shopify\.com"),
    ("nextjs", r"__NEXT_DATA__"),
    ("jsonld_event", r"\"@type\"\s*:\s*\"(?:Music)?Event\""),
]


def host(url: str | None) -> str | None:
    if not isinstance(url, str) or not url.strip():
        return None
    u = url.strip()
    if "://" not in u:
        u = "http://" + u
    h = urlsplit(u).netloc.lower().split("@")[-1].split(":")[0]
    return h[4:] if h.startswith("www.") else h


def platform_of_url(url: str | None) -> str | None:
    h = host(url)
    if not h:
        return None
    for suf, p in HOST_PLATFORM.items():
        if h == suf or h.endswith("." + suf):
            return p
    if re.search(r"\.ics(\?|$)", url or ""):
        return "ical"
    return None


def platforms_in_html(html: str) -> list[str]:
    return [p for p, rx in HTML_FP if re.search(rx, html or "", re.I)]


# Group A = a collector exists (adapters.py built-ins or plat/<name>.py). Platform names here are the URL platforms
# and HTML fingerprints above. Group B = known platform without a collector. Group C = custom site (no platform).
GROUP_A = {"tribe_events": "tribe", "wp_tw_ticketing": "tw_wp", "ticketweb_widget": "tw_list", "ticketweb": "tw_list",
           "squarespace_events": "squarespace_events", "viewcy_widget": "viewcy", "viewcy": "viewcy",
           "venuepilot_widget": "venuepilot", "venuepilot": "venuepilot", "eventbrite_widget": "eventbrite_org",
           "eventbrite": "eventbrite_org", "turntable": "turntable", "google_calendar": "ical", "ical": "ical",
           "inffuse_calendar": "inffuse", "jsonld_event": "jsonld"}
GROUP_B = {"dice_widget", "dice", "seetickets_widget", "seetickets", "etix_widget", "etix", "prekindle_widget",
           "prekindle", "tixr_widget", "tixr", "opendate_widget", "opendate", "wp_rockhouse", "eventon", "wix_events",
           "showclix", "ticketleap", "humanitix", "posh", "partiful", "shotgun", "squadup", "ovationtix", "universe",
           "axs", "ticketmaster", "livenation", "holdmyticket", "simpletix", "withfriends", "fever", "tix",
           "brownpapertickets", "ticketspice", "freshtix", "stubwire", "yapsody", "showpass", "mixily", "audienceview",
           "eventim"}


def group_of(platforms: list[str]) -> tuple[str, str | None]:
    """-> ('A', collector) / ('B', platform) / ('C', None). A wins when any listed platform has a collector."""
    for p in platforms:
        if p in GROUP_A:
            return "A", GROUP_A[p]
    for p in platforms:
        if p in GROUP_B:
            return "B", p
    return "C", None
