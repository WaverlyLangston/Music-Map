# Performer dataset — review and audit (December 2026)

All figures are **self-estimates**: Claude built the pipeline, reviewed every proposal and ran the audit.

## Funnel

| Step | Count | Main reasons for dropping out |
|---|---|---|
| Performers shown on the 1,332 displayable events | 2,011 keys | 1,547 carry no identity link in a performer field (no website / streaming link from any source) |
| Candidates (an identity link attached by a source) | 464 | — |
| Proposed by the gate | 90 (93 before the final MusicBrainz passes) | single source with no tie-back 355; no confirmed same-name billing 137; name not on any fetched page 123; MusicBrainz name collision 40; collision check incomplete 13; short / common name without reciprocity 12 (a candidate can fail several) |
| Reviewed by Claude | 93 (batches b1 = 60, b2 = 33) | wrong 1 ("Mel": a German artist's site on a fragment of "Mel and The Tall Boys"); unsure 1 ("Sarah King": Vermont folk singer's site on a Brooklyn jazz singer); 3 judged correct then dropped by the stricter final MusicBrainz checks (Big Shrimp, Benito Gonzalez collisions; Nick Finzer search incomplete) |
| **Admitted** | **88** | — |

Admitted by act type: 51 solo, 37 band. Identity basis: all 88 by reciprocity (86 mutual site ↔ YouTube channel / Bandcamp;
Luna and Static Dress also by a DoNYC website and Eventbrite Spotify that cross-link). None by two-source agreement
alone. Anchor links: 190 (website 87, YouTube 63, Bandcamp 37, Spotify 3); supporting DoNYC artist IDs 88.

## Event links

111 performer–event links on 103 displayable events (6 past, 105 upcoming as of 2026-12-03); 109 backed by the
observation that carries the matched link, 2 by the selling platform's lineup (Dice). Headliner 81, support 30.
Name-only and variant-name billings ("X Trio", "X Quartet") are logged as `possible_event` in `performer_evidence`.
Every link was read in the review packets and the audit (`review/event_labels.csv`).

## Audit

Every admitted performer (88 < 100, so all) re-checked from the fetched pages: identity, display name, each anchor link,
each event link (`work/audit_a1.txt`, `work/audit_a2.txt`; labels `review/audit_a1.csv`, `review/audit_a2.csv`).
Unclear counts as wrong.

| Iteration | Measure | Correct / n | Rate | Wilson 95% | Target |
|---|---|---|---|---|---|
| a1 | performers | 88 / 88 | 100% | 95.8–100 | ≥99.5%, lower bound ≥98%: rate met, **lower bound not reachable with n = 88** |
| a1 | anchor links | 189 / 190 | 99.47% | 97.1–99.9 | ≥99.5%: **missed** |
| a1 | event links | 111 / 111 | 100% | 96.7–100 | ≥99%: met |
| a2 | anchor links | 190 / 190 | 100% | 98.0–100 | met |

Error in a1: Roberta Piket's YouTube anchor was stored as `youtube:c:subscription_center` (a subscribe link). Fix:
`urls.py` reads `subscription_center?add_user=<user>` as `youtube:user:<user>`, and the gate re-normalises fetched
outbound links with the current classifier; re-checked in a2.

Notes from the audit (not errors in this dataset): Cinder Well's Dec 10 show exists as two events in the event stage
(Saint Vitus / Saint Vitus Bar); Magnolia Boulevard's Dec 17 event venue may be wrong (Groove vs Bleecker Bell). A few
web spot checks (Big Shrimp at Mercury Lounge, Magnolia Boulevard, Paper Lady, Touchdown Jesus, Jam Young's Dec 6 bill)
agreed with the data.

## Vetting sheet

All 88 admitted performers, highest risk first (short names, single reciprocity match, MusicBrainz collisions, no
MusicBrainz entry), with links, linked events and a correct / wrong / unclear dropdown, for Waverly:
https://claude.ai/artifact/VAAA3C6sKtrmwFgSbXWj4P (unlabelled).
