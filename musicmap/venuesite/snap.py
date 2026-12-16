"""Page-structure snapshots for writing or fixing a parser, fetched in Actions (no page text kept beyond 40-char samples).

  snap <name>|<url>|<text regex>[|<text regex>...]      (raw:<regex> = page source around a match, for data calls)
Writes data/venuesites/snaps/<name>.json: status, robots flag, and for each regex the tag/class skeleton of the
smallest ancestor (climbing up to 4 levels) around each of the first 3 matching text nodes, those
nodes' own text (<= 200 chars), plus every external link
(host + path) on the page. Structure only — descriptions and bios stay out of the public repo.
"""
from __future__ import annotations

import json
import re
from urllib.parse import urljoin, urlsplit

from bs4 import BeautifulSoup, NavigableString

from ..events.probe import _skel
from ..fetch import Fetcher
from .settings import DATA


def snap(spec: str) -> dict:
    name, url, *rxs = spec.split("|")
    f = Fetcher("venuesite_snap", persist=False, obey_robots=False)
    p = f.get(url)
    out = {"url": url, "status": p.status, "final_url": p.url, "robots_disallowed": bool(getattr(p, "robots_disallowed", False))}
    body = p.body or ""
    soup = BeautifulSoup(body, "lxml")
    for t in soup(["script", "style", "noscript"]):
        t.decompose()
    found = {}
    for rx in [x[4:] for x in rxs if x.startswith("raw:")]:      # raw:<regex> = the page source around a match, scripts included
        out.setdefault("raw", {})[rx] = [re.sub(r"\s+", " ", body[max(0, m.start() - 150): m.end() + 900])
                                         for m in list(re.finditer(rx, body))[:2]]
    for rx in [x[5:] for x in rxs if x.startswith("find:")]:     # find:<regex> = every distinct match itself
        out.setdefault("find", {})[rx] = list(dict.fromkeys(m.group(0)[:1500] for m in re.finditer(rx, body)))[:60]
    for rx in [x for x in rxs if not x.startswith(("raw:", "find:"))]:
        r = re.compile(rx, re.I)
        hits, texts = [], []
        for s in soup.find_all(string=r):
            if not isinstance(s, NavigableString):
                continue
            texts.append(re.sub(r"\s+", " ", str(s)).strip()[:200])   # the matched text node only (short boilerplate)
            el = s.parent
            for _ in range(4):
                if el.parent is None or len(el.get_text(" ", strip=True)) > 400:
                    break
                el = el.parent
            hits.append(_skel(el, budget=[0]))
            if len(hits) >= 3:
                break
        found[rx] = hits
        found[rx + " :: text"] = texts
    out["matches"] = found
    host = urlsplit(p.url or url).netloc
    ext = []
    for a in soup.find_all("a", href=True):
        h = urljoin(p.url or url, a["href"])
        u = urlsplit(h)
        if u.scheme.startswith("http") and u.netloc and u.netloc != host:
            ext.append(u.netloc + u.path[:80])
    out["external_links"] = list(dict.fromkeys(ext))[:80]
    out["iframes"] = [i.get("src") or i.get("data-src") for i in soup.find_all("iframe")][:15]
    d = DATA / "snaps"
    d.mkdir(parents=True, exist_ok=True)
    (d / f"{name}.json").write_text(json.dumps(out, indent=1, default=str))
    return out
