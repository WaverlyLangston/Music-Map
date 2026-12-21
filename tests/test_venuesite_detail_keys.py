from musicmap.venuesite import adapters as AD



class _P:
    ok = True
    url = "https://example.org/e/1"
    fetched_at = "2026-12-21T00:00:00Z"
    body = ('<script type="application/ld+json">{"@type":"MusicEvent","name":"Title Here","startDate":"2027-01-12T14:00",'
            '"performer":{"@type":"Person","name":"Title Here"},"offers":{"price":"30","priceCurrency":"USD",'
            '"url":"https://t.example.org/packages/1"}}</script><a href="https://t.example.org/packages/1">pkg</a>'
            '<a href="https://t.example.org/6342/6357">Buy</a>')


class _Ctx:
    def get(self, url):
        return _P()


def test_detail_jsonld_keys_limits_fields():
    cfg = {"detail": {"fields": ["price", "ticket_url"], "jsonld_keys": ["price_min", "price_max"],
                      "html": {"ticket_url": 'a[href*="t.example.org/"]:not([href*="/packages/"])@href'}}}
    it = {"title": "Title Here", "date": AD.WINDOW_START.isoformat(), "event_url": "https://example.org/e/1", "performers": []}
    out = AD.detail_pass(_Ctx(), cfg, [it])[0]
    assert out["price_min"] == 30
    assert out["ticket_url"] == "https://t.example.org/6342/6357"
    assert not out.get("performers")
