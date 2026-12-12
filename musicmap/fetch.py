"""Polite, cached HTTP fetcher.

* identifies itself with a clear User-Agent
* checks robots.txt per host (refuses disallowed URLs unless obey_robots=False, which records them as
  `robots_disallowed`); crawl-delay is honoured either way
* rate-limits per host (min interval, honours Crawl-delay if larger)
* caches every raw response gzipped with its fetch timestamp, so parsers can be
  re-run without refetching (cache lives on the `raw-cache` branch in Actions)
"""
from __future__ import annotations

import gzip
import os
import hashlib
import json
import time
import re
import urllib.robotparser
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import urlsplit

import requests

from . import config


def _robots_rules(text: str, ua: str) -> list[tuple[bool, str]]:
    """(allow, pattern) rules of the group for our user agent, else of '*'."""
    groups, cur, agents, last_was_agent = {}, None, [], False
    for line in text.splitlines():
        line = line.split("#", 1)[0].strip()
        if ":" not in line:
            continue
        k, v = (x.strip() for x in line.split(":", 1))
        k = k.lower()
        if k == "user-agent":
            if not last_was_agent:
                agents = []
            agents.append(v.lower())
            for a in agents:
                groups.setdefault(a, [])
            last_was_agent = True
        elif k in ("allow", "disallow"):
            last_was_agent = False
            for a in agents:
                groups.setdefault(a, []).append((k == "allow", v))
        else:
            last_was_agent = False
    name = ua.lower().split("/")[0]
    for a in groups:
        if a != "*" and a in name:
            return groups[a]
    return groups.get("*", [])


@dataclass
class Page:
    url: str
    status: int
    body: str
    fetched_at: str
    from_cache: bool
    content_type: str = ""
    blocked_by_robots: bool = False
    robots_disallowed: bool = False   # fetched although robots.txt disallows it (obey_robots=False callers only)

    @property
    def ok(self) -> bool:
        return 200 <= self.status < 300 and not self.blocked_by_robots

    def json(self):
        return json.loads(self.body)


def fix_mojibake(body: str) -> str:
    """UTF-8 bytes decoded as Latin-1 (server sent no charset) -> repair."""
    if "\u00e2\u0080" in body or "\u00c3" in body:
        try:
            return body.encode("latin-1").decode("utf-8")
        except (UnicodeEncodeError, UnicodeDecodeError):
            return body
    return body


def _key(url: str) -> str:
    return hashlib.sha1(url.encode()).hexdigest()


