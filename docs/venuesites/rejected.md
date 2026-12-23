# Rejected collectors

A collector is **rejected** when it was built and tried, and either can't meet the acceptance standard or has no
source to read, and more work on it isn't worth it now. Each entry says why and what would change that. Queue rows
move to the Done table with status `rejected <date>`. The config stays in place with `status: rejected` (never emitted).

| Venue | Collector | Date | Why | What would change it |
|---|---|---|---|---|
| Purgatory `v_a1179def54d7` (rock; genre round) | `eventbrite_org` (organizer 27975284733) | 2026-12-20 | The venue's site (purgatorybk.com, Wix) lists no events itself; its only listing link, the Eventbrite organizer, returns no events for any date (December or January–February). Its shows reach the map only through aggregators. | The organizer lists shows again, or the site gets a calendar. Re-run `collect,v_a1179def54d7`; if it has in-window rows, take it to a checker. |
| The Stephen Talkhouse `v_3843c614859c` | side draft, Tixr (`next_data`) | 2026-12-21 | Outside the five boroughs (rule G6): the venue's contact page gives 161 Main St, Amagansett, NY (Long Island). | Never, unless the map's area changes. |
| The Klein Memorial Auditorium `v_542a8f4e97c9` | side draft, custom (`date_lines`) | 2026-12-21 | Outside the five boroughs (rule G6): the venue's own site gives 910 Fairfield Ave, Bridgeport, CT. | Never, unless the map's area changes. |
| Lucky 13 Saloon `v_68d5a836fe2c` | `eventbrite_org` (organizer 115805969741), trial | 2026-12-21 | The venue's events page is flyer images with no dates or acts in text; its shows are sold through several Eventbrite organizers (its own and promoters'), and its own organizer's titles name no acts. No one source holds its calendar. | The venue posts a text calendar, or one organizer sells all its shows with acts in the titles. |
| Gottscheer Hall `v_cfbe73ff4553` | `tribe`, trial | 2026-12-21 | The events page lists no events (it points to Instagram); The Events Calendar REST API answers 404. | The site lists events again. |
| Jouvay Night Club `v_8ca0a3d67072` | none (`eventbrite_org` in the inventory) | 2026-12-21 | Its events page lists nightclub party nights with no billed acts (DJ-only, rule M5); the Eventbrite links are generic weekly party pages. | It bills live acts. |
| Gingers Bar `v_12f48b2213b7` | none (`squarespace_events` in the inventory) | 2026-12-21 | Its events page lists parties, markets and a NYE party for the window and, from 2023, karaoke, trivia, DJ nights and drag; nothing billed as live music. | It lists live-music nights. |
| Pine Box Rock Shop `v_22bcf35a5c87` | none (`inffuse` in the inventory) | 2026-12-21 | The calendar (a Boom Calendar widget, not Inffuse) lists only comedy, open-mic comedy, karaoke, trivia, games and improv through February 2027 (cloud browser, 2026-12-21). | It lists live music. |
| Desert 5 Spot `v_eb9d9a2a05fc` (genre round, DICE) | `dice_venue` | 2026-12-22 | Every January–February DICE listing is a line-dance lesson, not a music show (checker, genre-round-dice1.md). | The venue lists live music on DICE again; re-draft with a music filter. |
