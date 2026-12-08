
## Squarespace batch (Jazz Gallery, Bar LunAtico, Five Spot, Cellar Dog, Terra Blues, Bar Bayeux)
- Squarespace's default robots.txt (`User-agent: *`) disallows `?format=json`, `?format=ical`, `?view=`, `?month=` and `/api/` (the calendar block's `GetItemsByMonth`). Read the server-rendered collection page (`article.eventlist-event`: upcoming + latest past) and event pages instead (`plat/squarespace_events.py`).
- Calendar-view pages (`/calendar` at LunAtico, `/new-music` at Cellar Dog) render in JS from the disallowed API; find the collection behind them (event links show its path, e.g. `/calendar-link`). If no list page exists (LunAtico), summary blocks show only the next ~15 events: past nights of the month are kept only from earlier runs.
- Structured start/end times are often placeholders (Terra Blues 11:55 PM, Bayeux 11:00 PM); set times live in titles ("WED 8 & 9:30") or body text ("Sets at 7pm + 9pm", "TWO SETS: 9PM & 10:15PM"). Multi-night residencies (Jazz Gallery) are one item with two `event-date`s: expand per night.
- Ticket buttons can be per set and night ("7pm WED"); skip livestream/sponsorship/donation links. Resy "RESV." links are reservations, not tickets.
