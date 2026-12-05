# Event display info — LOG

## Potential issues
- 2026-12-03: Performers precision 92.8% [88.3–95.7] after 3 iterations — below the 97% target; title and programme names still enter the lineup.
- 2026-12-03: Comedians, podcasts and DJs listed by Songkick / Oh My Rockness as plain "MusicEvent" with no genre can reach `fit` (Jerry Seinfeld, Chicks in the Office, Horse Meat Disco); a performer-genre lookup is needed.
- 2026-12-03: 201 events are outside NYC (Berlin, Turin, NJ, Long Island, Hudson Valley) and some still slip through (Tarrytown Music Hall); the dedupe `borough` field is wrong for them.
- 2026-12-03: RA (518 URLs) and Ticketmaster (324) blocked the link check; their links are scored "blocked" (0.95 same-event) without page facts.
- 2026-12-03: 395 dead links, mostly Dice pages of events already past on 2026-12-03; a rerun later in the month will kill more.
- 2026-12-03: Smalls / Mezzrow / Jazzcultural venue names disagree between DoNYC and NYC Jazz Record for the same sets; shown values are whichever has more support.
- 2026-12-03: Dice and Eventbrite prices include fees ("$17.31"); shown as listed, not as face value.
- 2026-12-03: Only 1,332 of 6,956 events (19%) are displayable; 39% of events have no performer row at all.
- 2026-12-03: Room is never shown (sources almost never state it); `room` rows exist only when a source does.
- 2026-12-03: Audits judged links from stored checks, not by reopening pages; all rates are self-estimates.
- 2026-12-03: The fit model was trained on the first two audits' labels; only audit 3 is a clean hold-out.

## Went well
- 2026-12-03: The link check (11,628 URLs, 12 parallel jobs, 2 s per host) finished in one Actions run; 8,414 pages carried JSON-LD and 5,224 links were confirmed as the same event.
- 2026-12-03: Converting JSON-LD offsets/UTC to New York time fixed the "11 pm vs 6 pm" start conflicts seen in review (selling pages publish UTC).
- 2026-12-03: Date, start, venue, ticket and info links reached 99–100% in the final audit; dates come from selling pages for 2,210 events.
- 2026-12-03: Containment grouping of titles ("X Quartet" vs "X Quartet with …") turned most rival titles into agreement.
- 2026-12-03: A data-driven venue prior (share of curated-music and of DJ/club listings per venue) did more for map fit than any text rule.
- 2026-12-03: Description scoring ran entirely inside Actions; only hashes, lengths and features were committed.
- 2026-12-03: Scope rules v2 (M2 karaoke/trivia/dueling pianos forced out, M5 DJ nights without vinyl/composer/live evidence forced out, M7 via `musicmap/eventscope.py`, M8 grey areas capped at borderline) rebuilt in 4 min: 43 class changes, displayable unchanged at 1,332. Audits 1–3 refer to v1.

## Could be improved
- 2026-12-03: Build the performer dataset next and give performers a genre / "comedian" / "DJ" type from their platform pages; use it in map fit.
- 2026-12-03: Parse lineups from titles with a small grammar (with / w/ / + / & / feat. / presents / "and his band") instead of splits and penalties.
- 2026-12-03: Venue linkage will fix the outside-NYC and Smalls/Mezzrow problems at the source (one venue id, one borough).
- 2026-12-03: Re-run the link check weekly for upcoming events only; mark past events instead of calling their pages dead.
- 2026-12-03: Prefer the template description that names more acts when no real description exists.
- 2026-12-03: An independent human pass over the vetting sheet would replace the self-estimates.
