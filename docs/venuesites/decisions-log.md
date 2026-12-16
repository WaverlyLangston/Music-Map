
## 2026-12-12 — performers named only in description prose; drag nights with a DJ (Waverly)
- Performers that a venue names only in an event's description prose (not in the title or a lineup list) are **not required** for acceptance: performers stay empty and the gap is noted (prose parsing risks wrong names).
- Drag / burlesque nights count as music events **when their own text bills a DJ or a dance party** (Starr Bar "Bite Me! Drag Show" with DJ Mizz Pepperz). Config key `exclude_keep_text`.

## 2026-12-12 — open decisions 11–14 (Waverly)
- **11 SmallsLIVE prices (VS4):** leave as is (no price unless the room's page or its linked TicketWeb page shows one). Future: with regular site checks, split the TicketWeb pulls into small slices across runs (noted in rules.md VS4).
- **12 Berlin "Album Listening Party":** not an album release; `event_type` stays empty ("listening party" is a different kind of event).
- **13 Five Spot NYE:** the site describes events in the first horizontal image carousel the visitor flips through; read it (see Five Spot notes).
- **14 Phase 2 ordering:** Basement and Rubulad moved to the top by hand for now (`diy.py` MANUAL_TOP).
- Five Spot carousel built (v4): the home page's first panel is an Instagram feed; each image caption opens 'DEC 20 (SUN.) [BAND]'. Run 48961571313: 7 cards, all on nights the shows page already lists, names agree (recorded as `extras.carousel_name`); no December 30–31 show in either as of 2026-12-12. A card for a night the shows page lacks becomes its own event. No accepted fields changed (stable 13/13 slots), so no re-check.

## 2026-12-12 — DICE venues: checked in the built-in browser, on hold (Waverly)
- DICE's robots.txt blocks ClaudeBot site-wide, so WebFetch checkers cannot open dice.fm (checker pd1: nothing verifiable). Our collector's user agent is not blocked (no robots flags).
- Decision: the checker reads dice.fm pages in the built-in browser on Waverly's computer. **On hold** until she can run the Claude desktop app. The 10 DICE configs stay `building` (not emitted).
- Defects pd1 found in the data, fixed in dice_venue v4: roles reversed (playing order), duplicate act, $0 DICE tickets marked free, doors time unlabeled, fees-included prices unlabeled, non-music events by DICE tags.
- 2026-12-13 batch 4: The DL accepted (15/15, p2b4b). 3 Dollar Bill open (labeled description lineups, a contest prize, one doors time). Elsewhere deferred to an elsewhere.club collector (Eventbrite titles miss most acts; its 6 PM is the door time).

## 2026-12-15 — DICE accepted via the built-in browser; 3 Dollar Bill accepted; scrapercheck reconcile
- DICE checks ran in the built-in browser on Waverly's desktop (pd2 → pd3 → final). Accepted (11): Union Pool, Pianos, Sleepwalk, Saint Vitus, Cassette, Gold Sounds, The Delancey, Public Records, The Sultan Room, Alphaville, Rough Trade NYC. Madame X: no December music event left after excluding its drag show (held). Basement deferred.
- 3 Dollar Bill accepted (labeled lineups, Squarespace v15).
- Scrapercheck reconcile (`scrapercheck-reconcile.md`): Village Vanguard nb-hyphen date ranges fixed (a week had collapsed to one night); the rest are site changes, second-source fields or conventions — listed in `future-work.md`.
