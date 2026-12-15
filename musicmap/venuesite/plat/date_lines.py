"""Shows typed as text where a date line sits next to the title line — tier 2 helper for small custom venue sites,
written for the side-work custom-site drafts (sidework/custom, NOT VETTED). Unlike `text_lines`, the title can be the
line BEFORE the date line ("An Enchanted Christmas" / "Monday, December 14 — 7:30 PM").

config: urls; date_line: regex on one text line with a named group date (date text, any form dateutil reads) and an
        optional group time; title_offset: where the title line is relative to the date line (-1 = line before,
        default; 1 = line after); a second date line next to it (a second set) is stepped over; start_after / stop_at: regexes on lines that open and close the part to read;
        default_time_text: time used when the date line has none; time_offset: a line next to the date line that
        holds the time on its own ("7:30PM", "4:00PM & 6:00PM": the first time is read). Years: the window's unless the date text has one.
"""
from __future__ import annotations

import re

from ._util import html_lines

VERSION = 1


def collect(ctx, cfg: dict) -> list[dict]:
    items = []
    off = int(cfg.get("title_offset", -1))
    for url in cfg.get("urls") or []:
        p = ctx.get(url)
        if not p.ok:
            continue
        body = re.sub(r"(?is)<(script|style|noscript|template)\b.*?</\1>", "\n", p.body)
        lines = html_lines(body)
        on = not cfg.get("start_after")
        for i, ln in enumerate(lines):
            if not on:
                on = bool(re.search(cfg["start_after"], ln, re.I))
                continue
            if cfg.get("stop_at") and re.search(cfg["stop_at"], ln, re.I):
                break
            m = re.search(cfg["date_line"], ln, re.I)
            if not m:
                continue
            j = i + off                     # a show with two sets has two date lines: step over the other one
            while 0 <= j < len(lines) and re.search(cfg["date_line"], lines[j], re.I) and abs(j - i) < 4:
                j += -1 if off < 0 else 1
            if not 0 <= j < len(lines):
                continue
            title = lines[j].strip(" :–—-")
            if not title or re.search(cfg["date_line"], title, re.I):
                continue
            g = m.groupdict()
            tt = g.get("time")
            if not tt and cfg.get("time_offset") and 0 <= i + int(cfg["time_offset"]) < len(lines):
                tm = re.match(r"\s*(\d{1,2}(?::\d{2})?\s*[ap]\.?m\.?)", lines[i + int(cfg["time_offset"])], re.I)
                tt = tm.group(1) if tm else None
            items.append({"title": title, "date": g["date"],
                          "time_text": tt or cfg.get("default_time_text"),
                          "source_url": p.url, "fetched_at": p.fetched_at})
    return items
