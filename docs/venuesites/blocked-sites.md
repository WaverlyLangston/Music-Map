# Venue sites we can't currently collect, and robots.txt-flagged data (as of 2026-12-11)

"Events" is the venue's weighted December event count from the priority ranking (`data/venuesites/priority.csv`).
Requests come from GitHub Actions runners. We never sign in, solve CAPTCHAs or get around bot walls.

## Bot walls and blocks (the server refuses us)
| Rank | Venue | venue_id | URL | Block | Events |
|---|---|---|---|---|---|
| 8 | Zinc Bar | v_eeb3b10ce2d4 | https://zincbar.com/ | no response in discovery, HTTP 403 in collection runs; a bespoke collector is built (from inspecting the site in a browser) but can't run from Actions. 2026-12-21: Waverly wants to come back to it later; nothing changes for now | 32 |
| 22 | Brooklyn Bowl | v_558b52e9af0c | https://www.brooklynbowl.com/ | HTTP 429 rate limit on first request (bot protection) | 27 |
| 23 | The Juilliard School | v_0aed275607cb | https://www.juilliard.edu/stage-beyond/performance/calendar | HTTP 403 | 29 |
| 33 | Brooklyn Music Kitchen | v_6b21ab283597 | https://brooklynmusickitchen.com/ (also `/events/?ical=1`) | connection refused from Actions (HTTP 0) | 22 |
| 35 | TV Eye | v_37476141178c | https://tveyenyc.com/ ; SeeTickets pages | HTTP 403 on both | 17 |
| 39 | The Bell House | v_199419a931f0 | https://www.thebellhouseny.com/ | HTTP 429 rate limit | 14 |
| 14 | Five Spot Jazz | v_08435fd0cd15 | https://www.fivespotjazz.com/calendar | 2026-12-29: site rebuilt; shows load by script from SquadUP, whose robots.txt disallows `/api` and which answered with a bot check. We did not call the API | 14 |

Ticketmaster event pages (Brooklyn Bowl, The Bell House, Mercury Lounge) also refuse Actions (HTTP 0). Those events
come through the event pipeline's Ticketmaster source instead, once its API key is set up.

## Collected although robots.txt disallows it (flag `robots_disallowed`, since 2026-12-10)
robots.txt is no longer enforced (rule VS5). Each such request is logged and its observations flagged. Counts are
in-window December observations in the latest runs (`robots_disallowed_obs_in_window` in
`data/venuesites/runs/<run>/<venue_id>.json`).
| Venue | What robots.txt disallows | Used for | Flagged events (Dec) |
|---|---|---|---|
| Bar LunAtico | Squarespace `/api/open/GetItemsByMonth` (calendar block's month API) | the whole month (recall was 49% without it) | 54 (emitted) |
| SmallsLIVE (Smalls, Mezzrow, Jazzcultural) | `/search/upcoming-ajax/` calendar JSON | check-only second source (not emitted); agrees with the sitemap walk | 191 (not emitted) |
| Groove | — (now read from its Eventbrite organizer, not the Wix API) | — | 0 |
| Sour Mouse | — (Inffuse broker feed; no robots rule hit) | — | 0 |
Emitted events carrying the flag: **54** (all Bar LunAtico).

## Other technical limits (not blocks)
- Jazz at Lincoln Center Main Stage (rank 11): prices only appear on a JavaScript seat map. A headless browser in
  Actions could render it; not tried yet.

- **TicketWeb event pages** (2026-12-11): the event pipeline's `ticketweb_events` collector got HTTP 403 after ~30 of
  699 pages from Actions and stopped. Left blocked (no retries around it). Affects the VS4 price exception for
  SmallsLIVE rooms.

- 2026-12-12: robots.txt wildcard rules now flagged (RFC 9309). Friends and Lovers' `?tag=` lists are disallowed; the
  collector reads `/upcoming` instead (allowed). Checkers also find `?format=json` disallowed on Squarespace sites.
