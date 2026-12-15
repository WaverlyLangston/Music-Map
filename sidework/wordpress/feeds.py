"""Side work, step 2: for each WordPress venue site found by probe.py (sidework/wordpress/wp_sites.json), look at the
data it exposes: its event-like REST post types (first page, 10 items), the Events Manager iCal/RSS feeds when that
plugin is present, the calendar page itself (saved, trimmed), and up to 3 linked event pages (JSON-LD count, saved).
Same polite Ctx as the collectors. Writes sidework/wordpress/feeds_out/<venue_key>/.
"""
from __future__ import annotations

import json
import re
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from urllib.parse import urljoin, urlsplit

from musicmap.venuesite.adapters import Ctx
from musicmap.events import ld

SITES = Path("sidework/wordpress/wp_sites.json")
OUT = Path("sidework/wordpress/feeds_out")
CAP = 400_000


def trim_item(it: dict) -> dict:
    keep = {}
    for k, v in it.items():
        if k in ("_links", "yoast_head", "yoast_head_json", "guid"):
            continue
        if isinstance(v, dict) and "rendered" in v:
            v = v["rendered"]
        if isinstance(v, str) and len(v) > 2500:
            v = v[:2500] + "…"
        keep[k] = v
    return keep


def save(dirp: Path, name: str, body: str) -> None:
    (dirp / name).write_text(body[:CAP])


def run(site: dict) -> dict:
    vid = site["venue_key"]
    d = OUT / vid
    d.mkdir(parents=True, exist_ok=True)
    ctx = Ctx(f"sidework-wpfeeds-{vid}")
    base = site["base"].rstrip("/")
    res = {"venue_key": vid, "venue_name": site["venue_name"], "types": {}, "em": {}, "pages": []}
    links = []
    for typ, rb in (site.get("event_types") or {}).items():
        j, p = ctx.get_json(f"{base}/wp-json/wp/v2/{rb}", params={"per_page": 10})
        if isinstance(j, list):
            res["types"][typ] = {"status": p.status, "n": len(j), "keys": sorted(j[0].keys()) if j else []}
            (d / f"type_{typ}.json").write_text(json.dumps([trim_item(x) for x in j], indent=1)[:CAP])
            links += [x.get("link") for x in j if x.get("link")]
        else:
            res["types"][typ] = {"status": p.status}
    if "events-manager" in site.get("plugins", []):
        for u in (f"{base}/events.ics", f"{base}/events/feed/"):
            p = ctx.get(u)
            res["em"][u] = {"status": p.status, "ctype": p.content_type, "bytes": len(p.body or "")}
            if p.ok:
                save(d, "em_" + re.sub(r"\W+", "_", urlsplit(u).path) + ".txt", p.body)
    seen = set(site.get("pages") or [])
    for i, u in enumerate(site.get("pages") or []):
        if u.rstrip("/") == base and len(site["pages"]) > 1:
            continue
        p = ctx.get(u)
        if p.ok:
            save(d, f"page_{i}.html", p.body)
            n = len(ld.events_in(p.body))
            res["pages"].append({"url": p.url, "jsonld": n})
            host = urlsplit(base).netloc
            for m in re.findall(r"""href=["']([^"'#]+)["']""", p.body):
                full = urljoin(p.url, m)
                if urlsplit(full).netloc == host and re.search(r"/(event|events|show|shows|calendar|concert)s?/[^/?]+", full) \
                        and full not in seen:
                    links.append(full)
    done = 0
    for u in dict.fromkeys(links):
        if done >= 3 or u in seen:
            continue
        seen.add(u)
        p = ctx.get(u)
        if not p.ok:
            continue
        done += 1
        save(d, f"detail_{done}.html", p.body)
        res["pages"].append({"url": p.url, "jsonld": len(ld.events_in(p.body)), "detail": True})
    res["robots_disallowed"] = ctx.disallowed
    res["requests"] = ctx.log
    (d / "summary.json").write_text(json.dumps(res, indent=1))
    return res


def safe(site):
    try:
        return run(site)
    except Exception as e:  # noqa: BLE001
        print("error", site["venue_key"], type(e).__name__, e, flush=True)
        return {"venue_key": site["venue_key"], "error": str(e)[:200]}


def main(argv):
    sites = json.loads(SITES.read_text())
    if argv:
        sites = [s for s in sites if s["venue_key"] in argv]
    OUT.mkdir(parents=True, exist_ok=True)
    with ThreadPoolExecutor(max_workers=10) as ex:
        res = list(ex.map(safe, sites))
    (OUT / "summary.json").write_text(json.dumps(res, indent=1))
    print("done", len(res), flush=True)


if __name__ == "__main__":
    main(sys.argv[1:])
