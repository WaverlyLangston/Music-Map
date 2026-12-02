"""Source registry: name -> collector function + metadata (filled by @source decorators)."""
from __future__ import annotations

from dataclasses import dataclass
from typing import Callable


@dataclass
class Source:
    name: str
    fn: Callable
    source_type: str
    url: str
    method: str
    group: str  # A gov / B open / C listing / D sites


SOURCES: dict[str, Source] = {}


def source(name: str, source_type: str, url: str = "", method: str = "", group: str = ""):
    def deco(fn):
        SOURCES[name] = Source(name, fn, source_type, url, method, group)
        return fn
    return deco


def load_all():
    from . import gov, opendata, listings, sites  # noqa: F401  (register)
    return SOURCES
