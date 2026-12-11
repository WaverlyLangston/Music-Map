"""Small helpers shared by platform modules (kept out of adapters.py)."""
from __future__ import annotations

import html as _html
import json
import re
import time


def post_json(ctx, url: str, payload: dict, max_age_h: float | None = 6, headers: dict | None = None):
    """JSON POST through the polite cached fetcher (robots, throttle, raw cache), counted in ctx.stats."""
    t0 = time.time()
    p = ctx.f.post_json(url, payload, max_age_h=max_age_h, headers=headers)
    ctx.stats["seconds"] += time.time() - t0
    if p.from_cache:
        ctx.stats["cache_hits"] += 1
    else:
        ctx.stats["requests"] += 1
        ctx.stats["bytes"] += len(p.body or "")
    if p.blocked_by_robots:
        ctx.stats["robots_blocked"] += 1
    ctx.stats["statuses"][str(p.status)] = ctx.stats["statuses"].get(str(p.status), 0) + 1
    if not p.ok and len(ctx.stats["errors"]) < 10:
        ctx.stats["errors"].append(f"{p.status} POST {url[:100]}")
    if hasattr(ctx, "_note"):
        ctx._note(p, url)
    ctx.pages[url] = p.fetched_at
    try:
        return (json.loads(p.body) if p.ok else None), p
    except json.JSONDecodeError:
        return None, p


def html_lines(s: str | None) -> list[str]:
    """HTML fragment -> visible text lines (block and <br> boundaries), entities decoded, blanks dropped."""
    if not s:
        return []
    s = re.sub(r"(?i)<br\s*/?>|</(div|p|li|h\d)>", "\n", s)
    s = _html.unescape(re.sub(r"<[^>]+>", "", s)).replace("\xa0", " ")
    return [re.sub(r"[ \t]+", " ", x).strip() for x in s.split("\n") if x.strip()]
