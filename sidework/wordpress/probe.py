"""Side work: sort WordPress venue sites by the events plugin they use, and by whether they offer a structured feed.

Reads inventory/venue_platform_inventory.csv (from main). Probes every venue in the pool that has no collector yet
(not Ticketmaster, has a website) whose builder is WordPress or unknown. Per site, at most:
  home page, /wp-json/ (REST index: namespaces), /wp-json/wp/v2/types (post types), the calendar page,
  /events/ when the calendar page is just the home page.
Uses the venue-site Ctx (project User-Agent, >= 2 s between requests to a host, robots.txt read and logged,
403/429 never retried around). Writes sidework/wordpress/probe_out/<venue_key>.json and probe.csv.
"""
from __future__ import annotations

import csv
import json
import re
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from urllib.parse import urljoin, urlsplit

from musicmap.venuesite.adapters import Ctx
from musicmap.events import ld

OUT = Path("sidework/wordpress/probe_out")
INV = Path("inventory/venue_platform_inventory.csv")

PLUGIN_RE = re.compile(r"/wp-content/plugins/([a-z0-9_\-]+)/", re.I)
ICAL_RE = re.compile(r"""(?:href|src)=["']([^"']*(?:\.ics\b|[?&]ical=1|webcal:|ical-feed|[?&]feed=ical|outlook-ical)[^"']*)["']""", re.I)
REST_LINK_RE = re.compile(r"""<link[^>]+rel=["']https://api\.w\.org/["'][^>]*href=["']([^"']+)["']""", re.I)
WP_RE = re.compile(r"wp-content/|wp-includes/|/wp-json/|<meta name=[\"']generator[\"'] content=[\"']WordPress", re.I)
CLASS_HINTS = {  # strict markers seen in rendered markup (used only next to the plugin folder evidence)
    "the-events-calendar": r"tribe-events-",
    "events-manager": r"\bem-(?:event|calendar|events-list|item)\b|class=\"em ",
    "modern-events-calendar": r"\bmec-(?:wrap|event-article|calendar)",
    "eventON": r"\bajde_evcal|\beventon_list_event\b|\bevo_",
    "wp-event-solution": r"\betn-event",
}
EVENT_TYPE_RE = re.compile(r"event|show|concert|gig|perform|calendar|program|happening", re.I)


def base_of(url: str) -> str:
    u = url if "://" in url else "https://" + url
    s = urlsplit(u)
    return f"{s.scheme}://{s.netloc}"


def pool() -> list[dict]:
    rows = list(csv.DictReader(INV.open()))
    out = []
    for r in rows:
        if r["needs"] == "existing collector" or not r["website"] or "ticketmaster" in r["needs"].lower():
            continue
        b = (r["site_builder"] or "").lower()
        if b and "wordpress" not in b:
            continue
        out.append(r)
    return out


def scan_html(html: str, url: str) -> dict:
    plugins = sorted(set(m.lower() for m in PLUGIN_RE.findall(html)))
    hints = sorted(k for k, rx in CLASS_HINTS.items() if re.search(rx, html))
    ical = sorted(set(urljoin(url, m) for m in ICAL_RE.findall(html)))[:8]
    try:
        n_ld = len(list(ld.events_in(html)))
    except Exception:  # noqa: BLE001
        n_ld = -1
    rest = REST_LINK_RE.findall(html)
    return {"url": url, "is_wp": bool(WP_RE.search(html)), "plugins": plugins, "class_hints": hints,
            "ical_links": ical, "jsonld_events": n_ld, "rest_link": rest[0] if rest else None,
            "bytes": len(html)}


