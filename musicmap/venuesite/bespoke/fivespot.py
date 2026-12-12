"""Five Spot Jazz — tier 4. /upcomingshows is a free-form Squarespace page (fluid-engine text and button blocks),
not an events collection. Blocks in page order: a text block opening 'DEC 09 (WED.) [BAND]' (or 'EVERY MONDAY
[NAME]') starts a show; its lineup lines ('Name - Instrument 🔗Web'), its time line ('8PM-10PM (Doors Open:
5:30PM)'), any further text blocks (price notes) and the button that follows (RESV. = Resy reservation, SOLD OUT,
or a ticket link) belong to it until the next show heading. 'EVERY MONDAY' expands to the Mondays from the fetch date
to the end of the window. /pastshows is a video archive, not a calendar.
"""
from __future__ import annotations

import html as html_mod
import re
from datetime import date, datetime, timedelta
from urllib.parse import urljoin

from bs4 import BeautifulSoup, NavigableString

from ..extract import NY, times_in
from ..plat.squarespace_events import TICKET_HOSTS, html_lines, parse_lineup, price_line
from ..settings import WINDOW_END, WINDOW_START

URL = "https://www.fivespotjazz.com/upcomingshows"
MONTHS = {m: i for i, m in enumerate(["jan", "feb", "mar", "apr", "may", "jun", "jul", "aug", "sep", "oct", "nov",
                                      "dec"], 1)}
DAYS = ["monday", "tuesday", "wednesday", "thursday", "friday", "saturday", "sunday"]
HEAD_RX = re.compile(r"^\s*(?:(?P<mon>JAN|FEB|MAR|APR|MAY|JUN|JUL|AUG|SEP|OCT|NOV|DEC)[A-Z]*\.?\s+(?P<day>\d{1,2})\b|"
                     r"EVERY\s+(?P<every>MONDAY|TUESDAY|WEDNESDAY|THURSDAY|FRIDAY|SATURDAY|SUNDAY)S?\b)", re.I)


SPECIAL_RX = re.compile(r"^\s*(MONDAY|TUESDAY|WEDNESDAY|THURSDAY|FRIDAY|SATURDAY|SUNDAY)S?\s+SPECIAL\b", re.I)


def _year_for(mo: int, d: int, today: date) -> date:
    cands = [date(y, mo, d) for y in (today.year - 1, today.year, today.year + 1)]
    return min(cands, key=lambda c: abs((c - today).days))


LINK_KINDS = [("instagram.com", "instagram"), ("facebook.com", "facebook"), ("spotify.com", "spotify"),
              ("bandcamp.com", "bandcamp"), ("youtube.com", "youtube"), ("youtu.be", "youtube"),
              ("soundcloud.com", "soundcloud"), ("tiktok.com", "tiktok"), ("twitter.com", "twitter"), ("x.com/", "x")]


def link_kind(href: str) -> str:
    return next((k for h, k in LINK_KINDS if h in href.lower()), "website")


def _block_lines_links(b) -> list[tuple[str, list[tuple[str, str]]]]:
    """Lines of a text block with the links printed on each line ('Name - Instrument 🔗Web 🔗IG').
    Link labels are not text of the show; a label split over two <a>s with one href counts once."""
    b = BeautifulSoup(str(b), "lxml")
    found = []
    for a in b.select("a"):
        found.append((a.get_text(" ", strip=True), a.get("href") or ""))
        a.replace_with(NavigableString(f" ⟦{len(found) - 1}⟧ "))
    out = []
    for ln in html_lines(b):
        idx = [int(i) for i in re.findall(r"⟦(\d+)⟧", ln)]
        txt = re.sub(r"⟦\d+⟧", " ", ln)
        txt = re.sub(r"\s*🔗\s*", " ", txt)
        txt = re.sub(r"\s+", " ", txt).strip()
        links, seen = [], set()
        for i in idx:
            lab, h = found[i]
            if h and h not in seen:
                seen.add(h)
                labs = [found[j][0] for j in idx if found[j][1] == h]
                links.append(("".join(labs) if len(labs) > 1 else lab, h))
        if txt or links:
            out.append((txt, links))
    # a line holding only links belongs to the line above it
    merged = []
    for txt, links in out:
        if not txt and merged:
            merged[-1] = (merged[-1][0], merged[-1][1] + links)
        elif txt or links:
            merged.append((txt, links))
    return merged


