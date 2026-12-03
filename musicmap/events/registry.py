"""Event-source registry: name -> collector + metadata (filled by @source decorators)."""
from __future__ import annotations

from dataclasses import dataclass
from typing import Callable


@dataclass
class Source:
    name: str
    fn: Callable
    source_type: str     # aggregator / listing / ticketing / api / editorial
    url: str
    method: str          # html / jsonld / embedded_json / api / feed (+ detail)
    tier: str            # 1 DIY/small listings, 2 ticketing platforms, 3 large ticketing / APIs
    found_how: str = "prompt list"
    key: str = ""        # env var of the API key, if any
    terms: str = ""
    status_hint: str = ""


SOURCES: dict[str, Source] = {}


def source(name, source_type, url="", method="", tier="1", found_how="prompt list", key="", terms=""):
    def deco(fn):
        SOURCES[name] = Source(name, fn, source_type, url, method, tier, found_how, key, terms)
        return fn
    return deco


def load_all():
    from . import collectors  # noqa: F401  (registers)
    return SOURCES
