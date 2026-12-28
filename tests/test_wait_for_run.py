import time

import pytest
import requests

from musicmap import gitbranch as G


def test_never_starts_beside_an_unfinished_run(monkeypatch):
    class R:
        def json(self): return {"status": "in_progress"}
    monkeypatch.setattr(requests, "get", lambda *a, **k: R())
    monkeypatch.setattr(time, "sleep", lambda s: None)
    t = iter(range(0, 10**7, 600))
    monkeypatch.setattr(time, "time", lambda: next(t))
    with pytest.raises(SystemExit):
        G.wait_for_run("123", deadline=5 * 3600)
