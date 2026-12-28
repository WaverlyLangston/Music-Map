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


_TOK = re.compile("\u27e6([^\u27e7]*)\u27e7")


def lines_links(s: str | None, base: str) -> tuple[list[str], list[list[str]]]:
    """html_lines plus the links on each line (absolute). A link on a line with no text goes to the next line."""
    from urllib.parse import urljoin
    s = re.sub(r"(?is)<(script|style|noscript|template)\b.*?</\1>", "\n", s or "")
    s = re.sub(r"""(?is)<a\b[^>]*?\bhref\s*=\s*["']([^"']*)["'][^>]*>""", lambda m: "\u27e6" + m.group(1) + "\u27e7", s)
    lines, links, carry = [], [], []
    for ln in html_lines(s):
        hs = carry + [urljoin(base, h) for h in _TOK.findall(ln)]
        t = re.sub(r"[\s\u200b]+", " ", _TOK.sub("", ln)).strip()
        if t:
            lines.append(t); links.append(hs); carry = []
        else:
            carry = hs
    return lines, links


def near_facts(lines: list[str], links: list[list[str]], i: int, date_line: str, near: dict, page_url: str) -> dict:
    """Facts printed around a date line (opt-in `near`): the lines from `before` lines above it down to the next show,
    at most `after` lines on. price_rx / doors_rx: group 1 of the first match; link_rx: the first matching link there."""
    hi = i + 1
    while hi < len(lines) and hi <= i + int(near.get("after", 8)) and not re.search(date_line, lines[hi], re.I):
        hi += 1
    lo = max(0, i - int(near.get("before", 0)))
    out = {}
    for k, f in (("price_rx", "price_text"), ("doors_rx", "doors_text")):
        for ln in lines[lo:hi]:
            m = re.search(near[k], ln, re.I) if near.get(k) else None
            if m:
                out[f] = m.group(1).strip()
                break
    if near.get("link_rx"):
        h = next((h for hs in links[lo:hi] for h in hs if re.search(near["link_rx"], h, re.I)), None)
        if h:
            out[near.get("link_field", "ticket_url")] = h
    return out


INSTR = (r"piano|violin|viola|cello|bass|clarinet|flute|oboe|bassoon|horn|trumpet|trombone|tuba|harp|guitar|lute|organ|"
         r"harpsichord|percussion|drums|saxophone|soprano|mezzo-soprano|mezzo|alto|contralto|countertenor|tenor|baritone|"
         r"bass-baritone|conductor|narrator|voice|vocals")


def lineup_of(text: str) -> list[dict]:
    """'Ariadne Greif, soprano, Seth Parker Woods, cello, & Conor Hanick, piano' -> the three names with their part."""
    out = []
    for x in re.split(r"\s*(?:,|&|\band\b)\s*", text or ""):
        x = x.strip(" .;:")
        if not x:
            continue
        if re.fullmatch(INSTR, x, re.I):
            if out:
                out[-1]["instrument"] = x.lower()
            continue
        out.append({"name": x})
    return out
