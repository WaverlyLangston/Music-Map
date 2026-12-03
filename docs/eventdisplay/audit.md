# Event display info — audit (self-estimates)

Each audit is a fresh stratified random sample (events used in earlier reviews or audits excluded): displayable events
stratified by single/multi-source × first source, the rest by fit class; series parents excluded. For every shown
field Claude judged correct / wrong / unclear against all stored values and the fetched-page facts; **unclear counts
as wrong**. Map fit judged in / out / borderline (borderline counts as not in). Wilson 95% intervals. Ticket and info
links were judged from the stored check (live/redirected, same-event verdict, host) — pages were not reopened.
Labels: `data/eventdisplay/review/audit_{1,2,3}.csv`; rates: `audit_{k}_rates.csv`.

Targets: shown values ≥97% (lower bound ≥93%); date and time ≥99% (lower bound ≥96%); map fit: displayable events
truly in scope ≥97% (lower bound ≥93%).

## Iteration 1 (330 events: 175 displayable, 155 others)

| Field | Judged | Correct | Rate | 95% CI |
|---|---|---|---|---|
| name | 266 | 263 | 98.9% | 96.7–99.6 |
| performers | 242 | 211 | 87.2% | 82.4–90.8 |
| date | 328 | 328 | 100% | 98.8–100 |
| start | 235 | 233 | 99.1% | 97.0–99.8 |
| doors | 43 | 43 | 100% | 91.8–100 |
| venue name | 305 | 298 | 97.7% | 95.3–98.9 |
| ticket link | 174 | 174 | 100% | 97.8–100 |
| info link | 250 | 250 | 100% | 98.5–100 |
| price | 88 | 88 | 100% | 95.8–100 |
| age policy | 42 | 42 | 100% | 91.6–100 |
| status | 8 | 7 | 87.5% | 52.9–97.8 |
| map fit: fit+likely_fit truly in | 204 | 195 | 95.6% | 91.8–97.7 |
| map fit: out truly out | 23 | 23 | 100% | 85.7–100 |

Errors: performers — event/series names split from titles ("Jam in the Cafe", "Faculty Recital", "Comfort and Joy"),
Songkick noisy headliners, fragments ("Jr. Big Band", "Ramirez"), billing order, missing first-billed acts; venue —
Smalls / Mezzrow / Jazzcultural disagreements (unclear); fit — DJ nights at music venues, a drag night, a comedian
with a band, karaoke with a live band. Fixes for iteration 2: event-wording and Songkick-only penalties, title-order
billing, lineup completion from list titles, fragment removal, price-like titles generic, venue DJ share feature,
karaoke/comedy caps, fit model refit on 560 labels.

## Iteration 2 (235 events: 164 displayable, 71 others)

| Field | Judged | Correct | Rate | 95% CI |
|---|---|---|---|---|
| name | 202 | 202 | 100% | 98.1–100 |
| performers | 191 | 179 | 93.7% | 89.3–96.4 |
| date | 235 | 235 | 100% | 98.4–100 |
| start | 164 | 163 | 99.4% | 96.6–99.9 |
| venue name | 221 | 221 | 100% | 98.3–100 |
| ticket / info link | 115 / 176 | all | 100% | 96.8 / 97.9–100 |
| price / age / doors / status | 48 / 35 / 27 / 6 | all | 100% | 92.6 / 90.1 / 87.5 / 61.0–100 |
| map fit: fit+likely_fit truly in | 180 | 169 | 93.9% | 89.4–96.6 |

Fit errors: comedians and podcasts listed by Songkick / Oh My Rockness as music (Jerry Seinfeld ×2, Chicks in the
Office, a live podcast), DJ nights (Emo Night, GorillaT, William Black). Fixes for iteration 3: emo-night / club-night
DJ wording, podcast/talk wording, "single bare act from Songkick-style feeds" feature, comma lists split, refit on
760 labels.

## Iteration 3 — final (237 events: 162 displayable, 75 others)

| Field | Judged | Correct | Rate | 95% CI | Target met |
|---|---|---|---|---|---|
| name | 209 | 208 | 99.5% | 97.3–99.9 | yes |
| performers | 194 | 180 | 92.8% | 88.3–95.7 | **no** |
| date | 237 | 237 | 100% | 98.4–100 | yes |
| start | 161 | 161 | 100% | 97.7–100 | yes |
| doors | 28 | 28 | 100% | 87.9–100 | point yes, bound low (small n) |
| venue name | 220 | 220 | 100% | 98.3–100 | yes |
| ticket link | 117 | 117 | 100% | 96.8–100 | yes |
| info link | 172 | 172 | 100% | 97.8–100 | yes |
| price | 61 | 61 | 100% | 94.1–100 | yes |
| age policy | 34 | 34 | 100% | 89.9–100 | point yes, bound low (small n) |
| status | 6 | 6 | 100% | 61.0–100 | too few to judge |
| **map fit: fit+likely_fit truly in** | 178 | 175 | **98.3%** | 95.2–99.4 | yes |
| map fit: out truly out | 12 | 12 | 100% | 75.8–100 | point yes |

In-scope events classed `unlikely_fit`/`out` (missed): 3 of 189 judged in (iteration 2: 4 of 183; iteration 1: 10 of
230). `date_unconfirmed` events checked: 2 (iteration 1), both lack a confirmable date.

Stopping rule reached (3 iterations). **Performers stays below target**: remaining errors are title/programme names
taken as acts ("its annual Messiah Sing", "Storytellers Set", "Between Jazz & Rap"), fragments ("Henry Fraser (w/
Brandon Seabrook"), unsplit "A + B" names and incomplete lineups. Fit errors left: Horse Meat Disco and a DJ "Girls
Night" (DJ events without DJ wording), and an outside-NYC venue (Tarrytown) not caught.

## Description choice (light self-check)

40 events with two candidates, judged from public excerpts and the stored features: the best pointer was at least as
good as the second in 35 (87.5%). Misses: a Songkick template ("X at Venue at time") preferred over a DoNYC template
that names more acts.

## Vetting sheet for a person

100 events (40 displayable multi-source, 25 borderline fit, 20 flagged and not displayable, 15 displayable
single-source; none from the review or audit samples): https://claude.ai/artifact/9zWCbnobjzKEhZxrvLtai2 — display
values next to their top alternatives and links, fit class and reasons, a correct/wrong/unclear dropdown per field and
an in/out/borderline dropdown for fit. Source CSV: `data/eventdisplay/work/event_vetting.csv` (gitignored).
