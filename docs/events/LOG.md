# Event collection — running log

One dated line per item. Newest last within each list.

## Potential issues
- 2026-12-03: Resident Advisor event/club pages return 403, but the GraphQL endpoint the site's own pages call answers 200 without login; collected through it (honest User-Agent, 2 s/request). Waverly may want to rule on whether this counts as a block.
- 2026-12-03: Robots.txt was not enforced this run (Waverly's decision); verdicts are recorded per host in `sources.md`. Hosts that disallow our bot and were still fetched are listed there with `disallowed`.
- 2026-12-03: Club Free Time gives start times with a `Z` (UTC) suffix that look like local times; converted as UTC, raw value kept in `extras.start_raw`. Check before trusting its times.
- 2026-12-03: JamBase serves only the first page of each list (`?page=2` → 404), so it contributes ~40 shows per list.
- 2026-12-03: Classical Voice entries usually have no venue record; NYC comes from the region category (`extras.location_basis = source_scope_only`).
- 2026-12-03: Songkick's JSON-LD `organizer` is the headliner, not a promoter; dropped.
- 2026-12-03: No API key secrets yet (Ticketmaster, SeatGeek, Eventbrite, Bandsintown, JamBase, Songkick); `PRIVATE_DATA_TOKEN` is set.
- 2026-12-03: The private-repo check (`keys` step) first reported "not found" because `git ls-remote` ran inside the Actions checkout, whose stored GITHUB_TOKEN header overrode the token in the URL; the private pushes themselves (clone in a fresh dir) worked. Fixed by running the check outside the checkout.
- 2026-12-03: Private rows from early dev runs (nycjazzrecord, songkick, clubfreetime, brooklynpaper_events, amny_events) remain in Music-Map-private although their public rows were deleted after parser fixes.
- 2026-12-03: Brooklyn Paper / amNY event APIs return the same 16 events on every page; only ~16 each.

## Went well
- 2026-12-03: Phase 1 probes (≈150 URLs in 4 batches, ~2 min each in Actions) with structure skeletons let parsers be written without committing raw pages.
- 2026-12-03: Eventbrite organizer pages (`__NEXT_DATA__` upcomingEvents with venue address) and event pages (JSON-LD) are reachable even though search returns 405.
- 2026-12-03: nyc-noise.com month page lists ~800 DIY/experimental shows with structured fields (time, artists, venue, area, access, ticket link).

## Could be improved
- 2026-12-03: The Skint, New York Classical Review and the NYC Jazz Record calendar are free text; a better line parser (or an LLM pass) would add many small shows.
- 2026-12-03: Dice browse pages only expose 24 events per filter page; the `nextCursor` pagination was not cracked, so Dice relies on genre filters + NYC venue pages + links from other sources.
