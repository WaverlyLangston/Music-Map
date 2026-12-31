"""JamBase: every page of the list, as /page/N, up to the window's end."""
from types import SimpleNamespace as NS

from musicmap.events import collectors as C


def _run(monkeypatch, pages):
    asked, kept = [], []

    def get(u, **k):
        asked.append(u)
        return NS(ok=u in pages, status=200 if u in pages else 404, body=u)
    ctx = NS(notes=[], status="done", get=get, out_of_time=lambda: False, add=lambda ev, *a, **k: kept.append(ev["source_event_id"]))
    monkeypatch.setattr(C.schema, "WINDOW", ("2026-12-27", "2027-02-28"))
    monkeypatch.setattr(C, "JAMBASE_LISTS", ["concerts-in-brooklyn"])
    monkeypatch.setattr(C.ld, "events_in", lambda body: pages[body])
    monkeypatch.setattr(C.ld, "to_ev", lambda n, u: ({"source_url": n["url"], "extras": {}}, [], {}))
    C.jambase(ctx)
    return [a.rsplit("concerts-in-brooklyn", 1)[1] for a in asked], kept, ctx.notes


def _nodes(first, day, n=40):
    return [{"url": f"https://www.jambase.com/show/{first + i}", "startDate": day} for i in range(n)]


B = "https://www.jambase.com/concerts/us/new-york/concerts-in-brooklyn"


def test_follows_page_n_to_the_end_of_the_window(monkeypatch):
    pages = {B: _nodes(0, "2026-12-30"), B + "/page/2": _nodes(40, "2027-01-20"),
             B + "/page/3": _nodes(80, "2027-02-28", 20) + _nodes(100, "2027-03-01", 20),
             B + "/page/4": _nodes(120, "2027-03-02"), B + "/page/5": _nodes(160, "2027-03-09")}
    asked, kept, notes = _run(monkeypatch, pages)
    assert asked == ["", "/page/2", "/page/3", "/page/4"]       # page 3 straddles the end, page 4 is past it
    assert len(kept) == 160 and "window end" in notes[0]


def test_stops_at_a_missing_or_repeated_page(monkeypatch):
    pages = {B: _nodes(0, "2026-12-30"), B + "/page/2": _nodes(0, "2026-12-30")}
    assert _run(monkeypatch, pages)[0] == ["", "/page/2"]
    asked, kept, notes = _run(monkeypatch, {B: _nodes(0, "2026-12-30", 4)})
    assert asked == ["", "/page/2"] and len(kept) == 4 and "404" in notes[0]


def test_a_refusal_midway_keeps_what_was_read(monkeypatch):
    calls = []

    def get(u, raise_blocked=True, **k):
        calls.append((u, raise_blocked))
        return NS(ok=len(calls) < 2, status=200 if len(calls) < 2 else 403, body=B)
    kept = []
    ctx = NS(notes=[], status="done", get=get, out_of_time=lambda: False, add=lambda ev, *a, **k: kept.append(1))
    monkeypatch.setattr(C, "JAMBASE_LISTS", ["concerts-in-brooklyn"])
    monkeypatch.setattr(C.ld, "events_in", lambda body: _nodes(0, "2026-12-30"))
    monkeypatch.setattr(C.ld, "to_ev", lambda n, u: ({"source_url": n["url"], "extras": {}}, [], {}))
    C.jambase(ctx)
    assert len(calls) == 2 and calls[0][1] and not calls[1][1] and len(kept) == 40 and ctx.status == "partial"
