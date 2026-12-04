import json
from collections import Counter

from musicmap.performerdisplay.build import case_style, choose_name, page_name, resolve_link


def test_case_style():
    assert case_style("JON McLAUGHLIN") == "upper"
    assert case_style("mallory hawk") == "lower"
    assert case_style("Into It. Over It.") == "mixed"
    assert case_style("DJ Mike") == "mixed"


def test_page_name_strips_furniture():
    t = {"turbo goth", "alexander claffy"}
    n = json.dumps([["og:title", "Turbo Goth OFFICIAL"]])
    assert page_name(n, t, "youtube")[0] == "Turbo Goth"
    n = json.dumps([["title", "Alexander Claffy's Official Website - Claffy"]])
    assert page_name(n, t, "website")[0] == "Alexander Claffy"
    # design headings alone in caps do not count
    assert page_name(json.dumps([["h1_0", "TURBO GOTH"]]), t, "website") is None


def test_choose_name_tie_uses_listings_then_profile_type():
    votes = [{"styling": "JIM JAMES", "site": "website", "url_norm": "jimjames.com", "field": "og:site_name"},
             {"styling": "Jim James", "site": "youtube", "url_norm": "youtube:user:x", "field": "og:title"}]
    assert choose_name(votes, Counter({"Jim James": 3}), "Jim James")[0] == "Jim James"
    assert choose_name(votes, Counter(), "x")[0] == "Jim James"  # streaming/YouTube before website
    votes.append({"styling": "JIM JAMES", "site": "bandcamp", "url_norm": "bandcamp:x", "field": "bandcamp:title"})
    name, conf, *_ = choose_name(votes, Counter({"Jim James": 3}), "x")
    assert (name, conf) == ("JIM JAMES", "medium")


def test_resolve_links():
    page = {"outcome": "redirected", "final_url": "https://www.example-band.com/home", "parked": False}
    r = resolve_link("website", "example-band.com", page, None, {"example band"})
    assert r["display_url"] == "https://www.example-band.com/"
    page = {"outcome": "live", "outbound": json.dumps([{"url": "https://www.youtube.com/channel/UCvY1bOFQHqdqWimu3VyhNVg"}]),
            "url": "https://www.youtube.com/user/arihoenig?sub_confirmation=1"}
    r = resolve_link("youtube", "youtube:user:arihoenig", page, None, set())
    assert r["display_url"] == "https://www.youtube.com/channel/UCvY1bOFQHqdqWimu3VyhNVg"
    assert resolve_link("bandcamp", "bandcamp:luna", None, None, set())["display_url"] == "https://luna.bandcamp.com/"
    page = {"outcome": "redirected", "final_url": "https://shop.other.com/", "parked": False}
    assert not resolve_link("website", "example-band.com", page, None, {"example band"})["ok"]