def _block_lines(b) -> list[str]:
    return [t for t, _ in _block_lines_links(b) if t]


def parse_page(html: str, page_url: str, fetched_at: str | None = None) -> list[dict]:
    soup = BeautifulSoup(html, "lxml")
    today = datetime.fromisoformat(fetched_at).astimezone(NY).date() if fetched_at else date.today()
    shows, cur, pending = [], None, {}
    for b in (soup.select_one("main") or soup).select(".sqs-block-html, .sqs-block-button"):
        if "sqs-block-button" in (b.get("class") or []):
            if cur is None:
                continue
            a = b.select_one("a[href]")
            if not a:
                continue
            lab, u = a.get_text(" ", strip=True), urljoin(page_url, a["href"])
            cur["buttons"].append((lab, u))
            continue
        ll = _block_lines_links(b)
        lines = [t for t, _ in ll if t]
        if not ll:
            continue
        head = " ".join(lines[:2])
        m = HEAD_RX.match(head)
        sp = SPECIAL_RX.match(" ".join(lines))
        if not m and sp:     # 'Monday Special: No Music Charge!' just above or below the Monday show: belongs to it
            wd = sp.group(1).lower()[:3]
            if cur is not None and cur.get("wd") == wd:
                cur["lines"] += lines
            else:
                pending[wd] = " ".join(lines)
            continue
        if m:
            cur = {"head": head, "m": m, "lines": lines, "buttons": [], "line_links": ll}
            wd = (m.group("every") or "").lower()[:3] or (re.search(r"\((MON|TUE|WED|THU|FRI|SAT|SUN)", head, re.I)
                                                          or [None, ""])[1].lower()
            cur["wd"] = wd
            if wd and wd in pending:
                cur["lines"] = [cur["lines"][0], pending.pop(wd)] + cur["lines"][1:]
            shows.append(cur)
        elif cur is not None:
            cur["lines"] += lines
            cur["line_links"] += ll
    items = []
    for s in shows:
        m = s["m"]
        bt = re.search(r"\[(.+?)\]", s["head"])
        title = bt.group(1).strip() if bt else HEAD_RX.sub("", s["head"]).strip(" -")
        if m.group("every"):
            wd = DAYS.index(m.group("every").lower())
            d = max(today, WINDOW_START)
            d += timedelta(days=(wd - d.weekday()) % 7)
            nights = []
            while d <= WINDOW_END:
                nights.append(d)
                d += timedelta(days=7)
        else:
            nights = [_year_for(MONTHS[m.group("mon").lower()[:3]], int(m.group("day")), today)]
        body = s["lines"][1:] if not bt or bt.group(0) in s["lines"][0] else s["lines"][2:]
        tline = next((ln for ln in body if re.search(r"\d\s*[ap]\.?m", ln, re.I) and not re.search(r"\$", ln)), None)
        doors_m = re.search(r"doors?\s*(?:open)?\s*:?\s*(\d{1,2}(?::\d{2})?\s*[ap]\.?m)", tline or "", re.I)
        ttxt = re.sub(r"\(.*?\)", "", tline or "").strip()
        ts = times_in(ttxt)
        perfs = parse_lineup([ln for ln in body if ln != tline])
        if not perfs:       # a lone performer line under the heading, e.g. 'Jihee Heo' for [JIHEE HEO]
            perfs = [{"name": ln.strip()} for ln in body if ln.strip().lower() == title.lower()][:1]
        for p in perfs:
            p["role"] = "headliner" if p["name"].lower() in title.lower() else "band"
        # v2: links printed after each performer's line ('Name - Instrument 🔗Web 🔗IG')
        line_links = s.get("line_links") or []
        for p in perfs:
            ln = next((ls for t, ls in line_links if t.lower().startswith(p["name"].lower())), None)
            if ln:
                p["links"] = {}
                for lab, h in ln:
                    if re.search(r"\S\s+website\s*$", lab, re.I):
                        continue        # an act's 'MOMENTUM WEBSITE' button is the group's link, not this player's
                    p["links"].setdefault(link_kind(h), h)
                p["links"] = p["links"] or None
        # a link for the whole act ('🔗MOMENTUM WEBSITE', '🔗Blue LLama Website') makes the group a performer
        group_links = [(re.sub(r"\s*website\s*$", "", lab, flags=re.I).strip(), h) for t, ls in line_links
                       for lab, h in ls if re.search(r"\S\s+website\s*$", lab, re.I)]
        double = re.match(r"^double\s+header\s*:\s*(.+)$", title, re.I)
        if double and not perfs:        # 'Double Header: A, and the B House Band' (pattern checked by the checker)
            perfs = [{"name": n.strip(" ,"), "role": "headliner", "name_basis": "title_pattern"}
                     for n in re.split(r",\s*(?:and\s+)?|\s+and\s+", double.group(1)) if n.strip(" ,")]
        for gname, h in group_links:
            hit = next((p for p in perfs if gname.lower() in p["name"].lower()), None)
            if hit is not None and hit.get("role") == "headliner":
                hit.setdefault("links", {})["website"] = h
                if double:
                    hit["group"] = True
            elif gname.lower() == title.lower() or gname.lower() in title.lower():
                for p in perfs:
                    if p["role"] == "headliner":
                        p["role"] = "band"
                perfs.insert(0, {"name": title if gname.lower() == title.lower() else gname, "role": "headliner",
                                 "group": True, "links": {"website": h}})
        if perfs and not any(p["role"] == "headliner" for p in perfs):
            perfs = [{**p, "role": "unknown"} for p in perfs]
        # v2: the full name as published: 'EVERY MONDAY [JIHEE HEO] w/ Jam Session'; a dated show is its bracket
        # name plus any subtitle line under the heading ('RECORD RELEASE "HOUSE OF TRANE"')
        if m.group("every"):
            hl = next((ln for ln in s["lines"][:2] if "]" in ln), s["lines"][0])
            ev_name = (s["lines"][0] + " " + hl if hl != s["lines"][0] and "]" not in s["lines"][0] else hl).strip()
            for p in perfs:
                if p["role"] == "headliner":
                    p["host"] = True
        else:
            sub = []
            for ln in body:
                if ln == tline or parse_lineup([ln]) or ln.lower() == title.lower() or price_line([ln]):
                    break
                if re.sub(r"[^A-Za-z]", "", ln) and ln != ln.upper():
                    break           # only an all-caps subtitle line is part of the name, not description prose
                sub.append(ln)
            ev_name = title + (" – " + " ".join(sub) if sub and len(" ".join(sub)) <= 80 else "")
        ptxt = price_line(body)
        free = True if ptxt and re.search(r"no music charge|no cover|free\b", ptxt, re.I) else None
        tk = next(((u, plat) for lab, u in s["buttons"] for k, plat in TICKET_HOSTS.items() if k in u), (None, None))
        resv = next((u for lab, u in s["buttons"] if "resy.com" in u), None)
        sold = any(re.search(r"sold\s*out", lab, re.I) for lab, _ in s["buttons"])
        for n in nights:
            items.append({
                "title": title, "event_name": ev_name, "title_raw": s["head"], "date": n.isoformat(),
                "start": f"{n.isoformat()}T{ts[0]}:00" if ts else None,
                "end": f"{n.isoformat()}T{ts[1]}:00" if len(ts) > 1 and int(ts[1][:2]) >= 6 else None,
                "time_text": tline, "doors_text": doors_m.group(1) if doors_m else None,
                "date_raw": s["head"][:60], "event_url": page_url,
                "source_event_id": f"{n.isoformat()}|{title}"[:120],
                "ticket_url": tk[0], "ticket_platform": tk[1],
                "price_text": ptxt, "free": free,
                "performers": [dict(p) for p in perfs], "billing_rule": False,
                "performers_text": "; ".join(f"{p['name']} / {p['instrument']}" if p.get("instrument") else p["name"]
                                             for p in perfs) or None,
                "status_text": "sold out" if sold else None,
                "source_url": page_url, "fetched_at": fetched_at,
                "extras": {k: v for k, v in {"reservation_url": resv.replace(
                    re.search(r"date=[\d-]+", resv).group(0), f"date={n.isoformat()}") if resv and
                    re.search(r"date=[\d-]+", resv) else resv, "recurring": m.group("every")}.items() if v},
            })
    return items


