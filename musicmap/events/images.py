"""Free image fallback for thin event observations: OCR the event's flyer/cover image with Tesseract.

When it runs
  * automatically at the end of every collector run (`run_source`), for that run's thin observations;
  * on demand for existing data: `python -m musicmap.events images:<source>` (backfill).

Thin = no performers listed, or neither a clock time nor a venue name. Only observations whose source gave an image
URL are processed. No paid service, no API key: Tesseract runs inside the Actions job.

What is stored
  * public  data/events/observations/image_extract/<source>[__shard].parquet — one row per processed image:
    event_obs_id, image_url, image_sha256, OCR quality, ≤200-char redacted text excerpt, extracted performer
    candidates / times / price as JSON, status;
  * public  data/events/observations/performers/<source>__img.parquet — performer rows with
    name_basis = "image_ocr", role = "unknown", role_basis = "image_ocr" (billing order = reading order on the image);
  * private (Music-Map-private) events/image_text/ — full OCR text.
  Images themselves are never saved (memory only); already-processed images are skipped by URL and by hash.
"""
from __future__ import annotations

import hashlib
import io
import json
import os
import re
import time
from datetime import datetime, timezone

import pandas as pd

from . import schema

MAX_PER_RUN = int(os.environ.get("EVENTS_OCR_MAX", "600"))     # images per source per run
MIN_WORD_CONF = 70                                                # Tesseract word confidence kept
IMG_COLS = ["event_obs_id", "source", "run_id", "image_url", "image_sha256", "status", "ocr_chars", "ocr_mean_conf",
            "text_excerpt", "performers", "times", "price_text", "age_text", "method", "processed_at"]

NOISE_RX = re.compile(
    r"(https?://|www\.|\.com\b|@\w|#\w|\btickets?\b|\bdoors?\b|\bshow\b|\bpresents?\b|\bfree\b|\badv\b|\bdos\b|"
    r"\b(all ages|21\+|18\+)\b|\$\s?\d|\b\d{1,2}(:\d\d)?\s?(am|pm)\b|\b(mon|tue|wed|thu|fri|sat|sun)[a-z]*\b|"
    r"\b(jan|feb|mar|apr|may|jun|jul|aug|sep|oct|nov|dec)[a-z]*\.?\s?\d{1,2}(st|nd|rd|th)?\b|\b\d{1,2}(st|nd|rd|th)\b|"
    r"\b(new year|nye|christmas|holiday|follow|find|public|records|party|social|night|weekend|weekender|rooftop|"
    r"club|lounge|room|hall|studio|gallery|church|theat(er|re)|soho|tribeca|williamsburg|bushwick|greenpoint)\b|\b\d{1,2}[./]\d{1,2}\b|"
    r"\b(brooklyn|manhattan|queens|bronx|new york|nyc|ny)\b|\b(street|st\.|ave|avenue)\b|\b(sold out|rsvp|"
    r"lineup|line-up|featuring|special guests?|and more|tba|dj set|live|presented by|in association with|"
    r"admission|cover|tix|info|bar|kitchen|drinks|hosted by)\b)", re.I)
TIME_RX = re.compile(r"\b(doors?|show|music|set|start)s?\s*(?:at|@|:)?\s*(\d{1,2}(?::\d\d)?\s*(?:am|pm)?)", re.I)
PRICE_RX = re.compile(r"(\$\s?\d{1,3}(?:\.\d\d)?(?:\s*[-–/]\s*\$?\s?\d{1,3})?|\bfree\b)", re.I)
AGE_RX = re.compile(r"\b(all ages|21\s?\+|18\s?\+)", re.I)


def is_thin(erow: dict, n_perf: int, vrow: dict) -> bool:
    if n_perf == 0:
        return True
    return not erow.get("start_local") and not (vrow or {}).get("name_raw")


def image_url_of(ev: dict) -> str | None:
    u = (ev.get("extras") or {}).get("image_url") if isinstance(ev.get("extras"), dict) else None
    if isinstance(u, list):
        u = u[0] if u else None
    return u if isinstance(u, str) and u.startswith("http") else None


