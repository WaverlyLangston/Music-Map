"""A name nobody defined only crashes the one job that reaches it (the DICE venue reader, 2026-12-28)."""
import subprocess
import sys
from pathlib import Path

import pytest

pytest.importorskip("pyflakes")
ROOT = Path(__file__).resolve().parent.parent


def test_no_undefined_names():
    fs = [str(p) for d in ("musicmap", "scripts") for p in (ROOT / d).rglob("*.py")]
    out = subprocess.run([sys.executable, "-m", "pyflakes", *fs], capture_output=True, text=True).stdout
    assert not [x for x in out.splitlines() if "undefined name" in x]
