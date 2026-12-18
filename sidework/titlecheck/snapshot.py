"""Side work (vet-venue-map-work): open every source page behind the Title review sheet and save what a person sees.

For each row of sidework/titlecheck/pages.json (one per title in data/eventdisplay/review/title_review.csv), open each
of its pages (the event's info and ticket links plus every observation's source page) in headless Chromium with the
project's User-Agent, and write OUT/<row>/<n>.txt: the visible text, structured data (JSON-LD, Open Graph), image
alt text and the links. The page's main image (og:image) is saved small as <n>.jpg and read with tesseract into
<n>.ocr.txt, because some events name their acts only on the poster.

Polite: robots.txt is honoured for the project's User-Agent, one page at a time per shard with a pause, nothing
clicked except scrolling and "read more" buttons. Bot-check pages are saved as they are and flagged in index.tsv.

  python -m sidework.titlecheck.snapshot [--shard k/n] [--out DIR] [rows...]
"""
from __future__ import annotations

import argparse
import io
import json
import re
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

import requests

from musicmap.config import USER_AGENT
from sidework.vet.snapshot import BOT_RX, AD_RX, allowed

PAGES = Path(__file__).with_name("pages.json")
PAUSE_S = 2.5
MAX_CHARS = 120_000

JS_META = """() => {
  const ld = [...document.querySelectorAll('script[type="application/ld+json"]')].map(s => s.textContent);
  const meta = {};
  document.querySelectorAll('meta[property], meta[name]').forEach(m => {
    const k = m.getAttribute('property') || m.getAttribute('name');
    if (/^(og:|twitter:|description$)/.test(k)) meta[k] = m.getAttribute('content');
  });
  const imgs = [...document.images].filter(i => i.naturalWidth >= 300).slice(0, 12)
      .map(i => [i.currentSrc || i.src, (i.alt || '').trim(), i.naturalWidth, i.naturalHeight]);
  return {ld, meta, imgs};
}"""


def grab(page, url: str) -> dict:
    status = None
    try:
        resp = page.goto(url, wait_until="domcontentloaded", timeout=40_000)
        status = resp.status if resp else None
        try:
            page.wait_for_load_state("networkidle", timeout=10_000)
        except Exception:  # noqa: BLE001
            pass
        page.wait_for_timeout(2000)
        for _ in range(4):
            page.mouse.wheel(0, 2500)
            page.wait_for_timeout(500)
        # "read more" toggles hide part of some descriptions; expanding them changes nothing on the site
        for sel in ["button:text-matches('^\\s*(read|show|see) more\\s*$', 'i')"]:
            try:
                for el in page.locator(sel).all()[:3]:
                    el.click(timeout=1500)
                    page.wait_for_timeout(400)
            except Exception:  # noqa: BLE001
                pass
    except Exception as e:  # noqa: BLE001
        return {"url": url, "final": page.url, "status": status, "error": f"{type(e).__name__}: {e}"[:300]}
    out = {"url": url, "final": page.url, "status": status}
    try:
        out["title"] = page.title()
        out["text"] = page.inner_text("body")
    except Exception:  # noqa: BLE001
        out["text"] = ""
    frames = [fr for fr in page.frames[1:] if not AD_RX.search(fr.url or "")][:4]
    for fr in frames:
        try:
            t = fr.inner_text("body", timeout=3000)
            if t and len(t.strip()) > 40:
                out["text"] += f"\n===== FRAME {fr.url} =====\n{t}"
        except Exception:  # noqa: BLE001
            pass
    try:
        out.update(page.evaluate(JS_META))
    except Exception:  # noqa: BLE001
        pass
    try:
        links = page.eval_on_selector_all(
            "a[href]", "els => els.map(e => [(e.innerText||e.getAttribute('aria-label')||'').trim(), e.href])")
        seen = set()
        out["links"] = [(re.sub(r"\s+", " ", t)[:100], h) for t, h in links
                        if h.startswith("http") and not (t, h) in seen and not seen.add((t, h))][:400]
    except Exception:  # noqa: BLE001
        out["links"] = []
    return out


