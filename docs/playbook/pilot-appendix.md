# Appendix — lessons from the LES pilot that still apply

The pilot (three LES / East Village ZIPs, Nov 2026) is archived; see `archive/les-pilot/README.md`.
Only these carry over to the venue pipeline or to a future events stage:

- **Splink alone over-trusts shared buildings** (pilot E2): links from Splink only needed name similarity ≥ 60.
  The citywide dedupe solved the same problem with one ordinal location comparison and name rules.
- **Write parsers per platform** (E3): JSON-LD, the `tw-*` WordPress ticketing plugin, WordPress event cards,
  Ticketweb, Dice `__NEXT_DATA__` (prices in cents), Squarespace, VenuePilot. These live on in `musicmap/parsers.py`.
- **Targeted lookups beat blind crawling** (E6): look up names already known on DoNYC / OMR / Dice venue pages.
- **Data-quality pass** (E7): name links need a near-exact whole-name match (token-set similarity matched "Heaven",
  a London club, to Lucinda's licence alias "HEAVEN CAN WAIT"); split multi-DBA aliases; drop legal-entity names from
  the name index; choose phones by vote across sources and drop single-source out-of-area numbers; prefer a
  mixed-case spelling from another source; show "time TBA" rather than guessing an implausible a.m. start.
- **Blocked in the pilot and still blocked:** Eventbrite (405), Resident Advisor (403), Bandsintown (403),
  OMR shows API (401), Hot House (JS-rendered).
