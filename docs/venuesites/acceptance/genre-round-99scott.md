# 99 Scott (v_dc01ebc248b5) acceptance check — 2026-12-24T00:32:09Z

**Verdict: ACCEPTED**

- Recall: 7/7 = 100% (date + title). Misses: none. Non-music rows kept: none.
- Sources: DICE Main Room (7 events in window), DICE Inner Space (no events listed), 99scott.com (no public event calendar; booking pages only).
- Field check (date, start, doors, title, price_min, status, ticket link): all 7 rows match DICE.
  - Start = doors on all rows (DICE shows doors only), per convention. Jan 30 doors 22:30 correctly captured.
  - Sold out: MADDIX (Jan 23) and camoufly (Jan 30) show only a wait-list tier; CSV sold_out matches.
  - price_min matches the lowest DICE price incl. fees for all rows (From $93.12, From $21.89 included).
  - Lineups match DICE order (single headliner each).
- Errors: none.
- Minor observation (not a checked field): CSV room column is blank; all events are Main Room per DICE.