# ------------------------------------------------------------------ weekly poster (OCR) -----------------------
# Each week's show poster (an image above that week's shows, named 'SHOW POSTER DEC08-DEC13') prints the music cover,
# which the page text doesn't: 'MUSIC COVER | (MONDAY SPECIAL: NO MUSIC CHARGE) / TUE-THUR: $20 PER GUEST |
# FRI-SUN: $30 PER GUEST'. Read with tesseract (free; installed in Actions) and applied to the shows of that poster's
# dates. Waverly's pattern ($20 Tue-Thu, $30 Fri-Sun, Monday free) is a cross-check only (`expected_cover`).
DAYIX = {"mon": 0, "tue": 1, "wed": 2, "thu": 3, "fri": 4, "sat": 5, "sun": 6}
POSTER_RANGE = re.compile(r"(JAN|FEB|MAR|APR|MAY|JUN|JUL|AUG|SEP|OCT|NOV|DEC)\s*(\d{1,2})(?:\s*-\s*(JAN|FEB|MAR|APR|MAY|JUN|"
                          r"JUL|AUG|SEP|OCT|NOV|DEC)\s*(\d{1,2}))?", re.I)
COVER_RX = re.compile(r"\b(MON|TUE|WED|THU|FRI|SAT|SUN)[A-Z]*\s*(?:-|–|TO)\s*(MON|TUE|WED|THU|FRI|SAT|SUN)[A-Z]*\s*[:.]?\s*"
                      r"\$\s?(\d{1,3})(?:\.\d\d)?\s*(PER\s+(?:GUEST|PERSON))?", re.I)


