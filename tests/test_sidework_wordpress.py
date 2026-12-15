"""Side work: WordPress venue configs load and name adapters that exist."""
from pathlib import Path

import yaml

from musicmap.venuesite import adapters as AD

CONFIGS = sorted(Path("sidework/wordpress/configs").glob("v_*.yaml"))


def test_configs_exist():
    assert CONFIGS


def test_configs_valid():
    for p in CONFIGS:
        cfg = yaml.safe_load(p.read_text())
        assert cfg["venue_id"] == p.stem
        assert cfg.get("status") == "building"
        for s in cfg["sources"]:
            AD.resolve(s["adapter"])


class _Page:
    def __init__(self, url, body):
        self.url, self.body, self.ok, self.fetched_at, self.status = url, body, True, "2026-12-15T00:00:00+00:00", 200


class _Ctx:
    """Serves fixed bodies by URL (query string ignored); get_json parses them."""
    def __init__(self, bodies):
        self.bodies = bodies

    def get(self, url, params=None, **kw):
        return _Page(url, self.bodies[url.split("?")[0]])

    def get_json(self, url, params=None, **kw):
        import json
        p = self.get(url)
        return json.loads(p.body), p


def test_wp_cards_date_from_day_cell():
    from musicmap.venuesite.plat import wp_cards
    body = ('<div class="day has"><span class="lab">Dec 5</span><ul><li><a href="/e/a/"><span class="t">A</span></a>'
            '<span class="tm">7:00pm</span></li><li><a href="/e/b/"><span class="t">B</span></a>'
            '<span class="tm">9:30pm</span></li></ul></div>')
    cfg = {"urls": ["https://x.org/cal/?month={month_name}+{year}"],
           "html": {"item": "div.has li", "title": "span.t", "time_text": ".tm", "event_url": "a",
                    "date_ancestor": "div.has", "date_in_ancestor": ".lab"}}
    items = wp_cards.collect(_Ctx({"https://x.org/cal/": body}), cfg)
    assert [(i["title"], i["date"], i["time_text"]) for i in items] == [("A", "Dec 5", "7:00pm"), ("B", "Dec 5", "9:30pm")]
    assert items[0]["event_url"] == "https://x.org/e/a/"


def test_text_lines_stops_at_past_events():
    from musicmap.venuesite.plat import text_lines
    body = ("<p><strong>DECEMBER:</strong><br><strong>Friday 12/4: </strong>Band A, Band B</p>"
            "<p><strong>Saturday 12/12:</strong> Solo 9 pm</p><p>PAST EVENTS:</p><p><strong>Friday 12/6:</strong> Old</p>")
    cfg = {"urls": ["https://y.org/"], "date_line": r"^(?:fri|sat)[a-z]*\s+(?P<m>\d+)/(?P<d>\d+)\s*:?\s*(?P<rest>.*)$",
           "stop_at": "^past events", "default_time_text": "7:30 pm"}
    items = text_lines.collect(_Ctx({"https://y.org/": body}), cfg)
    assert [(i["title"], i["date"], i["time_text"]) for i in items] == [
        ("Band A, Band B", "12/4", "7:30 pm"), ("Solo 9 pm", "12/12", "9 pm")]


def test_wp_rest_acf_fields():
    import json
    from musicmap.venuesite.plat import wp_rest
    posts = [{"id": 1, "link": "https://z.com/event/1/", "acf": {"t": {"d": "NYE with DJ"}, "s": "12/31/2026 8:00 pm"}},
             {"id": 2, "link": "https://z.com/event/2/", "acf": {"t": {"d": "No date"}, "s": ""}}]
    cfg = {"base": "https://z.com", "type": "events", "fields": {"title": "acf.t.d", "start": "acf.s"}}
    items = wp_rest.collect(_Ctx({"https://z.com/wp-json/wp/v2/events": json.dumps(posts)}), cfg)
    assert [(i["title"], i["start"], i["event_url"]) for i in items] == [("NYE with DJ", "12/31/2026 8:00 pm",
                                                                         "https://z.com/event/1/")]
