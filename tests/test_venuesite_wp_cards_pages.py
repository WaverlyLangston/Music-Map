from musicmap.venuesite.plat.wp_cards_pages import page_fields

PAGE = """<div class="pricing"><h3>Pricing</h3><ul><li>$36 (includes $3 in fees) – $80 (includes $10 in fees)</li>
<li>VIP Seating: $102 (includes $12 in fees)</li><li>$25 Food &amp; Beverage Minimum</li></ul></div>
<ul class="showtimes"><li><a href="https://t.example/ticket/#/instances/A">Mon, Jan 4 :7:00 pm / 5:30 pm</a></li>
<li><a href="https://t.example/ticket/#/instances/B">Tue, Mar 2 :7:00 pm / 5:30 pm</a></li></ul>
<div class="featured-artists"><h3>Featuring</h3><div class="artist"><h4>David Yazbek</h4></div>
<div class="artist"><h4>Thom Sesma</h4><p>(Jan 4 only)</p></div><div class="artist"><h4>Eddie Cooper</h4></div></div>"""

PG = {"showtimes": "ul.showtimes li a", "pricing": "div.pricing li", "artists": "div.featured-artists .artist",
      "artist_name": "h4"}


def test_54below_page_fields():
    out = page_fields(PAGE, {"date": "2027-01-04", "ticket_url": "https://t.example/ticket/#/instances/A"}, PG)
    assert out["doors_text"] == "5:30 pm"
    assert (out["price_min"], out["price_max"]) == (36.0, 80.0)
    assert out["minimum_text"].startswith("$25")
    assert [p["name"] for p in out["performers"]] == ["David Yazbek", "Thom Sesma", "Eddie Cooper"]
    other = page_fields(PAGE, {"date": "2027-03-02", "ticket_url": "https://t.example/ticket/#/instances/B"}, PG)
    assert [p["name"] for p in other["performers"]] == ["David Yazbek", "Eddie Cooper"]
