# Rejected collectors

A collector is **rejected** when it was built and tried, and either can't meet the acceptance standard or has no
source to read, and more work on it isn't worth it now. Each entry says why and what would change that. Queue rows
move to the Done table with status `rejected <date>`. The config stays in place with `status: rejected` (never emitted).

| Venue | Collector | Date | Why | What would change it |
|---|---|---|---|---|
| Purgatory `v_a1179def54d7` (rock; genre round) | `eventbrite_org` (organizer 27975284733) | 2026-12-20 | The venue's site (purgatorybk.com, Wix) lists no events itself; its only listing link, the Eventbrite organizer, returns no events for any date (December or January–February). Its shows reach the map only through aggregators. | The organizer lists shows again, or the site gets a calendar. Re-run `collect,v_a1179def54d7`; if it has in-window rows, take it to a checker. |
