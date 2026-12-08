
## Squarespace batch (Jazz Gallery, Bar LunAtico, Five Spot, Cellar Dog, Terra Blues, Bar Bayeux)
- Squarespace's default robots.txt (`User-agent: *`) disallows `?format=json`, `?format=ical`, `?view=`, `?month=` and `/api/` (the calendar block's `GetItemsByMonth`). Read the server-rendered collection page (`article.eventlist-event`: upcoming + latest past) and event pages instead (`plat/squarespace_events.py`).
- Calendar-view pages (`/calendar` at LunAtico, `/new-music` at Cellar Dog) render in JS from the disallowed API; find the collection behind them (event links show its path, e.g. `/calendar-link`). If no list page exists (LunAtico), summary blocks show only the next ~15 events: past nights of the month are kept only from earlier runs.
- Structured start/end times are often placeholders (Terra Blues 11:55 PM, Bayeux 11:00 PM); set times live in titles ("WED 8 & 9:30") or body text ("Sets at 7pm + 9pm", "TWO SETS: 9PM & 10:15PM"). Multi-night residencies (Jazz Gallery) are one item with two `event-date`s: expand per night.
- Ticket buttons can be per set and night ("7pm WED"); skip livestream/sponsorship/donation links. Resy "RESV." links are reservations, not tickets.

## Framework and main-session collectors (SmallsLIVE, Birdland, Berlin) — 2026-12-08
- The workspace can't reach venue sites: inspect in the built-in browser, fetch only from Actions, and judge by what
  Actions gets (discovery probe digests). What the browser loads can still be off limits (robots.txt).
- **Check robots.txt before using the endpoint the page calls.** SmallsLIVE's calendar JSON is under `/search/`
  (disallowed); its events sitemap lists every event page newest-show-first, which is allowed and enough.
- One collector per site, not per venue: umbrella sites map rooms to venue ids (SmallsLIVE) or keep the room field
  (Birdland Jazz Club / Theater). Count acceptance per venue id.
- The TicketWeb WordPress plugin comes in two calendar variants: `get_events_artist_calendar` (+ one `/tm-event/` run
  page per artist with every set's price, doors, age and buy link) and `get_events_for_calendar` (`calendar2`, whose
  response carries popup dialogs with all details — no detail pages). Read the action name from the page.
- A site's own start time is often "doors" only (Mercury Lounge) or absent (Village Vanguard): store what is shown, never
  infer; the display then falls back to other sources.
- Stability must compare slots (venue, room, date, start), then fields: sites rename shows and sell out tiers between
  runs, which is not parser instability. Past nights drop off between runs; compare future slots only.
- First-pass collectors failed acceptance mostly on **performers** (lineups in descriptions as "Name - Instrument"
  lines, single-name "FEATURING:" lines, "w/ A, B & C" support lines, "TBA" sidemen) and **price** ($0 Eventbrite
  minimum read as free when the page states a music charge; a description sentence taken as price). Reservation links
  (Resy) were taken as tickets. All now handled in shared code (contract v1.1) or the platform module.
- Builder and checker must be different agents; the checker writes `acceptance.csv` and notes, never code.
- Usage: each builder/checker agent re-reads the docs and costs ~300–450k tokens; batch by platform, and let the main
  session fix checker findings (cheaper than another builder).