def probe(r: dict) -> dict:
    vid = r["venue_key"]
    ctx = Ctx(f"sidework-wp-{vid}")
    site = r["website"].split(",")[0].strip()
    base = base_of(site)
    cal = r["calendar_url"] or base + "/"
    res = {"venue_key": vid, "venue_name": r["venue_name"], "rank": r["phase2_rank"], "base": base,
           "calendar_url": cal, "inventory_platform": r["platform"], "inventory_builder": r["site_builder"],
           "pages": [], "rest": None, "types": None, "errors": []}
    home = ctx.get(base + "/")
    if home.ok:
        res["pages"].append(scan_html(home.body, home.url))
        base = base_of(home.url)          # follow redirects (www, https)
        res["base"] = base
    else:
        res["errors"].append(f"home {home.status}")
    is_wp = any(p["is_wp"] for p in res["pages"])
    if is_wp or not home.ok:
        j, p = ctx.get_json(base + "/wp-json/")
        if j and isinstance(j, dict):
            is_wp = True
            res["rest"] = {"status": p.status, "namespaces": j.get("namespaces") or [],
                           "event_routes": sorted(k for k in (j.get("routes") or {})
                                                  if re.search(r"event|calendar|show", k, re.I))[:60]}
            t, p2 = ctx.get_json(base + "/wp-json/wp/v2/types")
            if t and isinstance(t, dict):
                res["types"] = {k: {"rest_base": v.get("rest_base"), "name": v.get("name")}
                                for k, v in t.items() if isinstance(v, dict)}
            else:
                res["types"] = {"status": p2.status}
        else:
            res["rest"] = {"status": p.status, "namespaces": None}
    if is_wp:
        targets = []
        if cal.rstrip("/") != base.rstrip("/") and base_of(cal) == base:
            targets.append(cal)
        elif cal.rstrip("/") == base.rstrip("/") or base_of(cal) != base:
            if base_of(cal) != base and cal:
                targets.append(cal)
            targets.append(base + "/events/")
        for u in targets[:2]:
            pg = ctx.get(u)
            if pg.ok:
                res["pages"].append(scan_html(pg.body, pg.url))
            else:
                res["errors"].append(f"{u} {pg.status}")
    res["is_wp"] = is_wp
    res["robots_disallowed"] = ctx.disallowed
    res["requests"] = ctx.log
    (OUT / f"{vid}.json").write_text(json.dumps(res, indent=1))
    return res


def main(argv: list[str]) -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    rows = pool()
    if argv:
        rows = [r for r in rows if r["venue_key"] in argv]
    print(f"pool: {len(rows)} venues", flush=True)
    with ThreadPoolExecutor(max_workers=10) as ex:
        results = list(ex.map(probe_safe, rows))
    with (OUT / "probe.csv").open("w", newline="") as fh:
        w = csv.writer(fh)
        w.writerow(["rank", "venue_key", "venue_name", "base", "is_wp", "plugins", "class_hints", "rest_status",
                    "namespaces", "event_types", "jsonld_events", "ical_links", "robots_disallowed", "errors"])
        for x in results:
            pl = sorted({p for pg in x.get("pages", []) for p in pg["plugins"]})
            hints = sorted({h for pg in x.get("pages", []) for h in pg["class_hints"]})
            rest = x.get("rest") or {}
            types = x.get("types") or {}
            et = sorted(f"{k}:{v.get('rest_base')}" for k, v in types.items()
                        if isinstance(v, dict) and EVENT_TYPE_RE.search(k))
            w.writerow([x.get("rank"), x["venue_key"], x.get("venue_name"), x.get("base"), x.get("is_wp"),
                        " ".join(pl), " ".join(hints), rest.get("status"), " ".join(rest.get("namespaces") or []),
                        " ".join(et), max([pg["jsonld_events"] for pg in x.get("pages", [])] or [0]),
                        " ".join(sorted({i for pg in x.get("pages", []) for i in pg["ical_links"]}))[:400],
                        len(x.get("robots_disallowed") or []), "; ".join(x.get("errors") or [])])
    print("done", flush=True)


def probe_safe(r: dict) -> dict:
    try:
        return probe(r)
    except Exception as e:  # noqa: BLE001
        print(f"error {r['venue_key']}: {type(e).__name__} {e}", flush=True)
        return {"venue_key": r["venue_key"], "venue_name": r["venue_name"], "rank": r["phase2_rank"],
                "errors": [f"{type(e).__name__}: {e}"[:200]], "pages": []}


if __name__ == "__main__":
    main(sys.argv[1:])