def _ocr(img_bytes: bytes) -> tuple[str, list[str], float]:
    """Return (full text, kept lines, mean word confidence)."""
    import pytesseract
    from PIL import Image, ImageOps
    im = Image.open(io.BytesIO(img_bytes))
    im = ImageOps.exif_transpose(im).convert("L")
    if max(im.size) < 1400:  # upscale small covers: Tesseract reads ~30 px glyphs best
        f = 1400 / max(im.size)
        im = im.resize((int(im.width * f), int(im.height * f)))
    best = None
    for variant in (im, ImageOps.invert(im)):  # light-on-dark flyers read better inverted
        d = pytesseract.image_to_data(variant, output_type=pytesseract.Output.DICT, config="--psm 11")
        words = [(d["block_num"][i], d["par_num"][i], d["line_num"][i], d["text"][i], float(d["conf"][i]))
                 for i in range(len(d["text"])) if d["text"][i].strip() and float(d["conf"][i]) >= 0]
        good = [w for w in words if w[4] >= MIN_WORD_CONF]
        score = sum(len(w[3]) for w in good)
        if best is None or score > best[0]:
            best = (score, words, good)
    _, words, good = best
    lines = {}
    for b, p, l, t, c in good:
        lines.setdefault((b, p, l), []).append((t, c))
    kept = [(" ".join(t for t, _ in v), min(c for _, c in v)) for v in lines.values()]
    full = "\n".join(" ".join(w[3] for w in words if (w[0], w[1], w[2]) == k) for k in dict.fromkeys((w[0], w[1], w[2]) for w in words))
    conf = sum(w[4] for w in words) / len(words) if words else 0.0
    return full, kept, conf


_DICT = None


def _dictionary() -> set:
    """Lower-case English words (wamerican word list, installed in the workflow). Proper names are capitalised in
    that list, so they are not in this set."""
    global _DICT
    if _DICT is None:
        _DICT = set()
        for p in ("/usr/share/dict/american-english", "/usr/share/dict/words"):
            try:
                with open(p, encoding="utf-8", errors="ignore") as f:
                    _DICT = {w.strip() for w in f if w.strip() and w.strip().islower()}
                break
            except OSError:
                continue
    return _DICT


def _fold(t: str) -> str:
    import unicodedata
    return "".join(ch for ch in unicodedata.normalize("NFKD", t or "") if not unicodedata.combining(ch)).lower()


STOP_END = re.compile(r"\b(and|&|the|of|with|by|for|at|in|on|x)$", re.I)
_VENUES = None


def _venue_names() -> set:
    """Normalised venue names seen in any source (an OCR line naming a venue is not a performer)."""
    global _VENUES
    if _VENUES is None:
        try:
            v = schema.read_table("venues")["name_raw"].dropna()
            _VENUES = {re.sub(r"[^a-z0-9]", "", x.lower().removeprefix("the ")) for x in v if len(x) >= 4}
        except Exception:  # noqa: BLE001
            _VENUES = set()
    return _VENUES


def candidates(lines, title: str | None, venue: str | None) -> list[dict]:
    """Conservative performer candidates from OCR lines [(text, min_word_conf)] in reading order.
    Each: {name, conf, in_title}. A candidate must look like a name (capitalised words of >=2 letters, no
    boilerplate, dates, prices, venue names, dangling 'and/the/of'); single words need >=5 letters."""
    out = []
    norm_title = re.sub(r"[^a-z0-9 ]", " ", _fold(title))
    vn = _venue_names() | {re.sub(r"[^a-z0-9]", "", (venue or "").lower().removeprefix("the "))}
    for ln, conf in lines:
        for part in re.split(r"\s*(?:[,•·|+/]|\s-\s|\bw/|\bwith\b|\s&\s)\s*", ln):
            s = re.sub(r"\s+", " ", part).strip(" .:;-–—'\"*")
            if not (3 <= len(s) <= 40) or NOISE_RX.search(s) or re.search(r"[()\[\]{}<>=_~^]|\d", s) or STOP_END.search(s):
                continue
            words = s.split()
            if len(words) > 5 or any(len(re.sub(r"[^A-Za-z]", "", w)) < 2 and w not in ("&",) for w in words):
                continue
            if not all(w[0].isupper() or w[0].isdigit() for w in words if w[0].isalpha()):
                continue
            if len(words) == 1 and len(s) < 5:
                continue
            k = re.sub(r"[^a-z0-9]", "", s.lower())
            if k in vn or any(k and k in v and len(k) >= 0.6 * len(v) for v in vn if v):
                continue
            if k in {re.sub(r"[^a-z0-9]", "", o["name"].lower()) for o in out}:
                continue
            c = schema.clean_performer(s.title() if s.isupper() and len(s) > 3 else s)
            if c:
                words_l = [re.sub(r"[^a-z]", "", w.lower()) for w in c.split()]
                out.append({"name": c, "conf": round(conf, 1),
                            "in_title": bool(re.search(r"\b" + re.escape(re.sub(r"[^a-z0-9 ]", " ", _fold(c)).strip()) + r"\b", norm_title)),
                            "all_dictionary_words": bool(_dictionary()) and all(w in _dictionary() for w in words_l if w)})
        if len(out) >= 12:
            break
    return out


