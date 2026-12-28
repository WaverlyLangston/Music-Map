"""Light website check for in-scope venues (runs in GitHub Actions, workflow `display`).

Per candidate URL: robots.txt (every hop), ≥2 s per host, follow up to 6 redirects by hand so each new host's
robots is checked, then read only the homepage: <title>, JSON-LD Organization/LocalBusiness/MusicVenue/Place,
schema.org microdata, tel: links, a footer address, and parked / for-sale markers. No deeper crawl.

Blocked sites (robots, 401/403/429, captcha, crawl-delay > 20 s) are logged as blocked and never retried
another way.

Steps (python -m musicmap.display <step>):
  targets            write data/display/site_targets.parquet (run locally; committed)
  sitecheck@i/n      check shard i of n (hosts hashed), writes data/display/site_checks/part_i_of_n.parquet
  interim            site_checks from the collection's venue_sites crawl (same day, homepage + pages)
"""
from __future__ import annotations

import hashlib
import json
import os
import re
import subprocess
import threading
import time
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import datetime, timezone
from urllib.parse import urljoin, urlsplit, urlunsplit, parse_qsl, urlencode

import pandas as pd

from ..gitbranch import run_branch
from .common import OUT, ROOT

CHECK_DIR = OUT / "site_checks"
CKPT_DIR = OUT / "checkpoints"
PARKED_RX = re.compile(
    r"(this domain (is|may be) for sale|buy this domain|domain (is )?for sale|domain parked|parked (free|domain)|"
    r"hugedomains|dan\.com|sedo\.com|sedoparking|afternic|godaddy\.com/domainsearch|domain has expired|"
    r"this domain (name )?has (been )?(registered|expired)|is available for purchase|bodis\.com|parkingcrew|"
    r"above\.com|future home of something quite cool|website coming soon|under construction|account suspended|"
    r"this site can.t be reached|default web site page|welcome to nginx|apache2 (ubuntu|debian) default page|"
    r"index of /)", re.I)
TRACKING = re.compile(r"^(utm_|fbclid|gclid|mc_|_ga|ref$|ref_src|igshid|mkt_tok|hsa_|yclid|msclkid)", re.I)
FAX_NEAR = re.compile(r"fax", re.I)
TEL_RX = re.compile(r"(?:\+?1[\s.\-]?)?\(?([2-9]\d{2})\)?[\s.\-]?([2-9]\d{2})[\s.\-]?(\d{4})\b")


def clean_url(u: str | None) -> str | None:
    """Canonical form: https where the site served it, no fragment, no tracking parameters, lowercase host."""
    if not isinstance(u, str) or not u.strip():
        return None
    u = u.strip()
    if "://" not in u:
        u = "https://" + u
    try:
        sp = urlsplit(u)
    except ValueError:
        return None
    if not sp.netloc:
        return None
    q = urlencode([(k, v) for k, v in parse_qsl(sp.query, keep_blank_values=True) if not TRACKING.match(k)])
    path = sp.path or "/"
    return urlunsplit((sp.scheme.lower(), sp.netloc.lower(), path, q, ""))


# ------------------------------------------------------------------ targets --
def targets() -> pd.DataFrame:
    """Distinct candidate websites of in-scope business/civic venues (platform hosts dropped)."""
    from .candidates import load
    C = load()
    W = C["website"]
    W = W[W["entity_kind"].isin(["business", "outdoor_or_civic_place"]) & W["site_key"].notna()]
    W = W.assign(url=W["value"].map(clean_url)).dropna(subset=["url"])
    # one URL per site key per venue: the most-cited form
    g = (W.groupby(["site_key", "url"]).agg(venue_ids=("venue_id", lambda s: sorted(set(s))), n=("venue_id", "size"))
         .reset_index().sort_values(["site_key", "n"], ascending=[True, False]))
    g["host"] = g["url"].map(lambda u: urlsplit(u).netloc.lower().removeprefix("www."))
    g = g.drop_duplicates("site_key")
    OUT.mkdir(parents=True, exist_ok=True)
    g[["site_key", "url", "host", "venue_ids"]].to_parquet(OUT / "site_targets.parquet", index=False)
    print(f"site targets: {len(g)} urls, {g['host'].nunique()} hosts")
    return g