def save_image(url: str, dest: Path) -> str:
    """Save the poster small and OCR it; returns the OCR text ('' when none)."""
    try:
        from PIL import Image
        import pytesseract
        r = requests.get(url, headers={"User-Agent": USER_AGENT}, timeout=25)
        r.raise_for_status()
        im = Image.open(io.BytesIO(r.content)).convert("RGB")
        im.thumbnail((1000, 1000))
        im.save(dest.with_suffix(".jpg"), quality=80)
        big = Image.open(io.BytesIO(r.content)).convert("L")
        if max(big.size) < 1400:
            big = big.resize((big.width * 2, big.height * 2))
        txt = pytesseract.image_to_string(big)
        dest.with_suffix(".ocr.txt").write_text(txt)
        return txt
    except Exception as e:  # noqa: BLE001
        dest.with_suffix(".ocr.txt").write_text(f"IMAGE ERROR: {type(e).__name__}: {e}"[:300])
        return ""


def write(d: Path, n: int, g: dict, fetched: str) -> tuple[int, bool]:
    d.mkdir(parents=True, exist_ok=True)
    meta = g.get("meta") or {}
    lines = [f"URL: {g['url']}", f"FINAL: {g.get('final')}", f"HTTP: {g.get('status')}", f"TITLE: {g.get('title', '')}",
             f"FETCHED_AT_UTC: {fetched}"]
    if g.get("error"):
        lines.append(f"ERROR: {g['error']}")
    lines.append("===== META =====")
    lines += [f"{k}: {v}" for k, v in meta.items()]
    lines.append("===== JSON-LD =====")
    lines += [re.sub(r"\s+", " ", x)[:20_000] for x in (g.get("ld") or [])]
    lines.append("===== IMAGES (src | alt | w x h) =====")
    lines += [f"{s} | {a} | {w}x{h}" for s, a, w, h in (g.get("imgs") or [])]
    text = (g.get("text") or "")[:MAX_CHARS]
    lines += ["===== TEXT =====", text, "===== LINKS (text -> href) ====="]
    lines += [f"{t} -> {h}" for t, h in g.get("links") or []]
    (d / f"{n}.txt").write_text("\n".join(lines))
    return len(text), bool(BOT_RX.search(text[:5000]))


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("rows", nargs="*")
    ap.add_argument("--out", default="sidework_out/snap")
    ap.add_argument("--shard", default="0/1")
    a = ap.parse_args(argv)
    rows = json.loads(PAGES.read_text())
    k, n = (int(x) for x in a.shard.split("/"))
    rows = [r for r in rows if not a.rows or r["row"] in a.rows][k::n]
    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    index = ["row\tn\turl\tfinal\thttp\tchars\tbot_check\tocr_chars\tnote"]
    from playwright.sync_api import sync_playwright
    with sync_playwright() as p:
        br = p.chromium.launch()
        ctx = br.new_context(user_agent=USER_AGENT, viewport={"width": 1280, "height": 1800}, locale="en-US",
                             timezone_id="America/New_York")
        ctx.set_default_timeout(15_000)
        page = ctx.new_page()
        for r in rows:
            d = out / r["row"]
            for i, url in enumerate(r["urls"]):
                if not allowed(url):
                    index.append(f"{r['row']}\t{i}\t{url}\t\t\t0\t\t0\trobots.txt disallows")
                    print(r["row"], "robots disallow", url, flush=True)
                    continue
                fetched = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%MZ")
                g = grab(page, url)
                chars, bot = write(d, i, g, fetched)
                img = (g.get("meta") or {}).get("og:image") or next((s for s, *_ in g.get("imgs") or []), None)
                ocr = save_image(img, d / str(i)) if img and not bot and not g.get("error") else ""
                index.append(f"{r['row']}\t{i}\t{url}\t{g.get('final')}\t{g.get('status')}\t{chars}\t{int(bot)}\t"
                             f"{len(ocr.strip())}\t{(g.get('error') or '')[:100]}")
                print(r["row"], i, g.get("status"), chars, "BOT" if bot else "", url, flush=True)
                time.sleep(PAUSE_S)
        br.close()
    (out / f"index-{k}.tsv").write_text("\n".join(index) + "\n")
    return 0


if __name__ == "__main__":
    sys.exit(main())
