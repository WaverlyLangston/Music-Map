# Open decisions — event pipeline

Questions that would change the output, waiting on Waverly. Defaults in use are noted. Scope questions (what counts as
music) are kept with the rules in [music-scope.md](music-scope.md#open-questions-for-waverly).

| # | Question | Default in use | Affects |
|---|---|---|---|
| 1 | **Event vetting sheet:** label the 100-event sheet https://claude.ai/artifact/9zWCbnobjzKEhZxrvLtai2 (display values next to alternatives, correct/wrong/unclear per field, in/out/borderline for fit). It is the only independent quality check | Unlabelled; all rates are Claude's self-estimates | Display thresholds, map fit, reported rates |
| 2 | **Resident Advisor:** its pages return 403 but the GraphQL endpoint its own pages call answers without login. Keep collecting through it, or treat RA as blocked? | Collected (509 events in run 1) | Collection coverage (DJ/electronic) |
| 3 | **Ticketmaster and SeatGeek keys** (approval pending) — add as secrets `TICKETMASTER_KEY`, `SEATGEEK_CLIENT_ID` | Not collected | Big-venue coverage |
| 4 | **Leftover private rows** from early test runs of five sources (their public rows were deleted after parser fixes) | Left in `Music-Map-private` | Private-store hygiene |
| 5 | **Descriptions:** best and second-best description are chosen but not shown; a later stage may write a short original description from both (Waverly, 2026-12-03) | No description displayed | What users see |
| 6 | **Weekly bulk and daily update runs** (Waverly's plan): the incremental dedupe is designed (registry + saved model, [METHODS](../../eventdedupe/METHODS.md#incremental-runs-weekly--daily)) but not coded; collection month is hard-coded | Full rebuild for one month | All stages |
| 7 | **Next stages:** link events to the venue dataset (BIN, platform venue ids, names) and build the performer dataset (types, links) | Performer dataset built 2026-12-03 (88); venue linkage not started | Venue name/address shown, performer accuracy, map fit |
| 9 | **Performer reciprocity:** should a one-way link from the performer's own site to a streaming profile showing the same name count? | No (strict) | +145 candidates reviewable |
| 10 | **Performer confidence from the ledger** (Waverly, 2026-12-03, settled): independent sightings (separate events or source families, not repeats) of the same name with the same own-site / streaming link: 2 probable, 3 very likely, 4+ highly certain. One `performer_id` for life; `confirmed` and `confidence_level` are fields. Settled (Waverly, 2026-12-03): once a performer is **highly certain**, a new event listing the same name with the same link counts as a good event link; confidence in name–link pairs comes first | Strict rule for `confirmed`; highly-certain entities link events by name + link | Growth of the performer set |
| 12 | **Next, cleaner performer run** (Waverly plans one soon): add a second free link source (Bandsintown / Songkick artist APIs, Ticketmaster attractions); keep every platform's performer ID; collect genres everywhere (Songkick artist genres, MusicBrainz `inc=tags`, Dice/RA lineup genres); respect MusicBrainz Retry-After; skip Dice/Songkick/JamBase artist-page fetches | — | Next run |
| 11 | **Performer vetting sheet:** label https://claude.ai/artifact/VAAA3C6sKtrmwFgSbXWj4P | Unlabelled | Reported performer rates |
| 8 | **Prompts and quotes cleanup:** planning-chat messages are quoted verbatim in [prompts/README.md](prompts/README.md) like the venue playbook; tidy or summarise them later (Waverly, 2026-12-03) | Verbatim | Playbook readability |

Settled 2026-12-03 (now rules M2, M5, M7, M8 in [music-scope.md](music-scope.md)): outside-NYC events dropped at
collection; DJ nights without vinyl, composer or live evidence are out; karaoke always out; grey areas borderline.

## Performer display values (2026-12-04)
- **Held highly-certain performers (15):** none of their links shows their name. Default: off the card (`display_ok = false`). Alternative: show the name only, with no links.
- **Website-only all-caps styling** (JON McLAUGHLIN, CRENSHAW): kept per the stated rule (a name field on their only own profile) and flagged. Alternative: let a mixed-case listing form win when the only own-media evidence is a website.
- **Vetting sheet:** https://claude.ai/artifact/MmHbs18JfzRWSvDnunV9gv (115 performers, unlabelled).
