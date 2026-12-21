"""Music filter for mixed Eventbrite organizers (Union Hall, Brooklyn Art Haus): cases from the 2026-12-21 runs."""
from musicmap.venuesite.plat.eventbrite_music import classify

PVA = {"category": "Performing & Visual Arts"}


def dec(title, desc, **tags):
    return classify(title, desc, tags)[:2]


def test_comedy_and_improv_jam_out():
    assert dec("HAUS JAM!", "Have you always been itching to try improv?", **PVA, subcategory="Comedy",
               organizer=["comedy"])[0] == "drop"
    assert dec("Whiplash", "7:00pm Doors / 7:30pm Show", **PVA, subcategory="Comedy")[1] == "M3_comedy"


def test_karaoke_out_even_in_music_category():
    assert dec("KARAOKE TREMENDOUS", "sing your heart out", category="Music")[1] == "M2_karaoke_trivia"


def test_dj_party_out_vinyl_in():
    assert dec("Young Adult Friction: an indie + alt dance party",
               "a dance party celebrating indie and alternative music; we spin indie pop, post punk",
               category="Music", subcategory="Alternative")[1] == "M5_dj_not_vinyl_or_composer"
    assert dec("NYE Time Machine", "DJ Cowboy, playing throwback jams and the best new songs", category="Music")[0] == "drop"
    assert dec("Vinyl Night", "", category="Music", organizer=["vinylnight"])[0] == "keep"


def test_play_with_songs_is_theatre():
    assert dec("Nancy Drew", "Singer: A. Original Music: B. Original Songs by C", **PVA,
               subcategory="Theatre")[1] == "M4_filed_as_theatre"


def test_concert_kept():
    assert dec("Folkus", "an evening of folk songwriters performing original songs", category="Music")[0] == "keep"
    assert dec("Album release show", "The band plays the new record with a full band, two openers", **PVA)[0] == "keep"


def test_talks_and_classes_out():
    assert dec("BLOODSICK Book Release", "book launch with the author", category="Hobbies & Special Interest")[0] == "drop"
    assert dec("(CLASS) Become a Cemetery Explorer", "a lecture style class", **PVA)[0] == "drop"
