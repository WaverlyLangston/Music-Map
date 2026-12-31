"""Side work helper (coverage-collectors): fetch the given URLs politely (venue-site Ctx, robots read and logged, not
enforced; crawl-delay kept) and save each body to sidework/coverage/fetch_out/. PDFs are saved as bytes plus text.
Usage: python -m sidework.coverage.fetch URL ..."""
import hashlib
import json
import sys
from io import BytesIO
from pathlib import Path
from urllib.parse import urlsplit

from musicmap.venuesite.adapters import Ctx

OUT = Path("sidework/coverage/fetch_out")


def main(urls):
    OUT.mkdir(parents=True, exist_ok=True)
    idx, ctxs = [], {}
    headers = None
    for u in urls:
        if u.startswith("origin="):          # send the page's own Origin/Referer with the next requests (XHR replay)
            o = u.split("=", 1)[1]
            headers = {"Origin": o, "Referer": o.rstrip("/") + "/"} if o else None
            continue
        host = urlsplit(u).netloc
        ctx = ctxs.setdefault(host, Ctx(f"sidework-covfetch-{host}"))
        name = f"{host}_{hashlib.md5(u.encode()).hexdigest()[:8]}"
        if u.lower().split("?")[0].endswith(".pdf"):
            f = ctx.f
            f._throttle(u)
            r = f.s.get(u, timeout=120)
            (OUT / f"{name}.pdf").write_bytes(r.content)
            text = ""
            if r.status_code == 200:
                from pypdf import PdfReader
                rd = PdfReader(BytesIO(r.content))
                text = "\n\f\n".join((pg.extract_text() or "") for pg in rd.pages)
            (OUT / f"{name}.txt").write_text(text)
            idx.append({"url": u, "final": r.url, "status": r.status_code, "bytes": len(r.content), "file": name + ".txt"})
            print(r.status_code, len(r.content), u, flush=True)
            continue
        p = ctx.get(u, max_age_h=0, headers=headers)
        (OUT / f"{name}.txt").write_text(p.body or "")
        idx.append({"url": u, "final": p.url, "status": p.status, "bytes": len(p.body or ""), "file": name + ".txt",
                    "robots_disallowed": bool(p.robots_disallowed)})
        print(p.status, len(p.body or ""), u, flush=True)
    (OUT / "index.json").write_text(json.dumps(idx, indent=1))


if __name__ == "__main__":
    main(sys.argv[1:])
