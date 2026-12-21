from musicmap.venuesite import adapters as AD
from musicmap.venuesite.plat import month_grid as MG

PAGE = ('<script type="application/ld+json">{"@context":"https://schema.org","@type":"MusicEvent","name":"Show",'
        '"startDate":"%sT11:00","description":"BROADWAY PLAYHOUSE For ages 4-11 The songs",'
        '"offers":[{"@type":"Offer","name":"3-concert subscription","price":"70","priceCurrency":"USD",'
        '"url":"https://t.example.org/packages/fixed/465 "},{"@type":"Offer","name":"tickets","price":"25-89",'
        '"priceCurrency":"USD","url":"https://t.example.org/6410/6412"}]}</script>')


class _P:
    ok = True
    url = "https://example.org/e/1"
    fetched_at = None

    def __init__(self, body):
        self.body = body


class _Ctx:
    def get(self, url):
        return _P(PAGE % AD.WINDOW_START.isoformat())


def test_offers_skip_packages_and_ranges():
    cfg = {"offers": {"skip": "subscription|/packages/", "age": r"for ages \d+\s*[-–]\s*\d+"}}
    it = {"title": "Show", "date": AD.WINDOW_START.isoformat(), "event_url": "https://example.org/e/1"}
    out = MG._offers_pass(_Ctx(), cfg, [it])[0]
    assert (out["price_min"], out["price_max"]) == (25.0, 89.0)
    assert out["ticket_url"] == "https://t.example.org/6410/6412"
    assert out["age_text"] == "For ages 4-11"
