# The Wood Shop (v_4ec46faf2f6d) — acceptance check, 2026-12-24

**Verdict: NOT ACCEPTED** (one field error)

## Recall
- Reference list: thebrooklynmonarch.com/shows (KYD embed) filtered to "The Wood Shop" = 18 events in Jan 1 – Feb 28, 2027; DICE venue page lists 0.
- Collector rows: 18. Matched on date+title: 18/18 → **recall 100%**. Misses: none.
- Non-music rows: none (STIMULATE, KLUBHAUS, IKU, LSB+DRS, Luci, DJ Gera, Medicine Place are DJ/party nights → music).
- Other-room rows: none (all 18 KYD pages show The Wood Shop, 21a Meadow St).

## Field check (all 18 KYD event pages opened)
- date, title, price_min/max (single on-sale all-in tier each; sold-out tiers on IKU, Space Age, DJ Gera correctly ignored), status (scheduled), links: all match.
- start: 17/18 match.

## Errors
1. **Paper Skies, 2027-01-29: start blank in collector; KYD event page shows "Fri, Jan 29 at 7:00PM" (calendar also 7:00PM). Expected start 19:00.**

Files: /home/claude/check/v_4ec46faf2f6d/sample.yaml
