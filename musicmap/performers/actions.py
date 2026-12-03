"""Actions-side jobs for the performer stage (all fetching happens here).

  python -m musicmap.performers.actions fetch    # hop 1: every target; hop 2: profiles found on hop-1 pages
  python -m musicmap.performers.actions mb       # MusicBrainz: URL-relation lookups, artist url-rels, name search

Public output (no bio text): data/performers/fetch/pages.parquet, data/performers/fetch/mb.parquet.
Private output (bio / description text): $PRIV_OUT/bios/*.parquet -> Music-Map-private performers/bios/.
Rules: honest User-Agent, >= 2 s per registrable domain (MusicBrainz >= 1.1 s with contact UA), blocks logged and
never evaded, no logins. Emails and phone numbers are never stored.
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
from urllib.parse import urljoin, urlsplit

import pandas as pd
import requests
from bs4 import BeautifulSoup

from musicmap import config
from musicmap.performers.urls import classify

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "data/performers"
FETCH = OUT / "fetch"
PRIV_OUT = Path(os.environ.get("PRIV_OUT", ROOT / "data/performers_private"))
RUN_ID = os.environ.get("GITHUB_RUN_ID", datetime.now(timezone.utc).strftime("%Y%m%d%H%M%S"))
UA = config.USER_AGENT.replace("respects robots.txt", "performer profile check, 2 s per host")
MB_UA = "MusicMapPilotBot/0.1 ( https://github.com/WaverlyLangston/Music-Map )"
BLOCK_RX = re.compile(r"(cf-chl|challenge-platform|captcha|access denied|attention required|are you a robot|"
                      r"px-captcha|perimeterx|datadome|request unsuccessful|incapsula)", re.I)
LOGIN_RX = re.compile(r"(log ?in to (see|continue)|/accounts/login|loginForm|sign in to continue)", re.I)
PARKED_RX = re.compile(r"(domain (is )?for sale|buy this domain|this domain (may be|is) (for sale|parked)|"
                       r"parked (free|domain)|godaddy\.com/domainsearch|sedo\.com|dan\.com/buy|hugedomains|"
                       r"website (is )?(coming soon|under construction)|account (has been )?suspended)", re.I)
URL_RX = re.compile(r"https?:(?:\\?/){2}[^\s\"'<>\\)]+", re.I)
EMAIL_RX = re.compile(r"[\w.+-]+@[\w-]+\.[\w.-]+")
PHONE_RX = re.compile(r"(\+?\d[\d\s().-]{8,}\d)")


def _h(t: str) -> str:
    return hashlib.sha1(t.encode("utf-8", "ignore")).hexdigest()[:16]


def domain(url: str) -> str:
    h = (urlsplit(url).hostname or "").lower()
    parts = h.split(".")
    return ".".join(parts[-2:]) if len(parts) >= 2 else h


def scrub(t: str) -> str:
    return PHONE_RX.sub("[phone]", EMAIL_RX.sub("[email]", t))


def _ld_nodes(soup):
    out = []
    for s in soup.find_all("script", attrs={"type": "application/ld+json"}):
        try:
            d = json.loads(s.string or s.get_text() or "")
        except (ValueError, TypeError):
            continue
        stack = [d]
        while stack:
            x = stack.pop()
            if isinstance(x, list):
                stack.extend(x)
            elif isinstance(x, dict):
                if "@graph" in x:
                    stack.extend(x["@graph"] if isinstance(x["@graph"], list) else [x["@graph"]])
                out.append(x)
    return out


NYC_RX = re.compile(r"\b(new york|nyc|brooklyn|manhattan|queens|bronx|staten island|harlem|bushwick|"
                    r"williamsburg|greenwich village)\b", re.I)
TOUR_RX = re.compile(r"/(tour|tours|shows|live|events|concerts|dates|calendar|gigs|performances|schedule)(/|$)", re.I)


def _fold(s: str) -> str:
    import unicodedata
    s = unicodedata.normalize("NFKD", s or "").encode("ascii", "ignore").decode().lower()
    return re.sub(r"[^a-z0-9]+", " ", s).strip()


def mentions(vis: str, venues: list[str]) -> dict:
    fv = " " + _fold(vis) + " "
    hit = sorted({v for v in venues if v and len(_fold(v)) >= 5 and f" {_fold(v)} " in fv})
    return {"nyc_words": len(NYC_RX.findall(vis)), "venue_hits": json.dumps(hit)}


def parse(body: str, base_url: str, venues: list[str] | None = None) -> tuple[dict, list[dict]]:
    """-> (public facts, private texts). Public facts: names on page, outbound profile links, home base."""
    soup = BeautifulSoup(body, "lxml")
    meta = lambda **kw: (soup.find("meta", attrs=kw) or {}).get("content")  # noqa: E731
    names = []
    if soup.title:
        names.append(("title", soup.title.get_text(" ", strip=True)[:200]))
    for k, kw in (("og:title", {"property": "og:title"}), ("og:site_name", {"property": "og:site_name"}),
                  ("twitter:title", {"name": "twitter:title"}), ("author", {"name": "author"})):
        v = meta(**kw)
        if v:
            names.append((k, v.strip()[:200]))
    nodes = _ld_nodes(soup)
    same_as = []
    texts = []
    for n in nodes:
        t = n.get("@type")
        t = "/".join(t) if isinstance(t, list) else str(t or "")
        if any(x in t for x in ("Person", "MusicGroup", "Organization", "WebSite", "ProfilePage", "PerformingGroup")):
            nm = n.get("name")
            if isinstance(nm, str) and nm.strip():
                names.append((f"ld:{t}"[:40], nm.strip()[:200]))
            sa = n.get("sameAs")
            same_as += sa if isinstance(sa, list) else ([sa] if isinstance(sa, str) else [])
            d = n.get("description")
            if isinstance(d, str) and len(d.strip()) >= 40 and ("Person" in t or "MusicGroup" in t):
                texts.append(("ld_description", d.strip()))
    for i, h1 in enumerate(soup.find_all("h1")[:3]):
        v = h1.get_text(" ", strip=True)
        if v:
            names.append((f"h1_{i}", v[:200]))
    home = None
    bn = soup.select_one("#band-name-location")
    if bn:  # Bandcamp
        t = bn.select_one(".title")
        if t:
            names.append(("bandcamp:title", t.get_text(" ", strip=True)[:200]))
        loc = bn.select_one(".location")
        if loc:
            home = loc.get_text(" ", strip=True)[:100] or None
        bio = soup.select_one("#bio-text")
        if bio:
            texts.append(("bandcamp_bio", bio.get_text(" ", strip=True)))
    md = meta(property="og:description") or meta(name="description")
    if md and len(md.strip()) >= 40:
        texts.append(("meta_description", md.strip()))
    # outbound links: anchors, rel=me, iframes, JSON-LD sameAs, URLs inside scripts (JS-rendered link lists)
    links = []
    for a in soup.find_all(["a", "link"], href=True):
        links.append(("a", urljoin(base_url, a["href"])))
    for f in soup.find_all("iframe", src=True):
        links.append(("iframe", urljoin(base_url, f["src"])))
    for u in same_as:
        if isinstance(u, str):
            links.append(("sameAs", u))
    for s in soup.find_all("script"):
        for u in URL_RX.findall(s.string or ""):
            links.append(("script", u.replace("\\/", "/")))
    out, seen = [], set()
    own = domain(base_url)
    for how, u in links:
        if u.startswith(("mailto:", "tel:", "javascript:")):
            continue
        u = re.sub(r"/embed/(artist)/", r"/\1/", u)
        c = classify(u)
        if not c or c[2] not in ("anchor", "supporting"):
            continue
        if c[0] == "website" and domain("https://" + c[1]) == own:
            continue
        key = (c[1], how)
        if key in seen:
            continue
        seen.add(key)
        out.append({"how": how, "link_type": c[0], "url_norm": c[1], "url": u[:300]})
    # main visible text for websites (bio candidates): paragraphs >= 120 chars
    for s in soup(["script", "style", "noscript", "nav", "footer", "header"]):
        s.decompose()
    paras = [p.get_text(" ", strip=True) for p in soup.find_all("p")]
    paras = [p for p in paras if len(p) >= 120][:6]
    if paras:
        texts.append(("page_paragraphs", "\n\n".join(paras)[:6000]))
    vis = soup.get_text(" ", strip=True)
    tour = None
    for a in soup.find_all("a", href=True):
        u = urljoin(base_url, a["href"])
        if domain(u) == own and TOUR_RX.search(urlsplit(u).path or ""):
            tour = u.split("#")[0][:300]
            break
    facts = {"tour_url": tour, **mentions(vis, venues or []),"names": json.dumps(names, ensure_ascii=False), "outbound": json.dumps(out, ensure_ascii=False),
             "home_base": home, "n_outbound": len(out), "text_len": len(vis),
             "parked": bool(PARKED_RX.search(vis[:5000])) or (len(vis) < 200 and not out)}
    return facts, [(f, scrub(t)) for f, t in texts]


def fetch_one(sess, url: str, venues=None) -> tuple[dict, list]:
    rec = {"url": url, "fetched_at": datetime.now(timezone.utc).isoformat()}
    try:
        r = sess.get(url, timeout=30, allow_redirects=True)
    except requests.RequestException as e:
        rec.update(status=-1, outcome="error", error=str(e)[:200])
        return rec, []
    rec.update(status=r.status_code, final_url=r.url[:400], redirects=json.dumps([h.url for h in r.history][:8]))
    ct = r.headers.get("content-type", "")
    body = r.text if ("html" in ct or not ct) else ""
    if r.status_code in (401, 403, 429) or (body and BLOCK_RX.search(body[:5000]) and len(body) < 30000):
        rec["outcome"] = "blocked"
        return rec, []
    if r.status_code >= 400:
        rec["outcome"] = "dead"
        return rec, []
    if body and LOGIN_RX.search(body[:20000]) and "instagram.com" in r.url:
        rec["login_wall"] = True
    rec["outcome"] = "redirected" if r.history else "live"
    if not body:
        return rec, []
    try:
        facts, texts = parse(body, r.url, venues)
        rec.update(facts)
    except Exception as e:  # noqa: BLE001
        rec["parse_error"] = str(e)[:200]
        texts = []
    return rec, texts


class Fetcher:
    def __init__(self, deadline: float):
        self.sess = requests.Session()
        self.sess.headers.update({"User-Agent": UA, "Accept-Language": "en-US,en;q=0.8",
                                  "Accept": "text/html,application/xhtml+xml"})
        self.last: dict[str, float] = {}
        self.blocked: Counter = Counter()
        self.deadline = deadline

    def run(self, todo: pd.DataFrame, label: str) -> tuple[list, list]:
        todo = todo.assign(_d=todo.url.map(domain))
        todo = todo.assign(_k=todo.groupby("_d").cumcount()).sort_values(["_k", "_d"])
        rows, priv = [], []
        print(f"{label}: {len(todo)} URLs on {todo._d.nunique()} domains", flush=True)
        for k, t in enumerate(todo.to_dict("records"), 1):
            if time.time() > self.deadline:
                print("deadline reached", flush=True)
                break
            d = t["_d"]
            base = {kk: v for kk, v in t.items() if not kk.startswith("_")}
            if self.blocked[d] >= 8:
                rows.append({**base, "outcome": "skipped_host_blocked",
                             "fetched_at": datetime.now(timezone.utc).isoformat()})
                continue
            wait = self.last.get(d, 0) + 2.0 - time.time()
            if wait > 0:
                time.sleep(wait)
            venues = [v for v in str(t.get("venues") or "").split("|") if v]
            rec, texts = fetch_one(self.sess, t["url"], venues)
            self.last[d] = time.time()
            # performer websites: one extra page (tour / shows) on the same host, for venue and NYC mentions
            if t.get("kind") == "anchor" and t.get("link_type") == "website" and rec.get("tour_url") \
                    and time.time() < self.deadline:
                time.sleep(2.0)
                r2, _ = fetch_one(self.sess, rec["tour_url"], venues)
                self.last[d] = time.time()
                rec["tour_status"] = r2.get("status")
                rec["tour_nyc_words"] = r2.get("nyc_words")
                rec["tour_venue_hits"] = r2.get("venue_hits")
            if rec.get("outcome") == "blocked" or rec.get("login_wall"):
                self.blocked[d] += 1
            rec.pop("url", None)
            rows.append({**base, **rec})
            for f, tx in texts:
                priv.append({"url_norm": t["url_norm"], "url": t["url"], "kind": t["kind"], "field": f,
                             "text": tx, "length": len(tx), "hash": _h(tx), "fetched_at": rec["fetched_at"]})
            if k % 100 == 0:
                print(f"  {k}/{len(todo)} {Counter(r.get('outcome') for r in rows).most_common()}", flush=True)
        print(f"{label} done {Counter(r.get('outcome') for r in rows).most_common()} blocked: {dict(self.blocked)}",
              flush=True)
        return rows, priv


HOP2_TYPES = {"instagram", "spotify", "bandcamp", "soundcloud", "youtube", "website", "apple_music", "tidal",
              "deezer", "audiomack"}


def url_for(link_type: str, url_norm: str, url: str) -> str:
    if link_type == "spotify":
        return "https://open.spotify.com/artist/" + url_norm.rsplit(":", 1)[1]
    if link_type == "bandcamp":
        return f"https://{url_norm.split(':', 1)[1]}.bandcamp.com/"
    if link_type == "instagram":
        return "https://www.instagram.com/" + url_norm.split("/", 1)[1] + "/"
    if link_type == "soundcloud":
        return "https://" + url_norm
    if link_type == "website":
        return url if url.startswith("http") else "https://" + url_norm + "/"
    return url


def fetch():
    deadline = float(os.environ.get("PF_DEADLINE", time.time() + 5.5 * 3600))
    T = pd.read_parquet(OUT / "fetch_targets.parquet")
    T["hop"] = 1
    F = Fetcher(deadline)
    rows, priv = F.run(T, "hop1")
    # hop 2: profiles found on hop-1 pages (own anchors and platform artist pages), per performer key <= 8
    seen = set(T.url_norm)
    per_key: Counter = Counter()
    h2 = []
    chrome = Counter()  # links repeated across many pages of one platform are site chrome, not the artist's
    for r in rows:
        for o in json.loads(r.get("outbound") or "[]"):
            chrome[(r["kind"], o["url_norm"])] += 1
    for r in rows:
        if r.get("outcome") not in ("live", "redirected"):
            continue
        for o in json.loads(r.get("outbound") or "[]"):
            if o["link_type"] not in HOP2_TYPES or o["url_norm"] in seen:
                continue
            if r["kind"] != "anchor" and chrome[(r["kind"], o["url_norm"])] >= 5:
                continue
            keys = r["performer_keys"].split(",")
            if all(per_key[k] >= 8 for k in keys):
                continue
            seen.add(o["url_norm"])
            for k in keys:
                per_key[k] += 1
            h2.append({"url": url_for(o["link_type"], o["url_norm"], o["url"]), "url_norm": o["url_norm"],
                       "link_type": o["link_type"], "kind": "hop2", "performer_keys": r["performer_keys"],
                       "hop": 2, "found_on": r["url_norm"], "venues": r.get("venues")})
    if h2:
        r2, p2 = F.run(pd.DataFrame(h2), "hop2")
        rows += r2
        priv += p2
    FETCH.mkdir(parents=True, exist_ok=True)
    df = pd.DataFrame(rows)
    df["status"] = pd.to_numeric(df.get("status"), errors="coerce").astype("Int64")
    df.to_parquet(FETCH / "pages.parquet", index=False)
    if priv:
        (PRIV_OUT / "bios").mkdir(parents=True, exist_ok=True)
        pd.DataFrame(priv).to_parquet(PRIV_OUT / "bios" / f"fetched__{RUN_ID}.parquet", index=False)
    print("pages", len(df), "private texts", len(priv), flush=True)


# ------------------------------------------------------------------ MusicBrainz --
class MB:
    def __init__(self):
        self.s = requests.Session()
        self.s.headers.update({"User-Agent": MB_UA, "Accept": "application/json"})
        self.t = 0.0
        self.n = 0

    def get(self, path: str, params: dict) -> tuple[int, dict | None]:
        wait = self.t + 1.15 - time.time()
        if wait > 0:
            time.sleep(wait)
        self.t = time.time()
        self.n += 1
        try:
            r = self.s.get("https://musicbrainz.org/ws/2/" + path, params={**params, "fmt": "json"}, timeout=30)
        except requests.RequestException:
            return -1, None
        if r.status_code == 503:   # rate limited: back off, retry once
            time.sleep(6)
            self.t = time.time()
            try:
                r = self.s.get("https://musicbrainz.org/ws/2/" + path, params={**params, "fmt": "json"}, timeout=30)
            except requests.RequestException:
                return -1, None
        try:
            return r.status_code, r.json() if r.status_code == 200 else None
        except ValueError:
            return r.status_code, None


def mb_variants(url: str) -> list[str]:
    sp = urlsplit(url if "://" in url else "https://" + url)
    h = (sp.hostname or "").lower()
    bare = re.sub(r"^www\.", "", h)
    path = sp.path or "/"
    vs = []
    for host in (h, bare, "www." + bare):
        for p in (path, path.rstrip("/") or "/", path.rstrip("/") + "/"):
            for sch in ("https", "http"):
                v = f"{sch}://{host}{p}"
                if v not in vs:
                    vs.append(v)
    return vs[:4]


def mb():
    deadline = float(os.environ.get("PF_DEADLINE", time.time() + 5.5 * 3600))
    T = pd.read_parquet(OUT / "fetch_targets.parquet")
    names = pd.read_parquet(OUT / "mb_names.parquet") if (OUT / "mb_names.parquet").exists() else pd.DataFrame()
    m = MB()
    rows = []
    mbids = set()
    anchors = T[T.kind == "anchor"]
    print(f"mb: {len(anchors)} url lookups, {len(names)} name searches", flush=True)
    for t in anchors.itertuples():
        if time.time() > deadline:
            break
        cand = mb_variants(url_for(t.link_type, t.url_norm, t.url))
        found = None
        for v in cand:
            st, js = m.get("url", {"resource": v, "inc": "artist-rels"})
            if st == 200 and js:
                found = js
                break
            if st not in (404, 400):
                break
        arts = []
        if found:
            for rel in found.get("relations", []):
                a = rel.get("artist")
                if a:
                    arts.append({"mbid": a["id"], "name": a.get("name"), "type": rel.get("type"),
                                 "disambiguation": a.get("disambiguation")})
                    mbids.add(a["id"])
        rows.append({"query": "url", "key": t.url_norm, "found": bool(found), "artists": json.dumps(arts)})
    for mbid in sorted(mbids):
        if time.time() > deadline:
            break
        st, js = m.get(f"artist/{mbid}", {"inc": "url-rels+aliases"})
        if not js:
            rows.append({"query": "artist", "key": mbid, "found": False})
            continue
        urls = [{"type": r.get("type"), "url": (r.get("url") or {}).get("resource")} for r in js.get("relations", [])]
        rows.append({"query": "artist", "key": mbid, "found": True, "name": js.get("name"),
                     "sort_name": js.get("sort-name"), "artist_type": js.get("type"),
                     "area": (js.get("area") or {}).get("name"), "begin_area": (js.get("begin-area") or {}).get("name"),
                     "disambiguation": js.get("disambiguation"), "urls": json.dumps(urls),
                     "aliases": json.dumps([a.get("name") for a in js.get("aliases", [])][:20])})
    for r in names.itertuples():
        if time.time() > deadline:
            break
        q = 'artist:"' + r.name.replace('"', "") + '"'
        st, js = m.get("artist", {"query": q, "limit": 25})
        hits = []
        for a in (js or {}).get("artists", []):
            hits.append({"mbid": a["id"], "name": a.get("name"), "score": a.get("score"), "type": a.get("type"),
                         "area": (a.get("area") or {}).get("name"), "disambiguation": a.get("disambiguation")})
        rows.append({"query": "name", "key": r.name, "found": st == 200, "artists": json.dumps(hits)})
    FETCH.mkdir(parents=True, exist_ok=True)
    pd.DataFrame(rows).to_parquet(FETCH / "mb.parquet", index=False)
    print("mb requests", m.n, "rows", len(rows), flush=True)


# ------------------------------------------------------------------ bio features --
def bioscore():
    """Features of every stored bio text (collected listing bios + fetched page texts). Text stays private."""
    priv = Path(os.environ.get("PRIV_DIR", "priv"))
    parts = []
    for f in sorted((priv / "events" / "bios").glob("*.parquet")):
        d = pd.read_parquet(f)
        d = d.assign(origin="listing", key=d.perf_obs_id, field="listing_bio", kind=d.source)
        parts.append(d[["origin", "key", "source", "kind", "field", "text"]])
    for f in sorted((priv / "performers" / "bios").glob("*.parquet")) + sorted((PRIV_OUT / "bios").glob("*.parquet")):
        d = pd.read_parquet(f)
        d = d.assign(origin="fetched", key=d.url_norm, source="fetch:" + d.kind)
        parts.append(d[["origin", "key", "source", "kind", "field", "text"]])
    if not parts:
        print("no bio texts", flush=True)
        return
    d = pd.concat(parts, ignore_index=True).dropna(subset=["text"])
    d["text"] = d.text.astype(str)
    d = d.drop_duplicates(["origin", "key", "field", "text"])
    d["hash"] = d.text.map(_h)
    d["length"] = d.text.str.len()
    rep = d.groupby("hash").key.nunique()
    d["repeat_keys"] = d.hash.map(rep)
    T = pd.read_parquet(OUT / "fetch_targets.parquet")
    kn = pd.read_parquet(OUT / "key_names.parquet") if (OUT / "key_names.parquet").exists() else pd.DataFrame()
    names_by_url = defaultdict(set)
    if len(kn):
        knm = kn.groupby("performer_key").name.apply(set).to_dict()
        for t in T.itertuples():
            for k in t.performer_keys.split(","):
                names_by_url[t.url_norm] |= knm.get(k, set())
    po = pd.concat([pd.read_parquet(f, columns=["perf_obs_id", "name_raw"])
                    for f in sorted((ROOT / "data/events/observations/performers").glob("*.parquet"))])
    name_of_obs = dict(zip(po.perf_obs_id, po.name_raw))
    feats = []
    for r in d.itertuples():
        t = r.text
        names = {name_of_obs.get(r.key)} if r.origin == "listing" else names_by_url.get(r.key, set())
        ft = _fold(t)
        mention = any(n and len(_fold(n)) >= 3 and _fold(n) in ft for n in names)
        feats.append({"origin": r.origin, "key": r.key, "source": r.source, "field": r.field, "length": r.length,
                      "hash": r.hash, "repeat_keys": int(r.repeat_keys), "mentions_name": bool(mention),
                      "truncated": bool(re.search(r"(\.\.\.|…)\s*$", t)) or t.rstrip().endswith(("Read more",
                                                                                                      "more")),
                      "cookie_or_nav": bool(re.search(r"(cookie|privacy policy|subscribe to (our|the) newsletter|"
                                                      r"javascript|all rights reserved|sign up)", t, re.I)),
                      "first_person_or_bio": bool(re.search(r"\b(born|based in|formed|debut|album|band|singer|"
                                                            r"songwriter|composer|pianist|drummer|guitarist|"
                                                            r"saxophonist|bassist|producer|dj|ep|record(ed|ing)?)\b",
                                                            t, re.I))})
    FETCH.mkdir(parents=True, exist_ok=True)
    pd.DataFrame(feats).to_parquet(FETCH / "bio_features.parquet", index=False)
    print("bio features", len(feats), flush=True)


def mbretry():
    """name searches that failed (rate limits) in the first pass; appended to fetch/mb.parquet."""
    prev = pd.read_parquet(FETCH / "mb.parquet")
    names = pd.read_parquet(OUT / "mb_names.parquet")
    ok = set(prev[(prev["query"] == "name") & prev["found"]].key)
    todo = [n for n in names.name if n not in ok]
    m = MB()
    rows = []
    print("mb retry names", len(todo), flush=True)
    for n in todo:
        q = 'artist:"' + n.replace('"', "") + '"'
        st, js = m.get("artist", {"query": q, "limit": 25})
        hits = [{"mbid": a["id"], "name": a.get("name"), "score": a.get("score"), "type": a.get("type"),
                 "area": (a.get("area") or {}).get("name"), "disambiguation": a.get("disambiguation")}
                for a in (js or {}).get("artists", [])]
        rows.append({"query": "name", "key": n, "found": st == 200, "artists": json.dumps(hits), "status": st})
    new = pd.DataFrame(rows)
    out = pd.concat([prev[~((prev["query"] == "name") & prev.key.isin(set(new[new.found].key)))], new])
    out.to_parquet(FETCH / "mb.parquet", index=False)
    print("retry found", int(new.found.sum()), "of", len(new), Counter(new.status).most_common(), flush=True)


if __name__ == "__main__":
    for job in sys.argv[1:]:
        {"fetch": fetch, "mb": mb, "bioscore": bioscore, "mbretry": mbretry}[job]()
