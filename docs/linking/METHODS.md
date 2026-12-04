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

## Add-ons at the end of the linking stage (2026-12-04, current result)

**Result now:** 1,332 performances → **1,161 mapped** · 150 on the unmatched review list · **21 on the closed-venue
review** (separate). The 7 points that left the map were at venues the venue dataset calls closed (Downtown Music
Gallery 5, National Jazz Museum in Harlem 1, Hostos Center 1); they are now on the closed-venue review.

**Final dataset = what users see.** `event_points` (view `map_points`) is the only output shown, and only on the map:
confident events (event pipeline) × confident venues (venue pipeline: name, address and pin shown, not closed or
possibly closed) × a confident match, with trusted performers' display values (`performer_cards`, from the performer
pipeline, display_ok only; 168 events have one). The map shows the venue only; the event's room stays in
`event_points.room` as data and is not in `map_points`. If a venue's address isn't confident, its events aren't shown.

**1. Closed-venue check** (`musicmap/linking/closedcheck.py`). Confident events with no good match among confirmed
venues that do match, by the full map rule (2+ signals, margin, no constraint, sources agree), a venue marked closed
(`status = closed`) or possibly closed (website check) → `data/linking/closed_venue_review.parquet` and
[`closed_venue_review.md`](closed_venue_review.md), grouped by venue. Not on the map, not on the unmatched list. After
review, record `set_status open|closed` in `data/venuefix/corrections.csv`; the next run matches them normally.
Eligibility now also excludes `status = closed` (before, only possibly closed).

**2. Rooms and aliases ledger** (`musicmap/linking/ledgers.py`, `data/linking/ledger/relation_observations.parquet` →
`venue_relations.parquet`). Observed on confident events that a source names differently from the confirmed venue
they map to, or that their stated address places at a confirmed venue (one observation per venue, name and event, with
the event's date and time). Tiers by distinct events: 1 single · 2 probable · 3 very likely · 4+ highly certain.
**Confirmed** = 4+ events named so by 2+ sources and never `conflict` (the name is another venue record's own name, or
is seen at another venue). Confirmed names become extra names of the venue on later runs (name signal; the
shown-name check accepts them). First run: 11 candidate pairs, 4 conflicts (e.g. "Jazz at Lincoln Center" at Dizzy's
Club, "The Wood Shop" at The Meadows), none confirmed.

**3. Event-source venue id ledger** (`ledgers.py`, `id_observations.parquet` → `venue_ids.parquet`,
[`id_accuracy.md`](id_accuracy.md)). Built only from mapped events (never from the relations ledger). Per id: the venue,
distinct events, whether the venue dataset carries the id for that venue (`agree`), for another (`disagree`), or not at
all (`unlinked`), and how consistent the event sources' name and address are. Tiers 1–4+ as above; an id seen with two
venues is `conflict` and never counts. Effect on matching (from earlier runs only): a highly-certain id adds +1.5 to
the score; a highly-certain id the venue dataset doesn't carry (Eventbrite, RA) becomes a platform signal; conflict ids
are ignored. First run: 200 ids — DoNYC 77 (41 highly certain), Oh My Rockness 56 (30), Dice 24 (13), Eventbrite 39
(unlinked), RA 4; no conflicts.

All three ledgers read only entries from earlier days, so a run never confirms itself.

## Second pass (2026-12-04, after the SmallsLIVE and venue fixes) — current result

| | events |
|---|---|
| In scope | 1,332 performances |
| **Mapped** | **1,168 (87.7%)** on 151 venues (Manhattan 813, Brooklyn 327, Queens 21, Staten Island 4, Bronx 3) |
| Review | 164: one signal only 90 · venue ineligible 32 · no candidate 16 · constraint conflict 14 · ambiguous 12 |

What changed:
- **SmallsLIVE rooms.** DoNYC files every SmallsLIVE show under "Smalls Jazz Club"; the ticket page
  (smallslive.com/events/<id>) names the room. Fetched all 349 (Actions step `ticketvenue`): Smalls 103, Jazzcultural
  155, Mezzrow 89, 2 dead. They agree with NYC Jazz Record / Songkick / allevents on 285 of 287 events where those name
  a room. Corrected observations use the room's name (and Jazzcultural's address, which its page states); DoNYC's
  umbrella venue id, URL, BIN, address and coordinates are dropped. **49 points of the first pass were wrong**
  (30 Jazzcultural and 19 Mezzrow shows pinned at Smalls, DoNYC the only source) — every source in our data agreed, so
  rules and audit could not see it.
- **Venue corrections** (`data/venuefix/corrections.csv`, applied by `python -m musicmap.venuefix apply`): Saint Vitus
  move, Bowery Electric → Bowery Palace, duplicates of Brooklyn Paramount, Cellar Dog, Village Vanguard, Kato Sake Works,
  ShapeShifter Lab, Music Hall of Williamsburg, Pianos' Mezzanine room, the Smalls licence record; Music Hall of
  Williamsburg's observations moved off Terminal 5; the "Mezzrow" observation moved off Smalls.
- **Rules:** a venue's current and previous addresses count as one place when checking whether sources agree;
  umbrella websites (smallslive.com, bowerypresents.com, jazz.org, lincolncenter.org) never count as identity; merged
  records are ineligible (their observations now sit on the kept record).
- Of the 1,074 first-pass points, 1,025 keep their venue; 30 move (Smalls → JazzCultural), 19 go to review (DoNYC-only
  Mezzrow shows: the page names the room but no second source places it); 143 events are newly mapped or moved
  (JazzCultural 64, Mezzrow 61, Saint Vitus 12, Bowery Palace 3, Pianos 2, Brooklyn Paramount 1).

The first-pass result below is kept for the record.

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
