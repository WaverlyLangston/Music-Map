"""Run context for event collectors: fetcher (robots recorded, not enforced), checkpoints, block detection, writers."""
from __future__ import annotations

import json
import time
from dataclasses import dataclass, field
from urllib.parse import urlsplit

from ..collect.util import Blocked, is_blocked as _is_blocked, CAPTCHA_RX  # noqa: F401
from ..fetch import Fetcher, Page
from . import schema


def is_blocked(p: Page) -> str | None:
    b = _is_blocked(p)
    if b:
        return b
    body = p.body[:30000] if p.body else ""
    if p.status in (200, 202, 503) and ("cf-chl" in body or "challenge-platform" in body or "Just a moment..." in body[:3000]):
        return "cloudflare_challenge"
    if p.status == 503 and "captcha" in body.lower():
        return "captcha"
    return None


class Checkpoint:
    def __init__(self, name: str):
        self.path = schema.CKPT_DIR / f"{name}.json"
        self.d = json.loads(self.path.read_text()) if self.path.exists() else {}
        self.d.setdefault("done_keys", [])
        self._done = set(self.d["done_keys"])

    def done(self, key) -> bool:
        return str(key) in self._done

    def mark(self, key):
        k = str(key)
        if k not in self._done:
            self._done.add(k)
            self.d["done_keys"].append(k)

    def get(self, k, default=None):
        return self.d.get(k, default)

    def set(self, k, v):
        self.d[k] = v

    def save(self):
        self.path.write_text(json.dumps(self.d, indent=0, default=str))

    def reset(self):
        self.d = {"done_keys": []}
        self._done = set()
        self.save()


@dataclass
class EvCtx:
    source: str
    source_type: str
    shard: str | None = None
    shard_i: int = 0
    shard_n: int = 1
    deadline: float = float("inf")
    url: str = ""
    method: str = ""
    found_how: str = ""
    status: str = "done"
    robots: dict = field(default_factory=dict)       # host -> allowed / disallowed / unreachable
    notes: list = field(default_factory=list)
    stats: dict = field(default_factory=dict)
    source_is_music: bool = True
    loc_required: bool = False      # True for multi-city sources: drop sightings whose place can't be put in NYC
    _buf: dict = field(default_factory=lambda: {"events": [], "performers": [], "venues": [],
                                                "descriptions": [], "bios": [], "contacts": []})
    _seen: set = field(default_factory=set)
    image_queue: list = field(default_factory=list)
    _fetchers: dict = field(default_factory=dict)
    written: int = 0

    def __post_init__(self):
        self.ckpt = Checkpoint(self.source + (f"__{self.shard}" if self.shard else ""))
        self.t0 = time.time()

    # ---------- fetching ----------
    def fetcher(self, interval=2.0, persist=True) -> Fetcher:
        key = (interval, persist)
        if key not in self._fetchers:
            self._fetchers[key] = Fetcher("ev_" + self.source, min_interval=max(2.0, interval), persist=persist,
                                          obey_robots=False)
        return self._fetchers[key]

    def robots_verdict(self, url: str) -> str:
        host = urlsplit(url).netloc
        if host not in self.robots:
            f = self.fetcher()
            try:
                rp = f._robots_for(url)
                if rp is None:
                    self.robots[host] = "unreachable"
                else:
                    from .. import config
                    self.robots[host] = "allowed" if rp.can_fetch(config.USER_AGENT, url) else "disallowed"
            except Exception as e:  # noqa: BLE001
                self.robots[host] = f"error:{type(e).__name__}"
        return self.robots[host]

    def get(self, url, raise_blocked=True, interval=2.0, persist=True, **kw) -> Page:
        self.robots_verdict(url)
        p = self.fetcher(interval, persist).get(url, **kw)
        self.stats["requests"] = self.stats.get("requests", 0) + 1
        b = is_blocked(p)
        if b:
            self.stats[f"blocked_{b}"] = self.stats.get(f"blocked_{b}", 0) + 1
            if raise_blocked:
                raise Blocked(f"{b} at {url}")
        return p

    def post(self, url, payload, raise_blocked=True, headers=None, max_age_h=6) -> Page:
        self.robots_verdict(url)
        p = self.fetcher().post_json(url, payload, max_age_h=max_age_h, headers=headers)
        self.stats["requests"] = self.stats.get("requests", 0) + 1
        b = is_blocked(p)
        if b:
            self.stats[f"blocked_{b}"] = self.stats.get(f"blocked_{b}", 0) + 1
            if raise_blocked:
                raise Blocked(f"{b} at {url}")
        return p

    def out_of_time(self) -> bool:
        if time.time() > self.deadline:
            self.status = "partial"
            return True
        return False

    # ---------- rows ----------
    def bump(self, k, n=1):
        self.stats[k] = self.stats.get(k, 0) + n

    def add(self, ev: dict, performers: list | None = None, venue: dict | None = None, source_is_music=None) -> bool:
        self.bump("seen")
        res, why = schema.build(self.source, self.source_type, ev, performers or [], venue or {},
                                source_is_music=self.source_is_music if source_is_music is None else source_is_music,
                                loc_required=self.loc_required)
        if res is None:
            self.bump("dropped_" + why.split(":")[0])
            if why.startswith("scope"):
                self.bump("dropped_" + why.replace(":", "_"))
            return False
        e, ps, v, priv = res
        if e["event_obs_id"] in self._seen:
            self.bump("dup_in_run")
            return False
        self._seen.add(e["event_obs_id"])
        self.bump("kept")
        self.bump("scope_" + e["scope"])
        for t in json.loads(e["filter_tags"] or "[]"):      # rule FT1: what was tagged, for the source's statistics
            self.bump(f"tagged_{t['rule']}_{t['tag'].split(':')[0]}")
        self._buf["events"].append(e)
        self._buf["performers"] += ps
        from .images import image_url_of, is_thin
        iu = image_url_of(ev)
        if iu and is_thin(e, len(ps), v):  # queued for the free OCR fallback at the end of the run
            self.image_queue.append({"event_obs_id": e["event_obs_id"], "image_url": iu, "title": e["title"],
                                     "venue": v.get("name_raw")})
        self._buf["venues"].append(v)
        for k in ("descriptions", "bios", "contacts"):
            self._buf[k] += priv[k]
        if len(self._buf["events"]) >= 200:
            self.flush()
        return True

    def flush(self):
        sh = self.shard
        n = schema.write_table("events", schema.EVENT_COLS, "event_obs_id", self._buf["events"], self.source, sh)
        schema.write_table("performers", schema.PERF_COLS, "perf_obs_id", self._buf["performers"], self.source, sh)
        schema.write_table("venues", schema.VENUE_COLS, "venue_obs_id", self._buf["venues"], self.source, sh)
        for k in ("descriptions", "bios", "contacts"):
            schema.write_private(k, self._buf[k], self.source, sh)
        self.written += n
        for k in self._buf:
            self._buf[k] = []
        self.ckpt.set("seen_ids", sorted(self._seen))
        self.ckpt.save()
        if time.time() - getattr(self, "_last_commit", self.t0) > 1200:  # commit partial progress of long jobs
            from .__main__ import git_commit
            git_commit(f"events: {self.source} partial ({self.stats.get('kept', 0)} kept, run {schema.RUN_ID})")
            self._last_commit = time.time()
        return n

    def restore_seen(self):
        self._seen |= set(self.ckpt.get("seen_ids") or [])

    def fetch_stats(self):
        agg = {}
        for f in self._fetchers.values():
            for k, v in f.stats.items():
                agg[k] = agg.get(k, 0) + v
        return agg
