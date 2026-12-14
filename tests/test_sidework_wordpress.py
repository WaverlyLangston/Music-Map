"""Side work: WordPress venue configs load and name adapters that exist."""
from pathlib import Path

import yaml

from musicmap.venuesite import adapters as AD

CONFIGS = sorted(Path("sidework/wordpress/configs").glob("v_*.yaml"))


def test_configs_exist():
    assert CONFIGS


def test_configs_valid():
    for p in CONFIGS:
        cfg = yaml.safe_load(p.read_text())
        assert cfg["venue_id"] == p.stem
        assert cfg.get("status") == "building"
        for s in cfg["sources"]:
            AD.resolve(s["adapter"])
