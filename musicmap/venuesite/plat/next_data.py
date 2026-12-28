"""Event lists inside a Next.js page's `__NEXT_DATA__` JSON — tier 1 helper written for the side-work custom-site
drafts (sidework/custom, NOT VETTED). First used for a Tixr-backed calendar (The Stephen Talkhouse), whose page ships
its whole list (title, date, hour, buy link, prices) in the page data.

config: urls; list_path: dotted path to the list inside the page data (e.g. props.pageProps.eventsV2);
        fields: map of item keys to the list's keys — title, date (date text), time (time text), event_url,
        ticket_url, id, price_min, price_max; event_url_base: joined to a relative event_url; ticket_platform.
"""
from __future__ import annotations

import json
import re
from urllib.parse import urljoin

VERSION = 2


def _dig(d, path):
    for k in path.split("."):
        if isinstance(d, dict):
            d = d.get(k)
        elif isinstance(d, list) and k.isdigit() and int(k) < len(d):
            d = d[int(k)]
        else:
            return None
    return d


def collect(ctx, cfg: dict) -> list[dict]:
    f = cfg.get("fields") or {}
    items = []
    for url in cfg.get("urls") or []:
        p = ctx.get(url)
        if not p.ok:
            continue
        m = re.search(r'<script id="__NEXT_DATA__"[^>]*>(.*?)</script>', p.body, re.S)
        if not m:
            continue
        try:
            data = json.loads(m.group(1))
        except json.JSONDecodeError:
            continue
        for e in _dig(data, cfg["list_path"]) or []:
            if isinstance(e, dict) and cfg.get("item_path"):       # GraphQL rows keep their values one level down
                e = _dig(e, cfg["item_path"])
            if not isinstance(e, dict) or not e.get(f.get("title", "title")):
                continue
            it = {"title": str(e[f.get("title", "title")]).strip(), "source_url": p.url, "fetched_at": p.fetched_at}
            if f.get("start"):
                it["start"] = e.get(f["start"])
            if f.get("lineup_lines"):       # one act per line; prose (a long line) or one or two lines is not a lineup
                ls = [x.strip() for x in str(e.get(f["lineup_lines"]) or "").split("\n") if x.strip()]
                if len(ls) >= 3 and all(len(x) <= 40 for x in ls):
                    it["performers"], it["billing_rule"] = [{"name": x, "name_basis": "page_lineup"} for x in ls], False
            if f.get("date"):
                it["date"] = e.get(f["date"])
            if f.get("time") and e.get(f["time"]):
                it["time_text"] = e[f["time"]]
            for k in ("event_url", "ticket_url"):
                if f.get(k) and e.get(f[k]):
                    it[k] = urljoin(cfg.get("event_url_base") or p.url, str(e[f[k]]))
            if f.get("id") and e.get(f["id"]) is not None:
                it["source_event_id"] = str(e[f["id"]])
            for k in ("price_min", "price_max"):
                v = _dig(e, f[k]) if f.get(k) else None
                if isinstance(v, (int, float)):
                    it[k] = float(v)
            if cfg.get("ticket_platform"):
                it["ticket_platform"] = cfg["ticket_platform"]
            items.append(it)
    return items
