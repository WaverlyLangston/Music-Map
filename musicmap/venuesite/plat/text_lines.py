"""Shows typed as plain lines on a page ("Friday 12/4: Band A, Band B") — tier 2 helper for small venue sites that
keep their calendar as text in a WordPress page, written for the side-work WordPress drafts (sidework/wordpress,
NOT VETTED).

config: urls; date_line: regex on one text line with named groups m and d (month and day numbers) or date (any date
        text), and optional rest (the text after the date on the same line); when rest is empty the next line is the
        title. start_after / stop_at: regexes on lines that open and close the part of the page to read (a "PAST
        EVENTS" heading below would otherwise be read with the wrong year). default_time_text: time used when the
        title has none ("Shows at 7:30 unless noted"). The year is the window's (dates outside it drop out).
        join_wrapped: true joins the following lines to the title while the title ends with "," "&" or "+" or the
        next line starts with one (names broken over two lines); off unless set.
"""
from __future__ import annotations

import re

from ._util import html_lines

VERSION = 1
TIME_RX = r"\b\d{1,2}(?::\d{2})?\s*[ap]\.?m\.?\b"


def collect(ctx, cfg: dict) -> list[dict]:
    items = []
    for url in cfg.get("urls") or []:
        p = ctx.get(url)
        if not p.ok:
            continue
        lines = html_lines(p.body)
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
            g = m.groupdict()
            rest = (g.get("rest") or "").strip(" :–—-")
            if not rest and i + 1 < len(lines) and not re.search(cfg["date_line"], lines[i + 1], re.I):
                rest = lines[i + 1].strip(" :–—-")
            if not rest:
                continue
            if cfg.get("join_wrapped"):   # a name broken over lines: "Harlem Quartet" / "& Aldo López-Gavilán, piano"
                k = i + 1
                if (g.get("rest") or "").strip(" :–—-") == "":
                    k = i + 2                      # the title itself came from the next line
                while k < len(lines) and k < i + 5 and not re.search(cfg["date_line"], lines[k], re.I) and (
                        re.search(r"[,&+]\s*$", rest) or re.match(r"\s*[,&+]", lines[k])):
                    rest = re.sub(r"\s+", " ", f"{rest} {lines[k].strip()}").strip(" ,")
                    k += 1
            date = g.get("date") or f"{int(g['m'])}/{int(g['d'])}"
            tm = re.search(TIME_RX, rest, re.I)
            items.append({"title": rest, "date": date,
                          "time_text": tm.group(0) if tm else cfg.get("default_time_text"),
                          "source_url": p.url, "fetched_at": p.fetched_at})
    return items
