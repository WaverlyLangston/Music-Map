# Scrapercheck vs accepted venues — reconcile (2026-12-15)

> **Retired 2026-12-16.** Open items now live in [docs/QUEUE.md](../QUEUE.md); this file stays as the detail behind them. Add nothing new here.

Scored `scrapercheck/samples/` (hand-read 2026-12-14, Claude duet) against fresh runs (49700901962) for the accepted
venues that showed core-field differences. Overall: 170/174 sampled shows found, 94% of core fields right.

## Fixed
- **Village Vanguard:** the site writes date ranges with a non-breaking hyphen ("DECEMBER 15 ‑ DECEMBER 20"), so the
  Kenny Barron Sextet week was read as one night (Dec 16–20 missing). Range split now accepts U+2010/U+2011. Also: a
  block whose own button says "Sold Out" is marked sold out (the page currently shows TICKETS on every block).

## Site changed since the sample (no defect)
- Village Vanguard: the Monday Vanguard Jazz Orchestra block is no longer on the page.
- The Jazz Gallery: Tyshawn Sorey's lineup now lists three players (Emmanuel Michael dropped).
- Bar Bayeux: "Justin Henry" vs the sample's "Justin Henery" (spelling as the page shows it now; recheck).

## Not on the venue page (second source needed)
- Village Vanguard sold-out status lives only on SquadUp (future: SquadUp as a second source).
- SmallsLIVE doors (17:30) came from TicketWeb event pages, which return 403 after ~30 requests (VS4; future work:
  slice the TicketWeb pulls across scheduled runs).

## Conventions to settle (future work)
- `event_name` cleaning: "Live Music! Marxman" (Peck Slip), "TJG Signature Series presents TYSHAWN SOREY" (Jazz
  Gallery), room suffix "Joonbug NYE 2027 (The Roof)" (Superior Ingredients). The samples expect the bare act name.
- Close Up "Set 10:30pm, Session 11:30pm": the sample counts the 11:30 session as a second start.
- Sidemen listed only in descriptions (IBeam Michel Gentile FLOW, One Flight Up Asaf Yuria) and a DJ named in prose
  (Friends and Lovers Salsa Na'Ma) — not required under Waverly's 12-12 prose rule, unless they are a lineup list.
- One Flight Up "The Anaïs Reno Quartet": the sample names the leader (Anaïs Reno), ours the group.