def _garbled_title(name: str, title: str | None) -> bool:
    """An unconfirmed candidate that closely resembles part of the title is a mis-read of the title, not a new act."""
    if not title:
        return False
    from rapidfuzz import fuzz
    return fuzz.partial_ratio(_fold(name), _fold(title)) >= 80


def accept(cands: list[dict], title: str | None = None) -> list[dict]:
    """Image-level gate: keep candidates confirmed by the title, plus unconfirmed ones only when the line reads
    cleanly (word confidence >= 85), is not made only of ordinary English words ("Dinner Buffet", "Attire"), and the
    image yields a plausible lineup size (<= 8)."""
    conf_ok = [c for c in cands if c["in_title"] or (c["conf"] >= 85 and not c.get("all_dictionary_words")
                                                     and not _garbled_title(c["name"], title))]
    return conf_ok if len(conf_ok) <= 8 else [c for c in conf_ok if c["in_title"]]


def _done_images() -> tuple[set, set]:
    urls, hashes = set(), set()
    for f in (schema.OBS / "image_extract").glob("*.parquet"):
        d = pd.read_parquet(f, columns=["image_url", "image_sha256"])
        urls |= set(d["image_url"].dropna())
        hashes |= set(d["image_sha256"].dropna())
    return urls, hashes


