# Open decisions — performer pipeline

Questions that would change the output, waiting on Waverly. Defaults in use are noted; the strictest option is always
the default.

| # | Question | Default in use | Affects |
|---|---|---|---|
| 1 | **Vetting sheets:** label the performer sheet https://claude.ai/artifact/VAAA3C6sKtrmwFgSbXWj4P (88) and the display-values sheet https://claude.ai/artifact/MmHbs18JfzRWSvDnunV9gv (115). They are the only independent checks ([checks.md](checks.md)) | Unlabelled; all rates are self-estimates | Reported rates, rule fixes |
| 2 | **One-way links as reciprocity:** does a link from the performer's own site to a streaming profile showing the same name count? | No (strict) | +145 reviewable candidates; more Spotify / Apple names for display |
| 3 | **Second link source:** free keys for Bandsintown / Songkick artist APIs or Ticketmaster attractions | None | Two-family agreement becomes possible |
| 4 | **Split entities** (same name, two ids: website vs Spotify; 7 in December): join them with an id redirect table | Documented only (Waverly, 2026-12-04) | Fewer duplicate performers; confidence adds up across links |
| 5 | **Held highly-certain performers (15):** none of their links shows their name | Off the card (`display_ok = false`) | Alternative: name only, no links |
| 6 | **Website-only all-caps styling** (JON McLAUGHLIN, CRENSHAW) | Kept per the rule (a name field on their only own profile), flagged | Alternative: a mixed-case listing form wins when the only own-media evidence is a website |
| 7 | **Performer submissions** (`performer_submitted` tier, reserved): how performers submit or confirm their own information | Not built | Becomes the most authoritative tier |
| 8 | **Performer data back into events:** improve an event listing (performer names, links) only when the event–performer match is certain and the performer's information is better; otherwise events show what the event pipeline selected (Waverly, 2026-12-03) | Not built; event listings unchanged | Event display values, map fit (act types) |
| 9 | **Genres, home base, members, images** for display | Out for now (genres are collected in the ledger) | Card content, map filters |
| 10 | **Weekly runs:** performers rerun after each event run (stages 1–3 are rerunnable; review is needed only for new proposals) | Manual | Freshness |
| 11 | **Prompts and quotes cleanup:** planning messages are quoted verbatim in [prompts/README.md](prompts/README.md) | Verbatim | Readability |

## Settled
- Accuracy over size; no minimum count. Variants separate; no member relations (2026-12-03).
- Confidence scale 2 / 3 / 4+ from independent sightings; one id for life with `confirmed` and `confidence_level` as
  fields; highly-certain performers link events by the same name + link (2026-12-03).
- Display: confirmed + highly certain only; the performer's own styling; one link per site, two → blank; Instagram,
  ticketing, genres and other descriptive fields out for now; best two bio pointers only (2026-12-03).
- No Spotify API or any paid account or key (2026-12-03).
