"""Actions-side jobs for the event display stage.

  python -m musicmap.eventdisplay.actions linkcheck@i/n      # light check of candidate ticket / info links
  python -m musicmap.eventdisplay.actions descscore <privdir> # description features from the private store

Only parsed facts are written: status codes, final URLs, JSON-LD Event fields (name, dates, status, offers,
performers, location name, age range, @type, genre), status / age words seen on the page, and description
lengths, hashes and quality features. Never description text.
"""
from __future__ import annotations

import hashlib
import json
import os
import re
import sys
import time
from collections import Counter, defaultdict
from datetime import datetime, timezone
from pathlib import Path

import pandas as pd
import requests
from bs4 import BeautifulSoup

from musicmap import config
from musicmap.eventdisplay import signals as S
from musicmap.eventdisplay.common import OBS, OUT

LC_DIR = OUT / "link_checks"
GONE = (404, 410)                  # the only answers that mean "this page is gone" (LS1)
BLOCK_RX = re.compile(r"(cf-chl|challenge-platform|captcha|access denied|attention required|are you a robot|"
                      r"px-captcha|perimeterx|datadome|request unsuccessful|incapsula)", re.I)
UA = config.USER_AGENT.replace("respects robots.txt", "light link check, 2 s per host")


def _h(t: str) -> str:
    return hashlib.sha1(t.encode("utf-8", "ignore")).hexdigest()[:16]


def _txt(v):
    if v is None:
        return None
    if isinstance(v, dict):
        return v.get("name") or v.get("@id")
    if isinstance(v, list):
        return _txt(v[0]) if v else None
    return str(v).strip() or None


def compact_ld(n: dict) -> dict:
    from musicmap.events.ld import offers, performers, types
    o = offers(n)
    loc = n.get("location")
    if isinstance(loc, list):
        loc = loc[0] if loc else None
    desc = n.get("description")
    desc = desc if isinstance(desc, str) else None
    perf = [p.get("name") for p in performers(n) if p.get("name")][:20]
    g = n.get("genre")
    return {"type": "/".join(sorted(t for t in types(n) if t)), "name": _txt(n.get("name")),
            "startDate": _txt(n.get("startDate")), "doorTime": _txt(n.get("doorTime")),
            "endDate": _txt(n.get("endDate")),
            "eventStatus": (_txt(n.get("eventStatus")) or "").rsplit("/", 1)[-1] or None,
            "availability": o.get("status"), "price_min": o.get("price_min"), "price_max": o.get("price_max"),
            "currency": o.get("currency"), "offer_url": o.get("ticket_url"),
            "free": n.get("isAccessibleForFree") in (True, "true", "True"),
            "performers": perf, "location": _txt(loc) if not isinstance(loc, dict) else _txt(loc.get("name")),
            "age": _txt(n.get("typicalAgeRange")),
            "genre": g if isinstance(g, str) else (", ".join(map(str, g))[:120] if isinstance(g, list) else None),
            "desc_len": len(desc) if desc else 0, "desc_hash": _h(desc) if desc else None,
            "desc_feat": S.desc_features(desc) if desc else None}