class Fetcher:
    def __init__(self, source: str, min_interval: float | None = None,
                 raw_dir: Path | None = None, offline: bool | None = None, persist: bool = True,
                 obey_robots: bool = True):
        self.source = source
        self.obey_robots = obey_robots  # False: robots.txt is still read and recorded, but not enforced
        self.persist = persist  # False: never write raw pages to disk (citywide collection mode)
        self.min_interval = config.DEFAULT_MIN_INTERVAL_S if min_interval is None else min_interval
        self.raw_dir = (raw_dir or config.RAW) / source
        self.raw_dir.mkdir(parents=True, exist_ok=True)
        self.offline = (os.environ.get("MUSICMAP_OFFLINE") == "1") if offline is None else offline
        self.s = requests.Session()
        self.s.headers.update({"User-Agent": config.USER_AGENT,
                               "Accept-Language": "en-US,en;q=0.8"})
        self._robots: dict[str, urllib.robotparser.RobotFileParser | None] = {}
        self._last: dict[str, float] = {}
        self.stats = {"fetched": 0, "cache_hits": 0, "robots_blocked": 0, "robots_disallowed": 0, "errors": 0}

    # ---------- cache ----------
    def _path(self, url: str) -> Path:
        k = _key(url)
        return self.raw_dir / k[:2] / f"{k}.json.gz"

    def cached(self, url: str) -> Page | None:
        p = self._path(url)
        if not p.exists():
            return None
        d = json.loads(gzip.decompress(p.read_bytes()))
        return Page(d["url"], d["status"], fix_mojibake(d["body"]), d["fetched_at"], True, d.get("content_type", ""),
                    robots_disallowed=bool(d.get("robots_disallowed")))

    def _store(self, page: Page) -> None:
        if not self.persist:
            return
        p = self._path(page.url)
        p.parent.mkdir(parents=True, exist_ok=True)
        rec = {"url": page.url, "status": page.status, "fetched_at": page.fetched_at,
               "robots_disallowed": page.robots_disallowed,
               "content_type": page.content_type, "source": self.source, "body": page.body}
        p.write_bytes(gzip.compress(json.dumps(rec).encode(), 6))
        with open(self.raw_dir / "index.jsonl", "a") as f:
            f.write(json.dumps({"url": page.url, "status": page.status,
                                "fetched_at": page.fetched_at, "file": str(p.relative_to(self.raw_dir))}) + "\n")

    # ---------- robots ----------
    def _robots_for(self, url: str):
        parts = urlsplit(url)
        host = f"{parts.scheme}://{parts.netloc}"
        if host not in self._robots:
            rp = urllib.robotparser.RobotFileParser()
            try:
                r = self.s.get(host + "/robots.txt", timeout=20)
                if r.status_code in (401, 403):
                    rp.disallow_all = True
                elif r.status_code >= 400:
                    rp.allow_all = True
                else:
                    rp.parse(r.text.splitlines())
                    rp._raw_rules = _robots_rules(r.text, config.USER_AGENT)   # wildcard-aware rules (below)
            except requests.RequestException:
                rp = None  # robots unreachable: be conservative only if site unreachable anyway
            self._robots[host] = rp
        return self._robots[host]

    def allowed(self, url: str) -> bool:
        rp = self._robots_for(url)
        if rp is None:
            return True
        rules = getattr(rp, "_raw_rules", None)
        if rules is None:
            return rp.can_fetch(config.USER_AGENT, url)
        # RFC 9309 matching ('*' and '$' wildcards, longest match wins, Allow wins ties); the standard library's
        # parser ignores wildcards, so 'Disallow: /*?tag=*' (the Squarespace default) was never flagged
        parts = urlsplit(url)
        path = (parts.path or "/") + (("?" + parts.query) if parts.query else "")
        best = None
        for allow, pat in rules:
            if not pat:
                continue
            rx = "^" + re.escape(pat).replace(r"\*", ".*")
            rx = rx[:-2] + "$" if rx.endswith(r"\$") else rx
            if re.match(rx, path):
                key = (len(pat), allow)
                if best is None or key > best[0]:
                    best = (key, allow)
        return True if best is None else best[1]

    def _throttle(self, url: str) -> None:
        host = urlsplit(url).netloc
        rp = self._robots.get(f"{urlsplit(url).scheme}://{host}")
        delay = self.min_interval
        if rp is not None:
            cd = rp.crawl_delay(config.USER_AGENT)
            if cd:
                delay = max(delay, float(cd))
        wait = self._last.get(host, 0) + delay - time.time()
        if wait > 0:
            time.sleep(wait)
        self._last[host] = time.time()

    def post_json(self, url: str, payload: dict, max_age_h: float | None = 12, headers: dict | None = None) -> Page:
        """Cached JSON POST (public APIs that ticketing widgets call). Cache key = url + body."""
        key_url = url + "#" + json.dumps(payload, sort_keys=True)
        c = self.cached(key_url)
        if c is not None:
            age_h = (datetime.now(timezone.utc) - datetime.fromisoformat(c.fetched_at)).total_seconds() / 3600
            if self.offline or max_age_h is None or age_h <= max_age_h:
                self.stats["cache_hits"] += 1
                return c
        if self.offline:
            return Page(key_url, 0, "", "", False)
        disallowed = not self.allowed(url)          # always read robots.txt (crawl-delay is honoured either way)
        if self.obey_robots and disallowed:
            self.stats["robots_blocked"] += 1
            return Page(key_url, 0, "", datetime.now(timezone.utc).isoformat(), False, blocked_by_robots=True)
        self._throttle(url)
        now = datetime.now(timezone.utc).isoformat()
        try:
            r = self.s.post(url, json=payload, timeout=45, headers=headers or {})
        except requests.RequestException as e:
            self.stats["errors"] += 1
            return Page(key_url, -1, str(e), now, False)
        page = Page(key_url, r.status_code, r.text, now, False, r.headers.get("content-type", ""),
                    robots_disallowed=disallowed)
        self.stats["fetched"] += 1
        self.stats["robots_disallowed"] += int(disallowed)
        if r.status_code < 500 and self.persist:
            self._store(page)
        return page

    def post_form(self, url: str, data: dict, max_age_h: float | None = 6, headers: dict | None = None) -> Page:
        """Cached form POST (WordPress admin-ajax calendars). Cache key = url + sorted form fields."""
        key_url = url + "#form:" + json.dumps(data, sort_keys=True)
        c = self.cached(key_url)
        if c is not None:
            age_h = (datetime.now(timezone.utc) - datetime.fromisoformat(c.fetched_at)).total_seconds() / 3600
            if self.offline or max_age_h is None or age_h <= max_age_h:
                self.stats["cache_hits"] += 1
                return c
        if self.offline:
            return Page(key_url, 0, "", "", False)
        disallowed = not self.allowed(url)          # always read robots.txt (crawl-delay is honoured either way)
        if self.obey_robots and disallowed:
            self.stats["robots_blocked"] += 1
            return Page(key_url, 0, "", datetime.now(timezone.utc).isoformat(), False, blocked_by_robots=True)
        self._throttle(url)
        now = datetime.now(timezone.utc).isoformat()
        try:
            r = self.s.post(url, data=data, timeout=45, headers=headers or {})
        except requests.RequestException as e:
            self.stats["errors"] += 1
            return Page(key_url, -1, str(e), now, False)
        page = Page(key_url, r.status_code, r.text, now, False, r.headers.get("content-type", ""),
                    robots_disallowed=disallowed)
        self.stats["fetched"] += 1
        self.stats["robots_disallowed"] += int(disallowed)
        if r.status_code < 500 and self.persist:
            self._store(page)
        return page

    # ---------- main ----------
    def get(self, url: str, max_age_h: float | None = None, params: dict | None = None,
            headers: dict | None = None, check_robots: bool = True, timeout: float = 45) -> Page:
        if params:
            url = requests.Request("GET", url, params=params).prepare().url
        c = self.cached(url)
        if c is not None:
            age_h = (datetime.now(timezone.utc) - datetime.fromisoformat(c.fetched_at)).total_seconds() / 3600
            if self.offline or max_age_h is None or age_h <= max_age_h:
                self.stats["cache_hits"] += 1
                return c
        if self.offline:
            return Page(url, 0, "", "", False)
        disallowed = check_robots and not self.allowed(url)   # always read robots.txt (crawl-delay honoured)
        if disallowed and self.obey_robots:
            self.stats["robots_blocked"] += 1
            return Page(url, 0, "", datetime.now(timezone.utc).isoformat(), False, blocked_by_robots=True)
        self._throttle(url)
        now = datetime.now(timezone.utc).isoformat()
        try:
            r = self.s.get(url, timeout=timeout, headers=headers or {})
            if "charset" not in r.headers.get("content-type", "").lower():
                r.encoding = "utf-8"
            page = Page(url, r.status_code, fix_mojibake(r.text), now, False, r.headers.get("content-type", ""),
                        robots_disallowed=disallowed)
        except requests.RequestException as e:
            self.stats["errors"] += 1
            return Page(url, -1, str(e), now, False)
        self.stats["fetched"] += 1
        self.stats["robots_disallowed"] += int(disallowed)
        if r.status_code < 500 and self.persist:
            self._store(page)
        return page
