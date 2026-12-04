# Event–venue linking — methods (December 2026 run, 2026-12-04)

Links each displayable December 2026 performance to one confirmed venue and gives it that venue's display pin.
Accuracy before coverage: an event with no point is better than an event on the wrong venue. Prompt:
[`docs/playbook/linking/prompts/event-venue-linking-prompt.md`](../playbook/linking/prompts/event-venue-linking-prompt.md).

## Result

| | events |
|---|---|
| Displayable performances in scope (festival parents excluded) | 1,330 |
| **Mapped** (point = venue display pin) | **1,074** (80.8%) on 150 venues |
| Review list | 256 |
| · constraint conflict (sources disagree on the venue, names disagree, borough) | 108 |
| · one signal only | 73 |
| · venue ineligible (15 address not shown, 14 possibly closed, 2 name not shown, 1 not music) | 32 |
| · ambiguous (another venue record comes within the margin) | 27 |
| · no candidate | 16 |

Audit (self-estimates, [audit.md](audit.md)): right venue and right place 308/310 = 99.4% (Wilson 95% lower bound
97.7%) before the last rule change; both errors were one class (DoNYC "Smalls" listings merged with Mezzrow /
JazzCultural shows) and are now held back; remaining sample 307/307, lower bound 98.8%.

## Step 0: address normaliser fix

`musicmap/dedupe/norm.py` `UNIT_RX` had no word boundary after the unit keyword, so "Steinway St" lost "ste" + "inway"
and "Flatbush Ave" lost "fl" + "atbush". Fixed (keyword must end at a word boundary or run into a number: "Fl3");
"#4B" now works after a space; "Ground Floor"/"2nd Floor" are removed; a trailing postal locality after the street
type ("37-01 Bowne St Flushing") is dropped. Tests: `tests/test_norm_address.py`.

Impact, measured by re-running the dedupe prep with old and new code (`data/dedupe/` untouched):

- 4,622 of 250,951 observation address keys change (2,796 distinct keys); 14,317 spurious units disappear.
- 3,432 venues touched, 958 of them music candidates.
- **No venue contains members on different streets that the old key had collapsed** (3 hits were "#4E4"-style suite
  numbers in one building). The dedupe's BIN and distance rules had kept the bad keys from merging venues, and the
  display stage already re-parsed addresses with its own parser.

Decision: impact on clustering is nil, so no dedupe/display rerun and no id crosswalk; the fixed normaliser is
applied inside the linking stage (`musicmap/linking/prep.py` re-runs the dedupe prep into `data/linking/work/`).
Future dedupe runs pick up the fix automatically.

## Inputs

- Events: `data/eventdisplay/event_display.parquet` (`displayable` and `event_kind = performance`), event-side venue
  observations `data/events/observations/venues/*` joined through `data/eventdedupe/links.parquet`.
- Venues: `data/dedupe/venues.parquet`, `links.parquet` (member observations), `venue_values.parquet` (every name);
  `data/display/venue_display.parquet` and `display_fields.parquet`.
- **Eligible venue**: music candidate, display name shown, display address and pin shown, not possibly closed —
  5,405 venues. Everything else stays a candidate (so a strong match to it is reported) but is never mapped.
- **NYC Jazz Record Club Directory** (`data/collect/observations/nycjazzrecord.parquet`): ~400 calendar lines carry
  only a club name. The same publication's directory states each club's address, phone and site, and the calendar
  parser split lines on those directory names. Its facts are added as a separate event-side observation (no name)
  and count as **one signal at most**, however many facts match.

## Normalisation

Names: `norm_name` / `split_room` from the dedupe stage; a *loose* form drops the, NYC, Brooklyn, bar, lounge, club,
and/&. Generic names (`GENERIC_NAMES` in `prep.py`, or a name whose distinctive core is empty / digits) never decide a
match. Addresses: house number without hyphen + fixed street normaliser; "bt./btwn" tails cut; Harlem co-names
(Malcolm X Blvd = Lenox Ave, ACP Jr Blvd = 7 Ave, Frederick Douglass Blvd = 8 Ave); "Flatbush Ave Ext" = "Flatbush
Ave". Phones E.164; websites by `site_key` (domain, or domain + path on multi-tenant hosts). Phones and sites shared by
3+ venues are stop-listed.

