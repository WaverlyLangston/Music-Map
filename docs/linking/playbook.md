# Linking — decisions and results (December 2026)

**What it does.** Every displayable performance (festival parents excluded) gets candidate venues from shared keys
(name, loose name, address, BIN, phone, website, platform venue id) and from a 250 m ring around its own geocode.
Signals are pooled over all its source listings; a link is made only with ≥ 2 independent signals, no hard constraint,
an eligible venue, a 2.0-point margin over any viable rival, agreeing event sources and a name that matches the
venue's shown name. Details and reasons: [`docs/linking/methods.md`](methods.md).

## Decisions and why

| Decision | Why |
|---|---|
| Fixed `UNIT_RX` in the dedupe normaliser, applied inside linking only | Measured: 958 music candidates' keys change but no venue had been merged across streets; a rerun would change nothing |
| NYC Jazz Record Club Directory counts as one signal | The calendar names clubs only; its own directory states their addresses. One publication, so one signal however many facts match |
| Coordinates never count as a location signal | Some sources geocode from the name; only a stated address (or its BIN) counts |
| Margin 2.0 | Same links from 1.5 to 3.0 but three, all three correct at 2.0 (277 judged hard pairs) |
| Ineligible same-place records are not rivals | Room records ("Pianos: The Mezzanine") and unpinned duplicates (Cellar Dog) would otherwise block the eligible record |
| Event sources must agree on one place; a "twin" venue with an exact shown-name match and its own address blocks | The only audit errors: DoNYC "Smalls" listings merged with Mezzrow/JazzCultural shows |
| Name must match the venue's *shown* name unless 3+ signals | Catches alias-only links (Roxy Lounge → The Django; Terminal 5 holding Music Hall of Williamsburg) |
| Ledger entries from the same run don't count | Avoids self-confirmation |

## Results of the first pass (2026-12-04)

Superseded: the current run maps 1,161 of 1,332 on 148 venues after the SmallsLIVE fix and 17 venue corrections (see [README](README.md#december-2026-result)). Kept for the reasoning.

| | |
|---|---|
| In scope | 1,330 performances |
| Mapped | 1,074 on 150 venues (Manhattan 732, Brooklyn 314, Queens 21, Staten Island 4, Bronx 3) |
| Review | 256: constraint conflict 108 · one signal 73 · venue ineligible 32 · ambiguous 27 · no candidate 16 |
| Ineligible only | 32: address not shown 15 · possibly closed 14 · name not shown 2 · not music 1 |
| Distance flags | 381: 359 no event geocode (NYC Jazz Record lines) · 22 event geocode > 75 m from pin (event-side geocoder errors) |
| Common signal sets | location+name+phone+website 272 (mostly directory) · location+name+phone+platform+website 195 · location+name+platform 192 |
| Ledger | 450 confirmed · 187 rejected (Claude, hard-pair review) · 108 review |
| Audit | right venue/place 308/310 = 99.35% (LB 97.7%); after fix 307/307 (LB 98.8%, optimistic) |
| Unmatched audit | ~38 of 100 had a correct top candidate held back |

Recurring unmatched event-side venues: Mezzrow 59, JazzCultural 34, Cafe Wha? 13, Roxy Lounge at Roxy Hotel 12, Saint
Vitus 12, The Club Room 11, Dizzy's Club 9, Cassette 8, The Laundromat 8, The Wood Shop 5, Birdland 5 (name-only
lines), Jazz at Lincoln Center 4, Scholes Street Studio 4. Full list: [`docs/linking/review-unmatched.md`](review-unmatched.md).

## End-of-stage add-ons

Run inside `python -m musicmap.linking.outputs` (no extra command):

| Add-on | Reads | Writes | Feeds back |
|---|---|---|---|
| Closed-venue check | decisions, scored pairs | `closed_venue_review.parquet`, `docs/linking/closed-venue-review.md` | person reviews → `set_status` in `data/curated/venues.csv` |
| Rooms/aliases ledger | confident events placed at a confirmed venue by match or address, named differently | `ledger/relation_observations.parquet`, `ledger/venue_relations.parquet` | confirmed names (4+ events, 2+ sources, no conflict) → extra venue names in `prep` |
| Venue id ledger | mapped events' event-source venue ids | `ledger/id_observations.parquet`, `ledger/venue_ids.parquet`, `docs/events/2-dedupe/venue-id-accuracy.md` | highly-certain ids → +1.5 score; unlinked highly-certain ids → platform signal; conflict ids ignored |

Rules: observations accumulate across runs (deduplicated by event); a run reads only entries from earlier days; the
relations ledger never feeds the id ledger. The final dataset (`event_points`, view `map_points`) adds trusted
performers' cards and leaves the room out of the map view.
