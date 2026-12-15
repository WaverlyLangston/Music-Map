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

## 3. First Unitarian Congregational Society (v_628781ca0031), firstubrooklyn.org
- Time: about 5 minutes. Existing `ical` reader on the Events Manager feed `/events.ics`.
- The church calendar is mostly meetings, classes and services, so only titles naming music are kept, and choir
  practice is left out. v_d74dda96ac9b ("First Unitarian Church") is the same site listed a second time in the
  inventory; no second config was made.
- Quick check (live run 2026-12-15): 4 shows (Brooklyn Choir Project Dec 17, 18, 19; Noel Pointer Foundation Holiday
  Concert Dec 19 at 10:00 am, the time the feed gives). Worth a look in the deeper check: the title filter can miss
  a concert whose title names no music.

## 4. Ace Hotel Brooklyn (v_2e999167f9b4), acehotel.com
- Time: about 10 minutes. Existing `tribe` reader (The Events Calendar REST) on acehotel.com, which covers every Ace
  hotel; the config limits it to the five Brooklyn rooms by venue id.
- Quick check: 0 December shows. The unfiltered December list (242 events) has none at a Brooklyn room; its New York
  events are at Libera, 20 W 29th St, which is Ace Hotel New York in Manhattan. robots.txt disallows `/wp-json/`
  (read, not enforced; requests are logged and flagged).

## 5. St. Frances Cabrini Shrine (v_b45201d93c5f), cabrinishrinenyc.org
- Time: about 5 minutes. Existing `tribe` reader, Concert category only (id 91); the rest are masses and parish events.
- Quick check (live run): 1 show, Jazz WaHi First Night, Dec 31 at 5:00 pm.

## 6. Kvartira Books (v_b7cbd9b92112), kvartirabooks.org
- Time: about 5 minutes. Existing `ical` reader on the Eventin feed (`?etn_ical_feed=1`), music titles only (English
  and Russian words), music classes for small children left out.
- Quick check (live run): 0 shows. December has only children's music classes, which the first run kept by mistake.

## 7. Brooklyn Society for Ethical Culture (v_d2ecd9e6a7d9), bsec.org
- Time: about 15 minutes. First tried the existing `jsonld` reader on the Modern Events Calendar list page: its
  JSON-LD start times are 5 hours early (an 11:00 am class reads 06:00-05:00). Switched to the `html` reader on the
  same page's text.
- Music titles only (songs, choir, songwriter, concert and the like), rehearsals left out. The page shows about 12
  upcoming events at a time, so later December events appear as the month goes on.
- Quick check (saved page): 2 shows (Songs of Resistance Dec 13 1:30 pm, Songwriter Circle Dec 16 7:00 pm), times
  match the page.

## 8. Flairmaison Bar and Lounge (v_b71fc643f8dd), flairmaison.com
- Time: about 10 minutes. `html` reader on the theme's event cards at `/events/`.
- Weekly nights say "Every Monday" and are dropped (no date). Its JSON-LD labels local times as UTC (7:00 pm reads
  19:00+00:00), so it is not used. Comedy and the tech social are left out; the rest are DJ and party nights.
- Quick check (saved page): 2 shows (Socialite Saturday Dec 19 10:00 pm, New Year's Eve Ball Dec 31 7:00 pm), both
  match the cards.
