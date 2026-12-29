# Link rules LK1–LK4 (DRAFT, not vetted)

Status: draft by vet-venue-map-work, 2026-12-27, queue row d-19. Not vetted. **Off by default**
(`config/link_rules.json`, `"enabled": false`), so rebuilds keep today's links until Waverly turns it on; then rebuild.
`MUSICMAP_LINK_RULES=1` (or `0`) overrides the file for one run. Nothing was rebuilt or emitted from this change. With
the rules off, a local run gives today's links except where two addresses of the same page tie on score and the
other one is picked (24 links, same confidence; the pipeline's row order is not fixed, and two plain runs also differ
in a few names and prices). Code: `musicmap/eventdisplay/linkinfo.py` (LK1–LK4 helpers),
`build.py` `url_candidates()` / `choose_links()` / the link choice in `main()`, `actions.py` `check()`, `targets.py`.
Tests: `tests/test_link_rules_lk.py`, fixture `tests/fixtures/link_check_2026-12-26_bad.csv`.

## Why
The map link check of 2026-12-26 (all 3,067 links shown from Dec 26 to Feb 28; results in the project's
`link-check/` folder) found 76 shows with a bad link. Causes:
- the link check judged pages by HTTP status only, so pages that answer 200 but say "not found" passed;
- addresses that are never one show's page (search results, calendar files, widget files, festival-wide pages) were
  scored like event pages, and the "generic page" penalty skipped ticket sellers;
- refused or never-read pages scored nearly as well as pages that were read and worked.

Waverly (2026-12-27): keep the current priorities, but make sure links work, prioritize links that work, and don't
show broken ones.

## Rules
| id | Rule |
|---|---|
| LK1 | Eventim / See Tickets white-label addresses (`wl.eventim.us`, `wl.seetickets.us`) are rewritten to `https://www.eventim.us/event/<slug>/<id>` before checking and choosing. The white-label pages answer 200 with the show in their metadata, then say "This white label event URL does not exist." (checked 2026-12-26, 4 of 47 and in a browser; the www.eventim.us page for Kiwi Jr. sold tickets). A stored check of a white-label page counts as dead. |
| LK2 | Never a candidate: search results (`/search`, `?q=`), calendar files (`.ics`, `/calendar/ical/`), Wix embed files (`filesusr.com`), festival-wide pages (Winter Jazzfest `marathon` pages; Waverly 2026-12-21: events at venues, not festivals). One show's page on a festival site is kept. |
| LK3 | A page that answered but says it is gone counts as dead: a title or og:title with "page not found", "404", "does not exist", "no longer available", "has not launched" and similar; a Viewcy page titled only "Viewcy". A page read with no title and no event data, on a host whose pages normally show both, counts as `empty` (not working). `check()` now records soft 404s as dead for future runs. |
| LK4 | A link "works" when it was read and is not gone, or when it wasn't read (refused, skipped, never fetched) and its host is trusted: at least 5 pages read, at least 90% working. Order is unchanged (ES4 scores first); among equal scores a working link goes first, and a working ticket link that clears the bar (0.70) is chosen over a higher one that doesn't work. A ticket link that doesn't work gives way to a working page for the same show on the venue's own site or a box office, never to an aggregator listing. A link known to be broken is never shown; when nothing working is left and nothing unknown clears the bar, the show has no link. |
| LK5 | A ticket address that lost its subdomain gets it back before checking and choosing: `dice.fm/<code>` → `link.dice.fm`, `jazz.org/<n>/<n>` → `ticketing.jazz.org`, `venuepilot.com/e/…` → `tickets.venuepilot.com`. DoNYC prints them bare, and the bare address is a 404 (2026-12-28: 496 links). |

## Effect with the rules on (local run of `eventdisplay.build` on main 13cd0e5 data, 2026-12-27; not pushed)
- 263 shows (Dec 26–Feb 28) change link. 74 of the 76 bad links are gone: 58 now show a working or more direct link
  (See Tickets / Eventim pages for Baby's All Right and TV Eye, 3 Dollar Bill's own pages, the real TicketWeb pages for
  The Iridium), 16 show no link (Viewcy 404s at Close Up and Barbès, Bar Freda's widget, Branded Saloon's calendar
  file, two Winter Jazzfest marathon pages, a KYD page not launched, 4 Baby's All Right / TV Eye shows with no other link
  that clears the bar).
- Not caught (nothing in the saved check shows them): Smalls page for another date (Vanisha Gould, Jan 19), an
  Eventbrite show whose page said cancelled on Dec 21.
- Side effect to review: 189 other shows change because their ticket site can't be read by our check and the venue's
  own page can — Ticketmaster → Mercury Lounge / Bowery Ballroom pages (81), OvationTix → Jazz Gallery / Roulette
  pages (45), AXS → Webster Hall / Racket pages (26); the rest are same-site ties (KYD short link → its event page 14,
  TicketWeb 8, Ticketmaster 5, Jazz at Lincoln Center 5).

## LS1–LS3: the link check right after collection (added 2026-12-28, refresh-2026-12-28)
Order for every run from now on: collect → **link check** → matching → display. Code `musicmap/eventdisplay/linkstate.py`,
`targets.py obs`, `actions.py check()`, `eventdedupe/prep.py load()`; tests `tests/test_link_state.py`. Same switch as LK1–LK4.
| id | Rule |
|---|---|
| LS1 | Each page is `live` (read, shows something), `dead` (404, 410, or it says it is gone, LK3) or `unchecked` (refused, server error, timeout, not opened). Unchecked is unknown, not dead. Before 2026-12-28 every 4xx/5xx counted as dead. A host with 10+ pages read and over half gone is answering our checker, so its dead pages count as unchecked. |
| LS2 | A listing is dead when its own page is dead; a dead ticket link alone only removes the link. A venue's own calendar entry stays (the calendar was read minutes earlier). |
| LS3 | Matching leaves dead listings out, so support counts live and unchecked listings only (`data/eventdedupe/dead_listings.csv`). |

LK1–LK4 were turned on for refresh-2026-12-28 on Waverly's instruction; the result waits for her review.

## Waverly, 2026-12-29: venue pages are good links
Confirmed for shows whose ticket site cannot be read: link to the venue's page. Venue sites are probably the best source
of information and links; a working ticket link is still useful for convenience and is shown when there is one. ES4 and
LK4 already do this, so no code changed.
