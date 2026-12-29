from datetime import datetime, timezone

from musicmap.events.collectors import tw_next_page, tw_nyc_venues, tw_wait


def test_only_new_york_city_venues():
    s = "".join(f"<url><loc>https://www.ticketweb.com/venue/{x}</loc></url>" for x in (
        "iridium-new-york-ny/10153", "union-hall-brooklyn-ny/22", "showdown-saloon-portland-or/3", "town-ballroom-buffalo-ny/4", "brooklyn-bowl-nashville-tn/5"))
    assert [u.split("/")[-2] for u in tw_nyc_venues(s)] == ["iridium-new-york-ny", "union-hall-brooklyn-ny"]


def test_visiting_hours():
    t = lambda h, m=0: datetime(2026, 12, 29, h, m, tzinfo=timezone.utc)
    assert tw_wait(t(9)) == 0 and tw_wait(t(12, 59)) == 0
    assert tw_wait(t(8, 1)) == 3600 and tw_wait(t(13)) == 20 * 3600 + 60


def test_next_page():
    assert tw_next_page('<ul class="pagination"><li class="next"><a href="?page=2">Next</a></li></ul>', "https://www.ticketweb.com/venue/a/1").endswith("/venue/a/1?page=2")
    assert tw_next_page('<a href="/x">More</a>', "https://www.ticketweb.com/venue/a/1") is None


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