def enrich(ctx, items: list[dict]) -> dict:
    """items: [{event_obs_id, image_url, title, venue}] -> OCR, write image_extract + performer rows."""
    st = {"queued": len(items), "processed": 0, "with_performers": 0, "skipped_seen": 0, "errors": 0}
    if not items:
        return st
    try:
        import pytesseract  # noqa: F401
        pytesseract.get_tesseract_version()
    except Exception as e:  # noqa: BLE001
        ctx.notes.append(f"image OCR skipped: tesseract unavailable ({type(e).__name__})")
        st["status"] = "tesseract_unavailable"
        return st
    (schema.OBS / "image_extract").mkdir(parents=True, exist_ok=True)
    seen_urls, seen_hash = _done_images()
    rows, perf_rows, priv = [], [], []
    f = ctx.fetcher(persist=False)
    for it in items[:MAX_PER_RUN]:
        if time.time() > ctx.deadline - 120:
            st["stopped_at_deadline"] = True
            break
        url = it["image_url"]
        if url in seen_urls:
            st["skipped_seen"] += 1
            continue
        seen_urls.add(url)
        rec = {"event_obs_id": it["event_obs_id"], "source": ctx.source, "run_id": schema.RUN_ID, "image_url": url,
               "method": "tesseract", "processed_at": datetime.now(timezone.utc).isoformat(timespec="seconds")}
        try:
            f._throttle(url)
            r = f.s.get(url, timeout=60)
            ctx.stats["requests"] = ctx.stats.get("requests", 0) + 1
            if r.status_code != 200 or not r.headers.get("content-type", "").startswith("image"):
                rec["status"] = f"http_{r.status_code}"
                rows.append(rec)
                continue
            hsh = hashlib.sha256(r.content).hexdigest()[:32]
            rec["image_sha256"] = hsh
            if hsh in seen_hash:
                rec["status"] = "duplicate_image"
                rows.append(rec)
                continue
            seen_hash.add(hsh)
            full, kept, conf = _ocr(r.content)
        except Exception as e:  # noqa: BLE001
            st["errors"] += 1
            rec["status"] = f"error:{type(e).__name__}"
            rows.append(rec)
            continue
        raw_c = candidates(kept, it.get("title"), it.get("venue"))
        cands = accept(raw_c, it.get("title"))
        times = [{"label": m.group(1).lower(), "time": m.group(2)} for m in TIME_RX.finditer(full)][:4]
        price = PRICE_RX.search(full)
        age = AGE_RX.search(full)
        rec.update(status="ok" if full.strip() else "no_text", ocr_chars=len(full), ocr_mean_conf=round(conf, 1),
                   text_excerpt=schema.excerpt(full), performers=json.dumps(raw_c) if raw_c else None,
                   times=json.dumps(times) if times else None, price_text=price.group(1) if price else None,
                   age_text=age.group(1) if age else None)
        rows.append(rec)
        st["processed"] += 1
        if full.strip():
            priv.append({"event_obs_id": it["event_obs_id"], "source": ctx.source, "run_id": schema.RUN_ID,
                         "image_sha256": hsh, "text": full})
        if cands:
            st["with_performers"] += 1
            for i, c in enumerate(cands, 1):
                n = c["name"]
                perf_rows.append({"perf_obs_id": schema.h(it["event_obs_id"], "img", i, n), "event_obs_id": it["event_obs_id"],
                                  "source": ctx.source, "run_id": schema.RUN_ID, "name_raw": n,
                                  "name_basis": "image_ocr_title_confirmed" if c["in_title"] else "image_ocr",
                                  "billing_order": i, "role": "unknown", "role_basis": "image_ocr"})
    sh = f"{ctx.shard}__img" if ctx.shard else "img"
    if rows:
        df = pd.DataFrame(rows, columns=IMG_COLS)
        for c in IMG_COLS:
            df[c] = pd.to_numeric(df[c], errors="coerce") if c in ("ocr_chars", "ocr_mean_conf") else df[c].astype("string")
        p = schema.OBS / "image_extract" / (f"{ctx.source}__{ctx.shard}.parquet" if ctx.shard else f"{ctx.source}.parquet")
        if p.exists():
            df = pd.concat([pd.read_parquet(p), df], ignore_index=True)
        df.to_parquet(p, index=False, compression="zstd")
    schema.write_table("performers", schema.PERF_COLS, "perf_obs_id", perf_rows, ctx.source, sh)
    schema.write_private("image_text", priv, ctx.source, ctx.shard)
    return st


def backfill(source: str, ctx) -> dict:
    """OCR thin observations already collected for one source (any run)."""
    ev = pd.concat([pd.read_parquet(p) for p in (schema.OBS / "events").glob(f"{source}*.parquet")], ignore_index=True)
    pf = schema.read_table("performers")
    vn = schema.read_table("venues")
    has_p = set(pf["event_obs_id"])
    vname = dict(zip(vn["event_obs_id"], vn["name_raw"]))
    items = []
    for r in ev.itertuples(index=False):
        ex = json.loads(r.extras) if isinstance(r.extras, str) else {}
        url = image_url_of({"extras": ex})
        if not url:
            continue
        thin = r.event_obs_id not in has_p or (pd.isna(r.start_local) and pd.isna(vname.get(r.event_obs_id)))
        if thin:
            items.append({"event_obs_id": r.event_obs_id, "image_url": url, "title": r.title,
                          "venue": None if pd.isna(vname.get(r.event_obs_id)) else vname.get(r.event_obs_id)})
    return enrich(ctx, items)


