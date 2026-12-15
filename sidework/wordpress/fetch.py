"""Side work helper: fetch the given URLs politely (venue-site Ctx) and save each body to fetch_out/, for building
per-site settings from a container that can't reach venue sites. Usage: python -m sidework.wordpress.fetch URL ..."""
import hashlib
import json
import sys
from pathlib import Path
from urllib.parse import urlsplit

from musicmap.venuesite.adapters import Ctx

OUT = Path("sidework/wordpress/fetch_out")


def main(urls):
    OUT.mkdir(parents=True, exist_ok=True)
    idx = []
    ctxs = {}
    for u in urls:
        host = urlsplit(u).netloc
        ctx = ctxs.setdefault(host, Ctx(f"sidework-wpfetch-{host}"))
        p = ctx.get(u, max_age_h=0)
        name = f"{host}_{hashlib.md5(u.encode()).hexdigest()[:8]}.txt"
        (OUT / name).write_text(p.body or "")
        idx.append({"url": u, "final": p.url, "status": p.status, "bytes": len(p.body or ""), "file": name,
                    "robots_disallowed": bool(p.robots_disallowed)})
        print(p.status, len(p.body or ""), u, flush=True)
    (OUT / "index.json").write_text(json.dumps(idx, indent=1))


if __name__ == "__main__":
    main(sys.argv[1:])
