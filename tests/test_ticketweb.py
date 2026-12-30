from datetime import datetime, timezone

from musicmap.events.collectors import tw_more, tw_nyc_venues, tw_wait


def test_only_new_york_city_venues():
    s = "".join(f"<url><loc>https://www.ticketweb.com/venue/{x}</loc></url>" for x in (
        "iridium-new-york-ny/10153", "union-hall-brooklyn-ny/22", "showdown-saloon-portland-or/3", "town-ballroom-buffalo-ny/4", "brooklyn-bowl-nashville-tn/5"))
    assert [u.split("/")[-2] for u in tw_nyc_venues(s)] == ["iridium-new-york-ny", "union-hall-brooklyn-ny"]


def test_visiting_hours():
    t = lambda h, m=0: datetime(2026, 12, 29, h, m, tzinfo=timezone.utc)
    assert tw_wait(t(9)) == 0 and tw_wait(t(12, 59)) == 0
    assert tw_wait(t(8, 1)) == 3600 and tw_wait(t(13)) == 20 * 3600 + 60


def _nodes(n, day, first=0):
    return [{"url": f"https://www.ticketweb.com/event/x/{10000 + first + i}?a=b", "startDate": f"{day}T19:00"} for i in range(n)]


def test_later_pages_are_asked_for():
    end = "2027-02-28"
    assert not tw_more(_nodes(19, "2027-01-05"), set(), end)              # a short first page is the whole list
    known = set()
    assert tw_more(_nodes(20, "2027-01-05"), known, end)
    assert tw_more(_nodes(12, "2027-01-09", 20), known, end)               # a short later page still gets a follow-up
    assert not tw_more(_nodes(12, "2027-01-09", 20), known, end)           # nothing new: the list has ended
    assert not tw_more([], known, end)
    assert not tw_more(_nodes(20, "2027-03-01", 60), known, end)           # past the window


def test_reader_walks_pages_and_keeps_each_show_once(monkeypatch):
    from types import SimpleNamespace as NS
    from musicmap.events import collectors as C
    base = "https://www.ticketweb.com/venue/iridium-new-york-ny/10153"
    pages = {base: _nodes(20, "2027-01-05"), base + "?page=2": _nodes(20, "2027-01-20", 20), base + "?page=3": _nodes(5, "2027-02-10", 40)}
    asked, kept = [], []

    def get(u, **k):
        asked.append(u)
        return NS(ok=True, status=200, body=f"<loc>{base}</loc>" if u == C.TW_SITEMAP else u)
    ctx = NS(stats={}, notes=[], status="done", get=get, out_of_time=lambda: False, ckpt=None,
             add=lambda ev, *a, **k: kept.append(ev["ticket_platform_event_id"]))
    monkeypatch.setattr(C.window, "END", "2027-02-28")
    monkeypatch.setattr(C, "tw_after", lambda *a: None)
    monkeypatch.setattr(C, "tw_wait", lambda now: 0)
    monkeypatch.setattr(C.time, "sleep", lambda s: None)
    monkeypatch.setattr(C, "_collect_platform_urls", lambda rx: [])
    monkeypatch.setattr(C.ld, "events_in", lambda body: pages.get(body, []))
    monkeypatch.setattr(C.ld, "to_ev", lambda n, page: ({"source_url": n["url"], "start": n["startDate"], "title": "A"}, [], {}))
    C.ticketweb_events(ctx)
    assert asked[1:] == [base, base + "?page=2", base + "?page=3", base + "?page=4"]
    assert len(kept) == len(set(kept)) == 45 and ctx.stats["later_pages"] == 3 and not ctx.stats["unread_pages"]


def test_second_pass_waits_for_the_first(tmp_path, monkeypatch):
    import io
    import pytest
    from musicmap.events import collectors as C
    C.tw_after(str(tmp_path / "none"))                      # no file: no wait
    f = tmp_path / "after.txt"; f.write_text("123\n")
    states = iter(["in_progress", "completed"]); slept = []
    monkeypatch.setattr("urllib.request.urlopen", lambda *a, **k: io.BytesIO(b'{"status": "%s"}' % next(states).encode()))
    monkeypatch.setattr(C.time, "sleep", slept.append)
    C.tw_after(str(f))
    assert slept == [300]
    monkeypatch.setattr("urllib.request.urlopen", lambda *a, **k: io.BytesIO(b'{"status": "in_progress"}'))
    with pytest.raises(C.Blocked):
        C.tw_after(str(f))
