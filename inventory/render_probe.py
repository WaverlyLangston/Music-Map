"""Rendered platform probe for the venue inventory (side work, branch inventory-probe only; nothing here is used by
the collectors). For each venue: open its own homepage and up to three calendar-like pages in headless Chromium with
the project's honest User-Agent, >= 2 s between page loads, and record what reveals the site's event platform:
the hosts the page loads from (widgets, APIs), iframes, links to ticket sellers, HTML fingerprints on the rendered
DOM, JSON-LD event counts, event-like links and the generator tag. 403/429 and bot walls are recorded, never evaded.

  python inventory/render_probe.py <chunk> <n_chunks>    (reads inventory/render_ids.txt)
  python inventory/render_probe.py one <venue_id>
"""
from __future__ import annotations

import json
import re
import sys
import time
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import urljoin, urlsplit

import pandas as pd
from playwright.sync_api import sync_playwright

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from musicmap import config  # noqa: E402
from musicmap.venuesite import platforms as PF  # noqa: E402
from musicmap.venuesite.discover import CAL_RX, SKIP_RX, EVENT_HREF, _registry_urls  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "inventory" / "render_out"
EXTRA_FP = [("wix_events_app", r"wix-events|events-widget|data-hook=\"ev-|wix-one-events|_api/wix-events"),
            ("elfsight_events", r"eapps-events-calendar|elfsight-app-[^\"]*\"[^>]*events"),
            ("tockify", r"tockify"), ("timely", r"time\.ly|timely-"), ("eventon", r"eventon|ajde_evcal"),
            ("events_manager", r"em-cal|em-events-list|events-manager"), ("mec", r"mec-wrap|mec-event"),
            ("spektrix", r"spektrix"), ("tessitura", r"tnew|tessitura"), ("churchcenter", r"churchcenter"),
            ("aeg", r"aegpresents|aeg-presents|aegwebprod"), ("bandsintown_widget", r"widget\.bandsintown\.com"),
            ("songkick_widget", r"widget-app\.songkick\.com"), ("ra_widget", r"ra\.co/widget"),
            ("seated", r"widget\.seated\.com"), ("showpass", r"showpass\.com"), ("ticketleap", r"ticketleap"),
            ("boomtech", r"boomte\.ch|boomtech"), ("localist", r"localist"), ("trumba", r"trumba")]
TICKET_HOST_RX = re.compile("|".join(re.escape(h) for h in PF.HOST_PLATFORM), re.I)
DEC_RX = re.compile(r"\b(?:dec(?:ember)?\.?\s+\d{1,2}|\d{1,2}\s+dec(?:ember)?|12/\d{1,2}(?:/(?:20)?26)?)\b", re.I)


def own_urls(vid: str, R: pd.DataFrame) -> list[str]:
    urls = []
    for d in (ROOT / "data/venuesites/probes", ROOT / "inventory/probe_out/probes"):
        f = d / f"{vid}.json"
        if f.exists():
            dig = json.loads(f.read_text())
            for pg in dig.get("pages") or []:
                u = pg.get("final_url") or pg.get("url")
                if u and not PF.platform_of_url(u) and not SKIP_RX.search(u):
                    urls.append(u)
    urls += [u for u in _registry_urls(vid, R) if not PF.platform_of_url(u)]
    return list(dict.fromkeys(urls))