def posters(html: str, page_url: str, today: date) -> list[dict]:
    """Poster images in page order with the date range in their file name."""
    soup = BeautifulSoup(html, "lxml")
    out, seen = [], set()
    for img in (soup.select_one("main") or soup).select("img"):
        src = img.get("data-src") or img.get("data-image") or img.get("src") or ""
        if "poster" not in src.lower() or src in seen:
            continue
        seen.add(src)
        name = re.sub(r"(?:\+|_|%20)+", " ", src.split("?")[0].rsplit("/", 1)[-1])
        m = POSTER_RANGE.search(name)
        if not m:
            continue
        a = _year_for(MONTHS[m.group(1).lower()], int(m.group(2)), today)
        b = _year_for(MONTHS[(m.group(3) or m.group(1)).lower()], int(m.group(4) or m.group(2)), today)
        out.append({"url": urljoin(page_url, src.split("?")[0]), "first": a, "last": b})
    return out


def cover_from_text(txt: str) -> dict:
    """OCR text -> {weekday: price, ...}, 'mon_free', the line it came from."""
    t = re.sub(r"[ \t]+", " ", txt.upper().replace("§", "$").replace("S20", "$20").replace("S30", "$30"))
    out = {"by_day": {}, "raw": []}
    for m in COVER_RX.finditer(t):
        a, b, price = DAYIX[m.group(1)[:3].lower()], DAYIX[m.group(2)[:3].lower()], float(m.group(3))
        for d in range(a, b + 1):
            out["by_day"][d] = price
        out["raw"].append(m.group(0).strip())
    if re.search(r"MONDAY\s+SPECIAL\s*:?\s*NO\s+MUSIC\s+CHARGE", t):
        out["by_day"].setdefault(0, 0.0)
        out["raw"].append("MONDAY SPECIAL: NO MUSIC CHARGE")
    return out


def _footer(img: bytes) -> list[bytes]:
    """The cover is printed in the poster's footer (light text on black): crop the bottom quarter, invert to dark on
    light, enlarge — tesseract reads that far better than the whole photo poster. Falls back to the raw image."""
    try:
        import io
        from PIL import Image, ImageOps
        im = Image.open(io.BytesIO(img)).convert("L")
        w, h = im.size
        crop = im.crop((0, int(h * 0.75), w, h))
        crop = ImageOps.invert(crop)
        crop = crop.resize((crop.width * 2, crop.height * 2))
        crop = crop.point(lambda v: 255 if v > 150 else 0)
        buf = io.BytesIO()
        crop.save(buf, "PNG")
        return [buf.getvalue(), img]
    except Exception:  # noqa: BLE001
        return [img]


