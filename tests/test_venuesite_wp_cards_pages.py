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


PAGE2 = """<div class="pricing"><h3>Pricing</h3><p>7pm:</p><ul><li>$30.50 (includes $5.50 in fees) – $63.50 (includes
$8.50 in fees)</li></ul><p>9:30pm:</p><ul><li>$19.50 (includes $4.50 in fees) – $52.50 (includes $7.50 in fees)</li>
<li>$25 Food &amp; Beverage Minimum</li></ul></div>
<div class="featured-artists"><div class="artist"><h4>Andy Delgado</h4><h5 class="role">Producer/Director</h5></div>
<div class="artist"><h4>Sophia Leverett</h4></div>
<div class="artist no-headshot"><p><a href="/artists/mia/">Mia Zottolo</a> Emcee/Prod/Dir</p></div>
<div class="artist no-headshot"><p><a href="/artists/leo/">Leo Ash Evens</a> Producer/Director</p></div></div>"""


def test_54below_late_show_prices_and_roles():
    out = page_fields(PAGE2, {"date": "2027-02-09", "start_hhmm": "21:30"}, PG)
    assert (out["price_min"], out["price_max"]) == (19.5, 52.5)
    assert out["minimum_text"].startswith("$25")
    assert [p["name"] for p in out["performers"]] == ["Sophia Leverett", "Mia Zottolo"]
    early = page_fields(PAGE2, {"date": "2027-02-09", "start_hhmm": "19:00"}, PG)
    assert (early["price_min"], early["price_max"]) == (30.5, 63.5)


def test_54below_one_li_holds_all_prices():
    page = ('<div class="pricing"><p>9:30pm:</p><ul><li>$19.50 (includes $4.50 in fees) – $52.50 (includes $7.50 in '
            'fees) VIP Seating: $58 (includes $8 in fees) Premiums: $63.50 Prices shown are only valid online. '
            'Additional $6 in fees if purchased at the box office. $25 Food &amp; Beverage Minimum</li></ul></div>')
    out = page_fields(page, {"date": "2027-02-15", "start_hhmm": "21:30"}, PG)
    assert (out["price_min"], out["price_max"]) == (19.5, 52.5)
    assert out["minimum_text"].startswith("$25")
