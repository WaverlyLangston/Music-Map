# Venue sites — platforms: fingerprints and adapters

Fingerprints: `musicmap/venuesite/platforms.py` (`HOST_PLATFORM` for URLs, `HTML_FP` for pages). Adapters:
`musicmap/venuesite/adapters.py` (built-in) and `musicmap/venuesite/plat/<name>.py` (one module per platform).

| Platform | Fingerprint | Adapter | How it reads | Venues |
|---|---|---|---|---|
| schema.org JSON-LD | `"@type":"Event"` in ld+json | `jsonld` (tier 1) | list page(s) + event pages for missing fields | |
| TicketWeb WordPress plugin | `tw-` classes, `/tm-event/` pages | `tw_wp` (tier 2) | calendar page → nonce → `admin-ajax.php` `get_events_artist_calendar` (window) → each run's `/tm-event/` page once (lists every set: date, time, doors, age, price, buy link) | Birdland |
| The Events Calendar (WordPress) | `tribe-events`, `/wp-json/tribe/events/v1/` | `tribe` (tier 2) | REST API with start/end dates | |
| Squarespace events | `eventlist-event`, `summary-item-record-type-event`, `static1.squarespace.com` | `squarespace_events` (tier 2, `plat/`) | collection list HTML (+ summary blocks, + event pages for body/tickets/lineup; JSON-LD dates on old templates). The built-in `squarespace` adapter reads `?format=json`, which Squarespace's default robots.txt disallows — do not use it | Jazz Gallery, Bar LunAtico, Terra Blues, Cellar Dog, Bar Bayeux |
| Squarespace free-form page | text + button blocks | `bespoke: fivespot` (tier 4) | block order: heading block, lineup, time, then button | Five Spot Jazz |
| iCal | `BEGIN:VCALENDAR` | `ical` (tier 2) | .ics feed | |
| Viewcy | iframe viewcyembed.com/<org> or viewcy.com/calendar/o/<org> | `viewcy` (tier 2) | `www.viewcy.com/api/o/<org>/courses` (upcoming, one request); one obs per course event (set) | Barbès, Close Up |
| VenuePilot widget | `venuepilotSettings` accountIds, vp-widget.umd.js | `venuepilot` (tier 2) | POST `www.venuepilot.co/graphql` paginatedEvents (window dates) | The Bitter End |
| Eventbrite organizer | eventbrite.com/o/<slug>-<id> | `eventbrite_org` (tier 2) | `/api/organizer-profile/organizers/<id>/events/?page=&pageSize=50` | Cafe Wha? (third-party) |
| Eventbrite organizer, mixed programming | eventbrite.com/o/<slug>-<id> | `eventbrite_music` (tier 2) | as `eventbrite_org`, plus `/api/v3/destination/events/?event_ids=` (category, tags) and `/api/v3/events/<id>/structured_content/?purpose=listing` (description); decisions in `data/venuesites/musicfilter/` | Union Hall, Brooklyn Art Haus |
| Inffuse Events Calendar (Wix app) | TPA iframe plugin.eventscalendar.co | read its *feeds* instead | the widget only mirrors other calendars: its data calls (`broker.eventscalendar.co/api/eventbrite/...&calendar=<Eventbrite organizer id>`, `/api/google/...&calendar=<Google calendar id>`) name the feed; collect that feed with `eventbrite_org` or `ical` (Google public iCal) | Groove (Eventbrite organizer 37068192633), Sour Mouse (Google Calendar), Cafe Wha? (Eventbrite organizer) |
| Google Calendar (public) | calendar id in an embed or widget call | `ical` (tier 2) | `https://calendar.google.com/calendar/ical/<id>/public/basic.ics`; RRULE / EXDATE / RECURRENCE-ID expanded over the window | Sour Mouse |
| Squarespace calendar block month API | `/api/open/GetItemsByMonth?month=MM-YYYY&collectionId=<id>` | `squarespace_events` option `month_api_collection` | robots-disallowed by Squarespace default → flagged `robots_disallowed`; one request per month, then event pages | Bar LunAtico |
| SmallsLIVE | smallslive.com | `bespoke: smallslive` (tier 4) | events sitemap (newest show date first) + event pages; `/search/` is robots-disallowed | Smalls, Mezzrow, Jazzcultural |

Discovery (2026-12-07, top 40, from Actions): TicketWeb WP plugin on Birdland, Jazzcultural, Mercury Lounge
(mercuryeastpresents.com), Berlin, Blue Note (`/nyc/tm-event/`); Squarespace on Jazz Gallery, Bar LunAtico,
Terra Blues, Five Spot, Cellar Dog, Bar Bayeux, Baby's All Right; Wix events on Barbès, Groove, Close Up, Cafe Wha?,
Sour Mouse; VenuePilot widgets on Close Up, The Bitter End, Roulette; Dice venue pages for Sour Mouse, Baby's All
Right, TV Eye, Mad Bar, Drom, The Bell House. Blocked or unreachable from Actions: Zinc Bar (no response),
Brooklyn Bowl (429), Juilliard (403), The Bell House (429), TV Eye (403), Mezzrow's own domain (no response).
