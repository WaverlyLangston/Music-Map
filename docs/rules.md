# Rules register — how the final dataset is decided

One place that lists every rule the pipelines use to **define**, **filter**, **prioritise** and **display** data, from
collection to the app's data file. Each rule has an id. The code that applies it is named, and the stage's
`methods.md` has the full detail. When a rule changes, change the code, this page and the stage's methods together,
and add the date in the "Since" column.

Rule kinds: **D** definition · **F** filter (what is kept or dropped) · **P** priority (which value wins) · **T**
threshold · **S** display (what is shown and how).

Last full check against the code: 2026-12-18; rules added since are dated. "(Waverly)" marks a decision she made; the dated discussion is in the
[decisions log](venuesites/decisions-log.md).

## From gather to map, in short

| Step | What happens | Rules |
|---|---|---|
| 1. Gather | Event sites, ticket sellers and accepted venue websites are read for the dates in the window. Only listings outside New York or outside the dates are left out; everything else is kept, with tags. | G4–G8, M7, M9, FT1–FT4, E1–E3, VS0, VS5–VS10 |
| 2. Clean | Prices, times, lineups and titles are turned into one format. | P1, P7, E-NJR, VS6, VS12–VS14 |
| 3. Merge | Sightings of the same show become one event; early and late sets stay separate shows. A run of nights shares what is known about any one night. | ED1–ED8, ES13, ES15, ES16, ES20 |
| 4. Choose values | For each field the best-supported value wins: Waverly's facts, then the venue's own site, then ticket sellers, then other sites. Sources that disagree leave the field blank. | G1–G3, VS1–VS4, T1–T8, P2–P6, ES3–ES7, ES9, ES17, ES19 |
| 5. Is it music? | The one filter stage: listings that are not music shows are set aside by their tags, then every event gets a music score from the listings left; only `fit` and `likely_fit` go on. | FT1–FT9, M1–M10, VS11, VS12, ES8 |
| 6. Complete enough? | Date, venue, event name and performers must be confident. Four stand-ins are allowed. **Time and price may be missing.** | ES1, ES2, ES10–ES12, ES14, ES18 |
| 7. Place it | The event is matched to one venue with a confident address and pin. | L1–L6, VS3, VS8 |
| 7b. Genre | Event, then performers, then venue. Not shown yet. | GN1–GN6 |
| 8. Show it | One file holds the exact words the app shows; the map draws one night at a time. | A1–A10, MAP1–MAP9 |

## G — General (every pipeline)

| Id | Kind | Rule | Where | Since |
|---|---|---|---|---|
| G1 | P | Accuracy before coverage: a blank is better than a wrong value. Values are shown only when confident. | all stages | 2026-12-01 |
| G2 | P | Waverly's curated facts (`data/curated/*.csv`) outrank every automatic value; then a performer's own information (reserved), then the pipelines. | `musicmap/curated.py` | 2026-12-05 |
| G3 | D | Every stage keeps one row per sighting, then one row per real thing with every value and its provenance, then the best value per field. Conflicting values are kept, never deleted. | all stages | 2026-12-01 |
| G4 | F | Free sources only; honest User-Agent; ≥2 s between requests to a host (longer if the site asks, crawl-delay); blocks (403, 429, sign-ins, CAPTCHAs) are logged and never worked around; no social-media scraping; facts plus ≤200-character excerpts only; no private individuals' names or contacts. | `musicmap/fetch.py` | 2026-12-01 |
| G5 | F | The venue dataset stages obey robots.txt and use no API keys. Event stages and venue-site collectors read and record robots.txt but don't enforce it (VS5); event stages may use free API keys. | `musicmap/fetch.py`, `musicmap/events/` | 2026-12-02 |
| G6 | D | NYC = the five boroughs. | `musicmap/eventscope.py` (M7), venue geo rules | 2026-12-01 |
| G7 | D | Quality figures are Claude's self-estimates unless a person checked them. | docs | 2026-12-01 |
| G8 | D | **One window:** every pipeline collects and publishes the dates in `config/window.json` (now 2027-01-01 to 2027-02-28). Earlier months are frozen in `data/archive/<month>/`. Every run is started by a session; nothing is scheduled. | `musicmap/window.py` | 2026-12-16 |
| G9 | F | **What the app shows (Waverly):** every event we have good data for, as long as its date isn't past. Earlier months stay beside the live window until their nights pass. | `scripts/export_app_data.py` | 2026-12-16 |
| G10 | D | **No scheduled runs (Waverly):** nothing runs on a timer, except work she has asked to continue until it is resolved or when usage refreshes. | GitHub workflows | 2026-12-16 |
| G11 | D | **Who decides:** Claude's suggestions on a review list are never applied in bulk; only Waverly's own answers count. Claude may hide a single event or correct a single value in `data/curated/` with the evidence written beside it. | `data/curated/README.md` | 2026-12-17 |

## V — Venues ([docs/venues/](venues/README.md))

