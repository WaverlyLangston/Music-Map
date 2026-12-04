# Events 1 — Collection (December 2026 test run)

**Goal:** the largest raw set of December 2026 live-music events in the five boroughs from aggregators, listings and
ticketing platforms; one observation per event per source, every value traceable to one fetch. No dedupe, no venue
pairing. **Prompt:** [prompts/01-collection-prompt.md](prompts/01-collection-prompt.md). **Detail:** [`docs/events/METHODS.md`](../../events/METHODS.md),
[`docs/events/sources.md`](../../events/sources.md) (one row per source: URL, method, status, counts, notes),
[`docs/events/LOG.md`](../../events/LOG.md). Scope rules: [music-scope.md](music-scope.md).

## Decisions and why
| Decision | Why |
|---|---|
| Three public tables (events, performers, venues as listed) + private store keyed by the same ids | Later cross-source comparison needs each source's view kept separate; full descriptions and contacts are third-party text and personal data |
| Private store = repo `Music-Map-private` (`events/descriptions|bios|contacts`), pushed from Actions; public rows keep ≤200-char excerpt (emails/phones redacted), length and hash | Never commit sensitive text to the public repo; hash lets a later step detect description changes |
| robots.txt recorded per host, not enforced; blocks never evaded | Waverly's rule for this run |
| Probe first (`probe` step with JSON-LD / `__NEXT_DATA__` shapes and DOM skeletons) | Parsers written from the workspace without committing raw pages |
| Filters at collection: date window, five boroughs (M7: ZIP, coordinates, city name, DoNYC's "in City" line; multi-city sources need a location), scope `drop` only when clearly out (M2, M3, M5, M6) | Prompt: drop out-of-window/outside rows and log counts; keep borderline with evidence (M9) |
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

## Before a run
- **Repo secrets** (Music-Map → Settings → Secrets → Actions): `PRIVATE_DATA_TOKEN` (fine-grained token, Contents
  read/write on `Music-Map-private` only — descriptions, bios and contacts go there), `EVENTBRITE_TOKEN` (set).
  Optional, read when present: `TICKETMASTER_KEY`, `SEATGEEK_CLIENT_ID` (both pending approval in run 1),
  `BANDSINTOWN_APP_ID`, `JAMBASE_KEY`, `SONGKICK_KEY`. `keys` reports which exist (names only).
- **Private repo** `WaverlyLangston/Music-Map-private` must exist with a main branch. Without the token, private rows
  go to a 90-day Actions artifact instead.
- **Month:** the code is written for December 2026. For another month change these (search for `2026-12`,
  `December`, `DEC`):
  - `musicmap/events/schema.py` `WINDOW` (the filter every collector uses);
  - `musicmap/events/collectors.py`: `DEC` day list (DoNYC and Songkick day pages), nyc-noise month URL
    (`nyc-noise.com/2026-12`, twice), NYC Jazz Record PDF parsing (month name and page-header regex; the PDF is whichever issue the homepage links),
    The Events Calendar API window (`start_date`/`end_date`, Brooklyn Paper/amNY/Classical Voice), Dice and Eventbrite
    page filters (`st[:7] == "2026-12"`), Eventbrite API filter, SeatGeek and Ticketmaster windows;
  - `musicmap/events/summary.py` labels; `musicmap/events/probe_urls.txt` dated URLs (only if re-probing).
  - Then delete `data/events/checkpoints/` so every source starts over, and give the new run its own data folder or
    accept that rows append (every row carries `run_id`).

## Commands (full run, in order)
```bash
pip install -r requirements.txt && pytest tests/
scripts/run_events.sh "keys+probe" --wait               # secrets present? private repo reachable? probes (musicmap/events/probe_urls.txt)
# pass 1 — same-host sources never in parallel jobs; '+' chains steps in one job
scripts/run_events.sh "donyc ohmyrockness songkick resident_advisor nycjazzrecord nycnoise+clubfreetime+salsavida+allevents dice eventbrite jambase brooklynpaper_events amny_events classicalvoice" --wait
# pass 2 — ticketing pages linked from pass 1 (Eventbrite organizers, Opendate, Humanitix, Posh, Partiful, VenuePilot)
scripts/run_events.sh "eventbrite eventbrite_api opendate humanitix_events posh partiful venuepilot" --wait
scripts/run_events.sh "ticketmaster seatgeek" --wait    # only once the keys exist
scripts/run_events.sh "geocode+summary" --wait          # GeoSearch (venue stage cache reused) + sources table
scripts/events_status.sh 3                              # status of recent runs, no auth
```
Each collector checkpoints in `data/events/checkpoints/` (delete a file to start that source over), commits every
20 minutes and runs the image step (line-up text, then free OCR of flyers) on thin events at the end.
`images:<source>` backfills; `python -c "from musicmap.events import images; images.regate('<source>')"` re-applies
a changed OCR gate without re-reading images. After a parser fix, delete that source's rows before re-running
(append-only). Wall clock in run 1: ~4 h (Dice 2.3 h, DoNYC 1.5 h, Eventbrite API ~6 h job cap).

## Results (run 1, 2026-12-03)
9,230 event observations, 12,446 performer rows, 9,230 venue rows, ~4 h wall clock (Dice 2.3 h, DoNYC 1.5 h).
By type: listing 5,117, aggregator 1,456, ticketing 1,472, editorial 985, API 200 (Eventbrite API, partial at write-up).
Borough: Manhattan 5,558, Brooklyn 2,996, Queens 571, Bronx 54, Staten Island 31. Venue geocoded 78% (BIN 76%).
Dropped at collection: 3,975 outside December, 293 outside NYC / unplaceable, 50 undated, 462 clearly out of scope
(327 generic DJ nights). Headliners: 977 stated, 2,932 single performer, 2,094 inferred from order.

## Umbrella venue labels: `ticketvenue` step (added 2026-12-04)
DoNYC files every SmallsLIVE show under "Smalls Jazz Club", but the foundation runs three rooms (Smalls, Mezzrow,
Jazzcultural). Run `scripts/run_events.sh ticketvenue --wait` after collection: it fetches each smallslive.com/events
ticket page (robots honoured, ≥2 s per host) and writes `data/events/corrections/ticket_venue.parquet` (room named on
the page). December 2026: 349 pages → Smalls 103, Jazzcultural 155, Mezzrow 89, 2 dead; agrees with NYC Jazz Record,
Songkick and allevents on 285 of 287 events. The event dedupe prep, the event display build and the linking prep all
use the room instead of the umbrella label (`musicmap/events/corrections.py`). Add other umbrella labels to
`UMBRELLAS` in `musicmap/events/ticketvenue.py` when they turn up.
