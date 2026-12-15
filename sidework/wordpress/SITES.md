# WordPress venues: per-site log (rough drafts, not vetted)

Waverly's plan (2026-12-14): a quick draft per site that gets the right information most of the time, a quick check,
then the next site. A deeper check comes later. Each entry: time spent, approach, what was hard, quick-check result.


## 1. Arthur's Tavern (v_37ed6b24d697), arthurstavern.nyc
- Time: about 40 minutes (most of it on tooling shared by the later sites: fetch helper, offline runner, workflow).
- Approach: existing `html` reader on the Elementor "Events" page (`/events/`): one `.ecs-post-loop` card per set,
  title in `h3`, "December 14, 05:00 pm" in the card's heading. No events plugin; the theme's `events` post type has
  no dates in the REST API, so the page is the only source.
- Hard parts: the first live run got a 12 KB page with no cards (a later fetch got the full 300 KB page), cause unknown,
  worth watching in the deeper check. The page lists today onward only, so earlier December nights drop off.
- Quick check (page fetched 2026-12-15): 45 of 45 cards became shows, titles and dates match the cards. In 2 cards the
  time shown differs from the time in the card's own link (Eri Yamamoto Duo Dec 20: 3:00 pm vs 5:00 pm; Tomohiro Mori
  Dec 25: 7:00 pm vs 5:00 pm); the collector uses the shown time. No prices (the $15 per-set minimum is not a ticket).
