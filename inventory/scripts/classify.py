"""Classify each venue's site platform from discovery probe digests (no fetching)."""
import json, re, sys, os
from urllib.parse import urlsplit
import pandas as pd

REPO = os.environ.get("MUSICMAP_REPO", os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..")))
sys.path.insert(0, REPO)
from musicmap.venuesite import platforms as PF  # noqa: E402
from musicmap.venuesite.discover import CAL_RX, SKIP_RX  # noqa: E402


def is_cal_page(u):
    p = urlsplit(u or "").path
    return bool(CAL_RX.search(p)) and not SKIP_RX.search(u or "") and not notcal(u)

# calendar / listing tech -> (label, existing collector or None)
CAL = {
    "tribe": ("The Events Calendar (WordPress)", "tribe"),
    "tw_wp": ("TicketWeb WordPress plugin", "tw_wp"),
    "tw_list": ("TicketWeb listing", "tw_list"),
    "rockhouse": ("Rockhouse Partners (WordPress)", None),
    "eventon": ("EventON (WordPress)", None),
    "events_manager": ("Events Manager (WordPress)", None),
    "eventin": ("Eventin (WordPress)", None),
    "mec": ("Modern Events Calendar (WordPress)", None),
    "dice_widget": ("DICE widget", "dice_venue"),
    "venuepilot": ("VenuePilot widget", "venuepilot"),
    "seetickets": ("SeeTickets", None),
    "etix": ("Etix", None),
    "prekindle": ("Prekindle", None),
    "tixr": ("Tixr", None),
    "opendate": ("Opendate", None),
    "google_calendar": ("Google Calendar embed", "ical"),
    "ical_feed": ("iCal feed", "ical"),
    "inffuse": ("Inffuse calendar (Wix app)", "inffuse"),
    "viewcy": ("Viewcy", "viewcy"),
    "turntable": ("Turntable Tickets", "turntable"),
    "squarespace_events": ("Squarespace events", "squarespace_events"),
    "wix_events": ("Wix Events", None),
    "tockify": ("Tockify calendar", None),
    "elfsight": ("Elfsight widget (events calendar likely)", None),
    "spektrix": ("Spektrix", None),
    "tessitura": ("Tessitura (TNEW)", None),
    "churchcenter": ("Planning Center (Church Center)", None),
    "aeg": ("AEG Presents widget", None),
    "livenation": ("Live Nation venue site", None),
    "ovationtix": ("OvationTix", None),
    "axs": ("AXS", None),
    "ticketmaster": ("Ticketmaster", None),
    "bento": ("BentoBox (restaurant site)", None),
    "spothopper": ("SpotHopper (restaurant site)", None),
    "timely": ("Timely calendar", None),
    "localist": ("Localist calendar", None),
    "trumba": ("Trumba calendar", None),
    "showclix": ("ShowClix", None),
    "ticketleap": ("TicketLeap", None),
    "withfriends": ("Withfriends", None),
    "laylo": ("Laylo drops widget", None),
    "bandsintown": ("Bandsintown widget", None),
    "songkick": ("Songkick widget", None),
    "ra_widget": ("Resident Advisor widget", None),
    "seated": ("Seated widget", None),
    "showpass": ("Showpass", None),
    "boomtech": ("Boom calendar", None),
    "elfsight_events": ("Elfsight Event Calendar widget", None),
    "jsonld": ("schema.org JSON-LD events", "jsonld"),
}
# ticketing seller with a venue / organizer page a collector can read
SELLER = {"dice": ("DICE venue page", "dice_venue"), "eventbrite": ("Eventbrite organizer", "eventbrite_org"),
          "posh": ("Posh", None), "partiful": ("Partiful", None), "shotgun": ("Shotgun", None),
          "humanitix": ("Humanitix", None), "seetickets": ("SeeTickets", None), "etix": ("Etix", None),
          "tixr": ("Tixr", None), "ticketweb": ("TicketWeb", "tw_list"), "axs": ("AXS", None),
          "ticketmaster": ("Ticketmaster", None), "eventim": ("Eventim", None), "ovationtix": ("OvationTix", None),
          "prekindle": ("Prekindle", None), "opendate": ("Opendate", None), "venuepilot": ("VenuePilot", "venuepilot"),
          "ticketleap": ("TicketLeap", None), "showclix": ("ShowClix", None), "universe": ("Universe", None),
          "withfriends": ("Withfriends", None), "fever": ("Fever", None), "tix": ("Tix.com", None),
          "ticketspice": ("TicketSpice", None), "brownpapertickets": ("Brown Paper Tickets", None),
          "livenation": ("Live Nation", None), "simpletix": ("SimpleTix", None), "squadup": ("SquadUP", None)}
BUILDER = [("squarespace", "Squarespace"), ("wix", "Wix"), ("wordpress", "WordPress"), ("webflow", "Webflow"),
           ("shopify", "Shopify"), ("bento", "BentoBox"), ("spothopper", "SpotHopper"), ("godaddy", "GoDaddy"),
           ("cargo", "Cargo"), ("nextjs", "Next.js app")]
NOT_OWN = set(PF.HOST_PLATFORM.values())
NOTCAL_RX = re.compile(r"privat|past-events|/past|faq|cater|planning|rental|wedding|book-?(an?-)?event|contact|/about|/menu|/shop|/store|/news(?!-?events)", re.I)
def notcal(u):
    from urllib.parse import urlsplit as _u
    return bool(u) and bool(NOTCAL_RX.search(_u(u).path or ""))

OFFSITE_RX = re.compile(r"(^|\.)(bsky\.app|wa\.me|x\.com|twitter\.com|threads\.net|tiktok\.com|youtube\.com|"
                        r"youtu\.be|spotify\.com|apple\.com|google\.com|goo\.gl|maps\.app\.goo\.gl|yelp\.com|"
                        r"tripadvisor\.com|opentable\.com|resy\.com|sevenrooms\.com|tripleseat\.com|substack\.com)$")


def own_page_signals(pg):
    """Signals from one page of the venue's own site."""
    plats = set(pg.get("platforms") or [])
    sh = " ".join(pg.get("script_hosts") or [])
    api = " ".join(pg.get("api_hints") or [])
    ifr = " ".join(pg.get("iframes") or [])
    sk = json.dumps(pg.get("skeleton") or "")[:200000]
    feeds = " ".join(pg.get("feeds") or [])
    sig, ev = [], []

    def add(k, why):
        if k not in sig:
            sig.append(k); ev.append(why)
    if "tribe_events" in plats or "tribe/" in api: add("tribe", "tribe-events markup or REST API")
    if "wp_tw_ticketing" in plats: add("tw_wp", "tw- classes")
    if "wp_rockhouse" in plats: add("rockhouse", "rhp-events markup")
    if "eventon" in plats: add("eventon", "eventon/ajde_evcal markup")
    if "events-manager" in api or "em-cal" in sk or "em-event" in sk: add("events_manager", "events-manager plugin")
    if "eventin" in api: add("eventin", "eventin REST API")
    if re.search(r"\bmec-", sk) or "mec/v1" in api: add("mec", "mec- markup")
    if "widgets.dice.fm" in sh or "dice_widget" in plats: add("dice_widget", "DICE widget script/markup")
    if "venuepilot_widget" in plats: add("venuepilot", "VenuePilot widget")
    if "calendar.google.com" in ifr or "google_calendar" in plats: add("google_calendar", "Google Calendar embed")
    if "inffuse_calendar" in plats: add("inffuse", "Inffuse calendar")
    if "viewcy_widget" in plats: add("viewcy", "Viewcy embed")
    if "squarespace_events" in plats: add("squarespace_events", "Squarespace event list markup")
    wix = "wix" in plats or "parastorage" in sh or "wixstatic" in sh
    if "wix_events" in plats and wix: add("wix_events", "Wix site with events widget markup")
    if "tockify" in sh or "tockify" in ifr: add("tockify", "tockify script/embed")
    if "elfsight" in sh: add("elfsight", "elfsight script")
    if "spektrix" in sh or "spektrix" in ifr: add("spektrix", "spektrix web components")
    if "tnew" in sh.lower() or "tessitura" in sh.lower(): add("tessitura", "Tessitura script")
    if "churchcenter" in sh or "churchcenter" in ifr: add("churchcenter", "Church Center script")
    if "aegwebprod" in sh or "aegpresents" in sh: add("aeg", "AEG Presents widget script")
    if "livenationcdn" in sh: add("livenation", "Live Nation site assets")
    if "time.ly" in sh or "timely" in sh: add("timely", "Timely script")
    if "localist" in sh: add("localist", "Localist script")
    if "trumba" in sh: add("trumba", "Trumba script")
    if "turntabletickets.com" in sh + ifr + sk or ("turntable" in plats and "turntabletickets" in json.dumps(pg.get("ticket_links") or [])):
        add("turntable", "Turntable Tickets links/embed")
    if "embed.laylo.com" in sh: add("laylo", "Laylo embed")
    if re.search(r"\.ics\b", feeds + " " + json.dumps((pg.get("links") or {}).get("ical") or [])):
        add("ical_feed", "iCal feed link")
    if (pg.get("jsonld_events") or 0) > 0: add("jsonld", f"{pg.get('jsonld_events')} JSON-LD events")
    # widget-ish fingerprints that are really ticket links
    for fp, k in [("seetickets_widget", "seetickets"), ("etix_widget", "etix"), ("prekindle_widget", "prekindle"),
                  ("tixr_widget", "tixr"), ("opendate_widget", "opendate"), ("ticketweb_widget", "tw_list")]:
        if fp in plats: add(k, f"{fp} markup/links")
    b = []
    if "squarespace" in plats or "squarespace" in sh or "sqspcdn" in sh: b.append("squarespace")
    if wix: b.append("wix")
    if "wordpress" in plats: b.append("wordpress")
    if "webflow" in plats or "website-files.com" in sh: b.append("webflow")
    if "shopify" in plats: b.append("shopify")
    if "getbento" in sh: b.append("bento")
    if "spotapps" in sh: b.append("spothopper")
    if "wsimg.com" in sh: b.append("godaddy")
    if "cargo.site" in sh: b.append("cargo")
    if "nextjs" in plats: b.append("nextjs")
    return sig, ev, b


PRIO = ["elfsight_events", "bandsintown", "songkick", "ra_widget", "seated", "showpass", "boomtech", "tribe", "tw_wp", "rockhouse", "eventon", "events_manager", "eventin", "mec", "dice_widget", "venuepilot",
        "squarespace_events", "inffuse", "google_calendar", "ical_feed", "viewcy", "turntable", "wix_events", "tockify",
        "spektrix", "tessitura", "churchcenter", "aeg", "livenation", "timely", "localist", "trumba", "elfsight",
        "seetickets", "etix", "prekindle", "tixr", "opendate", "tw_list", "laylo", "jsonld"]
PRIO = [p for p in PRIO if p not in ("elfsight_events", "bandsintown", "songkick", "ra_widget", "seated", "showpass",
                                     "boomtech")]
PRIO = PRIO[:PRIO.index("elfsight")] + ["elfsight_events", "boomtech", "showpass", "seated", "bandsintown",
                                         "songkick", "ra_widget"] + PRIO[PRIO.index("elfsight"):]


def classify(d):
    pages = d.get("pages") or []
    own_hosts, own_ok, own_pages, third = set(), 0, [], []
    for pg in pages:
        u = pg.get("final_url") or pg.get("url") or ""
        tp = PF.platform_of_url(u)
        if OFFSITE_RX.search(PF.host(u) or ""):
            continue
        if tp:
            third.append((tp, pg))
        else:
            own_pages.append(pg)
            own_hosts.add(PF.host(u))
            if 0 < (pg.get("status") or 0) < 400 and not pg.get("blocked"):
                own_ok += 1
    sigs, evs, builders = [], {}, []
    cal_sigs = set()
    cal_pages = {}
    for pg in own_pages:
        if not (0 < (pg.get("status") or 0) < 400):
            continue
        s, e, b = own_page_signals(pg)
        u0 = pg.get('final_url') or pg.get('url')
        for k, w in zip(s, e):
            if is_cal_page(u0):
                cal_sigs.add(k)
            if k not in sigs:
                sigs.append(k); evs[k] = f"{w} on {u0}"
            elif is_cal_page(u0) and not is_cal_page(evs[k].split(" on ")[-1]):
                evs[k] = f"{w} on {u0}"
        builders += [x for x in b if x not in builders]
    # sellers: third-party pages that loaded + ticket links on own pages
    sellers = {}
    for tp, pg in third:
        st = pg.get("status") or 0
        path = urlsplit(pg.get("final_url") or pg.get("url") or "").path
        if tp in SELLER:
            kind = "venue/organizer page" if re.search(r"/(venue|o|organizer|groups|promo|orgs?|v)/", path) else "page"
            sellers.setdefault(tp, f"{tp} {kind} {'ok' if 0 < st < 400 else 'HTTP ' + str(st)}")
    tl = []
    for pg in own_pages:
        tl += pg.get("ticket_links") or []
    for t in tl:
        tp = PF.platform_of_url(t)
        if tp in SELLER:
            sellers.setdefault(tp, f"ticket links to {tp} on own site")
    blocked_own = own_pages and own_ok == 0
    best, bkey = None, (-1, -1, -1)
    for pg in own_pages:
        if not (0 < (pg.get("status") or 0) < 400):
            continue
        k = (0 if notcal(pg.get("final_url") or pg.get("url")) else 1, pg.get("own_dec_events") or 0, (pg.get("links") or {}).get("eventish") or 0)
        if k > bkey:
            best, bkey = pg, k
    first_url = next((pg.get("url") for pg in pages), "")
    return dict(cal_sigs=cal_sigs, cal_url=(best.get("final_url") or best.get("url")) if best else first_url,
                own_dec_events=bkey[1] if best else None, eventish_links=bkey[2] if best else None,
                own_hosts=sorted(h for h in own_hosts if h), own_pages_ok=own_ok, own_pages=len(own_pages),
                signals=[s for s in PRIO if s in sigs], evidence=evs, builders=builders, sellers=sellers,
                blocked_own=bool(blocked_own), n_pages=len(pages))


def decide(c):
    """-> platform, existing collector (name or ''), needs, confidence, note"""
    sig, sellers = c["signals"], c["sellers"]
    builder = ", ".join(dict(BUILDER).get(b, b) for b in c["builders"]) or ""
    if c["own_pages"] == 0 and not sellers:
        return "no website found", "", "find the venue's website first", "n/a", "no own site or seller page in the registry"
    if c["own_pages"] and c["blocked_own"] and not sellers:
        return "undetermined (site blocked or down)", "", "undetermined", "low", "own site did not load from Actions"
    soft = {"elfsight", "laylo"}
    cs = c.get("cal_sigs") or set()
    main = next((s for s in sig if s in cs and s != "jsonld" and s not in soft), None) or \
        next((s for s in sig if s not in ("jsonld",) and s not in soft), None)
    note = [f"{CAL[s][0]} present" for s in sig if s in soft]
    alts = [CAL[s][1] for s in sig if s != main and CAL[s][1]] + \
           [SELLER[t][1] for t in c["sellers"] if SELLER[t][1]]
    alts = list(dict.fromkeys(a for a in alts if a))
    if main:
        label, coll = CAL[main]
        if coll is None and alts:
            note.append("an existing collector may cover it instead: " + ", ".join(alts))
        loose = main in ("seetickets", "etix", "prekindle", "tixr", "opendate", "tw_list", "laylo", "elfsight",
                         "wix_events", "eventon", "events_manager")
        conf = "high" if (main in (c.get("rendered_sigs") or set()) and main in cs) or (not loose and main in cs) \
            else "medium"
        others = [CAL[x][0] for x in sig if x not in (main, "jsonld") and x not in soft]
        if others:
            note.append("also seen on the site: " + ", ".join(others))
            if conf == "high" and any(x in cs for x in sig if x not in (main, "jsonld")):
                conf = "medium"
        if len(c.get("own_hosts") or []) > 1:
            note.append("registry lists more than one website; check the evidence URL is the venue's own")
        return label, coll or "", ("existing collector" if coll else f"new platform collector: {label}"), conf, "; ".join(note)
    if "jsonld" in sig:
        return CAL["jsonld"][0], "jsonld", "existing collector", "high", ""
    # no calendar tech on own site: fall back to a seller page the venue uses
    for tp in ["dice", "eventbrite", "venuepilot", "ticketweb", "seetickets", "tixr", "etix", "prekindle", "opendate",
               "posh", "partiful", "shotgun", "humanitix", "ovationtix", "axs", "ticketmaster", "eventim", "livenation",
               "ticketleap", "showclix", "universe", "withfriends", "fever", "tix", "ticketspice", "brownpapertickets",
               "simpletix", "squadup"]:
        if tp in sellers:
            label, coll = SELLER[tp]
            own = ("own site did not load" if c["own_pages"] and c["own_pages_ok"] == 0 else
                   f"own site ({builder or 'hand-built'}) shows no known calendar platform")
            n = f"{own}; sells through {label} ({sellers[tp]})"
            if not coll and alts:
                n += "; an existing collector may cover it: " + ", ".join(alts)
            return f"{label} (seller)", coll or "", ("existing collector" if coll else f"new platform collector: {label}"), "medium", n
    if c["own_pages_ok"] == 0:
        return "undetermined (site blocked or down)", "", "undetermined", "low", "own site did not load from Actions"
    n = list(note)
    if not c.get("eventish_links") and not c.get("own_dec_events") and not c.get("dec_dates_rendered"):
        n.append("no event list found on the pages probed (may have no public calendar)")
        conf = "low"
    else:
        n.append(f"event-like links {c.get('eventish_links')}, December dates seen "
                 f"{max(c.get('own_dec_events') or 0, c.get('dec_dates_rendered') or 0)}")
        conf = "medium"
    return f"custom site ({builder or 'hand-built'})", "", "custom site collector", conf, "; ".join(n)


RFP = {"tribe_events": "tribe", "wp_tw_ticketing": "tw_wp", "wp_rockhouse": "rockhouse", "eventon": "eventon",
       "events_manager": "events_manager", "mec": "mec", "dice_widget": "dice_widget", "venuepilot_widget": "venuepilot",
       "google_calendar": "google_calendar", "inffuse_calendar": "inffuse", "viewcy_widget": "viewcy",
       "squarespace_events": "squarespace_events", "tockify": "tockify",
       "elfsight_events": "elfsight_events", "spektrix": "spektrix",
       "churchcenter": "churchcenter", "aeg": "aeg", "bandsintown_widget": "bandsintown",
       "songkick_widget": "songkick", "ra_widget": "ra_widget", "seated": "seated", "showpass": "showpass",
       "boomtech": "boomtech", "localist": "localist", "trumba": "trumba", "seetickets_widget": "seetickets",
       "etix_widget": "etix", "prekindle_widget": "prekindle", "tixr_widget": "tixr", "opendate_widget": "opendate",
       "ticketweb_widget": "tw_list"}


def render_signals(rd):
    """-> dict like classify() output pieces from a rendered digest."""
    sig, evs, b, sellers = [], {}, [], {}
    cal = set()
    ok = 0; blocked = 0; n = 0; best = None; bkey = (-1, -1, -1, -1)
    for pg in rd.get("pages") or []:
        n += 1
        st = pg.get("status") or 0
        u = pg.get("final_url") or pg.get("url")
        if OFFSITE_RX.search(PF.host(u) or "") or PF.platform_of_url(u):
            continue
        if st in (403, 429) or pg.get("bot_wall"):
            blocked += 1
        if not (0 < st < 400) or pg.get("bot_wall"):
            continue
        ok += 1
        fp = set(pg.get("fp") or [])
        hosts = " ".join(pg.get("request_hosts") or [])
        hints = " ".join(pg.get("request_hints") or [])
        frames = " ".join(pg.get("frames") or [])

        def add(k, why):
            if is_cal_page(u):
                cal.add(k)
            if k not in sig:
                sig.append(k); evs[k] = f"{why} on {u} (rendered)"
        wix = "wix" in fp or "parastorage" in hosts or "wixstatic" in hosts
        for f, k in RFP.items():
            if f in fp:
                add(k, f"{f} in rendered page")
        if "widgets.dice.fm" in hosts or "dice.fm" in hints and "widget" in hints:
            add("dice_widget", "loads the DICE widget")
        if "calendar.google.com" in frames:
            add("google_calendar", "Google Calendar iframe")
        if "turntabletickets" in hosts + frames:
            add("turntable", "loads Turntable Tickets")
        if "venuepilot" in hosts + hints:
            add("venuepilot", "calls VenuePilot")
        if "tockify" in hosts:
            add("tockify", "loads Tockify")
        if wix and re.search(r"wix-events|events-server|wix-one-events", hints + " " + " ".join(fp), re.I) and \
                ("wix_events_app" in fp or re.search(r"wix-events|events-server", hints)):
            add("wix_events", "Wix site calling the Wix Events service")
        if "spektrix" in hosts: add("spektrix", "loads Spektrix")
        if "aegwebprod" in hosts or "aegpresents" in hosts: add("aeg", "loads the AEG Presents widget")
        if "livenationcdn" in hosts: add("livenation", "Live Nation site assets")
        if re.search(r"tessitura|tnew", hosts, re.I): add("tessitura", "loads Tessitura")
        if re.search(r"time\.ly|timely\.fun", hosts, re.I): add("timely", "loads Timely")
        if (pg.get("jsonld_events") or 0) > 0:
            add("jsonld", f"{pg.get('jsonld_events')} JSON-LD events")
        for tp, links in (pg.get("seller_links") or {}).items():
            if tp in SELLER:
                cnt = next((x for x in links if x.startswith("n=")), "")
                sellers.setdefault(tp, f"links to {tp} on own site ({cnt.replace('n=', '')} links, rendered)")
        if "squarespace" in fp or "sqspcdn" in hosts or "squarespace" in hosts: b.append("squarespace")
        if wix: b.append("wix")
        if "wordpress" in fp: b.append("wordpress")
        if "webflow" in fp or "website-files.com" in hosts: b.append("webflow")
        if "shopify" in fp or "cdn.shopify" in hosts: b.append("shopify")
        if "getbento" in hosts: b.append("bento")
        if "spotapps" in hosts: b.append("spothopper")
        if "wsimg.com" in hosts: b.append("godaddy")
        if "cargo.site" in hosts: b.append("cargo")
        k2 = (0 if notcal(pg.get("final_url") or pg.get("url")) else 1, pg.get("jsonld_events") or 0, pg.get("eventish_links") or 0, pg.get("dec_dates_in_text") or 0)
        if k2 > bkey:
            best, bkey = pg, k2
    return dict(cal=cal, sig=sig, evs=evs, builders=list(dict.fromkeys(b)), sellers=sellers, ok=ok, blocked=blocked, n=n,
                best=best, bkey=bkey)


def merge(c, rs):
    """Fold rendered signals into classify() output."""
    if rs is None:
        c["rendered"] = "not rendered"
        return c
    c["cal_sigs"] = set(c.get("cal_sigs") or set()) | rs["cal"]
    c.setdefault("rendered_sigs", set()).update(rs["sig"])
    for k in rs["sig"]:
        if k not in c["signals"]:
            c["signals"].append(k); c["evidence"][k] = rs["evs"][k]
    c["signals"] = [s for s in PRIO if s in c["signals"]]
    if "tw_wp" in c["signals"] and "tw_list" not in c["signals"] and "ticketweb" not in c["sellers"]:
        c["signals"].remove("tw_wp")         # "tw-" alone is also Tailwind's class prefix (SpotHopper sites)
    c["builders"] = list(dict.fromkeys(c["builders"] + rs["builders"]))
    for k, v in rs["sellers"].items():
        c["sellers"].setdefault(k, v)
    if rs["ok"]:
        c["own_pages_ok"] = max(c["own_pages_ok"], rs["ok"])
        c["own_pages"] = max(c["own_pages"], rs["n"])
        c["blocked_own"] = False
        bp = rs["best"]
        c["eventish_links"] = max(c.get("eventish_links") or 0, bp.get("eventish_links") or 0)
        c["dec_dates_rendered"] = bp.get("dec_dates_in_text")
        if (bp.get("eventish_links") or 0) > 0 and (notcal(c.get("cal_url")) or (not notcal(bp.get("final_url") or bp.get("url")) and (bp.get("eventish_links") or 0) >= (c.get("eventish_links") or 0))):
            c["cal_url"] = bp.get("final_url") or bp.get("url")
    elif rs["n"] and not c["own_pages_ok"]:
        c["own_pages"] = max(c["own_pages"], rs["n"])
        c["blocked_own"] = True
    c["rendered"] = f"{rs['ok']}/{rs['n']} pages loaded" + (f", {rs['blocked']} blocked" if rs["blocked"] else "")
    return c