def ocr(img: bytes) -> str | None:
    import shutil
    import subprocess
    if not img or not shutil.which("tesseract"):
        return None
    out = []
    for data, psm in [(d, p) for d in _footer(img) for p in ("6", "4", "11")]:
        r = subprocess.run(["tesseract", "stdin", "stdout", "--psm", psm], input=data, capture_output=True, timeout=120)
        if r.returncode == 0:
            t = r.stdout.decode("utf-8", "replace")
            out.append(t)
            if cover_from_text(t)["by_day"]:
                break
    return "\n".join(out) or None


def apply_posters(items: list[dict], cover: list[dict], expected: dict | None) -> list[dict]:
    exp = {DAYIX[k[:3].lower()]: float(v) for k, v in (expected or {}).items()}
    for it in items:
        d = date.fromisoformat(it["date"])
        pc = next((c for c in cover if c["first"] <= d <= c["last"] and d.weekday() in c["by_day"]), None)
        if pc is None:
            continue
        price = pc["by_day"][d.weekday()]
        ex = it.setdefault("extras", {})
        ex["poster_ocr"] = {"url": pc["url"], "text": " | ".join(pc["raw"])}
        if exp:
            ex["poster_ocr"]["pattern_check"] = "agrees" if exp.get(d.weekday()) == price else "differs"
        if it.get("price_text") or it.get("price_min") is not None or it.get("free"):
            continue        # the page's own words win over the poster
        if it.get("status_text") == "sold out" and not it.get("ticket_url"):
            continue        # e.g. Dec 11: a private party on the poster, SOLD OUT on the page — no public cover
        if price == 0:
            it["free"], it["price_text"] = True, "No music charge (weekly poster)"
        else:
            it["price_min"] = it["price_max"] = price
            it["price_text"] = f"Music cover ${price:g} per guest (weekly poster)"
    return items


HOME = "https://www.fivespotjazz.com/"
CARD_RX = re.compile(r"^\s*(?P<mon>JAN|FEB|MAR|APR|MAY|JUN|JUL|AUG|SEP|OCT|NOV|DEC)[A-Z]*\.?\s+(?P<day>\d{1,2})\s*"
                     r"\((?P<wd>[A-Z]+)\.?\)\s*\[(?P<name>[^\]]+)\]", re.I)


def carousel(html: str, page_url: str, today: date) -> list[dict]:
    """v4 (Waverly 2026-12-12): the home page's first image panel, an Instagram feed: each image's alt / caption
    attribute is the post caption ('🎹 DEC 20 (SUN.) [BAND] @handle …'). -> [{date, name, image, post, caption}] for
    captions with a real date ('[DATE] ([DAY])' placeholders skipped)."""
    soup = BeautifulSoup(html or "", "lxml")
    out, seen = [], set()
    for el in soup.find_all(True):
        for att in ("alt", "data-description", "title", "aria-label", "data-title"):
            v = el.get(att)
            if not isinstance(v, str) or "[" not in v:
                continue
            v = html_mod.unescape(v)
            m = CARD_RX.search(re.sub(r"^[^A-Za-z]+", "", v.strip()))
            if not m:
                continue
            d = _year_for(MONTHS[m.group("mon").lower()[:3]], int(m.group("day")), today)
            key = (d, re.sub(r"\W+", " ", m.group("name")).strip().lower())
            if key in seen:
                break
            seen.add(key)
            a = el if el.name == "a" else el.find_parent("a")
            img = el if el.name == "img" else el.select_one("img")
            out.append({"date": d.isoformat(), "name": m.group("name").strip(),
                        "post": a.get("href") if a is not None else None,
                        "image": (img.get("data-src") or img.get("src")) if img is not None else None,
                        "caption": v.strip()[:500]})
            break
    return out


