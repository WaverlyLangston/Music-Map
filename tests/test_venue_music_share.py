import pandas as pd

from musicmap.eventdisplay import fit as F
from musicmap.eventdisplay.venue_history import counts


def _obs(rows):
    return pd.DataFrame(rows, columns=["event_id", "source", "title", "venue_raw"])


def test_ticket_page_copies_say_nothing_about_the_room():
    base = [("a", "songkick", "Kurt Elling", "Birdland"), ("a", "venue_site", "Kurt Elling", "Birdland"), ("b", "venue_site", "Emma Smith", "Birdland")]
    before = counts(_obs(base))["music"]
    after = counts(_obs(base + [("b", "ticketweb_events", "Emma Smith", "Birdland"), ("a", "ticketweb_events", "Kurt Elling", "Birdland")]))["music"]
    assert before == after == {"birdland": [1, 1]}
    assert counts(_obs(base + [("b", "allevents", "Emma Smith", "Birdland")]))["music"] == {"birdland": [1, 2]}


def _g(title, text):
    return pd.DataFrame([dict(title=title, subtitle=None, genre_raw=None, tags_raw=None, category_raw=None, description_excerpt=text)])


def test_comedy_in_a_singers_biography(monkeypatch):
    monkeypatch.setattr(F, "MUSIC_ACTS", {"marilynmaye", "johnmulaney"})
    pf = pd.DataFrame({"name_raw": ["Marilyn Maye"]})
    bio = _g("Marilyn Maye", "no entertainer gives you more in terms of great music, great theater, and great comedy")
    assert F.comedy_only_in_bio(bio, pf, 0.95)
    assert not F.comedy_only_in_bio(bio, pf, 0.8)                                            # not a music room
    assert not F.comedy_only_in_bio(bio, pd.DataFrame({"name_raw": ["Someone Else"]}), 0.95)     # no music source lists the act
    jm = pd.DataFrame({"name_raw": ["John Mulaney"]})
    assert not F.comedy_only_in_bio(_g("John Mulaney", "The Emmy-winning comedian"), jm, 0.95)
    assert not F.comedy_only_in_bio(_g("John Mulaney: Comedy", "An evening"), jm, 0.95)
