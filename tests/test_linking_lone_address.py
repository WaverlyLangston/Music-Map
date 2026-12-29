from musicmap.linking.match import lone_bad_address


def o(source, name):
    return dict(source=source, name_raw=name)


def test_one_source_with_a_wrong_address():
    assert lone_bad_address([[o("donyc", "Brooklyn Steel"), o("ohmyrockness", "Brooklyn Steel")], [o("brooklynpaper", "Brooklyn Steel")]])
    # another name, or no majority: the sources really disagree
    assert not lone_bad_address([[o("allevents", "Refuge"), o("eventbrite", "Refuge")], [o("songkick", "Refuge - Scholes")]])
    assert not lone_bad_address([[o("donyc", "Brooklyn Steel")], [o("brooklynpaper", "Brooklyn Steel")]])