# ------------------------------------------------------------------ fetching --
class Checker:
    def __init__(self, interval: float = 2.0):
        from ..fetch import Fetcher
        self.f = Fetcher("display_sitecheck", min_interval=interval, persist=False)
        self.lock = threading.Lock()

    def robots(self, url: str) -> tuple[str, float]:
        """('allowed'|'disallowed'|'unreachable', crawl_delay)"""
        from .. import config
        with self.lock:
            rp = self.f._robots_for(url)
        if rp is None:
            return "unreachable", 0.0
        try:
            cd = float(rp.crawl_delay(config.USER_AGENT) or 0)
        except (TypeError, ValueError):
            cd = 0.0
        return ("allowed" if rp.can_fetch(config.USER_AGENT, url) else "disallowed"), cd

    def get(self, url: str, max_hops: int = 6) -> dict:
        chain, robots_res, cur = [], "allowed", url
        for _ in range(max_hops + 1):
            rb, cd = self.robots(cur)
            if rb == "disallowed":
                return {"status": 0, "final_url": cur, "chain": chain, "robots": "disallowed", "blocked": "robots", "body": ""}
            if cd > 20:
                return {"status": 0, "final_url": cur, "chain": chain, "robots": f"crawl_delay_{int(cd)}",
                        "blocked": f"crawl_delay_{int(cd)}s", "body": ""}
            robots_res = rb if robots_res == "allowed" else robots_res
            self.f._throttle(cur)
            try:
                r = self.f.s.get(cur, timeout=25, allow_redirects=False)
            except Exception as e:  # noqa: BLE001 — network errors are data here
                return {"status": -1, "final_url": cur, "chain": chain, "robots": robots_res,
                        "blocked": None, "body": "", "error": f"{type(e).__name__}: {str(e)[:120]}"}
            if r.status_code in (301, 302, 303, 307, 308) and r.headers.get("location"):
                nxt = urljoin(cur, r.headers["location"])
                chain.append({"url": cur, "status": r.status_code})
                if nxt == cur or any(c["url"] == nxt for c in chain):
                    return {"status": r.status_code, "final_url": nxt, "chain": chain, "robots": robots_res,
                            "blocked": None, "body": "", "error": "redirect loop"}
                cur = nxt
                continue
            body = r.text[:600_000] if "html" in (r.headers.get("content-type") or "html") else ""
            blocked = None
            if r.status_code in (401, 403, 405, 429):
                blocked = f"http_{r.status_code}"
            elif len(body) < 20000 and re.search(r"(captcha|cf-chl|challenge-platform|px-captcha|are you a robot|datadome)",
                                                 body, re.I):
                blocked = "captcha"
            return {"status": r.status_code, "final_url": cur, "chain": chain, "robots": robots_res,
                    "blocked": blocked, "body": body}
        return {"status": 0, "final_url": cur, "chain": chain, "robots": robots_res, "blocked": None, "body": "",
                "error": "too many redirects"}


def parse_home(html: str, base: str) -> dict:
    from bs4 import BeautifulSoup
    from ..collect.common import jsonld_nodes, place_from_node, _types
    from ..collect.sites import ADDR_RX
    out = {"title": None, "ld_name": None, "ld_types": None, "ld_address": None, "ld_phone": None, "ld_url": None,
           "md_name": None, "md_phone": None, "md_address": None, "tel_links": [], "fax_numbers": [],
           "footer_address": None, "og_site_name": None, "parked": False}
    if not html:
        return out
    soup = BeautifulSoup(html, "lxml")
    if soup.title:
        out["title"] = re.sub(r"\s+", " ", soup.title.get_text(" ", strip=True))[:200] or None
    og = soup.find("meta", attrs={"property": "og:site_name"})
    if og and og.get("content"):
        out["og_site_name"] = og["content"].strip()[:150]
    want = {"Organization", "LocalBusiness", "MusicVenue", "Place", "EventVenue", "BarOrPub", "NightClub",
            "PerformingArtsTheater", "Restaurant", "EntertainmentBusiness", "CivicStructure", "Library", "Park",
            "Church", "PlaceOfWorship", "FoodEstablishment", "CafeOrCoffeeShop", "Museum", "ArtGallery",
            "Hotel", "LodgingBusiness", "MusicGroup", "PerformingGroup", "StadiumOrArena", "CommunityCenter"}
    try:
        nodes = [n for n in jsonld_nodes(html) if _types(n) & want]
    except Exception:  # noqa: BLE001
        nodes = []
    # prefer the most specific place node with an address
    nodes.sort(key=lambda n: (0 if _types(n) & {"MusicVenue", "EventVenue", "NightClub", "BarOrPub",
                                                 "PerformingArtsTheater", "LocalBusiness"} else 1,
                              0 if n.get("address") else 1))
    if nodes:
        try:
            p = place_from_node(nodes[0])
            out.update(ld_name=p["name"], ld_types=",".join(p["types"]) or None, ld_address=p["address_raw"],
                       ld_phone=p["phone"], ld_url=p["website"])
        except Exception:  # noqa: BLE001
            pass
    md = soup.find(attrs={"itemtype": re.compile(r"schema\.org/(LocalBusiness|Organization|MusicVenue|Place|"
                                                 r"EventVenue|NightClub|BarOrPub|Restaurant)", re.I)})
    if md:
        def ip(name):
            el = md.find(attrs={"itemprop": name})
            return re.sub(r"\s+", " ", (el.get("content") or el.get_text(" ", strip=True))).strip()[:200] if el else None
        out.update(md_name=ip("name"), md_phone=ip("telephone"), md_address=ip("address"))
    for a in soup.find_all("a", href=re.compile(r"^tel:", re.I)):
        d = re.sub(r"\D", "", a["href"])[-10:]
        ctx = (a.get_text(" ", strip=True) + " " + (a.parent.get_text(" ", strip=True)[:80] if a.parent else ""))
        if len(d) == 10:
            (out["fax_numbers"] if FAX_NEAR.search(ctx) and not re.search(r"(tel|phone|call)", ctx, re.I)
             else out["tel_links"]).append("+1" + d)
    out["tel_links"] = sorted(set(out["tel_links"]))[:5]
    txt = soup.get_text(" ", strip=True)
    for m in re.finditer(r"fax[^0-9]{0,12}" + TEL_RX.pattern, txt, re.I):
        out["fax_numbers"].append("+1" + m.group(1) + m.group(2) + m.group(3))
    out["fax_numbers"] = sorted(set(out["fax_numbers"]))[:5]
    foot = soup.find("footer") or soup.find(attrs={"class": re.compile("footer", re.I)}) or soup.find(
        attrs={"id": re.compile("footer", re.I)})
    ftxt = re.sub(r"\s+", " ", foot.get_text(" ", strip=True)) if foot else txt[-3000:]
    m = ADDR_RX.search(ftxt)
    if m:
        out["footer_address"] = m.group(0).strip(" ,")[:150]
    head = (out["title"] or "") + " " + txt[:4000]
    out["parked"] = bool(PARKED_RX.search(head)) and len(txt) < 6000
    return out


