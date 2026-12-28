import pandas as pd
import pytest

from musicmap.eventdisplay import actions as A, linkstate as LS


@pytest.fixture(autouse=True)
def on(monkeypatch):
    monkeypatch.setenv("MUSICMAP_LINK_RULES", "1")


class R:
    def __init__(self, code, body="<title>Show</title>", url="https://x.org/e/1"):
        self.status_code, self.text, self.url, self.history, self.headers = code, body, url, [], {"content-type": "text/html"}


class Sess:
    def __init__(self, r): self.r = r
    def get(self, *a, **k): return self.r


@pytest.mark.parametrize("code,want", [(200, "live"), (404, "dead"), (410, "dead"), (500, "error"), (503, "error"), (401, "error"),
                                       (403, "blocked"), (429, "blocked"), (405, "error")])
def test_only_gone_means_dead(code, want):
    assert A.check(Sess(R(code)), "https://x.org/e/1")["outcome"] == want


def test_soft_404_is_dead():
    assert A.check(Sess(R(200, "<title>Page not found</title>")), "https://x.org/e/1")["outcome"] == "dead"


def C(rows):
    return pd.DataFrame([{"status": 200, **r, "canon": r["url"][8:]} for r in rows])


def test_states():
    s = LS.page_states(C([{"url": "https://a.org/1", "outcome": "live"}, {"url": "https://a.org/2", "outcome": "dead", "status": 404},
                          {"url": "https://a.org/3", "outcome": "dead", "status": 503}, {"url": "https://a.org/4", "outcome": "blocked", "status": 403},
                          {"url": "https://a.org/5", "outcome": "live", "page_title": "404"}, {"url": "https://a.org/6", "outcome": "skipped_host_blocked"}]))
    assert list(s.values()) == ["live", "dead", "unchecked", "unchecked", "dead", "unchecked"]


def test_a_host_that_answers_gone_to_everything_is_unchecked():
    s = LS.page_states(C([{"url": f"https://b.org/{i}", "outcome": "dead", "status": 404} for i in range(12)]))
    assert set(s.values()) == {"unchecked"}


def test_listing_state():
    f = LS.listing_state
    assert f("donyc", "dead", "live") == "dead"            # its own page is gone
    assert f("donyc", "live", "dead") == "live"            # only the ticket link is gone
    assert f("songkick", "unchecked", None) == "unchecked"
    assert f("songkick", "unchecked", "live") == "live"
    assert f("venue_site", "dead", None) == "live"         # the calendar itself was just read