| Id | Kind | Rule | Where | Since |
|---|---|---|---|---|
| V1 | D | A venue is any place that hosts live music at all. Out: comedy, karaoke, Broadway, plays, dueling pianos, trivia. DJ-only places count only for vinyl or composer DJs. | `musicmap/collect/`, `music_candidate` in dedupe | 2026-12-01 |
| V2 | D | One business = one venue. Rooms are attributes. Different businesses in one building stay separate. A successor business at the same premises is a separate venue linked as successor. | `musicmap/dedupe/` | 2026-12-02 |
| V3 | F | Collect broadly and tag evidence (`music_evidence`, `dj_evidence`, `exclusion_signals`); filter later. | `musicmap/collect/` | 2026-12-01 |
| V4 | P | Dedupe link keys (source id, website, phone, email, social) are stop-listed when used at ≥3 locations, by ≥4 names or across >300 m. A key link also needs a compatible location and a related name. | `musicmap/dedupe/keys.py` | 2026-12-02 |
| V5 | P | Pair decisions: ordered rules first (cannot-link for overlapping licences at one building with unrelated names; non-match >300 m apart; match on compatible keys, same licensee and similar); then Splink p ≥0.9 with a name relation; then the calibrated classifier (match ≥0.69, non-match <0.19); Claude's judgements override the model. | `musicmap/dedupe/pairs.py`, `calibrate.py` | 2026-12-02 |
| V6 | P | Clustering unions edges strongest-first and refuses a union that crosses a cannot-link. | `musicmap/dedupe/cluster.py` | 2026-12-02 |
| V7 | P | Display value per field = the distinct value with the most support from independent sources (no double counting), confidence `(1 − e^(−k·top))·(0.45 + 0.55·top/(top+rival))`. Source trust, e.g. for names: own site 1.0 > curated listings 0.85 > MusicBrainz/Wikipedia 0.75 > OSM/Overture 0.6 > licences 0.5. | `musicmap/display/score.py` | 2026-12-03 |
| V8 | T | Show thresholds: name 0.68, address 0.70, phone 0.75, website 0.75, pin 0.70. | `data/display/review/thresholds.json` | 2026-12-03 |
| V9 | F | Privacy: a DIY "DM for address" withholds the address (borough only, no pin). Organisation-only venues whose only addresses come from registries are not shown. Person names are not shown as venue names. | `musicmap/display/` | 2026-12-03 |
| V10 | D | Core venue = open music candidate with a confident name, address and pin. | `musicmap/core.py` | 2026-12-05 |
| VC1 | F | A shown name, address (with its pin), phone or website stays when a rebuild shows nothing or something it trusts less. A value the rebuild trusts at least as much replaces it. | `musicmap/display/carry.py` | 2026-12-28 |
| VC2 | F | A venue whose name and address were shown before stays a music venue and stays in the display table. | `musicmap/display/carry.py` | 2026-12-28 |
| VC3 | F | A venue with upcoming shows is open: its accepted reader lists some, or two or more listing sites do. | `musicmap/display/carry.py` | 2026-12-28 |
| VC4 | F | The word "closed" on a page or in an article does not close a venue by itself; lapsed licences and "permanently closed" records do. Changes under VC1-VC4 are listed in `data/display/review/carried.csv`. | `musicmap/display/carry.py` | 2026-12-28 |

## E — Events ([docs/events/](events/README.md))

### Filter stage (one place, since 2026-12-30)

