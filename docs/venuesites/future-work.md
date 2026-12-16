# Venue sites — future work (flagged 2026-12-15, Waverly)

> **Retired 2026-12-16.** Open items now live in [docs/QUEUE.md](../QUEUE.md); this file stays as the detail behind them. Add nothing new here.

Not scheduled; pick up when Waverly says so.

1. **Side collectors through acceptance** (`sidework/`, all marked not vetted): AEG Presents (Racket, Webster Hall,
   Brooklyn Steel, Terminal 5), Tockify (Seeds, The Red Lion, Sunny's), 10 WordPress drafts, 29 custom-site drafts.
   Each needs the full process: a separate checker, two runs compared with `accept.py stability`, ~30 events per venue.
   AEG and Tockify first. Venues claimed by side work: `sidework/claims.csv`.
2. **Config-only venues from the inventory** (`inventory/platform_summary.csv`): DICE 93 (after the browser check
   works), Eventbrite organizers 61, Squarespace 49, WordPress The Events Calendar 33, JSON-LD 28, Google Calendar 9,
   Inffuse 11, VenuePilot 3.
3. **Custom collectors** for high-ranked custom sites: Elsewhere (elsewhere.club, deferred from batch 4), Rubulad,
   ShapeShifter Lab and the rest of the inventory's custom sites; Wix Events (38 venues, no collector).
4. **Open defects at built venues:** The Broadway, Bowery Palace, An Beal Bocht, Market Hotel / Trans-Pecos (JS
   widget), Hart Bar (robots-disallowed calendar embed), Brooklyn Art Haus, Soho Live, Basement, Judson, Purgatory,
   Union Hall, pinkFROG, Good Room, Roulette; Phase 1: LunAtico, Groove, Sour Mouse, Five Spot NYE roles, Terra Blues
   co-leader roles.
5. **Performer pipeline:** local review and build after the Actions fetch (`c122507`).
6. **Regular runs:** accepted venues are collected only when a session triggers them; set up a schedule (and slice the
   SmallsLIVE TicketWeb pulls across runs, rules VS4).
7. **Scrapercheck conventions** (see `docs/venuesites/scrapercheck-reconcile.md`): event_name cleaning of "presents" /
   "Live Music!" prefixes; sidemen listed in descriptions.
8. **Waiting on Waverly:** vetting sheet labels; Smalls jam "Free" and Cafe Wha? NYE price; LunAtico / Zinc Bar access;
   JALC Main Stage pricing.
9. **Vetting tabs** for The DL, 3 Dollar Bill and the 11 DICE venues; review the conflicts list (102 → 123 after VS9).
10. **Madame X** (DICE): no December music event after excluding its drag show; re-check when it lists one.
