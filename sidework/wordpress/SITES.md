# WordPress venues: per-site log (rough drafts, not vetted)

Waverly's plan (2026-12-14): a quick draft per site that gets the right information most of the time, a quick check,
then the next site. A deeper check comes later. Each entry: time spent, approach, what was hard, quick-check result.

Summary (2026-12-15): 10 drafts in about 2 hours 15 minutes, including about 30 minutes of one-time tooling
(`fetch.py`, `local.py`). Six reuse existing readers (`html`, `ical`, `tribe`); three needed a new small reader
(`wp_cards`, `text_lines`, `wp_rest`). Per site, most of the time went to finding where the dates really are
(page text, a day cell, a feed, ACF fields) and to deciding which events count as music; the readers themselves were
quick. Two sites (BSEC, Flairmaison) publish JSON-LD with wrong time zones, so their page text is read instead.
The main risk is not the readers: Arthur's Tavern, First Unitarian and Cabrini sometimes get a bot-check page from
GitHub's runners, and those runs find 0 shows.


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
  a concert whose title names no music. The second live run (49510119185) got the bot-check page instead of the
  feed, so it found 0.

## 4. Ace Hotel Brooklyn (v_2e999167f9b4), acehotel.com
- Time: about 10 minutes. Existing `tribe` reader (The Events Calendar REST) on acehotel.com, which covers every Ace
  hotel; the config limits it to the five Brooklyn rooms by venue id.
- Quick check: 0 December shows. The unfiltered December list (242 events) has none at a Brooklyn room; its New York
  events are at Libera, 20 W 29th St, which is Ace Hotel New York in Manhattan. robots.txt disallows `/wp-json/`
  (read, not enforced; requests are logged and flagged).

## 5. St. Frances Cabrini Shrine (v_b45201d93c5f), cabrinishrinenyc.org
- Time: about 5 minutes. Existing `tribe` reader, Concert category only (id 91); the rest are masses and parish events.
- Quick check (live run): 1 show, Jazz WaHi First Night, Dec 31 at 5:00 pm. The second live run (49510119185) got the
  bot-check page from the REST API, so it found 0.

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

## 9. The Record Shop (v_1fc8ba7e8857), 360recordshop.com
- Time: about 15 minutes, including a small new reader, `musicmap/venuesite/plat/text_lines.py` (new file), for
  calendars typed as plain lines ("Friday 12/4: act, act, act").
- Approach: the home page is the calendar. Reading stops at the "PAST EVENTS" heading, because older months below it
  would otherwise get this year's date. "Shows at 7:30 unless noted" is used as the time. Acts are split at commas
  (a slash joins players in one set; "FLUTE FEST feat:" is dropped from the names).
- Quick check (saved page): 4 of 4 December shows, dates and acts match the page. No event links (the page has none).

## 10. The Gallery at Dream Downtown (v_53d7d10bdd6a), taogroup.com
- Time: about 15 minutes, including a small new reader, `musicmap/venuesite/plat/wp_rest.py` (new file), for themes
  that keep events as a REST post type with the dates in ACF fields; the venue's term (308) filters Tao Group's
  shared events list.
- Quick check (saved REST page): 1 December show, New Year's Eve with Josh Fawaz, Dec 31 8:00 pm, with its ticket
  link; the other two posts are Oct 31 2026 and Dec 27 2025. The performer is taken from "with <name>" titles only.

## Looked at, not built (each a few minutes)
| Venue | Why not |
|---|---|
| Hammerstein Ballroom (v_83efc7e0d5e6) | Shows load from a Timely calendar embed with no data in the page; needs a Timely reader (Secret Room NYC uses Timely too). Also on Ticketmaster. |
| Paramount Hudson Valley (v_4da1173755ab), The Stone Pony (v_b161cc0a6ef7), Badehaus Berlin (v_16d29bd21041), The Ainsworth (v_5cb987f31a6e) | Outside New York City (Peekskill, Asbury Park, Berlin, Hoboken). The first three have feeds an existing reader fits (Events Manager iCal, EventON JSON-LD). |
| Bronx Music Hall (v_632db850cf45) | Tickets and dates on OvationTix, not on the WordPress site. |
| Nowadays (v_f720f3353516) | Programming is on Resident Advisor. |
| St Luke & St Matthew (v_d2d038e6f566) | Calendar is in the Church Center app. |
| Seeds (v_9108599545d3) | Tockify calendar, already drafted in the Tockify side work (PR #5). |
| Broadway Comedy Club, Magnet Theater | Comedy and improv. |
| Young People's Chorus (v_568a465899ec) | A performing group; its December dates are at other places (St. Patrick's Cathedral, a garden, TV). |
| Hotel Chantelle, Antun's, Obvio | December lists only a New Year's Eve party (and a bar crawl). |
| Connect Astoria, Prime Astoria, Row House | Weekly DJ or party nights with no dated listings (Row House shows Instagram posts; its iCal file is empty). |
| Church of the Incarnation, West End Presbyterian, Coptic Diocese, Co-Cathedral of St. Joseph, The Name Christ Culture, YM&YWHA, Campos Plaza | Church or community calendars with no dated music events in December (Incarnation's page is prose; West End lists a recital series with no dates). |
| The Rabbit Books & Bar | Book events only. |
| Private-event spaces: The Bronze Owl, Casa Thirteen, Capitale, The Plaza Hotel, HK Hall, Union Square Loft, Brooklyn Botanic Garden (Patina), East End Studios, Casa CeCe, Bowtie Bar, Electric Room, Pa-Nash Catering | Rental or private-party pages, no public calendar. |
| Not a venue site | Ritmos 60 (ritmo.it is an Italian welding firm), Winnie's Bar (wineauthorities.com is a North Carolina wine shop), Saint Michael's (a church directory site), Ernest Neuman Studios, Engine Room Audio, Smash Studios, February Media, 81 Leonard Gallery, New York Kids Club, Romantic First Dance, Mad Radio, UPTOWN Magazine, Answer The Call, The Parris Foundation, Igbo Organization (no page), Ella Baker School (page not found). |