| Id | Kind | Rule | Where | Since |
|---|---|---|---|---|
| FT1 | F | **All filtering happens at one stage (Waverly).** Collection leaves out only listings outside New York (M7), outside the dates, or with no date. Everything else is kept and tagged: the rule, the word, and whether it stands in the title, the category or the description. City permits and Parks events are still asked for by music word, as part of the request to that source. | `events/schema.py` `build()`, `eventscope.py` `text_tags()`, `eventdisplay/filters.py` | 2026-12-30 |
| FT2 | F | A listing whose place is unknown is kept, tagged `location_unknown`. It reaches the map only if matching joins it to a placed listing, or linking finds its venue with two independent signals (L2). | `events/schema.py`, `linking/match.py` | 2026-12-30 |
| FT3 | F | A venue reader's own music rules (`exclude_title_all`, `include_title`, `include_category`, `exclude_genres`, DICE tags …) tag the listing; the filter stage sets it aside. Rules about place (`include_room`, `exclude_title_place`) and rows that are no show ("closed", passes) still leave the row out. Counts, alarms and acceptance checks are about untagged rows. | `venuesite/collect.py` `place_and_tag()`, `venuesite/tagging.py` | 2026-12-30 |
| FT4 | F | Eventbrite's own category, subcategory and tags are read for every Eventbrite listing. Filed as comedy, theatre or dance (not "DJ/Dance", "Musical" or "Opera"): out, when no other site lists the show; beside other sites it is evidence only. A venue-reader listing whose own text shows no music loses VS11's trust. | `events/eventbrite_tags.py`, `filters.py` | 2026-12-30 |
| FT5 | F | Karaoke, trivia, dueling pianos (M2): out when the venue's own title, or at least half of the listings, say so in the title or category. In a description only, the show is not ruled out by it. | `filters.py` `decide()` | 2026-12-30 |
| FT6 | F | A listing titled or filed as comedy, with no live-music word, is set aside; the show is judged on the rest. A listing with no live-music word that only mentions comedy or a DJ is set aside when other listings describe the show; alone, it is judged by the usual rules (M5, DJ rule). | `filters.py` | 2026-12-30 |
| FT7 | F | A word that stands only in the description of a plainly musical show does not count ("CBS Hit Comedy" in a singer's biography): acts are billed, the text names an instrument, ensemble or genre, the room is at least 70% music or the show is on a music calendar without comedians, and nothing calls the act a comedian. "Plays" is not a theatre word, "Jazz Improv" not a comedy word. | `eventdisplay/fit.py` `mentions()` | 2026-12-30 |
| FT8 | F | For CG1, comedy in a description counts only beside words like "comedian", or when the text has no music word. | `fit.py` `comedy_names()` | 2026-12-30 |
| FT9 | F | New Year or "Countdown" wording is no doubt at a room that is at least 90% music with acts billed (Smoke's Coltrane festival). | `fit.py` `features()` | 2026-12-30 |
| FT10 | F | A listing set aside as not music lends the show no name, act, time or price. A venue reader's explicit rule (title, genre, category, presenter) takes the whole show off, also when Songkick or another site lists it (comedians at Gramercy Theatre, a fashion week at Webster Hall). Weaker signs (not on the reader's music list, DICE tags, a word in the text) take only that listing out, and the show then gets no benefit of the doubt (FA, FB, VS11). Online copies ("LIVESTREAM") are no event in a place. | `filters.py` `decide()`, `lends_nothing()`; `build.py` | 2026-12-31 |
| FT11 | F | For the DJ rule, a DJ's page on DoNYC is no music link (DoNYC makes one for every name): it takes Resident Advisor, Songkick, Bandcamp, SoundCloud, Spotify and the like, or a ticket on sale for the night. A bar's resident "DJ Awesome" therefore stays out. | `fit.py` `features()` | 2026-12-31 |

Record: `data/eventdisplay/filter_log.parquet` (every listing's tags and verdict) and `filter_report.csv` (per rule and source: listings tagged, set aside,
dropped before 2026-12-30, and shows that reached the map); `python -m musicmap.eventdisplay.filters` prints it.

### Collection

| Id | Kind | Rule | Where | Since |
|---|---|---|---|---|
| M1–M10 | D/F | **What counts as a music event**: live music of any genre or size is in (M1); karaoke, dueling pianos and trivia are always out (M2); comedy is out (M3); theatre is out (M4); DJs count only if vinyl or composer DJs, or with live music (M5); classes, talks, screenings and markets are out (M6); five boroughs only (M7); grey areas such as Nutcracker, opera and carol sings are borderline, kept but not shown (M8); collect broadly (M9); the map shows `fit` (≥0.95) and `likely_fit` (≥0.86) events with a confident date, venue name, event name and performers (M10). M10's exceptions are ES10–ES12. Open mics and jam sessions count as music (M1). The full table is in [events/music-scope.md](events/music-scope.md). | `musicmap/eventscope.py` | v2 2026-12-03 |
| CG1 | F | An act counts as a comedian only when most of the listings that name it are comedy; one mention of improv or comedy in a musician's listing does not hold back their other shows. | `eventdisplay/fit.py comedy_names()` | 2026-12-28 |
| CG3 | F | The word "comedy" in a musician's biography does not hold the show back when the room is at least 90% music, a music-only source lists the act too, and no title, category or excerpt calls the act a comedian (Marilyn Maye, "great music, great theater, and great comedy"). | `eventdisplay/fit.py comedy_only_in_bio()` | 2026-12-30 |
| E1 | F | Aggregators, ticketing platforms, editorial calendars, government permit data and, since 2026-12-08, accepted venue websites (VS0). Each source's records are kept separately. | `musicmap/events/collectors.py` | 2026-12-02 |
| E2 | D | Ticket sellers ("selling platforms"): Dice, Eventbrite (site and API), Resident Advisor, Humanitix, Partiful and TicketWeb event pages (`ticketweb_events`), plus any fetched page whose host is a primary seller (Ticketmaster, AXS, SeeTickets, Etix, Tixr, KYD, VenuePilot …). | `musicmap/eventdisplay/common.py` `SELLERS`, `linkinfo.py` `tier()` | 2026-12-04; TicketWeb 2026-12-07 |
| E3 | F | TicketWeb's search and venue pages block us (HTTP 530), so TicketWeb is collected by opening every TicketWeb event link that other sources give (the same as Opendate, Posh, Partiful, VenuePilot and Humanitix pages). Page-title boilerplate ("Tickets for X \| TicketWeb - Venue …") is stripped from the name. | `collectors.py` `PLATFORM_PAGES` | 2026-12-07 |
| E-NJR1 | D | NYC Jazz Record calendar (monthly PDF): acts separated by **semicolons** are separate performances, each its own event, with all performers equal. Times pair with acts in order: the first act gets the first time, the second act the second time. If the counts don't match, the first act gets the first time and the others none. If there is one time, only the first act gets it. | `collectors.py` `njr_items()` | 2026-12-07 |
| E-NJR2 | D | One act with several times that night is one event with several sets. All set times are kept (`extras.set_times`), the start is the first set, and a first set after midnight is on the next calendar day. | `njr_items()`, `njr_times()` | 2026-12-07 |
| E-NJR3 | D | A name in quotes before a colon is the event name; the comma-separated names after it are the performers (also "A with B, C"), with no headliner (`role = performer`, `stated_equal`). A "with" right after the quoted name only joins the names and is dropped (`"Christmas" with Jane Monheit` → Jane Monheit; 2026-12-23). | `njr_items()`, `schema.assign_roles()` | 2026-12-07 |
| P1 | D | Price text becomes numbers at collection: "$45-55" is the range 45–55 (inclusive); "$15+" is a minimum; "Free", "No cover" and "$0" are free; adv/door prices are kept. A source's numeric price fields win over its text. Resident Advisor's "0" means not set. Stored observations were backfilled. DoNYC event pages: the "Tickets:" heading is the price; a note in brackets ("children under 12 free") is kept aside, not read as a free tier. | `musicmap/events/price.py` `parse()`, `fill()`; `schema.build()` | 2026-12-20 |
| P7 | D | A letter O typed for a zero in a dollar amount is a zero ("$2O" is $20). | `price.py` `parse()` | 2026-12-18 |

### Dedupe ([2-dedupe/methods.md](events/2-dedupe/methods.md))

| Id | Kind | Rule | Where | Since |
|---|---|---|---|---|
| ED1 | D | One performance at one place at one time is one event. Early and late sets that a source lists separately are sibling events (`same_night_group`). Festivals and series are parents of their performances. | `musicmap/eventdedupe/` | 2026-12-03 |
| ED2 | P | Hard constraints beat scores: one act can't be at two venues at once, and one ticket platform doesn't give one show two ids. Exact ticket links are the strongest identity evidence; a shared performer or venue link plus a name match is strong. | `eventdedupe/pairs.py` `decide()` | 2026-12-03 |
| ED3 | D | Same-source listings with different ids but the exact same title, start and venue are one event, flagged `same_source_double_listing` for review. | `pairs.py` | 2026-12-03 |
| ED4 | T | Classifier: the two cut-offs are recalibrated at every rebuild from Claude's labelled pairs, aiming for 95% correct matches (last rebuild: match ≥0.75, non-match <0.11). Model matches also need their own identity evidence (title, act or link); venue + night alone never links. Authority: Claude > rules > model. | `eventdedupe/calibrate.py` | 2026-12-04 |
| ED6 | D | Event ids are kept across runs: a cluster whose members were already filed under an event id (`registry.parquet`) keeps the id most of them had; only new events get a new id (`e_` + hash of the earliest founding sighting). Claude's pair labels are kept by observation id in `review/claude_pair_labels.parquet`. | `eventdedupe/cluster.py`, `review.py` `labels()` | 2026-12-07 |
| ED5 | D | After-midnight starts belong to the previous night: before 5 am when events are merged, before 6 am in the app's file and on the map. No show has started between 5 and 6 am so far. An exact 00:00 is date-only. | `eventdedupe/prep.py`, `eventdisplay/linkinfo.py` `night_of` | 2026-12-03 |
| ED7 | D | An instrument is not an identity: two guitarists on one bill are two people. | `eventdedupe/prep.py` | 2026-12-18 |
| ED8 | D | **A run of nights, duplicates:** when two sites' listings of a show were joined with confidence on one night, the same two listings (same venue, same titles) are joined on the run's other nights, if the starts are equal or one is missing. Pairs a rule has separated stay apart. | `eventdedupe/cluster.py` `run_twins()` | 2026-12-20 (Waverly) |
| ED9 | D | **Dates must agree for a match (Waverly):** listings that name different nights are never one event, even with a shared link. Both sides are flagged and stay off the map unless a ticket page confirms the date. When one source lists both nights it is a run of two shows, not a disagreement. | `eventdedupe/cluster.py`, `merge.py`; `eventdisplay/build.py choose_date()` | 2026-12-28 |
| ED9b | F | A show only Songkick lists, at 2-7 am, has no confirmed date. | `eventdisplay/build.py choose_date()` | 2026-12-28 |
| ED10 | D | **Link check before matching (Waverly):** each listing is live, dead or unchecked (LS1–LS3, [link-rules.md](events/link-rules.md)); only live and unchecked listings count as support. Unchecked is unknown, not dead. | `eventdisplay/linkstate.py`, `eventdedupe/prep.py` | 2026-12-28 |

### Display ([3-display/methods.md](events/3-display/methods.md))

| Id | Kind | Rule | Where | Since |
|---|---|---|---|---|
| ES1 | F | An event is displayable only when its date, venue name, event name and performers are all shown with confidence and its map-fit class is `fit` or `likely_fit`; ES10–ES12 and ES14 are the only exceptions. A missing start time, price or link does not hold an event back (ES10 and ES11 ask for more). Unconfirmed dates are never shown (no "TBA"). | `eventdisplay/build.py` | 2026-12-03 |
| ES2 | T | Show thresholds: name 0.70, performers 0.70 (each performer 0.60), date 0.90, start 0.95, doors 0.95, end 0.97, venue name 0.72, ticket/info link 0.70, price 0.85, age 0.80, status 0.80. | `data/eventdisplay/review/thresholds.json` | 2026-12-04 |
| ES3 | P | Date: the selling page confirms → shown; ≥2 sources agree with none disagreeing → shown; one reliable source → shown; any disagreement → not shown and the event is not displayable. | `build.py` `choose_date()` | 2026-12-03 |
| T1 | P | **Start time, step 1:** a ticket seller's time (E2) is used. Its own fetched page and its listing are the same seller. On DICE the listed start is the doors time: the collector takes the earliest set time in the event's Lineup block (within 4 h after it) as the start and keeps the old start as doors. | `build.py` `_start_rule()` | 2026-12-20 |
| T2 | P | **Step 2:** with no seller time, a time that two or more independent sources give (a listing site and its own event page count once) and no source contradicts. | `_start_rule()`, `independent_sources()` | 2026-12-07 |
| T3 | P | **Step 3:** with no seller time, a time only one source gives and no source contradicts. | `_start_rule()` | 2026-12-07 |
| T4 | F | **Disagreement:** if sellers disagree with each other, or (with no seller) sources give different clock times, no time is shown and the event goes on the review list `data/eventdisplay/review/time_price_conflicts.csv` (`time_conflict = true`). Different clock times count as a disagreement even when close (e.g. 7:00 vs 7:30, often doors vs show). The later sets of a jazz-calendar act (E-NJR2) are not a disagreement. | `_start_rule()`, `build.py` main | 2026-12-07 |
| T5 | F | A start between 6 and 10:59 am from a non-seller is usually a date-only placeholder: its confidence is ×0.9, so it is not shown. | `_start_rule()` | 2026-12-03 |
| T6 | D | Twins that are the same time are merged before comparing: an AM/PM twin 12 h apart goes to the evening value, and a UTC twin (+5 h, or +4 h in summer, landing before 6 am) goes to the New York value. Songkick 03:30/06:00/09:00/12:00 and exact 00:00 are date-only. | `build.py` `choose_clock()` | AM/PM 2026-12-03; UTC 2026-12-07 |
| T7 | S | Several sets: the start is the first set, and `times_text` lists all of them ("7, 8:45 & 10:15 pm"). | `build.py` `fmt_times()` | 2026-12-07 |
| T8 | P | Doors and end times keep the earlier rule: the seller wins, otherwise trust-weighted support with a penalty for conflicts over 30 min. Doors later than the start, or more than 4 h before it, are treated as placeholders. | `choose_clock()` | 2026-12-03 |
| P2 | P | **Price, same order as start times:** the ticket sellers' prices first; otherwise the other sources' prices when they all agree (two or more = `agree`, one = `single`). | `build.py` `_price_rule()` | 2026-12-07 |
| P3 | D | Two prices agree when they are equal within $1, or when one is a range that includes the other (inclusive); the range is shown. One seller whose listing and own page differ (fees, price tiers) shows the span of its prices. | `price.covers()`, `_merge_prices()` | 2026-12-07 |
| P4 | S | **Free:** a listing that says free shows "Free" ("Free w/ RSVP" on RSVP platforms), even when only one source says so. A seller's price beats an aggregator's "free". | `_price_rule()` | 2026-12-07 |
| P5 | F | **Price disagreement** (sellers disagree with each other, or non-seller prices that don't agree under P3): no price is shown and the event goes on the review list. "Free" next to another source's price is shown as Free and listed for review. | `_price_rule()`, `build.py` main | 2026-12-07 |
| P6 | S | Price display: "$15", "$15–20", "$15+", "$15 adv / $20 door", "Free". | `price.display()` | 2026-12-07 |
| ES4 | P | Ticket link: primary sellers 1.0 > venue box office 0.8–0.9 > aggregator 0.4 > resale 0.25, × page alive × same event. Info link: venue's own site > seller > other > aggregator. An Eventbrite API record's own event address that no link check has opened yet counts as live and the same event (the API returned it for this event); a check that found it dead or another event still wins. | `build.py` `choose_links()` | 2026-12-20 |
| ES4b | P | **On since refresh-2026-12-28 (Waverly reviews before it goes live; `config/link_rules.json`):** link rules LK1–LK5 — white-label Eventim rewrite, no search/calendar-file/widget/festival-wide pages, soft-404 pages count as dead, and links that work come first ([link-rules.md](events/link-rules.md)). | `linkinfo.py`, `build.py` `choose_links()` | 2026-12-27 |
| ES5 | P | Event name: title variants are cleaned and grouped; the group with the most trusted support wins and its shortest variant is shown. Generic or venue-only titles ×0.45. No constructed names, except the lineup under ES10. | `build.py` `choose_name()` | 2026-12-03 |
| ES6 | P | Performers: performer keys from dedupe, support from distinct sources plus a link bonus; image-OCR-only names are weak unless corroborated; order follows the titles, then billing. | `build.py` `choose_performers()` | 2026-12-03 |
| ES7 | S | Status is shown only when atypical (sold out, cancelled, postponed, low tickets), with the date seen. No source description text is shown. | `build.py` | 2026-12-03 |
| ES8 | S | **No filter on act names.** An event read and ruled out by hand is listed in `config/ruled_out_events.csv` and that decision covers only its own date. Every event kept off the map is recorded with its titles, tags, matched wording and reason in `data/events/ruled_out/<window>.csv`; nothing reads that record yet (it is there to inform later filters). | `eventdisplay/fit.py` `ruled_out`, `eventdisplay/ruled_out.py` | 2026-12-16 |
| ES9 | P | **A weak wording never hides a listed act.** When one source's title scrap or a flyer reading contains an act that a source lists as a performer (or that two independent sources name), the act is kept and the scrap dropped ("Veronica Swift: Love Inside Out" → Veronica Swift). A piece of one title or a flyer reading can't replace anything. When the venue's own site gives the lineup, a piece of another site's title that contains none of its names is dropped ("Salsa Meets Jazz", "Fat Tuesday"). The person a memorial concert is for, and a piece named in quotes after the act, are not performers. | `build.py` `drop_title_scraps()`, `not_playing()` | 2026-12-16 |
| ES10 | F | **No confident event name (Waverly):** the event is let through when date, start, venue and performers are all confident (a missing price holds nothing back since 2026-12-17, as long as there is an event or ticket link), and the lineup is seen repeatedly: the first act and at least half of all acts come from two or more independent sources. The performers are then the name (`name_basis = performers`). Not for club nights of DJs (M5). The venue's address and pin must be confident too (L1). | `build.py` `let_through()` | 2026-12-16 |
| ES11 | F | **Genre as the title (Waverly):** when an event still has no confident name or no confident performer after the rules above, and date, start and venue are confident and there is a price or a link, it is let through if its title is nothing but genre words (`config/genres.csv`) and fillers ("Surf Rock Show!", "Citypop & Y2K J-Pop"). Words that are also ordinary English ("house", "metal") need a music word beside them. Genre words, and lists of composers (`config/composers.csv`, "Elgar & Britten"), are never shown as performers. | `title_rules.py` `genre_reading()`, `not_an_act()` | 2026-12-16 |
| ES12 | F | **Act only in the title (Waverly):** events confident in everything but performers are read for an act in the title (venue name, "X presents", series names, "live", "album release" and similar removed). Only an act found in our performer records (confirmed, or at least "very likely" in the link ledger, F3), by its own name or as the leader of a named group, goes through. Then ES11. What is left goes to `data/eventdisplay/review/title_review.csv` for a person; answers go in `data/curated/title_acts.csv`: `act` (these names are the performers; wins over any reading), `name` (the title is fine without performers), `genre`, or `hold`. | `title_rules.py` `title_acts()`, `match_known()`, `answers()` | 2026-12-16 |
| ES12b | F | **Strict title reading (Waverly 2026-12-20):** when ES12 finds no known act and nothing else names the performers, the title still stands in for them if the reading is one we can trust: exactly one act, no event words in it ("show", "tour", "presents", "celebration", a number…), not a kind of event or program, and either a band word ("Trio", "Quartet", "Band", "Orchestra", "Ensemble"…) in a title with no colon, dash or bar, or another source lists that exact name as a performer at a different event. Measured on the title review sheet and on other events at the same venues: 100 readings, none wrong (`sidework/fixcheck/confidence.py` on branch fixcheck). `performers_basis = strict title reading`. | `title_rules.py` `strict_title_act()`, `billed_index()`; `build.py` `let_through()` | 2026-12-20 |
| ES13 | D | **Group size is information (Waverly):** a "Trio" and a "Quartet" of the same leader are different billings. At different times both are kept. At the same room and start they can't both be right: the venue's own site decides and the other listing is recorded in `data/eventdisplay/review/group_size_conflicts.csv`. An event let in by ES10–ES12 is held as a duplicate only when venue, night, **start** and leader all match a show already there. | `title_rules.py` `group_sizes()`, `hold_duplicates()` | 2026-12-16 |
| ES14 | F | **Two sets of one show stand together:** when an accepted venue's own site lists the same title twice in a night and one set is on the map, the other set is too, with the same performers. | `title_rules.py` `other_sets()` | 2026-12-17 |
| ES15 | D | **What a run is:** one show at one venue on several nights, found when one page is given for each of the nights, or when the same title plays there with at most 3 days between nights. The same title further apart (a weekly residency) is not a run. A page given for three or more different shows is a calendar, not a show's page. | `eventdisplay/runs.py` `groups()` | 2026-12-20 (Waverly) |
| ES16 | P | **Confidence about one night counts for all nights of the run.** Name, performers and venue are carried from a confident night to a night that says the same or nothing (confidence at most 0.9). Start, doors, price and age are carried only when two or more confident nights agree and none differs. Performers also need the shared page, or the act's name in the title. Never carried: the date (a source must list that night) and sold out. A night that says something different keeps its own value. A night let in this way gives way to any other listing of the act there that night. Every carried value is logged in `data/eventdisplay/review/run_carried.csv`. | `runs.py` `carry()` | 2026-12-20 (Waverly) |
| ES17 | P | **Links for each night:** a page counts as this night's link when the venue's own calendar, or the ticket seller's own listing, gives it for this night, even if our checker could not open it or read a date on it; and when it is the run's page and was confirmed for another night. Never when the page is gone, shows another event, or is the homepage or a calendar. A seller address for a single performance that is given for several nights is not used; the run's event page is. | `build.py` `choose_links()`, `runs.py` `Pages` | 2026-12-20 (Waverly) |
| ES18 | F | Open mics, open jams and recitals stay: whoever plays is usually not announced, so a confident title, venue and date, with a price or link, are enough. | `build.py` `let_through()` | 2026-12-20 (Waverly) |
| ES19 | D | **Where a status came from is kept:** one row for every sighting behind sold out, cancelled, postponed or rescheduled, with the source, its exact wording, the page and the date seen, and also any ticket page that showed a normal sale. Rows are added to, not replaced. Correct a flag with a `status` row in `data/curated/events.csv`. | `data/eventdisplay/status_evidence.csv` | 2026-12-20 (Waverly) |
| ES20 | F | The same show twice in one slot (same venue, night and start, and the same title or leader) is shown once; the listing with more sources stays. | `title_rules.py` `hold_duplicates()` | 2026-12-20 |

## GN — Genre (built 2026-12-20, not shown in the app until Waverly has compared a sample)

| Id | Kind | Rule | Where | Since |
|---|---|---|---|---|
| GN1 | P | **Order:** the event's own words, then its performers, then the venue's usual music, else no genre. The level used is stored with the genre. | `musicmap/genre.py` `assign()` | 2026-12-20 (Waverly) |
| GN2 | P | **Event level, in order:** venue page title, venue page description, genre tag given by a listing site, listing title, listing description. When listings of the same rank name different genres with no majority, the next rank is asked. | `event_level()` | 2026-12-20 |
| GN3 | D | Genre words come from `config/genres.csv` (492 genres in 17 families); listing tags are translated in `config/genre_tags.csv`. Everyday words ("house", "soul") count only beside a music word or a clear genre. Genre words in the names of places and organisations ("Jazz Gallery") don't count. Text naming four or more families settles nothing. Only the words are stored, never the text. | `read_terms()`, `settle()` | 2026-12-20 |
| GN4 | D | **Performer level:** every listing that ties a genre to a performer is one row with its own id (performer name + link + listing). Songkick's first genre for the act counts, and the genre of a show the act headlined. A genre is used when at least 60% of sightings agree and there are two, or one with the performer's link known. Headliner first, then the second name. Confidence grows as elsewhere: single, probable, very likely, highly certain, vetted. | `data/genre/performer_sightings.parquet`, `performer_genres.csv` | 2026-12-20 (Waverly) |
| GN5 | T | **Venue level, broad families only:** one family covers 60% of at least five shows with a known genre, or two families together cover 75%; needs three different titles. Otherwise "jazz" or "blues" in the venue's name. Otherwise none. Kept with the venue in `data/core/venues.parquet`. | `data/genre/venue_genres.csv` | 2026-12-20 (Waverly) |
| GN6 | P | Waverly's answers in `data/curated/genres.csv` (event, performer or venue) outrank all of it. | `curated()` | 2026-12-20 |

## F — Performers ([docs/performers/](performers/README.md))

| Id | Kind | Rule | Where | Since |
|---|---|---|---|---|
| F1 | D | Identity = name plus the performer's own website or streaming links, matched exactly. Labels, agents and members are not used. Platform artist pages and MusicBrainz ids are supporting evidence only. | `musicmap/performers/` | 2026-12-03 |
| F2 | D | Confirmed = strict link match (reciprocity or two source families) + name on the page + one performance at a displayable event + no conflicts + Claude's review. | `performers/gate.py`, `build.py` | 2026-12-03 |
| F3 | T | Confidence from independent sightings of the same name with the same link: 2 probable, 3 very likely, 4+ highly certain. Repeat listings don't count. | `performers/ledger.py` | 2026-12-04 |
| F4 | D | One `performer_id` for life; variants ("X", "X Trio") stay separate. | `ledger.py` | 2026-12-04 |
| F5 | S | Display only confirmed and highly-certain performers: the name as the performer styles it on their own media, exactly one link per site (two different links → blank and flagged), no Instagram or ticketing links for now. | `musicmap/performerdisplay/` | 2026-12-04 |
| F6 | P | Performer data changes event listings only where the match is certain and the information is better. | linking, export | 2026-12-04 |

## VS — Venue sites ([docs/venuesites/](venuesites/README.md))

| Id | Kind | Rule | Where | Since |
|---|---|---|---|---|
| VS0 | F | Only collectors whose config says `status: accepted` (checked against the live site by an agent that did not build the collector: at least 98% of shows found, every checked field correct on the shows checked, the same result in two runs; each venue on its own, never pooled. Venues accepted before 2026-12-16 passed at 97% per field) are emitted to the event pipeline, as source `venue_site` (source type `venue`), latest run only, in-window rows only. Sidemen (`band` role) stay in extras, not acts. | `musicmap/venuesite/emit.py` | 2026-12-08 |
| VS1 | P | **Start time, step 0:** a venue-site time beats sellers and every other source (curated facts still win). Other times on the same event are noted in the reason ("venue site overrides …"). | `eventdisplay/build.py` `_start_rule()` | 2026-12-08 |
| VS2 | P | **Price, step 0:** a venue-site price beats sellers and aggregators; a disagreement is flagged, not hidden. Titles, names, performer order and age use trust 3.0 for `venue_site` (above any sum of other sources). | `_price_rule()`, `common.py` `TRUST` | 2026-12-08 |
| VS3 | P | **Linking:** a venue-site observation carries our venue id as key `vs:<venue_id>`; it counts as a highly certain platform id. Umbrella sites (SmallsLIVE, Birdland) map each room to its venue id or keep the room field. When an accepted venue site names the venue, another venue named only by a listing site is not a rival, and a listing site's other name at the same address is not a disagreement (2026-12-16; it had kept 50 Dizzy's shows off the map). | `linking/prep.py`, `linking/match.py` | 2026-12-08 |
| VS4 | P | **Venue site authoritative on price** (config `site_price_authoritative: true`; SmallsLIVE: Smalls, Mezzrow, Jazzcultural): when the venue's own page shows no price, no price is shown — other sources' prices are ignored. The only exception is the price on the page the venue links to for buying that event's tickets (its TicketWeb event page, via the ticket-link fetch or a seller observation of that same URL). Kept as is (Waverly 2026-12-12): no price shown when neither page has one. Planned: once venue-site checks run regularly, fetch the linked TicketWeb pages in small checkpointed slices across runs (TicketWeb returned 403 after ~30 pages in one run; blocks are never worked around). | `eventdisplay/build.py` `choose_price()` | 2026-12-11 |
| VS5 | F | **robots.txt** is read but not enforced for venue-site fetches; each disallowed request is logged and flagged `robots_disallowed` on the observations it fed (count in `docs/venuesites/blocked-sites.md`). Crawl-delay is honoured; 403/429, sign-ins, CAPTCHAs and bot walls stay off limits. | `musicmap/fetch.py`, `venuesite/adapters.py Ctx` | 2026-12-11 |
| VS6 | F | **Titles:** `title_raw` keeps the published title; the event name is the clean name. Performers may be split out of a title only with a per-venue pattern in config (`title_performers`) verified by the checker. `event_type` only from the site's own words. Check-only second sources are never emitted. | `venuesite/extract.py`, `emit.py` | 2026-12-11 |
| VS7 | F | **Dates from a venue site:** an accepted venue site alone confirms an event's date (confidence 0.97, as one seller or aggregator), so venue-only shows are displayable. | `eventdisplay/build.py choose_date` | 2026-12-11 |
| VS8 | F | **Superseded listings:** at a venue with an accepted venue site, a map event that no venue-site observation backs and that sits on the same date and start as a venue-site event is left off the map (`data/linking/review/superseded_by_venue_site.csv`). | `linking/outputs.py` | 2026-12-11 |
| VS9 | F | **Past nights stay:** sites drop nights once they pass, so emit keeps nights before the latest run's date from earlier runs under the same config. | `venuesite/emit.py` `latest_run()` | 2026-12-15 |
| VS10 | F | **Side collectors** (`sidework/`, not vetted) write to `data/venuesites/side/` and are never emitted until they pass acceptance and their config moves to `config/venuesites/`. | `venuesite/collect.py` `use_side()` | 2026-12-16 |
| VS11 | F | **Map fit at accepted venues:** a show on an accepted venue's own music calendar counts as `likely_fit` when the room mostly hosts music (at least half its listings also appear in curated music sources, this window and earlier ones, or it is on the list of nightly music rooms in `venuesite/rank.py`), acts are billed, and nothing suggests comedy, theatre, drag, DJ-only, a talk or a grey area. (The word "theatre" in a musician's biography is no doubt at a room where at least 90% of listings are music, 2026-12-18.) Needed because curated sources list a new month weeks after the venues do. | `eventdisplay/fit.py`, `eventdisplay/venue_history.py` | 2026-12-16 |
| VS11b | F | The share of a room's listings that are music leaves out shows listed only by the venue itself or by its ticket page (TicketWeb), since neither says anything about curated music sources. | `eventdisplay/venue_history.py` | 2026-12-30 |
| VS12 | F | **Drag and burlesque nights (Waverly)** count as music when their own text bills a DJ or a dance party. Set per venue (`exclude_keep_text`). | `config/venuesites/` | 2026-12-12 |
| VS13 | F | **Performers named only in running text (Waverly)** are not required for acceptance and are not guessed; the gap is noted. Lineups with a fixed form in a description are read where a venue uses them: "Name (Guitar & Vocals)" (Blue Note), "Name @handle" (Wonderville), "Pianist: Name" lines (Eventbrite). | `venuesite/bespoke/`, `plat/`, `events/schema.py` | 2026-12-12; forms 2026-12-17 |
| VS14 | F | **The title is the act** at a venue whose feed has no performer field, only when the venue's own description says so ("Anbessa Orchestra is a seven piece group"). Barbès only. | `venuesite/plat/viewcy.py` `title_is_act()` | 2026-12-17 |
| VS8b | F | A listing with no start time from a single source is left off when the venue's own collected calendar lists shows before and after that night but not this one. | `linking/outputs.py own_calendar_silent()` | 2026-12-28 |

