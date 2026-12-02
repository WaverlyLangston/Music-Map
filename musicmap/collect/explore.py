"""Explore: fetch URLs (robots respected) and commit a *structural digest* — status, robots verdict,
title, links, JSON-LD types, repeated CSS classes, sitemap entries and a short text head — so parsers
can be written from the dev workspace (which cannot reach these hosts). No page bodies are stored.
Digests are temporary scaffolding and get deleted once the collectors are written.
"""
from __future__ import annotations

import collections
import hashlib
import json
import re
from urllib.parse import urljoin, urlsplit

from bs4 import BeautifulSoup

from .. import config
from ..fetch import Fetcher
from .util import is_blocked

OUT = config.DATA / "collect" / "explore"


def digest(f: Fetcher, url: str) -> dict:
    p = f.get(url)
    d = {"url": url, "final_status": p.status, "robots_allowed": not p.blocked_by_robots,
         "blocked": is_blocked(p), "bytes": len(p.body or ""), "content_type": p.content_type}
    host = f"{urlsplit(url).scheme}://{urlsplit(url).netloc}"
    rp = f._robots.get(host)
    if rp is not None:
        try:
            d["crawl_delay"] = rp.crawl_delay(config.USER_AGENT)
            d["sitemaps"] = rp.site_maps()
        except Exception:
            pass
    body = p.body or ""
    if not body:
        return d
    if "xml" in (p.content_type or "") or body.lstrip().startswith("<?xml"):
        locs = re.findall(r"<loc>\s*([^<\s]+)\s*</loc>", body)
        d["sitemap_locs_n"] = len(locs)
        d["sitemap_locs"] = locs[:60] + (locs[-20:] if len(locs) > 80 else [])
        return d
    if body.lstrip()[:1] in "[{":
        try:
            j = json.loads(body)
            d["json_head"] = json.dumps(j)[:3000]
            return d
        except ValueError:
            pass
    s = BeautifulSoup(body, "lxml")
    d["title"] = s.title.get_text(strip=True)[:150] if s.title else None
    links = []
    seen = set()
    for a in s.find_all("a", href=True):
        h = urljoin(url, a["href"])
        if h in seen:
            continue
        seen.add(h)
        links.append([h[:200], a.get_text(" ", strip=True)[:60]])
    d["links_n"] = len(links)
    d["links"] = links[:500]
    jl = []
    for t in s.find_all("script", type="application/ld+json"):
        try:
            j = json.loads(t.string or "")
        except ValueError:
            continue
        nodes = j if isinstance(j, list) else (j.get("@graph") or [j])
        for n in nodes[:30]:
            if isinstance(n, dict):
                jl.append({"type": n.get("@type"), "keys": sorted(n.keys())[:25],
                           "sample": json.dumps(n)[:600]})
    d["jsonld"] = jl[:12]
    d["next_data"] = bool(s.find("script", id="__NEXT_DATA__"))
    nd = s.find("script", id="__NEXT_DATA__")
    if nd and nd.string:
        d["next_data_head"] = nd.string[:2500]
    cls = collections.Counter()
    for el in s.find_all(True, class_=True):
        for c in el.get("class", []):
            cls[f"{el.name}.{c}"] += 1
    d["classes"] = [[k, v] for k, v in cls.most_common(60) if v >= 3]
    for el in s(["script", "style", "noscript"]):
        el.decompose()
    d["text_head"] = re.sub(r"\s+", " ", s.get_text(" ", strip=True))[:1500]
    d["iframes"] = [i.get("src") for i in s.find_all("iframe") if i.get("src")][:10]
    d["scripts_src"] = [x.get("src") for x in s.find_all("script", src=True)][:30]
    return d


def run(urls: list[str]) -> dict:
    OUT.mkdir(parents=True, exist_ok=True)
    f = Fetcher("explore_collect", min_interval=2.0, persist=False)
    stats = {}
    for u in urls:
        u = u.strip()
        if not u or u.startswith("#"):
            continue
        try:
            d = digest(f, u)
        except Exception as e:
            d = {"url": u, "error": f"{type(e).__name__}: {e}"}
        name = re.sub(r"[^a-z0-9]+", "_", u.lower().split("://", 1)[-1])[:80] + "_" + hashlib.md5(u.encode()).hexdigest()[:6]
        (OUT / f"{name}.json").write_text(json.dumps(d, indent=1, default=str))
        stats[u] = d.get("final_status") or d.get("error")
    return stats