def check(sess: requests.Session, url: str) -> dict:
    from musicmap.events.ld import events_in
    rec = {"url": url, "fetched_at": datetime.now(timezone.utc).isoformat()}
    t0 = time.time()
    try:
        r = sess.get(url, timeout=30, allow_redirects=True)
    except requests.RequestException as e:
        rec.update(status=-1, outcome="error", error=str(e)[:200])
        return rec
    rec["elapsed_s"] = round(time.time() - t0, 2)
    rec["status"] = r.status_code
    rec["final_url"] = r.url
    rec["redirects"] = json.dumps([h.url for h in r.history][:8])
    rec["content_type"] = r.headers.get("content-type", "")[:80]
    body = r.text if "html" in rec["content_type"] or "json" in rec["content_type"] or not rec["content_type"] else ""
    if r.status_code in (401, 403, 429, 503) or (body and r.status_code >= 400 and BLOCK_RX.search(body[:5000])):
        rec["outcome"] = "blocked" if (r.status_code in (403, 429) or BLOCK_RX.search(body[:5000])) else "error"
    elif r.status_code in GONE:
        rec["outcome"] = "dead"
    elif r.status_code >= 400:        # LS1: a server error or a refusal says nothing about the show: unchecked, not dead
        rec["outcome"] = "error"
    elif BLOCK_RX.search(body[:3000]) and len(body) < 20000:
        rec["outcome"] = "blocked"
    else:
        rec["outcome"] = "redirected" if r.history else "live"
    if not body or rec["outcome"] in ("blocked",):
        return rec
    try:
        soup = BeautifulSoup(body, "lxml")
        rec["page_title"] = (soup.title.get_text(" ", strip=True) if soup.title else "")[:200]
        og = soup.find("meta", attrs={"property": "og:title"})
        rec["og_title"] = (og.get("content") or "")[:200] if og else None
        # LK3: answered 200 but the page says it is gone (soft 404), or a white-label page (LK1)
        from musicmap.eventdisplay.linkinfo import soft_dead
        if rec["outcome"] in ("live", "redirected") and soft_dead(rec):
            rec["outcome"] = "dead"
            rec["error"] = soft_dead(rec)
        evs = events_in(body)
        rec["n_ld_events"] = len(evs)
        rec["ld_events"] = json.dumps([compact_ld(n) for n in evs[:10]], default=str)
        for s in soup(["script", "style", "noscript"]):
            s.decompose()
        vis = soup.get_text(" ", strip=True)[:60000]
        rec["text_status"] = json.dumps(S.status_of(vis))
        rec["text_age"] = S.age_of(vis)
        rec["text_len"] = len(vis)
    except Exception as e:  # noqa: BLE001 - parse failures are recorded, not fatal
        rec["parse_error"] = str(e)[:200]
    return rec


def linkcheck(spec: str):
    i, n = map(int, spec.split("@", 1)[1].split("/"))
    tg = pd.read_parquet(OUT / "link_targets.parquet")
    tg = tg[tg["shard"] == i]   # targets.py packs hosts into 12 shards
    LC_DIR.mkdir(parents=True, exist_ok=True)
    out_p = LC_DIR / f"part_{i:02d}_of_{n:02d}.parquet"
    done = set()
    rows = []
    if out_p.exists():
        prev = pd.read_parquet(out_p)
        rows = prev.to_dict("records")
        done = set(prev["canon"]) if "canon" in prev else set()
    for q in LC_DIR.glob("part_*.parquet"):      # a link can sit in another shard's file from an earlier check of this run
        if q != out_p:
            c = pd.read_parquet(q)
            if "canon" not in c:                 # a shard that had nothing to open left an empty file
                continue
            done |= set(c.canon[c.outcome.isin(["live", "redirected", "dead"])])
    deadline = float(os.environ.get("ED_DEADLINE", time.time() + 5 * 3600))
    sess = requests.Session()
    sess.headers.update({"User-Agent": UA, "Accept-Language": "en-US,en;q=0.8",
                         "Accept": "text/html,application/xhtml+xml"})
    last: dict[str, float] = {}
    todo = tg[~tg["canon"].isin(done)]
    # interleave hosts so the 2 s per-host wait overlaps across hosts
    todo = todo.assign(_k=todo.groupby("host").cumcount()).sort_values(["_k", "host"])
    print(f"shard {i}/{n}: {len(todo)} URLs to check ({len(done)} done)", flush=True)
    blocked_hosts: Counter = Counter()
    for k, t in enumerate(todo.itertuples(), 1):
        if time.time() > deadline:
            print("deadline reached", flush=True)
            break
        if blocked_hosts[t.host] >= 25:   # a host that blocks us is logged, never evaded; stop spending time on it
            rows.append({"canon": t.canon, "url": t.url, "host": t.host, "outcome": "skipped_host_blocked",
                         "fetched_at": datetime.now(timezone.utc).isoformat()})
            continue
        wait = last.get(t.host, 0) + 2.0 - time.time()
        if wait > 0:
            time.sleep(wait)
        last[t.host] = time.time()
        rec = check(sess, t.url)
        last[t.host] = time.time()
        if rec.get("outcome") == "blocked":
            blocked_hosts[t.host] += 1
        rows.append({"canon": t.canon, "host": t.host, **rec})
        if k % 100 == 0:
            pd.DataFrame(rows).astype({"status": "Int64"}, errors="ignore").to_parquet(out_p, index=False)
            print(f"  {k}/{len(todo)} {Counter(r.get('outcome') for r in rows).most_common()}", flush=True)
    if not rows:                                 # an empty file would stop the next check
        print("nothing to open", flush=True)
        return
    df = pd.DataFrame(rows)
    if "status" in df:
        df["status"] = pd.to_numeric(df["status"], errors="coerce").astype("Int64")
    df.to_parquet(out_p, index=False)
    print("done", Counter(df["outcome"]).most_common(), "blocked hosts:", dict(blocked_hosts), flush=True)