## L — Linking ([docs/linking/](linking/README.md))

| Id | Kind | Rule | Where | Since |
|---|---|---|---|---|
| L1 | F | Only displayable performances are linked (festival and series parents excluded), and only to eligible venues: music candidate, name, address and pin shown, not possibly closed. | `musicmap/linking/match.py` | 2026-12-04 |
| L2 | T | A link needs ≥2 independent signals, a 2.0-point margin over the next venue, agreeing event sources, and the venue's shown name (or a confirmed room/alias). Candidates come from shared keys and a 250 m ring. A geocode more than 75 m from the pin is flagged but allowed. | `match.py`, `data/linking/thresholds.json` | 2026-12-04 |
| L3 | F | Events matching only a closed venue are not mapped; they go to the closed-venue review. Unmatched events go to `review_unmatched` with their most likely venue. | `linking/outputs.py` | 2026-12-04 |
| L4 | D | Rooms/aliases: 1–4 tiers by distinct events, confirmed at 4+ events from 2+ sources. The map shows the venue only, never the room. | `data/linking/ledger/` | 2026-12-05 |
| L5 | D | Event-site venue ids earn 1–4 confidence from repeated high-confidence matches (ledger in `data/eventdedupe/venue_id_ledger/`). | `linking/` | 2026-12-05 |
| L6 | D | The final dataset (map points) is the high-confidence overlap of the event, venue and performer processes. | `data/linking/event_points.parquet` | 2026-12-04 |
| L7 | F | When two or more sources place a show at one address and a single other source gives the same venue name another address, that one address is ignored (Brooklyn Paper prints Brooklyn Steel in Salem, Illinois). A different name, or no majority, still holds the show for review. | `linking/match.py lone_bad_address()` | 2026-12-28 |
| L8 | F | When a listing gives no usable street address and the geocoder answers with a street the listing never names ("The Lower-Level of 2A Bar" became 2A Grove Street), that guess is ignored: it is not a second place. | `linking/prep.py guessed_geocode()` | 2026-12-30 |

