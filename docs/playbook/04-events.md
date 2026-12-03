# Stage 4 — Event collection (December 2026 test run)

**Goal:** the largest raw set of December 2026 live-music events in the five boroughs from aggregators, listings and
ticketing platforms; one observation per event per source, every value traceable to one fetch. No dedupe, no venue
pairing. **Prompt:** [prompts/04-events-prompt.md](prompts/04-events-prompt.md). **Detail:** `docs/events/METHODS.md`,
`docs/events/sources.md` (one row per source), `docs/events/LOG.md`.

## Decisions and why
| Decision | Why |
|---|---|
| Three public tables (events, performers, venues as listed) + private store keyed by the same ids | Later cross-source comparison needs each source's view kept separate; full descriptions and contacts are third-party text and personal data |
| Private store = repo `Music-Map-private` (`events/descriptions|bios|contacts`), pushed from Actions; public rows keep ≤200-char excerpt (emails/phones redacted), length and hash | Never commit sensitive text to the public repo; hash lets a later step detect description changes |
| robots.txt recorded per host, not enforced; blocks never evaded | Waverly's rule for this run |
| Probe first (`probe` step with JSON-LD / `__NEXT_DATA__` shapes and DOM skeletons) | Parsers written from the workspace without committing raw pages |
| Filters at collection: date window, five boroughs (multi-city sources need a location), scope `drop` only when clearly out | Prompt: drop out-of-window/outside rows and log counts; keep borderline with evidence |
| Billing roles: stated > headline field > single performer > first = headliner, last = opener | Prompt's billing rules; `role_basis` records which |
| Title splitting only for lineup-style titles, never on `&`/`and` | Band names; `name_basis = title_split` marks these rows |
| Organizer pages as the way into Eventbrite | Search returns 405; organizer and event pages are allowed page types and reachable |
| RA through its GraphQL endpoint | Pages 403, the endpoint the pages call answers without login (flagged in LOG for Waverly) |
| Geocode venue addresses with GeoSearch, reusing the venue stage's cache | BIN/BBL is the strongest key for pairing events with venues later |

## Thin observations (added after run 1)
Free fallback for events with no performers (or no time and venue): first an explicit line-up block in the listing
text, then Tesseract OCR of the event's image inside the same Actions job (`musicmap/events/images.py`; results in
`observations/image_extract/` and performer rows with `name_basis = image_ocr`; full OCR text private). It runs
automatically at the end of every collector; `images:<source>` backfills. Paid vision models are deliberately not used.

## Sources (72 with a status; full table in `docs/events/sources.md`)
- **Collected (21 done):** DoNYC (daily music listings + detail pages), Songkick (metro calendar one day at a time),
  NYC Jazz Record (December calendar PDF), Oh My Rockness (shows on every venue page), Resident Advisor (GraphQL),
  nyc-noise.com (DIY/experimental month page), Club Free Time, allevents (5 borough lists, paged), Dice (browse + ~160
  genre filters + 673 NYC venue pages → event pages), Eventbrite (673 organizer pages → event pages; plus the API with
  `EVENTBRITE_TOKEN`), JamBase, Salsavida, Brooklyn Paper and amNY (Events Calendar API), Classical Voice, Humanitix,
  Partiful/Opendate/Posh/VenuePilot pages linked from other sources.
- **Blocked (19):** Bandsintown (403; API robots-disallowed and artist-only), BrooklynVegan listings, Bachtrack, Eventbrite
  search (405), RA pages, Shotgun (429), AXS, SeeTickets/Eventim (queue page), Tixr, TicketWeb (530), Etix, Ticketleap
  (captcha), OvationTix, Mood, JazzNearYou, Night After Night and ODEA (Substack challenge), OMR shows API (401).
- **Need a key (6):** Ticketmaster, SeatGeek (approval pending), Bandsintown, JamBase, Songkick (no new keys), Edmtrain.
- **Empty / skipped:** client-rendered calendars (Hot House, WBGO, Universe, Overlook), newsletters without archives
  (Nonsense NYC), editorial sites without listings (Time Out, Village Voice, Gothamist, BKMAG, Secret NYC), free-text
  calendars not parsed this run (The Skint, New York Classical Review), Fever, Live Nation, Bushwick Daily.

## Commands
```bash
scripts/run_events.sh "keys+probe"                      # secrets present? private repo reachable? + probes
scripts/run_events.sh "donyc ohmyrockness songkick resident_advisor nycjazzrecord nycnoise+clubfreetime+salsavida+allevents dice eventbrite jambase brooklynpaper_events amny_events classicalvoice" --wait
scripts/run_events.sh "eventbrite eventbrite_api opendate humanitix_events posh partiful venuepilot" --wait   # 2nd pass: links found by pass 1
scripts/run_events.sh "ticketmaster seatgeek" --wait    # once the keys exist
scripts/run_events.sh "geocode+summary" --wait
```
Same-host collectors never run in parallel jobs; each checkpoints in `data/events/checkpoints/` (delete the file to
start a source over) and commits every 20 minutes.

## Results (run 1, 2026-12-03)
9,230 event observations, 12,446 performer rows, 9,230 venue rows, ~4 h wall clock (Dice 2.3 h, DoNYC 1.5 h).
By type: listing 5,117, aggregator 1,456, ticketing 1,472, editorial 985, API 200 (Eventbrite API, partial at write-up).
Borough: Manhattan 5,558, Brooklyn 2,996, Queens 571, Bronx 54, Staten Island 31. Venue geocoded 78% (BIN 76%).
Dropped at collection: 3,975 outside December, 293 outside NYC / unplaceable, 50 undated, 462 clearly out of scope
(327 generic DJ nights). Headliners: 977 stated, 2,932 single performer, 2,094 inferred from order.
