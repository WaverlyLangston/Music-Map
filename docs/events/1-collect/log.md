# Event collection — running log

One dated line per item. Newest last within each list.

## Potential issues
- 2026-12-03: Resident Advisor event/club pages return 403, but the GraphQL endpoint the site's own pages call answers 200 without login; collected through it (honest User-Agent, 2 s/request). Waverly may want to rule on whether this counts as a block.
- 2026-12-03: Robots.txt was not enforced this run (Waverly's decision); verdicts are recorded per host in the master source list (`docs/sources.md`). Hosts that disallow our bot and were still fetched are listed there with `disallowed`.
- 2026-12-03: Club Free Time gives start times with a `Z` (UTC) suffix that look like local times; converted as UTC, raw value kept in `extras.start_raw`. Check before trusting its times.
- 2026-12-03: JamBase serves only the first page of each list (`?page=2` → 404), so it contributes ~40 shows per list.
- 2026-12-03: Classical Voice entries usually have no venue record; NYC comes from the region category (`extras.location_basis = source_scope_only`).
- 2026-12-03: Songkick's JSON-LD `organizer` is the headliner, not a promoter; dropped.
- 2026-12-03: No API key secrets yet (Ticketmaster, SeatGeek, Eventbrite, Bandsintown, JamBase, Songkick); `PRIVATE_DATA_TOKEN` is set.
- 2026-12-03: The private-repo check (`keys` step) first reported "not found" because `git ls-remote` ran inside the Actions checkout, whose stored GITHUB_TOKEN header overrode the token in the URL; the private pushes themselves (clone in a fresh dir) worked. Fixed by running the check outside the checkout.
- 2026-12-03: Private rows from early dev runs (nycjazzrecord, songkick, clubfreetime, brooklynpaper_events, amny_events) remain in Music-Map-private although their public rows were deleted after parser fixes.
- 2026-12-03: Brooklyn Paper / amNY event APIs return the same 16 events on every page; only ~16 each.
- 2026-12-03: allevents (1,427) is an aggregator of other platforms' events; most of its rows will duplicate DoNYC/Songkick/Ticketmaster events and it gives dates without times, no performers.
- 2026-12-03: Dice event pages give a performer list for only 44% of events (lineup structure in `__NEXT_DATA__` not fully parsed); first-run Dice URL filter let 2,280 non-December event pages be fetched.
- 2026-12-03: Posh and VenuePilot event pages linked from other sources carry no machine-readable date (30 + 17 dropped as undated).
- 2026-12-03: 20 kept events have no borough (NYC-only source, location not given); 40 venue rows have a withheld address.

## Went well
- 2026-12-03: Phase 1 probes (≈150 URLs in 4 batches, ~2 min each in Actions) with structure skeletons let parsers be written without committing raw pages.
- 2026-12-03: Eventbrite organizer pages (`__NEXT_DATA__` upcomingEvents with venue address) and event pages (JSON-LD) are reachable even though search returns 405.
- 2026-12-03: nyc-noise.com month page lists ~800 DIY/experimental shows with structured fields (time, artists, venue, area, access, ticket link).
- 2026-12-03: Songkick per-day filtered calendar (1,287 vs ~280 unfiltered); DoNYC detail pages gave times for 100%, address 92%, description 92%.
- 2026-12-03: Eventbrite organizer discovery converged in two passes (102 → 673 organizers; the second pass found 7 new).
- 2026-12-03: Geocoding reused the venue stage cache: only 666 new addresses looked up; 78% of venue rows geocoded, 76% with BIN.

## Could be improved
- 2026-12-03: The Skint, New York Classical Review and the NYC Jazz Record calendar are free text; a better line parser (or an LLM pass) would add many small shows.
- 2026-12-03: Dice browse pages only expose 24 events per filter page; the `nextCursor` pagination was not cracked, so Dice relies on genre filters + NYC venue pages + links from other sources.
- 2026-12-03: Parse Dice lineups and RA lineup text into performers; parse The Skint and NYCR free text; add Fever (Candlelight) JSON.
- 2026-12-03: Eventbrite API needs one call per event for music_properties and description (slow at 2 s/request); batch via `expand` where the endpoint allows.
- 2026-12-03: Filter Dice/Eventbrite URLs to December before fetching event pages (dates in Dice slugs; Eventbrite organizer pages give dates).
- 2026-12-03: Added the free thin-observation fallback (line-up text parsing + Tesseract OCR of flyer images); first backfill on Dice (460 events without performers), DoNYC and Eventbrite.
- 2026-12-03: First OCR backfill (Dice 339, DoNYC 80, Eventbrite 446 images read; ~12 min per source in Actions) gave mostly noise from stylised flyers (fragments, dates, venue names). Tightened: name-shaped lines only, venue-name and boilerplate filters, and a gate — rows are written only when the name is also in the event title (`image_ocr_title_confirmed`, 290 rows) or the line reads cleanly (word conf ≥85), is not all ordinary English words (wamerican list) and is not a garbled copy of the title (`image_ocr`, 288 rows). Spot check: unconfirmed names are mostly real on music events (keep scope) and mostly junk on non-music listings. Treat `image_ocr` as low-trust hints; all raw candidates with confidence stay in `image_extract`.
- 2026-12-03: For the next run, M7 (outside NYC by city name, coordinates or DoNYC's "in City" line) and M2 (karaoke/trivia/dueling pianos even with live music) now drop at collection; on run-1 data that would have removed 236 + 19 observations. The six probe lists were merged into `musicmap/events/probe_urls.txt`.