## A — The app's data file ([docs/app/data-contract.md](app/data-contract.md))

The pipeline ends in **one file**, `app/public/data/app/app.json`, that says exactly what the app shows. The app does
no choosing: it places each string in its slot, and a null value means the slot shows nothing.

| Id | Kind | Rule | Where | Since |
|---|---|---|---|---|
| A1 | S | **Event name:** shown only when it is more than the performer names. When the name is only the performers (all or some of them, joined by with/and/featuring/x/b2b …), `show.name` is null and the app shows no name line; the venue name already heads the event. | `scripts/export_app_data.py` `is_just_performers()` | 2026-12-06; no fallback 2026-12-07 |
| A2 | S | **Performers** are always in the performers line, never moved into the name's place. | export, `EventSheet.tsx` | 2026-12-07 |
| A3 | S | Performers line: up to three names, then "+ N more". Map card: the first two names. | export `performers_line()` | 2026-12-06 |
| A4 | S | **Time:** "8:00 PM"; several sets "7:00, 8:45 & 10:15 PM"; when only the doors time is known, that time is shown without saying it is doors; no time → "time not listed". The map card shows the first set. | export `fmt_clock()`, `fmt_sets()` | 2026-12-07 |
| A5 | S | Date: "Sat Dec 12", on the real calendar day of the start (after-midnight sets on the next day). | export `fmt_day()`, `start_at()` | 2026-12-06 |
| A6 | S | **Price:** the display price (P6), "Free", or "price not listed". | export `price_text()` | 2026-12-07 |
| A7 | S | Link: the ticket link labelled "tickets", else the event page labelled "event page", else none. | export | 2026-12-06 |
| A8 | F | Cancelled and postponed events are left out; sold-out events stay with a sold-out tag. Events from the 1st of the current month on are exported, including archived nights before the live window (no gap while a new window is gathered). | export `build()` | 2026-12-06 |
| A9 | S | Search text = venue name, venue aliases, event name (even when not shown) and performers, folded (lower case, accents removed, "&" → "and"). | export | 2026-12-06 |
| A10 | S | **Map card = one per venue per night:** venue name; one line per show not yet started, in start order (time + first two performers); a later set of the same act gets its own faint line ("2nd set"); at most three lines, then "+ N more tonight"; the walk/train lines once at the bottom. The lines come from each event's `show` block; the app only drops started shows. **Decided, not built yet:** today a card shows only the venue's first show still to start; tapping the venue lists them all. | export (planned `show.cardLines`), `map/engine.ts` | 2026-12-10 |
| A11 | F | **Venues without events** the app can still name in map search (`quiet`): core venues with no exported event, known to at least two independent music listings (Oh My Rockness, DoNYC, Dice, Songkick, NYC Jazz Record, Big Apple Jazz, MusicBrainz, DoDIY) and whose website is not dead. Shown as "No upcoming events listed", never as a dot. | export `quiet_venues()` | 2026-12-23 |

