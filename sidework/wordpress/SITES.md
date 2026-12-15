# WordPress venues: per-site log (rough drafts, not vetted)

Waverly's plan (2026-12-14): a quick draft per site that gets the right information most of the time, a quick check,
then the next site. A deeper check comes later. Each entry: time spent, approach, what was hard, quick-check result.


## 1. Arthur's Tavern (v_37ed6b24d697), arthurstavern.nyc
- Time: about 40 minutes (most of it on tooling shared by the later sites: fetch helper, offline runner, workflow).
- Approach: existing `html` reader on the Elementor "Events" page (`/events/`): one `.ecs-post-loop` card per set,
  title in `h3`, "December 14, 05:00 pm" in the card's heading. No events plugin; the theme's `events` post type has
  no dates in the REST API, so the page is the only source.
- Hard parts: the site sometimes answers with a "One moment, please..." bot-check page (12 KB, a script challenge)
  instead of the calendar; 2 of the 3 live collect runs got it, the fetch helper's run got the real page. The collector
  does not work around it (repo rule G5), so on those runs it finds 0 shows and reports `no_in_window_events`. This is
  the main risk for Arthur's Tavern and needs a decision in the deeper check. The page lists today onward only, so earlier December nights drop off.
- Quick check (page fetched 2026-12-15): 45 of 45 cards became shows, titles and dates match the cards. In 2 cards the
  time shown differs from the time in the card's own link (Eri Yamamoto Duo Dec 20: 3:00 pm vs 5:00 pm; Tomohiro Mori
  Dec 25: 7:00 pm vs 5:00 pm); the collector uses the shown time. No prices (the $15 per-set minimum is not a ticket).

## 2. 54 Below (v_76e0e3ba076d), 54below.org
- Time: about 15 minutes, including a small new reader, `musicmap/venuesite/plat/wp_cards.py` (new file): the `html`
  reader's selectors plus a date taken from the card's day cell (`date_ancestor`), a date from the event link
  (`date_from_url`), and month names in calendar URLs (`{month_name}`). Later month-grid sites can reuse it.
- Approach: the month calendar `/calendar/?month=December+2026`; one list item per performance, date from the day
  cell, time from `.performance-time`. Skipped: "LIVESTREAM" rows (the online stream of a show already listed),
  "Private Event", "Closed - No Shows", and the grey days from November and January.
- Hard parts: none beyond the date being outside the card. Performers are not split out of titles yet (many titles
  are "Performer: Show Title", some are not), and prices are only on the event pages.
- Quick check (calendar fetched 2026-12-15): 55 of 55 performances in December became shows with the right date,
  time, title and event link.
