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
| 7 | **Next stages:** link events to the venue dataset (BIN, platform venue ids, names); feed performer act types and certain performer data back into events ([performer playbook](../performers/README.md)) | Performer dataset built 2026-12-03 (88); venue linkage not started | Venue name/address shown, performer accuracy, map fit |
| 8 | **Prompts and quotes cleanup:** planning-chat messages are quoted verbatim in [prompts/README.md](prompts/README.md) like the venue playbook; tidy or summarise them later (Waverly, 2026-12-03) | Verbatim | Playbook readability |

Settled 2026-12-03 (now rules M2, M5, M7, M8 in [music-scope.md](music-scope.md)): outside-NYC events dropped at
collection; DJ nights without vinyl, composer or live evidence are out; karaoke always out; grey areas borderline.

## Performers
Performer questions (reciprocity, confidence, split ids, display choices, vetting sheets) are in the performer
playbook: [../performers/open-decisions.md](../performers/open-decisions.md).

## Added 2026-12-04
- Rebuild the event dedupe with the corrected SmallsLIVE rooms (prep now applies them) to split the 2 remaining mixed
  events, or leave them on the linking review list.