def probe_page(page, url: str, reqs: list) -> dict:
    reqs.clear()
    out = {"url": url}
    try:
        resp = page.goto(url, wait_until="domcontentloaded", timeout=30000)
        out["status"] = resp.status if resp else None
        try:
            page.wait_for_load_state("networkidle", timeout=12000)
        except Exception:  # noqa: BLE001
            pass
        page.wait_for_timeout(2500)
        out["final_url"] = page.url
        html = page.content()
        frames_html = ""
        for fr in page.frames[1:12]:
            try:
                frames_html += fr.content()[:400000]
            except Exception:  # noqa: BLE001
                pass
    except Exception as e:  # noqa: BLE001
        out["error"] = f"{type(e).__name__}: {e}"[:200]
        return out
    body = html + frames_html
    out["title"] = (re.search(r"<title[^>]*>(.*?)</title>", html, re.S | re.I) or [None, None])[1]
    out["title"] = (out["title"] or "").strip()[:120]
    gen = re.search(r'<meta[^>]+name=["\']generator["\'][^>]+content=["\']([^"\']+)', html, re.I)
    out["generator"] = gen.group(1)[:80] if gen else None
    out["bot_wall"] = bool(re.search(r"cf-challenge|challenge-platform|captcha|Just a moment|Access denied|"
                                     r"Attention Required", html[:20000], re.I)) and len(html) < 60000
    out["fp"] = sorted(set(PF.platforms_in_html(body)) | {k for k, rx in EXTRA_FP if re.search(rx, body, re.I)})
    hosts = sorted({urlsplit(u).netloc for u in reqs if u.startswith("http")})
    own = PF.host(out.get("final_url") or url) or ""
    out["request_hosts"] = [h for h in hosts if own not in h][:80]
    out["request_hints"] = sorted({u[:160] for u in reqs if re.search(
        r"wix-events|events-server|/_api/|tockify\.com/api|elfsight|dice\.fm|eventbrite|calendar\.google|"
        r"\.ics|wp-json/(?:tribe|eventon|events-manager|mec)|graphql|venuepilot|seetickets|etix|tixr|"
        r"prekindle|opendate|ticketweb|axs\.com|ticketmaster|spektrix|tnew|bandsintown|songkick", u, re.I)})[:30]
    out["frames"] = [f.url[:200] for f in page.frames[1:12]]
    hrefs = page.eval_on_selector_all("a[href]", "els => els.map(e => { let h = ''; try { h = new URL(e.getAttribute('href'), document.baseURI).href } catch (x) {} return [h, (e.innerText || e.textContent || '').trim().slice(0, 40)] })")
    hrefs = [(h, t) for h, t in hrefs if isinstance(h, str) and h.startswith("http")]
    tl = {}
    for h, _ in hrefs:
        p = PF.platform_of_url(h)
        if p and p not in PF.SOCIAL:
            tl.setdefault(p, []).append(h[:200])
    out["seller_links"] = {k: sorted(set(v))[:4] + [f"n={len(set(v))}"] for k, v in tl.items()}
    evl = {h for h, _ in hrefs if re.search(EVENT_HREF, urlsplit(h).path) and PF.host(h) == own}
    out["eventish_links"] = len(evl)
    out["eventish_sample"] = sorted(evl)[:6]
    out["jsonld_events"] = len(re.findall(r'"@type"\s*:\s*"(?:Music|Theater|Comedy|Social|Dance)?Event"', html))
    text = page.inner_text("body")[:300000] if html else ""
    out["dec_dates_in_text"] = len(DEC_RX.findall(text))
    cands = []
    for h, t in hrefs:
        u = h.split("#")[0]
        if PF.host(u) == own and (CAL_RX.search(urlsplit(u).path) or CAL_RX.search(t)) and not SKIP_RX.search(u + " " + t):
            cands.append(u)
    out["calendar_candidates"] = list(dict.fromkeys(cands))[:6]
    return out


def main(k: int, n: int) -> None:
    ids = [l.strip() for l in (ROOT / "inventory/render_ids.txt").read_text().splitlines() if l.strip()][k::n]
    R = pd.read_parquet(ROOT / "data/venuesites/registry.parquet")
    OUT.mkdir(parents=True, exist_ok=True)
    with sync_playwright() as pw:
        br = pw.chromium.launch()
        for vid in ids:
            if (OUT / f"{vid}.json").exists():
                continue
            try:
                one(br, vid, R)
            except Exception as e:  # noqa: BLE001
                print(vid, "error", e, flush=True)
        br.close()


def one(br, vid: str, R: pd.DataFrame) -> None:
    if True:
        if True:
            ctx = br.new_context(user_agent=config.USER_AGENT, viewport={"width": 1280, "height": 1600})
            page = ctx.new_page()
            page.set_default_timeout(20000)
            page.set_default_navigation_timeout(30000)
            reqs: list[str] = []
            page.on("request", lambda r: reqs.append(r.url))
            queue = own_urls(vid, R)[:4]
            dig = {"venue_id": vid, "probed_at": datetime.now(timezone.utc).isoformat(timespec="seconds"), "pages": []}
            seen = set()
            while queue and len(seen) < 4:
                u = queue.pop(0)
                if u in seen:
                    continue
                seen.add(u)
                t0 = time.time()
                pg = probe_page(page, u, reqs)
                if "ERR_CERT" in (pg.get("error") or "") or "ERR_SSL" in (pg.get("error") or ""):
                    if u.startswith("https://"):                 # broken certificate: try the plain-http address
                        alt = probe_page(page, "http://" + u[8:], reqs)
                        alt["note"] = "https certificate invalid; loaded over http"
                        pg = alt if alt.get("status") else pg
                pg["seconds"] = round(time.time() - t0, 1)
                dig["pages"].append(pg)
                if len(dig["pages"]) == 1 and pg.get("status") and pg["status"] < 400:
                    queue = queue + [c for c in pg.get("calendar_candidates") or [] if c not in seen]
                if pg.get("status") in (403, 429) or pg.get("bot_wall"):
                    break                      # blocks are recorded, never evaded
                time.sleep(2)
            ctx.close()
            (OUT / f"{vid}.json").write_text(json.dumps(dig, indent=1)[:150000])
            print(vid, [(p.get("url"), p.get("status"), p.get("fp")) for p in dig["pages"]], flush=True)


if __name__ == "__main__":
    if sys.argv[1] == "one":                   # one venue per process; the workflow kills it if it hangs
        R = pd.read_parquet(ROOT / "data/venuesites/registry.parquet")
        OUT.mkdir(parents=True, exist_ok=True)
        with sync_playwright() as pw:
            br = pw.chromium.launch()
            one(br, sys.argv[2], R)
            br.close()
    else:
        main(int(sys.argv[1]), int(sys.argv[2]))