## Candidates and signals (`match.py`)

Candidates: any venue sharing a key (name, loose name, address, BIN, phone, site, platform id) with any of the event's
venue observations, plus venues within 250 m of the event's own geocode. Signals, pooled over the event's observations:

| signal | weight | rule |
|---|---|---|
| name | 3 exact / 2.6 loose / 2 near | near = rapidfuzz ≥ 88 on loose forms or containment covering ≥ 60%; generic names weigh 0.5 and never count |
| location | 3 | same BIN, or same house number + street, from a *stated* address (coordinates alone never count; BIN and address = one signal) |
| platform | 4 | same DoNYC / Oh My Rockness / Resident Advisor / Dice venue id |
| website | 2.5 | same site key, not stop-listed |
| phone | 2.5 | same number, not stop-listed |
| directory | — | NYC Jazz Record directory facts, one signal together |
| ledger | 1 | confirmed key from an earlier run (never from the same run, never alone) |

## Decision rules (all required to map)

1. **≥ 2 independent signals** on the best eligible candidate.
2. **Hard constraints** on that candidate: borough contradiction (from address-bearing observations only; directory
   boroughs ignored), ZIP contradiction without a location signal and > 400 m, ledger rejection.
3. **Unique**: no viable rival (eligible, or ineligible with ≥ 2 signals) within **2.0 score points**. Rivals failing
   a hard constraint are not viable. An ineligible record of the same place (same base name and a shared address/BIN
   key: room records like "Pianos: The Mezzanine", unpinned duplicates like Cellar Dog) is not a rival.
4. **Event sources agree**: the event's observations with stated addresses form one place (union of shared key, house
   numbers within 4 on one street, or ≤ 250 m); no source names a different specific venue that the chosen venue
   doesn't carry; no other eligible venue whose *shown* name is exactly the event's venue name and that has its own
   location signal sits > 25 m away (Smalls vs Mezzrow). Otherwise → `constraint_conflict`.
5. **Name check**: if the event's venue name differs from the chosen venue's shown name (similarity < 0.6) and fewer
   than 3 signals agree → review (catches alias-only matches such as "Roxy Lounge" → The Django, and the Terminal 5 /
   Music Hall of Williamsburg false merge).
6. **Siblings**: same-night groups and series children must point to one venue, else all go to review.
7. **Distance flag** (not a block): event geocode > 75 m from the pin, or no event geocode → `distance_flag`.

Thresholds: `data/linking/thresholds.json`, set from 277 in-session hard-pair judgements
(`data/linking/review/hard_pairs.csv`): margins 1.5–3.0 give the same links but three, all three correct at 2.0;
a margin of 4.0 drops 86 correct links.

## Outputs

`data/linking/event_points.parquet` (GeoParquet, EPSG:4326) and `.geojson`; `review_unmatched.parquet` and
[`review_unmatched.md`](review_unmatched.md); `pair_decisions.parquet` (every scored pair, decision, constraint hits,
Claude judgement where reviewed); `venue_link_ledger.parquet`; `linking.duckdb` (gitignored; views `map_points`,
`unmatched_review`, `flagged_points`); `checkmap/` (plain Leaflet check map, ZIP-area basemap); review files in
`data/linking/review/`. `match_confidence` = score / 12.5 capped at 1 (a ranking aid, not a probability).

Flags on mapped points: 359 `no_event_geocode` (mostly NYC Jazz Record lines), 364 `source_directory`, 22 `distance`
(event-side geocoder errors: Webster Hall, Music Hall of Williamsburg, Brooklyn Bowl ZIP 11211, Kaufman Music Center
7 km, Baby's All Right ZIP 10006), 3 `alias_name`, 1 `name_near`, 1 `name_loose`.

No pages were fetched: stored values were enough for every judgement made (logged in [LOG.md](LOG.md)).
