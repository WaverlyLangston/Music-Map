# Linking — lessons learned (December 2026)

## Fix first next time
1. **DONE 2026-12-04 — umbrella venue label, not a dedupe error.** DoNYC files every SmallsLIVE show under "Smalls
   Jazz Club"; the ticket pages name the room (Smalls 103, Jazzcultural 155, Mezzrow 89). The merges were right; the
   venue value was wrong, and 49 first-pass points sat at Smalls while every stored source agreed — the audit missed
   them. Lesson: when one source supplies most events at a venue, check a few against the selling page.
2. **DONE 2026-12-04 (venuefix) — venue duplicates and stale records block links:** Cellar Dog, Village Vanguard (7th Ave vs 7th Ave S), Kato Sake
   Works (old address), Brooklyn Paramount (1 University Plaza copy), Bowery Palace / The Bowery Electric (rename),
   Saint Vitus (moved to 428 Troutman St; the eligible record is the old address). Feed these to the venue dedupe.
3. **DONE 2026-12-04 (venuefix relink) — Smalls carried "Mezzrow" as an alias** (shared smallslive.com) and Terminal 5 holds Music Hall of Williamsburg's
   address and DoNYC id. Aliases from shared websites need a check in the venue dedupe.

## What worked
- Measuring the address-bug impact before rerunning anything: zero clustering change, so no crosswalk needed.
- A source's own directory (NYC Jazz Record) turns name-only listings into two-signal matches; count it once.
- Rules before scores: a simple weighted score with a margin was enough; every rule-mapped hard pair was correct.
- Treating "sources disagree" as its own hard constraint (union of observations by key / house number / 250 m).
- Requiring the event's venue name to match the venue's *shown* name catches alias-only matches cheaply.

## Gotchas
- Event display `borough` defaults to Manhattan for name-only listings; directory rows carry the same default.
- `DataFrame.flags` is a pandas attribute: always read the column as `df["flags"]`.
- A ledger written by a run must not be read back as evidence in the same run.
- Permit "event location" venues (names like "Webster Hall: 125 East 11th Street , …") appear as near-name rivals.
- Allevents sometimes puts an address or "Brooklyn, NY" in the venue-name field; ignore such names for disagreement.
- Event-side geocodes are often off by a ZIP (Brooklyn Bowl 11211, Baby's All Right 10006): distance flags, not errors.
