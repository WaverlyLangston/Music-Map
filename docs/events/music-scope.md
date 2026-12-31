# What counts as a music event (scope rules)

The one list to read, argue with and improve. Each rule has an id; the code that applies it cites the id. The rules
live in code in [`musicmap/eventscope.py`](../../musicmap/eventscope.py) (`RULES`, plus the geography and
grey-area tests), and are applied in two places:

| Where | What happens |
|---|---|
| **Collection** (`musicmap/events/schema.py`, `scope_tag()` and `build()`) | Since 2026-12-30 nothing is dropped here for what it is (rules FT1–FT9 in [rules.md](../rules.md)); only M7 and the dates decide. The "Collection" column below is history. Every listing is kept and tagged `keep` / `borderline` with `music_evidence`, `dj_evidence`, `exclusion_signals` |
| **Map fit** (`musicmap/eventdisplay/fit.py`, `score_event()`) | Every event gets a fit confidence 0–1 and a class (`fit`, `likely_fit`, `borderline`, `unlikely_fit`, `out`) from a logistic model trained on Claude's labels, then the hard rules below override it |

## The rules (version 2, 2026-12-03)

| Id | Rule | Collection | Map fit |
|---|---|---|---|
| M1 | **In:** an event whose draw is music performed live, any genre or size — open mics, jam sessions, recitals, classical included | kept | model decides; positive evidence: music-only sources, performers with music-platform links, live/band wording, genres, page typed `MusicEvent`, venue's history of music listings |
| M2 | **Out always:** karaoke, dueling pianos, trivia — even with live music | dropped | forced `out` |
| M3 | **Out:** comedy and stand-up. A comedy listing with live-band wording is at most borderline | dropped if no live-music wording | capped at 0.3 (0.6 with live wording), so never shown |
| M4 | **Out:** theatre — Broadway, plays, musicals, theatre-district venues | tagged | strong negative features (theatre-district venue list, exclusion tags, page typed `TheaterEvent`) |
| M5 | **DJs:** only vinyl or composer DJs count. Any other DJ event is out unless it also has live music (live wording, a performer with a music-platform link, or a page typed `MusicEvent`) | generic DJ without live wording dropped | forced `out` |
| M6 | **Out:** non-music listings — classes, workshops, talks, podcasts, screenings, tours, exhibitions, markets, networking, fitness | dropped when nothing points to music | negative features |
| M7 | **Five boroughs only** | dropped: ZIP/coordinates outside NYC, a non-NYC city, or DoNYC's "at X in City, Day" line | forced `out` (category "outside NYC") |
| M8 | **Grey areas are borderline** (kept, not displayed): Nutcracker/ballet, opera, Lessons & Carols / carol sings, drag or cabaret with singing, piano-bar singalongs. A jazz/band take on the Nutcracker is a concert, and a venue *named* "… Piano Bar" doesn't count | kept | `fit`/`likely_fit` lowered to `borderline` |
| M9 | **Collect broadly:** borderline listings are kept with their evidence; only clearly-out listings are dropped | — | — |
| M10 | **What the map shows:** only `fit` or `likely_fit` events (confidence ≥ 0.86) that also have a confident date, venue name, event name and performers (exceptions: rules ES10–ES12 and ES14 in [rules.md](../rules.md)) | — | `displayable` flag |

Class cut-offs (from `data/eventdisplay/review/fit_model.json`): fit ≥ 0.95, likely_fit ≥ 0.86, borderline ≥ 0.45,
unlikely_fit ≥ 0.05, otherwise out.