SENT_RX = re.compile(r"(?<=[.!?])\s+|\n+")
_MON = "jan feb mar apr may jun jul aug sep oct nov dec".split()
DATE_RX = re.compile(r"\b(jan(?:uary)?|feb(?:ruary)?|mar(?:ch)?|apr(?:il)?|may|june?|july?|aug(?:ust)?|sept?(?:ember)?|"
                     r"oct(?:ober)?|nov(?:ember)?|dec(?:ember)?)\.?\s+(\d{1,2})(?:st|nd|rd|th)?\b|\b(1[0-2]|[1-9])/(\d{1,2})\b",
                     re.I)


def month_days(text: str) -> list[tuple[int, int]]:
    """(month, day) of every date written in the text ('Jan 14', 'February 3rd', '1/14')."""
    return [(_MON.index(a[:3].lower()) + 1, int(b)) if a else (int(c), int(d)) for a, b, c, d in DATE_RX.findall(text)]


def vsgenres(privdir: str):
    """GN3: genre words in the venue sites' own full descriptions (private store, priv/venuesites/text) ->
    data/eventdisplay/venue_site_genres.parquet, one row per venue-site listing. The words only, never the text."""
    from musicmap.genre import read_terms
    root = Path(privdir).parent / "venuesites" / "text"
    rows = []
    for f in sorted(root.glob("*.parquet")):
        d = pd.read_parquet(f)
        txt = next((c for c in ("description", "text", "description_raw") if c in d), None)
        if txt is None or "obs_id" not in d:
            print(f.name, "columns", list(d.columns), flush=True)
            continue
        for r in d.dropna(subset=[txt]).drop_duplicates("obs_id", keep="last").to_dict("records"):
            rows.append({"venue_site_obs_id": r["obs_id"], "len": len(str(r[txt])), "genres": json.dumps(dict(read_terms(str(r[txt]))))})
    out = pd.DataFrame(rows, columns=["venue_site_obs_id", "len", "genres"]).drop_duplicates("venue_site_obs_id", keep="last")
    out.to_parquet(OUT / "venue_site_genres.parquet", index=False)
    print(len(out), "venue-site descriptions read,", int((out.genres != "{}").sum()), "with genre words", flush=True)