## MAP — What the map and search draw ([docs/app/spec.md](app/spec.md))

| Id | Kind | Rule | Where | Since |
|---|---|---|---|---|
| MAP1 | F | **One night at a time.** The map opens on tonight: shows that have not started, plus those before 6 am the next morning. Shows leave the map the minute they start. A show with no time counts for its whole date. | `logic/time.ts` `isToday()` | 2026-12-07 |
| MAP2 | S | **Another night:** the control under the search bar steps a day back or on, or picks any date up to the last one we have. A future night shows all its shows. The choice lasts for the session; a date that has come means tonight. | `NightPicker.tsx`, `logic/mapdata.ts` | 2026-12-18 |
| MAP3 | D | One dot per venue with a show that night; rooms are never shown. | `todayIndex()` | 2026-12-06 |
| MAP4 | D | Walks start from your location if you share it and are in the five boroughs; otherwise from a random point near a cluster of venues with shows, new each session. Your location stays on your device. | `MapPage.tsx`, `logic/fallback.ts` | 2026-12-06 |
| MAP5 | T | **What gets a card:** the 5 venues nearest on foot, within about a 30-minute walk (2.4 km). If fewer than 3 are that close, the nearest 3. Every other venue is a dot. | `logic/zoom.ts` | 2026-12-06 |
| MAP6 | T | Walking speed is 80 m a minute. The subway line appears only when it is not slower than walking: walk to the station + 3 min wait + 1.8 min a stop + 4 min a change (at most 2) + walk out (Waverly). | `routing/train.ts` | 2026-12-11 |
| MAP7 | S | Order is always soonest first; shows with no time come after that night's timed shows. | `compareByStart()` | 2026-12-07 |
| MAP8 | F | Search covers every show still to come. Every word typed must appear in the venue, event name or performers; accents and punctuation don't matter. With a time filter on, shows with no time are left out. | `logic/search.ts` | 2026-12-06 |
| MAP9 | S | "Show on map" for a show on another night turns the map to that night. | `MapPage.tsx` | 2026-12-18 |

## Where the rules are not settled

| Question | What happens now |
|---|---|
| Doors time shown as if it were the start (A4) | Shown, not labelled |
| Opera, carol sings, Nutcracker, cabaret with singing (M8) | Held back as borderline |
| Cards for venues with several shows (A10) | Design chosen, not built |
| Blue Note, Wonderville, Freddy's Bar and Barbès collectors changed on 2026-12-17 | Same result in two runs; not yet checked against the live sites (QUEUE jf-2) |