## Where the rules came from
| Date | Decision | Source |
|---|---|---|
| 2026-12-01 | No comedy, karaoke, Broadway, dueling pianos, plays or trivia; DJs only if vinyl or composer; any live music counts | Waverly, venue planning chat ([prompts](../venues/prompts/README.md)) |
| 2026-12-02 | Same criteria for events; "use the same vinyl and composer rule for djs as before"; five boroughs, December | Waverly, event collection planning ([prompts/README.md](prompts/README.md)) |
| 2026-12-03 | Map fit added to display: confidence that an event is "appropriate for my map"; only fit/likely fit displayed | Waverly, event display planning |
| 2026-12-12 | Drag or burlesque nights count when their own text bills a DJ or dance party (VS12) | Waverly |
| 2026-12-16 | No filter on act names; a genre as the title is enough (ES8, ES11) | Waverly |
| 2026-12-25 | VS11: an event on an accepted venue collector's calendar, with acts billed and no doubt signal (comedy, theatre, drag, DJ/party, talk, grey area, listening party), is likely_fit at any venue; the venue no longer has to score venue_music ≥ 0.5 or be a nightly-music room | Waverly (option 1) |
| 2026-12-26 | Comedy guard (CG): an act or title head seen on comedy-flagged listings, or a title naming comedy / stand-up / roast / improv / podcast / live taping / fashion show / speed dating / museum tour / book talk / in conversation, is borderline at most. FA: venue_music ≥ 0.7 with no doubt signal → likely_fit. FB: two or more independent music signals (music-only source, linked act, MusicEvent page, genre, live wording, DoNYC music), at least one of the first three, with no doubt signal → likely_fit. The guard's title words also cover book clubs, readings, lectures and sports (basketball, leagues, wrestling, boxing, tournaments, game nights). Grey areas (M8) stay borderline | Waverly (comedy guard + options A and B) |
| 2026-12-26 | DJ rule (FD, M5 exemption): a DJ night listed on Resident Advisor or with a linked DJ is likely_fit unless its title names a theme party (emo, tribute, decades, artist nights, mashups, sing-alongs, brunch, bingo, bottle/hookah/open-bar promos …) or it is at a bar-party promoter (San Antonios); an RA listing with no billed act counts only at a venue where most listings are DJ nights (venue_dj ≥ 0.5; added 2026-12-27 after an antiques fair came in). Other DJ-only listings keep the vinyl / composer / live test (M5). Comedy guard, karaoke/trivia and grey areas still apply | Waverly (recommended DJ rule) |
| 2026-12-30 | One filter stage: collection checks only New York and the dates and tags everything else; `eventdisplay/filters.py` decides (FT1–FT9) | Waverly |
| 2026-12-03 | **v2:** M2 forced out, M5 forced out, M7 also applied at collection, M8 grey areas borderline | Waverly accepted Claude's proposed defaults (playbook request) |

**Effect of v2 on the December data** (rebuild of 2026-12-03): 43 events changed class (35 DJ nights unlikely → out,
5 grey-area events fit/likely → borderline, 3 others); displayable stayed 1,332. At collection, M7 would have
dropped 236 more observations (Hoboken 82, Berlin 24, Pawling 21, Newark 19, …) and M2 19 more; that takes effect on
the next collection run (the December observations were not re-collected).

## Current counts (December 2026, out + unlikely_fit by category)
other 1,731 · DJ non-vinyl 506 · outside NYC 201 · comedy 200 · class/workshop 171 · theatre 110 · grey area 77 ·
market 67 · social/networking 66 · talk/screening 65 · musical 41 · exhibition/tour 29 · fitness 28 · karaoke 15 ·
trivia 8 · dueling pianos 1. Borderline: 1,444 (mostly "other": thin listings with weak evidence either way).

## Known weak spots (to improve)
- **Comedians, podcasts and DJs listed as music** by Songkick and Oh My Rockness ("MusicEvent" pages). Performer
  types from a performer dataset would fix most of these.
- **"Other" is too big.** Most borderline and unlikely events have no strong signal at all; a reason code per event
  ("no performers, generic title") would make review faster.
- **Grey areas by title only.** M8 reads titles; descriptions are scored inside Actions (`desc_features`) and could add
  "cabaret"/"singalong" evidence.
- **DJ evidence** relies on wording ("DJ", "b2b", "open to close") and RA listings; vinyl/composer DJs are found only
  when the text says so.
- **Outside-NYC city list** is hand-made (`NON_NYC_CITY`); coordinates catch the rest when present.

## Open questions for Waverly
- Grey areas: should any of them move firmly in (e.g. opera, Lessons & Carols with a choir) or out (drag brunch)?
- Should jazz/classical "Nutcracker" concerts stay exempt from M8 (current) or count as grey too?
- Should a comedy night with a house band ever be shown (M3 currently says no)?

## How to change a rule
1. Edit the rule text in `musicmap/eventscope.py` (`RULES`) **and** this page; add a row to "Where the rules came from".
2. Change the test it needs (`GREY_RX`, `away_from_nyc`, `scope_tag()` or `score_event()`), and add a case to
   `tests/test_events_smoke.py`.
3. `pytest tests/`, then `bash scripts/eventdisplay_all.sh` and compare `map_fit.parquet` class counts before/after
   (the snippet in [3-display/playbook.md](3-display/playbook.md) "Checking a rule change").
4. Collection-time changes take effect on the next collection run.
5. If displayable events changed materially, run a fresh map-fit audit (`python -m musicmap.eventdisplay.audit sample <k>`).
