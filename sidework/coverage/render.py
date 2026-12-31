"""Side work helper (coverage-collectors): open each URL in headless Chromium, wait for it to settle, save the rendered
HTML and every JSON response the page loaded, to sidework/coverage/fetch_out/. Stops on a page that shows a bot or
human check (nothing is clicked or solved). Usage: python -m sidework.coverage.render URL ..."""
import hashlib
import json
import re
import sys
import time
from pathlib import Path

OUT = Path("sidework/coverage/fetch_out")
CHECK = re.compile(r"verify (that )?you are (a )?human|captcha|cf-challenge|are you a robot|access denied", re.I)


def main(urls):
    from playwright.sync_api import sync_playwright
    OUT.mkdir(parents=True, exist_ok=True)
    idx = []
    with sync_playwright() as pw:
        b = pw.chromium.launch()
        pg = b.new_page()
        for u in urls:
            name = f"r_{hashlib.md5(u.encode()).hexdigest()[:8]}"
            got = []

            def on_resp(r, got=got):
                try:
                    if "json" in (r.headers.get("content-type") or ""):
                        got.append({"url": r.url, "status": r.status, "body": r.text()[:3_000_000]})
                except Exception:
                    pass
            pg.on("response", on_resp)
            try:
                pg.goto(u, wait_until="networkidle", timeout=60000)
            except Exception as e:
                print("goto", u, e, flush=True)
            time.sleep(3)
            html = pg.content()
            pg.remove_listener("response", on_resp)
            stopped = bool(CHECK.search(html[:20000]))
            (OUT / f"{name}.html").write_text(html)
            (OUT / f"{name}.json").write_text(json.dumps(got))
            idx.append({"url": u, "file": name, "html_bytes": len(html), "json_n": len(got), "check_seen": stopped})
            print(u, len(html), len(got), "CHECK" if stopped else "", flush=True)
            if stopped:
                break
            time.sleep(8)
        b.close()
    (OUT / "render_index.json").write_text(json.dumps(idx, indent=1))


if __name__ == "__main__":
    main(sys.argv[1:])