def carry_over(source: str) -> dict:
    """FL1: a listing collected again keeps the acts read from its flyer. The image itself is not read twice (`_done_images`)
    and a listing's id changes with every run, so the acts would stay behind with the old id. Only the very same listing
    counts (its id of the earlier run, worked out again) with the very same image; nothing is fetched."""
    files = sorted((schema.OBS / "image_extract").glob(f"{source}*.parquet"))
    evs = sorted((schema.OBS / "events").glob(f"{source}.parquet")) + sorted((schema.OBS / "events").glob(f"{source}__*.parquet"))
    if not files or not evs:
        return {"source": source, "listings": 0, "performer_rows": 0}
    x = pd.concat([pd.read_parquet(f) for f in files], ignore_index=True)
    x = x[(x["source"] == source) & x["performers"].notna()]
    reads = {(r.event_obs_id, r.image_url): r for r in x.itertuples(index=False)}
    runs = sorted(set(x["run_id"].dropna()))
    ev = pd.concat([pd.read_parquet(f) for f in evs], ignore_index=True)
    has_p = set(schema.read_table("performers")["event_obs_id"])
    rows = []
    for e in ev.itertuples(index=False):
        if e.event_obs_id in has_p:
            continue
        url = image_url_of({"extras": json.loads(e.extras) if isinstance(e.extras, str) else {}})
        r = next((reads[k] for k in ((schema.h(source, e.source_event_id, n), url) for n in runs) if k in reads), None)
        if r is None:
            continue
        title = re.sub(r"[^a-z0-9 ]", " ", _fold(e.title if isinstance(e.title, str) else ""))
        cands = json.loads(r.performers)
        for c in cands:
            c["in_title"] = bool(re.search(r"\b" + re.escape(re.sub(r"[^a-z0-9 ]", " ", _fold(c["name"])).strip()) + r"\b", title))
        for i, c in enumerate(accept(cands, e.title if isinstance(e.title, str) else None), 1):
            rows.append({"perf_obs_id": schema.h(e.event_obs_id, "img", i, c["name"]), "event_obs_id": e.event_obs_id,
                         "source": source, "run_id": r.run_id, "name_raw": c["name"],
                         "name_basis": "image_ocr_title_confirmed" if c["in_title"] else "image_ocr",
                         "billing_order": i, "role": "unknown", "role_basis": "image_ocr"})
    schema.write_table("performers", schema.PERF_COLS, "perf_obs_id", rows, source, "img")
    return {"source": source, "listings": len({r["event_obs_id"] for r in rows}), "performer_rows": len(rows)}


def regate(source: str) -> dict:
    """Re-apply the candidate gate to stored OCR candidates (image_extract) and rewrite the source's image performer
    rows, without refetching or re-OCRing any image. Use after changing `accept` / the dictionary rule."""
    p = schema.OBS / "image_extract" / f"{source}.parquet"
    if not p.exists():
        return {"source": source, "rows": 0}
    x = pd.read_parquet(p)
    ev = pd.concat([pd.read_parquet(f) for f in (schema.OBS / "events").glob(f"{source}*.parquet")], ignore_index=True)
    titles = dict(zip(ev["event_obs_id"], ev["title"]))
    rows = []
    for r in x[x["performers"].notna()].itertuples(index=False):
        cands = json.loads(r.performers)
        for c in cands:  # older rows lack the newer flags
            words_l = [re.sub(r"[^a-z]", "", w.lower()) for w in c["name"].split()]
            c["all_dictionary_words"] = bool(_dictionary()) and all(w in _dictionary() for w in words_l if w)
            t = re.sub(r"[^a-z0-9 ]", " ", _fold(titles.get(r.event_obs_id) or ""))
            c["in_title"] = bool(re.search(r"\b" + re.escape(re.sub(r"[^a-z0-9 ]", " ", _fold(c["name"])).strip()) + r"\b", t))
        for i, c in enumerate(accept(cands, titles.get(r.event_obs_id)), 1):
            rows.append({"perf_obs_id": schema.h(r.event_obs_id, "img", i, c["name"]), "event_obs_id": r.event_obs_id,
                         "source": source, "run_id": r.run_id, "name_raw": c["name"],
                         "name_basis": "image_ocr_title_confirmed" if c["in_title"] else "image_ocr",
                         "billing_order": i, "role": "unknown", "role_basis": "image_ocr"})
    out = schema.OBS / "performers" / f"{source}__img.parquet"
    if out.exists():
        out.unlink()
    schema.write_table("performers", schema.PERF_COLS, "perf_obs_id", rows, source, "img")
    return {"source": source, "performer_rows": len(rows), "events": len({r["event_obs_id"] for r in rows})}
