# One filter stage: branch `filters-one-stage` compared with the live flow (2026-12-30)

**Not live.** Same listings as the live map (no new collection), December 27 to February 28. The old code was run again first and gave exactly the live result,
so the differences below come from this branch.

| | Live | Branch |
|---|---|---|
| Shows on the map | 4,581 | 4,606 |
| Shows gained / lost | | 25 / 0 |
| Venues with a show | 242 | 242 |
| Venue-site listings kept | 4,393 | 4,476 (83 were dropped) |
| Same show under a new id | | 14 |
| Display step (build only / whole step) | 10.8 min | 12.4 min (whole step) |
| Tests | 422 | 434 |

## What changed
- Collection checks only New York and the dates. Everything else is kept and tagged (rules FT1-FT4, [rules.md](../../rules.md)).
- One stage filters: `musicmap/eventdisplay/filters.py`. The two Eventbrite venue readers and every other venue reader's music rules now tag too.
- "Location unknown" listings are kept, so matching or linking can place them. A bug that hid the note on listings without a lineup is fixed.
- Later rules corrected: a word in a description no longer decides (FT5-FT8); New Year wording at music rooms (FT9); "decades" added to the theme-party list, as
  the DJ rule already said.
- City permits and Parks events keep their music-word request.

## What it shows
- 83 venue-site listings the old collection dropped came back. 17 are karaoke, dueling pianos and similar, 1 a comedy title: still out. 24 belong to shows now on the map,
  most of which other sources already listed.
- Most gains come from the corrected later rules, not from the extra listings.
- Tagged as comedy in the title or category: 548 listings, none on the map.

## Not measured yet
The other sources' dropped listings were never saved (1,360 dropped by a filter and 174 for an unknown place in the last run, venue sites not included). Their effect shows only after a new collection run.
The venue readers' own rules likewise: their code is tested on saved samples, not on live pages.

## Known gaps
- 14 shows get a new id because event matching was recalculated; a star saved on one of them would be lost.
- The Men Who Laugh (Young Ethel's, January 8) is still held: the band's name reads as comedy.
- Union Hall's and Brooklyn Art Haus's 102 earlier decisions come out the same in a test.

## Future analysis
- `data/eventdisplay/filter_log.parquet`: every listing, its tags, and what set it aside.
- `data/eventdisplay/filter_report.csv`: per rule, place of the word and source: tagged, set aside, dropped before, judged music, on the map. Copy of this run:
  `tags-by-rule-and-source.csv`. Printed by `python -m musicmap.eventdisplay.filters`, and by every linking run.
- Each source's collection statistics count tags (`tagged_<rule>_<tag>`).

## Shows gained
| Date | Venue | Show | Before |
|---|---|---|---|
| 2027-01-05 7 pm | 54 Below | Linda Eder: Play It Forward | held by the music filter |
| 2027-01-31 7 pm | 54 Below | Linda Eder: Play It Forward | held by the music filter |
| 2027-01-15 7 pm | Baby's All Right | Chicha Libre | held for another reason (name, acts or place) |
| 2026-12-31 11 pm | Birdland | Birdland Big Band New Year's Eve with Special Guest Emma Smith | held by the music filter |
| 2027-01-15 9:30 pm | Birdland | Kate Kortum | held by the music filter |
| 2027-01-15 7 pm | Birdland | Kate Kortum | held by the music filter |
| 2027-02-21 5:30 pm | Birdland | Jon Gordon Nonet | held by the music filter |
| 2026-12-31 10 pm | Brooklyn Paramount | Reggae Fest | held by the music filter |
| 2026-12-31 10 pm | Brooklyn Steel | William Black | held by the music filter |
| 2027-01-27 9 pm | Dizzy's Club | Anderson Brothers Play Early Ellington | held by the music filter |
| 2027-02-05 10 pm | Knockdown Center | Zack Fox | held for another reason (name, acts or place) |
| 2026-12-31 9 pm | Night Club 101 | BEEN CATCHER, ILMHAY, James Ivy DJ | held for another reason (name, acts or place) |
| 2027-01-30 8 pm | Outer Heaven | Outer Heaven presents: Fundido - gabby cocco | held by the music filter |
| 2027-01-15 10 pm | Pacha New York | Âme DJ, Red Axes, Pachanga Boys | held by the music filter |
| 2027-01-08 9:30 pm | Paragon | Galcher Lustwerk, DJ SWISHA b2b JEWELSSEA, DAY/DEM | not collected, or a set that was missing |
| 2027-01-30 9:30 pm | Paragon | OOMFCON: Amarji King, BEARCAT, DJ Freedem + | held for another reason (name, acts or place) |
| 2027-01-21 6 pm | SOB's | The G Simone Experience: Birthday Celebration | held for another reason (name, acts or place) |
| 2026-12-30 9 pm | Shrine | Farafina Grooves | held by the music filter |
| 2027-01-28 7 pm | Shrine | Robin Hackett | held by the music filter |
| 2026-12-28 8 pm | Smoke | COUNTDOWN COLTRANE FESTIVAL: A Supreme Blue: Inspired by “A Love Supreme” and “Kind of Blue” | not collected, or a set that was missing |
| 2026-12-28 10 pm | Smoke | COUNTDOWN COLTRANE FESTIVAL: A Supreme Blue: Inspired by “A Love Supreme” and “Kind of Blue” | held by the music filter |
| 2027-01-03 8 pm | Smoke | COUNTDOWN COLTRANE FESTIVAL: A Supreme Blue: Inspired by “A Love Supreme” and “Kind of Blue” | held by the music filter |
| 2027-01-08 8 pm | Smoke | COUNTDOWN COLTRANE FESTIVAL: James Carter Quintet | not collected, or a set that was missing |
| 2027-01-09 10 pm | Smoke | COUNTDOWN COLTRANE FESTIVAL: James Carter Quintet | not collected, or a set that was missing |
| 2027-01-24 6 pm | The Cutting Room | "NOT Just Sinatra" starring Steven Maglio & his Big Band Orchestra | held by the music filter |