def merge_carousel(items: list[dict], cards: list[dict], page_url: str, fetched_at: str | None) -> list[dict]:
    """A card whose night the shows page lists is recorded on that show (agreement check); a card for a night the
    shows page lacks becomes its own event (name and night from the card; no time, price or lineup)."""
    by_date = {}
    for it in items:
        by_date.setdefault(it["date"], []).append(it)
    for c in cards:
        if c["date"] in by_date:
            for it in by_date[c["date"]]:
                it.setdefault("extras", {})["carousel_name"] = c["name"]
            continue
        items.append({"title": c["name"].upper() if c["name"].isupper() else c["name"], "event_name": c["name"],
                      "title_raw": f"{c['date']} [{c['name']}]", "date": c["date"], "start": None,
                      "date_raw": c["date"], "event_url": page_url, "source_event_id": f"{c['date']}|{c['name']}"[:120],
                      "performers": [{"name": c["name"], "role": "headliner", "name_basis": "carousel_card"}],
                      "source_url": page_url, "fetched_at": fetched_at, "url_role": "venue_home_carousel",
                      "extras": {"carousel_only": True, "instagram_post": c["post"]}})
    return items


def collect(ctx, cfg: dict) -> list[dict]:
    p = ctx.get(cfg.get("url", URL))
    if not p.ok:
        return []
    items = [it for it in parse_page(p.body, p.url, p.fetched_at)
             if WINDOW_START <= date.fromisoformat(it["date"]) <= WINDOW_END]
    if cfg.get("poster_ocr", True) and hasattr(ctx, "get_bytes"):
        today = datetime.fromisoformat(p.fetched_at).astimezone(NY).date() if p.fetched_at else date.today()
        cover = []
        for ps in posters(p.body, p.url, today):
            if ps["last"] < WINDOW_START or ps["first"] > WINDOW_END:
                continue
            txt = ocr(ctx.get_bytes(ps["url"] + "?format=1500w"))
            c = cover_from_text(txt) if txt else {"by_day": {}, "raw": []}
            ctx.stats.setdefault("notes", []).append(
                f"poster {ps['first']}..{ps['last']}: ocr={'none' if txt is None else len(txt)} cover={c['raw']} "
                f"text={' / '.join(ln for ln in (txt or '').splitlines() if re.search(r'[$§]|COVER|CHARGE|GUEST', ln, re.I))[:240]}")
            if c["by_day"]:
                cover.append({**ps, **c})
        ctx.stats.setdefault("notes", []).append(f"posters read by OCR: {len(cover)}")
        items = apply_posters(items, cover, cfg.get("expected_cover"))
    if cfg.get("carousel", True):
        h = ctx.get(HOME)
        if h.ok:
            today = datetime.fromisoformat(h.fetched_at).astimezone(NY).date() if h.fetched_at else date.today()
            cards = [c for c in carousel(h.body, h.url, today)
                     if WINDOW_START <= date.fromisoformat(c["date"]) <= WINDOW_END]
            ctx.stats.setdefault("notes", []).append(f"home carousel cards: {len(cards)}; "
                                                     f"not on the shows page: "
                                                     f"{sorted(c['date'] for c in cards if c['date'] not in {i['date'] for i in items})}")
            if not cards:      # structure note for the next fix (no page text beyond the card labels)
                soup = BeautifulSoup(h.body or "", "lxml")
                labs = [t for t in soup.find_all(string=re.compile(r"\[[^\]]{3,}\]")) if CARD_RX.search(str(t).strip())][:3]
                chain = [" > ".join(f"{x.name}.{'.'.join((x.get('class') or [])[:2])}" for x in list(t.parents)[:7][::-1])
                         for t in labs]
                ig = [a.get("href") for a in soup.select("a[href*='instagram']")][:3]
                attrs = re.findall(r'(?:alt|title|data-title|data-description|aria-label)="([^"]*\[[^"]{3,60})', h.body or "")[:3]
                ctx.stats.setdefault("notes", []).append(
                    f"carousel structure: labels_in_text={len(labs)} chains={chain} ig={ig} label_attrs={attrs} "
                    f"scripts_with_label={len(re.findall(r'DEC\s+\d+\s*\([A-Z]+\.?\)\s*\[', h.body or ''))}")
            items = merge_carousel(items, cards, h.url, h.fetched_at)
    return items
