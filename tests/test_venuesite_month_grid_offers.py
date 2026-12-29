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


ROSTER = ('<div id="event"><div class="description"><p>Intro text, with a comma.</p><p>Benjamin Pawlak, piano<br>'
          'Julian Gonzalez, bassoon<br>Hava Polinsky, violin</p><p>BENJAMIN PAWLAK – Sonata for Bassoon</p></div></div>'
          '<script type="application/ld+json">{"@type":"MusicEvent","name":"Benjamin Pawlak Three Sonatas",'
          '"startDate":"%sT19:30","offers":{"@type":"Offer","name":"Tickets","price":"35","url":"https://t/6565/6566"}}'
          '</script>')


class _CtxR:
    def get(self, url):
        return _P(ROSTER % AD.WINDOW_START.isoformat())


def test_offers_roster_lines():
    cfg = {"offers": {"roster": True}}
    it = {"title": "Benjamin Pawlak Three Sonatas", "date": AD.WINDOW_START.isoformat(), "event_url": "https://e/1"}
    out = MG._offers_pass(_CtxR(), cfg, [it])[0]
    assert [(p["name"], p["role"]) for p in out["performers"]] == [
        ("Benjamin Pawlak", "headliner"), ("Julian Gonzalez", "band"), ("Hava Polinsky", "band")]
    assert out["price_min"] == 35


def test_roster_and_age_together():
    """A roster line must not overwrite the event the age text is read from (Kaufman, 2026-12-28)."""
    cfg = {"offers": {"roster": True, "age": r"for ages \d+"}}
    it = {"title": "Benjamin Pawlak Three Sonatas", "date": AD.WINDOW_START.isoformat(), "event_url": "https://e/1"}
    assert MG._offers_pass(_CtxR(), cfg, [it])[0]["performers"]
