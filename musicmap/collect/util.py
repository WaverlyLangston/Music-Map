"""Shared helpers for collectors: run context, checkpoints, block detection, Socrata paging."""
from __future__ import annotations

import json
import re
import time
from dataclasses import dataclass, field
from datetime import datetime, timezone

from ..fetch import Fetcher, Page
from . import schema

BLOCK_STATUSES = {401, 403, 405, 429}
CAPTCHA_RX = re.compile(r"(captcha|cf-chl|challenge-platform|px-captcha|are you a robot|access denied|"
                        r"please enable js and disable any ad blocker|datadome)", re.I)
LOGIN_RX = re.compile(r"(<form[^>]+(login|signin|sign-in)|please log ?in to continue)", re.I)


class Blocked(Exception):
    """Source refused us (401/403/405/429, captcha, login wall). Log and move on; never evade."""


def is_blocked(p: Page) -> str | None:
    if p.blocked_by_robots:
        return "robots"
    if p.status in BLOCK_STATUSES:
        return f"http_{p.status}"
    if p.ok and len(p.body) < 20000 and CAPTCHA_RX.search(p.body[:20000]):
        return "captcha"
    return None


class Checkpoint:
    """Per-source (per-shard) resumable state committed to data/collect/checkpoints/."""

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
            self._done.add(k); self.d["done_keys"].append(k)

    def get(self, k, default=None):
        return self.d.get(k, default)

    def set(self, k, v):
        self.d[k] = v

    def save(self):
        self.path.write_text(json.dumps(self.d, indent=0, default=str))

    def reset(self):
        self.d = {"done_keys": []}; self._done = set(); self.save()


@dataclass
class Ctx:
    source: str
    source_type: str
    shard: str | None = None           # e.g. "2of6"
    shard_i: int = 0
    shard_n: int = 1
    deadline: float = float("inf")
    rows: list = field(default_factory=list)
    stats: dict = field(default_factory=dict)
    notes: list = field(default_factory=list)
    status: str = "done"
    url: str = ""
    method: str = ""
    robots: str = "n/a"
    _fetchers: dict = field(default_factory=dict)
    _written: int = 0

    def __post_init__(self):
        self.ckpt = Checkpoint(self.source + (f"__{self.shard}" if self.shard else ""))
        self.t0 = time.time()

    def fetcher(self, name=None, interval=2.0, persist=True) -> Fetcher:
        key = (name or self.source, interval, persist)
        if key not in self._fetchers:
            self._fetchers[key] = Fetcher(name or self.source, min_interval=interval, persist=persist)
        return self._fetchers[key]

    def get(self, url, interval=2.0, persist=True, raise_blocked=True, **kw) -> Page:
        f = self.fetcher(interval=interval, persist=persist)
        p = f.get(url, **kw)
        b = is_blocked(p)
        if b:
            self.stats[f"blocked_{b}"] = self.stats.get(f"blocked_{b}", 0) + 1
            if raise_blocked:
                raise Blocked(f"{b} at {url}")
        return p

    def time_left(self) -> float:
        return self.deadline - time.time()

    def out_of_time(self) -> bool:
        if time.time() > self.deadline:
            self.status = "partial"
            return True
        return False

    def add(self, **kw):
        self.rows.append(schema.obs(self.source, self.source_type, **kw))

    def flush(self):
        """Write buffered rows + checkpoint (called periodically and at the end)."""
        n = schema.write(self.source, self.rows, self.shard)
        self._written += n
        self.rows = []
        self.ckpt.save()
        return n

    @property
    def written(self):
        return self._written

    def fetch_stats(self):
        agg = {}
        for f in self._fetchers.values():
            for k, v in f.stats.items():
                agg[k] = agg.get(k, 0) + v
        return agg


# ------------------------------------------------------------------ Socrata --
def socrata_rows(ctx: Ctx, domain: str, dataset: str, where: str | None = None, select: str | None = None,
                 order: str = ":id", page: int = 50000, ckpt_key: str | None = None):
    """Yield pages of rows from a Socrata dataset (resumable by offset via the checkpoint)."""
    base = f"https://{domain}/resource/{dataset}.json"
    ck = ckpt_key or f"offset:{dataset}:{where}"
    v = ctx.ckpt.get(ck, 0) or 0
    if isinstance(v, str) and v.startswith("complete"):
        return
    offset = int(v)
    while True:
        params = {"$limit": page, "$offset": offset, "$order": order}
        if where:
            params["$where"] = where
        if select:
            params["$select"] = select
        for attempt in range(6):
            p = ctx.get(base, interval=2.0, persist=False, params=params, timeout=180)
            if p.ok or not (p.status >= 500 or p.status == -1):
                break
            time.sleep(60 * (attempt + 1))  # transient Socrata 5xx: back off and retry
        if not p.ok:
            raise RuntimeError(f"{dataset} -> {p.status}: {p.body[:300]}")
        batch = p.json()
        offset += len(batch)
        last = len(batch) < page
        ctx.ckpt.set(ck, f"complete:{offset}" if last else offset)  # saved by the caller's flush()
        yield batch
        if last:
            return


def socrata_done(ctx: Ctx, dataset: str, where: str | None = None) -> bool:
    v = ctx.ckpt.get(f"offset:{dataset}:{where}")
    return isinstance(v, str) and v.startswith("complete")


def now_iso():
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def download(ctx: Ctx, url: str, path, interval: float = 2.0, chunk: int = 1 << 20, timeout: float = 600) -> int:
    """Stream a (binary) file to disk after a robots.txt check; returns bytes written. Raises Blocked."""
    import requests
    from pathlib import Path
    f = ctx.fetcher(interval=interval, persist=False)
    if not f.allowed(url):
        raise Blocked(f"robots at {url}")
    f._throttle(url)
    n = 0
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    with f.s.get(url, stream=True, timeout=timeout) as r:
        if r.status_code in BLOCK_STATUSES:
            raise Blocked(f"http_{r.status_code} at {url}")
        r.raise_for_status()
        with open(path, "wb") as out:
            for b in r.iter_content(chunk):
                out.write(b); n += len(b)
    f.stats["fetched"] += 1
    return n
