# Rejected collectors

A collector is **rejected** when it was built and tried, and either can't meet the acceptance standard or has no
source to read, and more work on it isn't worth it now. Each entry says why and what would change that. Queue rows
move to the Done table with status `rejected <date>`. The config stays in place with `status: rejected` (never emitted).

| Venue | Collector | Date | Why | What would change it |
|---|---|---|---|---|
| Purgatory `v_a1179def54d7` (rock; genre round) | `eventbrite_org` (organizer 27975284733) | 2026-12-20 | The venue's site (purgatorybk.com, Wix) lists no events itself; its only listing link, the Eventbrite organizer, returns no events for any date (December or January–February). Its shows reach the map only through aggregators. | The organizer lists shows again, or the site gets a calendar. Re-run `collect,v_a1179def54d7`; if it has in-window rows, take it to a checker. |
| The Stephen Talkhouse `v_3843c614859c` | side draft, Tixr (`next_data`) | 2026-12-21 | Outside the five boroughs (rule G6): the venue's contact page gives 161 Main St, Amagansett, NY (Long Island). | Never, unless the map's area changes. |
| The Klein Memorial Auditorium `v_542a8f4e97c9` | side draft, custom (`date_lines`) | 2026-12-21 | Outside the five boroughs (rule G6): the venue's own site gives 910 Fairfield Ave, Bridgeport, CT. | Never, unless the map's area changes. |
