from musicmap.linking.prep import guessed_geocode as g


def test_a_street_the_listing_never_names_is_a_guess():
    a = "The Lower-Level of 2A Bar, New York, NY 10009"
    assert g("The Lower-Level of 2A Bar", a, "2A GROVE STREET, New York, NY, USA")
    assert not g("315 West 44th Street", "315 West 44th Street, New York, NY 10036", "315 WEST 44 STREET, New York, NY, USA")
    assert not g("Corner of Grove Street", "Corner of Grove Street, New York", "2A GROVE STREET, New York, NY, USA")
    assert not g("The Lower-Level of 2A Bar", a, None)
