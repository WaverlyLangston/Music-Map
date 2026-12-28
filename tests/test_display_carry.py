import pandas as pd

from musicmap.display.carry import carry, with_shows

C = ["venue_id", "status", "possibly_closed", "address_withheld", "name", "name_confidence", "address", "address_confidence",
     "phone", "phone_confidence", "website", "website_confidence", "lat", "lon", "borough"]


def V(*rows):
    return pd.DataFrame([dict(zip(C, r)) for r in rows], columns=C).set_index("venue_id")


row = lambda v, st="open", pc=False, nm="A", nc=.95, ad="1 X St", ac=.95, w="a.com", wc=.95: (v, st, pc, False, nm, nc, ad, ac, None, 0, w, wc, 40.7, -74.0, "Manhattan")


def D(**st):
    return pd.DataFrame([dict(venue_id=v, status=s, status_evidence=e, music_candidate=m) for v, (s, e, m) in st.items()]).set_index("venue_id")


def test_values_stay_unless_better_supported():
    old = V(row("a"), row("b"), row("c"))
    new = V(row("a", ad=None, ac=.6, w="other.com", wc=.8), row("b", ad="9 Y St", ac=.99), row("c"))
    n, d, log = carry(new, old, D(a=("open", "", True), b=("open", "", True), c=("open", "", True)), set())
    assert n.at["a", "address"] == "1 X St" and n.at["a", "website"] == "a.com" and n.at["b", "address"] == "9 Y St"
    assert sorted(log.field) == ["address", "website"]


def test_music_venue_stays_and_closed_needs_no_shows():
    old = V(row("a"), row("b"), row("c"))
    new = V(row("b", st="closed", pc=True), row("c", st="closed"))
    n, d, _ = carry(new, old, D(a=("unknown", "", False), b=("closed", "note", True), c=("closed", "note", True)), {"b"})
    assert "a" in n.index and d.at["a", "music_candidate"] and n.at["a", "status"] == "unknown"
    assert d.at["b", "status"] == "open" and not n.at["b", "possibly_closed"] and d.at["c", "status"] == "closed"


def test_two_listing_sites_make_a_venue_open():
    s = pd.Series({"a": "dice lists events; donyc lists events", "b": "dice lists events", "c": None})
    assert with_shows(s, {"z"}) == {"a", "z"}


def test_a_stray_closed_note_does_not_close_a_venue():
    n, d, _ = carry(V(row("a", st="closed"), row("b", st="closed")), V(row("a", st="unknown"), row("b")),
                    D(a=("closed", "wikipedia: closed/RIP note", True), b=("closed", "all licences inactive/expired", True)), set())
    assert d.at["a", "status"] == "unknown" and d.at["b", "status"] == "closed"
