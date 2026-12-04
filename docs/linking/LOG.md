# Event–venue linking — log

## Potential issues
- 2026-12-04 The event dedupe merged DoNYC "Smalls Jazz Club" listings with Mezzrow and JazzCultural shows (93 events now on the review list); fix in the event dedupe, not here.
- 2026-12-04 The Smalls venue record carries "Mezzrow" as an alias (shared smallslive.com website) — venue dedupe/alias issue; rule 4 guards against it.
- 2026-12-04 Venue duplicates still split links: Cellar Dog (unpinned copy), Village Vanguard (178 7th Ave vs 7th Ave S), Kato Sake Works (old 5 Central Ave), Brooklyn Paramount (1 University Plaza copy), Bowery Palace vs The Bowery Electric (renamed).
- 2026-12-04 Terminal 5 venue still holds Music Hall of Williamsburg's address and DoNYC id (known dedupe false merge); the name check holds those links back.
- 2026-12-04 Saint Vitus moved to 428 Troutman St; DoNYC and Songkick still list 1120 Manhattan Ave, and the eligible record is the old address — 12 events held back.
- 2026-12-04 Event display `borough` defaults to Manhattan for name-only listings; never use it as evidence.
- 2026-12-04 Jazz at Lincoln Center venue records show wrong addresses (3 Columbus Circle, 10 Lincoln Center Plaza).
- 2026-12-04 Iteration-2 audit (100%) is optimistic: its fix was designed after seeing the two errors.
- 2026-12-04 Pair scoring takes ~2.5 min, mostly name similarity against all names of 437k spatial candidates.

## Went well
- 2026-12-04 The address bug had no clustering impact (BIN/distance rules held), so no dedupe rerun was needed.
- 2026-12-04 The NYC Jazz Record Club Directory turned ~400 name-only lines into two-signal matches.
- 2026-12-04 Every pair the rule mapped in the 277-pair hard review was judged correct.
- 2026-12-04 Audit iteration 1 already met both targets (99.35%, LB 97.7%).
- 2026-12-04 Platform ids (DoNYC, OMR, RA, Dice) plus stated addresses carry most links; 2+ signals with a name match is the common shape.

## Could be improved
- 2026-12-04 A ledger written in a run was briefly counted as evidence in the same run; now entries from today are ignored (first_seen < today).
- 2026-12-04 Light verification fetching (ticket-page JSON-LD, venue contact pages) was not built; stored values sufficed this time, but distance-flagged and review cases would benefit.
- 2026-12-04 Permit "event location" records (street-segment names) clutter candidate lists; filter entity_kind event_location from candidates.
- 2026-12-04 Cache name-similarity per (event name, venue) to cut scoring time.
- 2026-12-04 Feed review-list fixes (venue duplicates, aliases, missing DIY venues) back to the venue pipeline before the next month's run.

## Second pass (2026-12-04)
- 2026-12-04 Potential issue: DoNYC's "Smalls Jazz Club" is an umbrella for Smalls, Mezzrow and Jazzcultural; 49 first-pass points were wrong and the audit missed them because every stored source agreed.
- 2026-12-04 Potential issue: two events still merge a late-night Smalls listing (Songkick, 23:55) with a Jazzcultural set (22:30) — Justin Robinson, Dec 11–12; held as ambiguous; a full event-dedupe rebuild with the corrected venues should split them.
- 2026-12-04 Went well: fetching the 349 ticket pages (Actions, ~13 min) settled the rooms; 285/287 agree with other sources.
- 2026-12-04 Went well: venue merges/moves as a reviewed corrections file (ids stable, idempotent) instead of a full dedupe rerun.
- 2026-12-04 Could be improved: audits should include "same-source-only" concentration checks (one source, one label, many events) and verify a few against the selling page.
