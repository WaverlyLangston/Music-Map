# Venue sites we can't currently collect (as of 2026-12-11)

"Events" is the venue's weighted December event count from the priority ranking (`data/venuesites/priority.csv`).
Requests come from GitHub Actions runners. We never sign in, solve CAPTCHAs or get around bot walls.

## Bot walls and blocks (the server refuses us)
| Rank | Venue | venue_id | URL | Block | Events |
|---|---|---|---|---|---|
| 8 | Zinc Bar | v_eeb3b10ce2d4 | https://zincbar.com/ | no response in discovery, HTTP 403 in collection runs; a bespoke collector is built (from inspecting the site in a browser) but can't run from Actions | 32 |
| 22 | Brooklyn Bowl | v_558b52e9af0c | https://www.brooklynbowl.com/ | HTTP 429 rate limit on first request (bot protection) | 27 |
| 23 | The Juilliard School | v_0aed275607cb | https://www.juilliard.edu/stage-beyond/performance/calendar | HTTP 403 | 29 |
| 33 | Brooklyn Music Kitchen | v_6b21ab283597 | https://brooklynmusickitchen.com/ (also `/events/?ical=1`) | connection refused from Actions (HTTP 0) | 22 |
| 35 | TV Eye | v_37476141178c | https://tveyenyc.com/ ; SeeTickets pages | HTTP 403 on both | 17 |
| 39 | The Bell House | v_199419a931f0 | https://www.thebellhouseny.com/ | HTTP 429 rate limit | 14 |

Ticketmaster event pages (Brooklyn Bowl, The Bell House, Mercury Lounge) also refuse Actions (HTTP 0). Those events
come through the event pipeline's Ticketmaster source instead, once its API key is set up.

## Data reachable only in ways robots.txt disallows (not bot walls)
These could be collected if we choose to ignore robots.txt; requests would then be flagged `robots_disallowed`.
| Rank | Venue | What robots.txt blocks | Effect today | Events |
|---|---|---|---|---|
| 18 | Bar LunAtico | `/api/` serving the calendar after the first page | recall 49%, not accepted | 31 |
| 12 | Groove | Wix events API (`/_api/`); pages need a per-visitor token | not collected | 26 |
| 26 | Sour Mouse | same Wix setup as Groove | not collected | 5 |
| — | SmallsLIVE | calendar JSON under `/search/` | none: collected via the sitemap instead (slower) | — |

## Other technical limits (not blocks)
- Jazz at Lincoln Center Main Stage (rank 11): prices only appear on a JavaScript seat map. A headless browser in
  Actions could render it; not tried yet.