def check_one(ck: Checker, url: str) -> dict:
    r = ck.get(url)
    row = {"url": url, "status_code": r["status"], "final_url": clean_url(r["final_url"]),
           "redirect_chain": json.dumps(r["chain"]) if r["chain"] else None, "robots": r["robots"],
           "blocked": r.get("blocked"), "error": r.get("error"),
           "fetched_at": datetime.now(timezone.utc).isoformat(timespec="seconds"), "check_source": "display_sitecheck"}
    p = parse_home(r["body"], r["final_url"]) if (200 <= r["status"] < 300 and not r.get("blocked")) else parse_home("", "")
    row.update({k: (json.dumps(v) if isinstance(v, list) else v) for k, v in p.items()})
    return row


def _commit(msg: str):
    if os.environ.get("DISPLAY_COMMIT") != "1":
        return
    sh = lambda *a: subprocess.run(list(a), cwd=str(ROOT), capture_output=True, text=True)
    sh("git", "add", "-A", "data/display/site_checks", "data/display/checkpoints")
    if sh("git", "diff", "--cached", "--quiet").returncode == 0:
        return
    sh("git", "commit", "-qm", msg)
    for i in range(6):
        if sh("git", "pull", "--rebase", "-X", "theirs", "origin", run_branch()).returncode == 0 and \
                sh("git", "push", "origin", f"HEAD:refs/heads/{run_branch()}").returncode == 0:
            return
        time.sleep(5 * (i + 1))


