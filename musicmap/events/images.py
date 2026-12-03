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
    r"\b(jan|feb|mar|apr|may|jun|jul|aug|sep|oct|nov|dec)[a-z]*\.?\s?\d{1,2}\b|\b\d{1,2}[./]\d{1,2}\b|"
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
        lines.setdefault((b, p, l), []).append(t)
    kept = [" ".join(v) for v in lines.values()]
    full = "\n".join(" ".join(w[3] for w in words if (w[0], w[1], w[2]) == k) for k in dict.fromkeys((w[0], w[1], w[2]) for w in words))
    conf = sum(w[4] for w in words) / len(words) if words else 0.0
    return full, kept, conf


def candidates(lines: list[str], title: str | None, venue: str | None) -> list[str]:
    """Conservative performer candidates from OCR lines (reading order)."""
    out = []
    skip = {re.sub(r"\W+", "", (x or "").lower()) for x in (venue,)}
    for ln in lines:
        for part in re.split(r"\s*(?:[,•·|+/]|\s-\s|\bw/|\bwith\b)\s*", ln):
            s = re.sub(r"\s+", " ", part).strip(" .:;-–—'\"*")
            if not (2 <= len(s) <= 40) or NOISE_RX.search(s):
                continue
            letters = sum(ch.isalpha() for ch in s)
            if letters < 0.7 * len(s.replace(" ", "")) or letters < 3 or len(s.split()) > 6:
                continue
            k = re.sub(r"\W+", "", s.lower())
            if k in skip or k in {re.sub(r"\W+", "", o.lower()) for o in out}:
                continue
            c = schema.clean_performer(s.title() if s.isupper() and len(s) > 3 else s)
            if c:
                out.append(c)
        if len(out) >= 12:
            break
    return out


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
        cands = candidates(kept, it.get("title"), it.get("venue"))
        times = [{"label": m.group(1).lower(), "time": m.group(2)} for m in TIME_RX.finditer(full)][:4]
        price = PRICE_RX.search(full)
        age = AGE_RX.search(full)
        rec.update(status="ok" if full.strip() else "no_text", ocr_chars=len(full), ocr_mean_conf=round(conf, 1),
                   text_excerpt=schema.excerpt(full), performers=json.dumps(cands) if cands else None,
                   times=json.dumps(times) if times else None, price_text=price.group(1) if price else None,
                   age_text=age.group(1) if age else None)
        rows.append(rec)
        st["processed"] += 1
        if full.strip():
            priv.append({"event_obs_id": it["event_obs_id"], "source": ctx.source, "run_id": schema.RUN_ID,
                         "image_sha256": hsh, "text": full})
        if cands:
            st["with_performers"] += 1
            for i, n in enumerate(cands, 1):
                perf_rows.append({"perf_obs_id": schema.h(it["event_obs_id"], "img", i, n), "event_obs_id": it["event_obs_id"],
                                  "source": ctx.source, "run_id": schema.RUN_ID, "name_raw": n, "name_basis": "image_ocr",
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
