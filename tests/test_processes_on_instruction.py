"""Data processes run only when instructed (docs/processes.md, Waverly 2026-12-29)."""
import re
from pathlib import Path

import pytest
import yaml

ROOT = Path(__file__).resolve().parents[1]
FLOWS = {p.stem: yaml.safe_load(p.read_text()) for p in (ROOT / ".github/workflows").glob("*.yml")}
DATA = ["collect", "display", "events", "venuesites", "eventdisplay", "performers", "app-assets", "design"]


def test_nothing_is_scheduled():
    assert [n for n, f in FLOWS.items() if "schedule" in (f[True] or {})] == []


def test_every_trigger_file_job_is_covered():
    named = {n for n, f in FLOWS.items() for p in ((f[True] or {}).get("push") or {}).get("paths", []) if p.startswith("triggers/")}
    assert named == set(DATA)


@pytest.mark.parametrize("name", DATA)
def test_first_jobs_need_an_instruction(name):
    roots = [j for j in FLOWS[name]["jobs"].values() if "needs" not in j]
    assert roots
    for j in roots:
        assert j["if"] == ("github.event_name == 'workflow_dispatch' || startsWith(github.event.head_commit.message, "
                           f"format('trigger {name}@{{0}}:', github.ref_name))")


@pytest.mark.parametrize("name", ["collect", "display", "events", "venuesites", "eventdisplay", "performers"])
def test_scripts_write_the_commit_the_job_waits_for(name):
    s = (ROOT / f"scripts/run_{name}.sh").read_text()
    assert re.search(rf'commit -qm "trigger {name}@\$BR: \$1"', s) and f"triggers/{name}.txt" in s