def descscore(privdir: str):
    """Per description observation: length, hash, boilerplate share, relevance, other-date mentions, signals."""
    p = Path(privdir) / "descriptions"
    files = sorted(p.glob("*.parquet"))
    print(len(files), "private description files", flush=True)
    d = pd.concat([pd.read_parquet(f) for f in files], ignore_index=True) if files else pd.DataFrame()
    d = d.dropna(subset=["text"]).drop_duplicates(["event_obs_id", "text"])
    obs = pd.read_parquet(OBS / "events", columns=None) if (OBS / "events").is_file() else \
        pd.concat([pd.read_parquet(f) for f in sorted((OBS / "events").glob("*.parquet"))], ignore_index=True)
    perf = pd.concat([pd.read_parquet(f, columns=["event_obs_id", "name_raw"])
                      for f in sorted((OBS / "performers").glob("*.parquet"))], ignore_index=True)
    pnames = perf.groupby("event_obs_id")["name_raw"].apply(lambda s: [x for x in s if isinstance(x, str)]).to_dict()
    from musicmap.genre import read_terms
    ven = pd.concat([pd.read_parquet(f, columns=["event_obs_id", "name_raw"])
                     for f in sorted((OBS / "venues").glob("*.parquet"))], ignore_index=True).dropna()
    vens = ven.groupby("event_obs_id")["name_raw"].apply(lambda s: sorted(set(s))).to_dict()
    meta = obs.set_index("event_obs_id")[["source", "title", "date", "subtitle"]].to_dict("index")
    rows = []
    # candidate texts: private descriptions + public subtitles
    texts = [(r.event_obs_id, "description", r.text) for r in d.itertuples()]
    texts += [(o, "subtitle", m["subtitle"]) for o, m in meta.items() if isinstance(m.get("subtitle"), str)
              and len(m["subtitle"]) >= 15]
    # sentence frequency per source (boilerplate detection)
    sent_src: dict[str, Counter] = defaultdict(Counter)
    hash_cnt: Counter = Counter()
    for oid, fld, t in texts:
        src = meta.get(oid, {}).get("source", "?")
        hash_cnt[(src, _h(t))] += 1
        for s in {x.strip().lower() for x in SENT_RX.split(t) if len(x.strip()) >= 40}:
            sent_src[src][s] += 1
    for oid, fld, t in texts:
        m = meta.get(oid, {})
        src = m.get("source", "?")
        sents = [x.strip().lower() for x in SENT_RX.split(t) if len(x.strip()) >= 40]
        rep = sum(len(s) for s in sents if sent_src[src][s] >= 5) / max(1, sum(len(s) for s in sents)) if sents else 0
        tl = t.lower()
        names = [n for n in pnames.get(oid, []) if len(n) >= 3]
        name_hits = sum(1 for n in names if n.lower() in tl)
        ttoks = {w for w in re.findall(r"[a-z0-9']{4,}", (m.get("title") or "").lower())}
        t_hit = len([w for w in ttoks if w in tl]) / len(ttoks) if ttoks else 0
        day = None
        if isinstance(m.get("date"), str) and len(m["date"]) >= 10:
            day = (int(m["date"][5:7]), int(m["date"][8:10]))
        days = month_days(t)
        other = sum(1 for x in days if day and x != day)
        same = sum(1 for x in days if day and x == day)
        f = S.desc_features(t)
        rows.append({"event_obs_id": oid, "source": src, "field": fld, "len": f["len"], "hash": _h(t),
                     "hash_repeat": hash_cnt[(src, _h(t))], "boiler_share": round(rep, 3),
                     "n_boiler": f["n_boiler"], "truncated": f["truncated"], "n_settime": f["n_setime"],
                     "n_price": f["n_price"], "has_age": f["has_age"], "age": S.age_of(t),
                     "status_words": json.dumps(S.status_of(t)),
                     "name_hits": name_hits, "names_n": len(names), "title_hit": round(t_hit, 2),
                     "dates_same": same, "dates_other": other, "signals": json.dumps(f["signals"]),
                     # GN3: genre words found in the text (the words only, never the text); 
                     "genres": json.dumps(dict(read_terms(t, vens.get(oid, ()))))})
    out = pd.DataFrame(rows)
    out.to_parquet(OUT / "desc_features.parquet", index=False)
    print(len(out), "description features written", out["field"].value_counts().to_dict(), flush=True)


if __name__ == "__main__":
    for a in sys.argv[1:]:
        if a.startswith("linkcheck@"):
            linkcheck(a)
        elif a == "vsgenres":
            vsgenres(os.environ.get("PRIV_DIR", "priv/events"))
        elif a == "descscore":
            descscore(os.environ.get("PRIV_DIR", "priv/events"))
