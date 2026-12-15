"""WordPress REST post types with event fields in ACF — tier 1 helper for venue sites whose theme stores events as a
custom post type (no events plugin), written for the side-work WordPress drafts (sidework/wordpress, NOT VETTED).

config: base (site root); type (REST route under /wp-json/wp/v2/, e.g. "events"); params (filters such as a venue
        taxonomy term: {event_venue: 308}); pages (max pages of 50, default 4);
        fields: item key -> dotted path into the post JSON ("acf.event_start_date", "acf.links.0.link.url",
        "title.rendered"); keys as in the html adapter (title, start, date, time_text, end, ticket_url,
        description, price_text, ...). event_url defaults to the post's link.
A post whose start/date path is empty is skipped (a blank beats a guessed date).
"""
from __future__ import annotations

import html as _html

VERSION = 1


def _get(o, path: str):
    for k in path.split("."):
        if isinstance(o, list):
            o = o[int(k)] if k.isdigit() and int(k) < len(o) else None
        elif isinstance(o, dict):
            o = o.get(k)
        else:
            return None
        if o is None:
            return None
    return o


def collect(ctx, cfg: dict) -> list[dict]:
    base = cfg["base"].rstrip("/")
    url = f"{base}/wp-json/wp/v2/{cfg['type']}"
    f = cfg["fields"]
    items = []
    for page in range(1, int(cfg.get("pages", 4)) + 1):
        j, p = ctx.get_json(url, params={"per_page": 50, "page": page, **(cfg.get("params") or {})})
        if not isinstance(j, list) or not j:
            break
        for post in j:
            it = {}
            for k, path in f.items():
                v = _get(post, path)
                if isinstance(v, str) and v.strip():
                    it[k] = _html.unescape(v).strip()
            if not (it.get("start") or it.get("date")) or not it.get("title"):
                continue
            it.setdefault("event_url", post.get("link"))
            it.update(source_event_id=post.get("id"), source_url=p.url, fetched_at=p.fetched_at)
            items.append(it)
        if len(j) < 50:
            break
    return items