def run(shard_i: int = 0, shard_n: int = 1, threads: int = 8, deadline: float | None = None):
    deadline = deadline or float(os.environ.get("DISPLAY_DEADLINE", time.time() + 5.5 * 3600))
    T = pd.read_parquet(OUT / "site_targets.parquet")
    T = T[[int(hashlib.md5(h.encode()).hexdigest(), 16) % shard_n == shard_i for h in T["host"]]]
    CHECK_DIR.mkdir(parents=True, exist_ok=True); CKPT_DIR.mkdir(parents=True, exist_ok=True)
    part = CHECK_DIR / f"part_{shard_i}_of_{shard_n}.parquet"
    done = pd.read_parquet(part) if part.exists() else pd.DataFrame()
    seen = set(done["url"]) if len(done) else set()
    todo = [u for u in T["url"] if u not in seen]
    # group by host so one host is never fetched by two threads at once
    by_host: dict[str, list[str]] = {}
    for u in todo:
        by_host.setdefault(urlsplit(u).netloc.lower(), []).append(u)
    print(f"shard {shard_i}/{shard_n}: {len(T)} targets, {len(todo)} to do, {len(by_host)} hosts")
    ck = Checker()
    rows, lock, t_flush = [], threading.Lock(), time.time()

    def work(urls):
        res = []
        for u in urls:
            if time.time() > deadline:
                break
            try:
                res.append(check_one(ck, u))
            except Exception as e:  # noqa: BLE001
                res.append({"url": u, "status_code": -1, "error": f"{type(e).__name__}: {str(e)[:120]}",
                            "fetched_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
                            "check_source": "display_sitecheck"})
        return res

    def flush():
        nonlocal done, rows
        if rows:
            done = pd.concat([done, pd.DataFrame(rows)], ignore_index=True) if len(done) else pd.DataFrame(rows)
            for c in done.columns:
                if done[c].dtype == object:
                    done[c] = done[c].astype("string")
            done.to_parquet(part, index=False)
            rows = []
        _commit(f"display: site checks shard {shard_i}/{shard_n} ({len(done)} urls)")

    with ThreadPoolExecutor(max_workers=threads) as ex:
        futs = [ex.submit(work, us) for us in by_host.values()]
        for fu in as_completed(futs):
            with lock:
                rows += fu.result()
                if time.time() - t_flush > 600:
                    flush(); t_flush = time.time()
    flush()
    print(f"shard {shard_i}/{shard_n}: {len(done)} urls checked")


# ------------------------------------------------------------------ interim (from the collection crawl) --
def interim() -> pd.DataFrame:
    """Site checks reconstructed from the collection's venue_sites crawl (2026-12-02, homepage + ≤8 pages).

    The crawl kept the status, title, JSON-LD place, phones and addresses but not the redirect chain,
    so final_url is the crawled root and redirect_chain is unknown."""
    import duckdb
    from .common import OBS_GLOB
    con = duckdb.connect()
    O = con.execute(f"""select obs_id, source_url, status_raw, name, alt_names, category_raw, phone, address_raw,
                                street, zip, lat, lon, fetched_at, extras
                         from '{OBS_GLOB}' where source='venue_sites'""").df()
    O = O.astype(object).where(O.notna(), None)
    rows = []
    for r in O.itertuples(index=False):
        st = re.match(r"http (-?\d+)", r.status_raw or "")
        bl = re.search(r"blocked:(\S+)", r.status_raw or "")
        ex = json.loads(r.extras) if r.extras else {}
        titles = json.loads(r.alt_names) if r.alt_names else []
        has_ld = bool(re.search(r"\(", r.category_raw or ""))
        other_ph = ex.get("other_phones") or []
        rows.append({
            "url": clean_url(r.source_url), "status_code": int(st.group(1)) if st else None,
            "final_url": clean_url(r.source_url), "redirect_chain": None,
            "robots": "disallowed" if (bl and bl.group(1) == "robots") else ("allowed" if st and int(st.group(1)) != 0 else None),
            "blocked": bl.group(1) if bl else None, "error": None, "fetched_at": r.fetched_at,
            "check_source": "venue_sites_crawl", "obs_id": r.obs_id,
            "title": titles[0] if titles else None,
            "ld_name": r.name if has_ld else None,
            "ld_types": re.search(r"\((.*)\)", r.category_raw).group(1) if has_ld else None,
            "ld_address": r.address_raw if has_ld else None, "ld_phone": None, "ld_url": None,
            "md_name": None, "md_phone": None, "md_address": None,
            "tel_links": json.dumps(sorted({p for p in [r.phone] + ["+1" + x for x in other_ph] if p})),
            "fax_numbers": json.dumps([]), "footer_address": None if has_ld else r.address_raw,
            "og_site_name": None,
            "parked": bool(PARKED_RX.search(titles[0])) if titles else False,
            "pages_fetched": ex.get("pages_fetched")})
    S = pd.DataFrame(rows)
    return S


def combine() -> pd.DataFrame:
    """Fresh display_sitecheck rows win over the interim crawl rows for the same URL/host."""
    S = interim()
    parts = sorted(CHECK_DIR.glob("part_*.parquet")) if CHECK_DIR.exists() else []
    if parts:
        F = pd.concat([pd.read_parquet(p) for p in parts], ignore_index=True)
        F["host_k"] = F["url"].map(_hostk)
        S["host_k"] = S["url"].map(_hostk)
        S = pd.concat([F, S[~S["host_k"].isin(set(F["host_k"]))]], ignore_index=True).drop(columns="host_k")
    S["host_k"] = S["url"].map(_hostk)
    S = S.sort_values(["check_source", "status_code"]).drop_duplicates("url")
    S.to_parquet(OUT / "site_checks.parquet", index=False)
    return S


def _hostk(u):
    try:
        return urlsplit(u).netloc.lower().removeprefix("www.")
    except (ValueError, AttributeError):
        return None
