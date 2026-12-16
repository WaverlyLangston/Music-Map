"""Side work (vet-venue-map-work): render each side draft's human-facing pages and save what a person would see.

For every venue in sidework/vet/pages.yaml (or only the ids given), open each page in headless Chromium with the
project's User-Agent, wait for it to settle, scroll, and write the visible text of the page (and of any embedded
frames, e.g. a Tockify calendar) plus its links to OUT/<venue_id>/<n>.txt. These files are the source for the
hand-checked samples in sidework/vet/samples; the collectors' own output is never read here.

Polite: robots.txt is honoured for the project's User-Agent, pages are opened one at a time with a pause between them,
and nothing is clicked except scrolling. A bot-check or error page is saved as it is and flagged in index.tsv.

  python -m sidework.vet.snapshot [venue ids] [--out DIR]
"""
from __future__ import annotations

import argparse
import re
import sys
import time
import urllib.robotparser
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import urljoin, urlsplit

import requests
import yaml

from musicmap.config import USER_AGENT

PAGES = Path(__file__).with_name("pages.yaml")
BOT_RX = re.compile(r"verify you are human|are you a robot|captcha|access denied|just a moment|"
                    r"attention required|request blocked|enable javascript and cookies|queue-it|waiting room", re.I)
MAX_CHARS = 250_000
AD_RX = re.compile(r"doubleclick|googlesyndication|google\.com/recaptcha|facebook|twitter|youtube|vimeo|"
                   r"googletagmanager|hotjar|intercom|hubspot|klaviyo|about:blank", re.I)
PAUSE_S = 3.0

_robots: dict[str, urllib.robotparser.RobotFileParser | None] = {}


def allowed(url: str) -> bool:
    u = urlsplit(url)
    base = f"{u.scheme}://{u.netloc}"
    if base not in _robots:
        rp = urllib.robotparser.RobotFileParser()
        try:
            r = requests.get(base + "/robots.txt", headers={"User-Agent": USER_AGENT}, timeout=20)
            if r.status_code >= 400:
                rp = None                      # no robots file: everything allowed
            else:
                rp.parse(r.text.splitlines())
        except requests.RequestException:
            rp = None
        _robots[base] = rp
    rp = _robots[base]
    return True if rp is None else rp.can_fetch(USER_AGENT, url)


def grab(page, url: str) -> dict:
    status = None
    try:
        resp = page.goto(url, wait_until="domcontentloaded", timeout=40_000)
        status = resp.status if resp else None
        try:
            page.wait_for_load_state("networkidle", timeout=12_000)
        except Exception:  # noqa: BLE001  (busy pages never go idle; carry on with what has drawn)
            pass
        page.wait_for_timeout(2500)
        for _ in range(8):
            page.mouse.wheel(0, 2500)
            page.wait_for_timeout(700)
        page.wait_for_timeout(1500)
    except Exception as e:  # noqa: BLE001
        return {"url": url, "final": page.url, "status": status, "error": f"{type(e).__name__}: {e}"[:300]}
    parts = []
    try:
        parts.append(("main", page.inner_text("body")))
    except Exception:  # noqa: BLE001
        parts.append(("main", ""))
    frames = [fr for fr in page.frames[1:] if not AD_RX.search(fr.url or "")][:6]
    for fr in frames:
        try:
            t = fr.inner_text("body", timeout=3000)
            if t and len(t.strip()) > 40:
                parts.append((fr.url, t))
        except Exception:  # noqa: BLE001
            pass
    links = []
    for fr in [page.main_frame, *frames]:
        try:
            for text, href in fr.eval_on_selector_all(
                    "a[href]", "els => els.map(e => [(e.innerText||e.getAttribute('aria-label')||'').trim(), e.href])"):
                if href and not href.startswith(("javascript:", "mailto:", "tel:")):
                    links.append((re.sub(r"\s+", " ", text)[:120], urljoin(fr.url, href)))
        except Exception:  # noqa: BLE001
            pass
    seen, uniq = set(), []
    for t, h in links:
        if (t, h) not in seen:
            seen.add((t, h))
            uniq.append((t, h))
    try:
        title = page.title()
    except Exception:  # noqa: BLE001
        title = ""
    return {"url": url, "final": page.url, "status": status, "title": title, "parts": parts, "links": uniq}


def write(out: Path, vid: str, n: int, g: dict, fetched: str) -> tuple[int, bool]:
    d = out / vid
    d.mkdir(parents=True, exist_ok=True)
    lines = [f"URL: {g['url']}", f"FINAL: {g.get('final')}", f"HTTP: {g.get('status')}", f"TITLE: {g.get('title', '')}",
             f"FETCHED_AT_UTC: {fetched}", f"USER_AGENT: {USER_AGENT}"]
    if g.get("error"):
        lines.append(f"ERROR: {g['error']}")
    text = ""
    for where, t in g.get("parts", []):
        text += f"\n===== TEXT ({where}) =====\n{t}\n"
    text = text[:MAX_CHARS]
    lines.append(text)
    lines.append("===== LINKS (text -> href) =====")
    lines += [f"{t} -> {h}" for t, h in g.get("links", [])][:3000]
    (d / f"{n}.txt").write_text("\n".join(lines))
    return len(text), bool(BOT_RX.search(text[:5000]))


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("ids", nargs="*")
    ap.add_argument("--out", default="sidework_out/snap")
    ap.add_argument("--shard", default="0/1", help="k/n: only every n-th venue starting at k (parallel runs)")
    a = ap.parse_args(argv)
    pages = yaml.safe_load(PAGES.read_text())
    k, n = (int(x) for x in a.shard.split("/"))
    ids = [i for i in pages if not a.ids or i in a.ids][k::n]
    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    index = ["venue_id\tn\turl\tfinal\thttp\tchars\tbot_check\tnote"]
    from playwright.sync_api import sync_playwright
    with sync_playwright() as p:
        br = p.chromium.launch()
        ctx = br.new_context(user_agent=USER_AGENT, viewport={"width": 1280, "height": 2000}, locale="en-US",
                             timezone_id="America/New_York")
        ctx.set_default_timeout(15_000)
        page = ctx.new_page()
        for vid in ids:
            for n, url in enumerate(pages[vid].get("pages") or []):
                if not allowed(url):
                    index.append(f"{vid}\t{n}\t{url}\t\t\t0\t\trobots.txt disallows")
                    print(vid, "robots disallow", url, flush=True)
                    continue
                fetched = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%MZ")
                g = grab(page, url)
                chars, bot = write(out, vid, n, g, fetched)
                index.append(f"{vid}\t{n}\t{url}\t{g.get('final')}\t{g.get('status')}\t{chars}\t{int(bot)}\t"
                             f"{g.get('error', '')[:100]}")
                print(vid, n, g.get("status"), chars, "BOT" if bot else "", url, flush=True)
                time.sleep(PAUSE_S)
        br.close()
    (out / f"index-{ids[0] if len(ids) == 1 else k}.tsv").write_text("\n".join(index) + "\n")
    return 0


if __name__ == "__main__":
    sys.exit(main())
