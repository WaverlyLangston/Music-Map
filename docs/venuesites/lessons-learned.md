
## Squarespace batch (Jazz Gallery, Bar LunAtico, Five Spot, Cellar Dog, Terra Blues, Bar Bayeux)
- Squarespace's default robots.txt (`User-agent: *`) disallows `?format=json`, `?format=ical`, `?view=`, `?month=` and `/api/` (the calendar block's `GetItemsByMonth`). Read the server-rendered collection page (`article.eventlist-event`: upcoming + latest past) and event pages instead (`plat/squarespace_events.py`).
- Calendar-view pages (`/calendar` at LunAtico, `/new-music` at Cellar Dog) render in JS from the disallowed API; find the collection behind them (event links show its path, e.g. `/calendar-link`). If no list page exists (LunAtico), summary blocks show only the next ~15 events: past nights of the month are kept only from earlier runs.
- Structured start/end times are often placeholders (Terra Blues 11:55 PM, Bayeux 11:00 PM); set times live in titles ("WED 8 & 9:30") or body text ("Sets at 7pm + 9pm", "TWO SETS: 9PM & 10:15PM"). Multi-night residencies (Jazz Gallery) are one item with two `event-date`s: expand per night.
- Ticket buttons can be per set and night ("7pm WED"); skip livestream/sponsorship/donation links. Resy "RESV." links are reservations, not tickets.

## Framework and main-session collectors (SmallsLIVE, Birdland, Berlin) — 2026-12-08
- The workspace can't reach venue sites: inspect in the built-in browser, fetch only from Actions, and judge by what
  Actions gets (discovery probe digests). What the browser loads can still be off limits (robots.txt).
- **Check robots.txt before using the endpoint the page calls.** SmallsLIVE's calendar JSON is under `/search/`
  (disallowed); its events sitemap lists every event page newest-show-first, which is allowed and enough.
- One collector per site, not per venue: umbrella sites map rooms to venue ids (SmallsLIVE) or keep the room field
  (Birdland Jazz Club / Theater). Count acceptance per venue id.
- The TicketWeb WordPress plugin comes in two calendar variants: `get_events_artist_calendar` (+ one `/tm-event/` run
  page per artist with every set's price, doors, age and buy link) and `get_events_for_calendar` (`calendar2`, whose
  response carries popup dialogs with all details — no detail pages). Read the action name from the page.
- A site's own start time is often "doors" only (Mercury Lounge) or absent (Village Vanguard): store what is shown, never
  infer; the display then falls back to other sources.
- Stability must compare slots (venue, room, date, start), then fields: sites rename shows and sell out tiers between
  runs, which is not parser instability. Past nights drop off between runs; compare future slots only.
- First-pass collectors failed acceptance mostly on **performers** (lineups in descriptions as "Name - Instrument"
  lines, single-name "FEATURING:" lines, "w/ A, B & C" support lines, "TBA" sidemen) and **price** ($0 Eventbrite
  minimum read as free when the page states a music charge; a description sentence taken as price). Reservation links
  (Resy) were taken as tickets. All now handled in shared code (contract v1.1) or the platform module.
- Builder and checker must be different agents; the checker writes `acceptance.csv` and notes, never code.
- Usage: each builder/checker agent re-reads the docs and costs ~300–450k tokens; batch by platform, and let the main
  session fix checker findings (cheaper than another builder).

## Re-check rounds — 2026-12-08/09
- Most second-round failures were one small text pattern each: an Eventbrite charge sentence cut at a JSON quote,
  "NO COVER CHARGE. ALL MUSICIANS WELCOME" (free for the audience) vs "no cover charge for musicians", a seating time
  preceded by a label ("NYE 7:00 p.m."), a lineup split across two lines ("Featuring A / sax" then "w/ B / bass …").
  Test the checker's exact strings in a fixture before rerunning; each re-check costs two Actions runs and an agent.
- Known gaps left in accepted collectors (do not affect their December sample, fix when touched next):
  Blue Note `lineup()` reads only the first `<p>` (pages with one line per `<p>` come out empty);
  The Django NYE 22:00 drops a 7th performer and keeps "(Aladdin, SIX)" in a name; Barbès "Name & Name (inst)," lists
  (Slavic Soul Party) stay empty; The Bitter End "W/FW/…" support lines stay empty (all-or-nothing rule).
- JALC Main Stage prices render only in the seat-map JavaScript; Dizzy's prices are server-rendered. Main Stage stays
  failed until a rendered (Playwright) source is worth its cost.
- SmallsLIVE recall for Dec 23–31 can't be checked in a browser without the robots-disallowed `/search/` pagination;
  the collector reaches those dates through the events sitemap.

## Round 2 — 2026-12-11
- **Wix "Events Calendar" (Inffuse) widgets are mirrors.** Open the widget URL in a browser tab and list its data
  calls: each names the feed it reads (an Eventbrite organizer id, a public Google Calendar id). Collect the feed; no
  Wix token needed. Groove and Sour Mouse moved from "failed" to group A this way.
- **The workspace cannot download Actions artifacts** (blob host not on the proxy allowlist) and has no access to
  Music-Map-private: inspect page structure in the built-in browser with a short DOM script (block → text + hrefs),
  not screenshots.
- **Links printed beside lineups** (Five Spot '🔗Web 🔗IG', split across two `<a>` with one href) are attached to the
  line they follow; a link labelled '<Act> WEBSITE' is the group's.
- **Prices only in images** (Five Spot weekly poster footer): OCR in Actions (tesseract), applied by weekday within the
  poster's date range (from its file name); the page's own words win; Waverly's pattern is a cross-check only.
- **Event types** are easy to over-match: 'Pearl Jam' is not a jam session and a description's 'holiday' is not a
  holiday show; types come from titles / series labels, and only jam sessions and releases from descriptions.
- **Act links on residencies:** a link counts as "the venue's own" only if it appears on most *different* shows (by
  title), not most rows — a 42-night Chris Botti residency had its artist links dropped as venue boilerplate. Artist
  websites are kept when labelled as a website or when the host carries the act's name (`chrisbotti.com`).
- **Roles follow the title's structure,** not mere presence in the title: names after "with" / "special guests" are
  guests, or band when the lead is a named group ("Aaron Diehl Trio with Peter Washington and Kenny Washington").
  Lineup and title spell names differently ("Elé Salif Howell" / "Elé Howell", "Will" / "William", "Richard" /
  "Richie"): `extract.name_in` matches on the exact last name plus a first name sharing its first three letters.
- **Minimums are not prices:** "$20 FOOD & DRINK MINIMUM" and dates inside URLs ("SourMouse-Dec-4-2026") were parsed
  as prices; `norm_price` now strips URLs and minimum phrases first.
- **Checker fetching:** the checker may only open URLs that came from its own searches or fetches; one unanswered
  permission prompt blocks the rest of that site. Some venue checks (SmallsLIVE event pages, TicketWeb) stayed
  unverifiable in round 2.
- **"CLOSED FOR THE HOLIDAY"** rows are non-events (dropped in `extract.build`).
- **Single-source dates were hidden** (round 2): an event only the venue site lists had date confidence 0.8, below
  the display bar, so venue-only shows never reached the map until rule VS7. Its fix surfaced stale aggregator
  listings on the same slots (rule VS8).
- **Checker access:** background checker agents can only fetch after the person approves each domain's prompt; a
  prompt that times out makes the tool refuse all later prompts for that agent. Ping Waverly at the start of every
  check, have the agent fetch immediately, and re-run a check rather than wait.
- **iCal times in UTC** (`…T000000Z`) are 7 pm in New York; read as a "date-only midnight in disguise" they lost the
  start. iCal times are converted to local before extraction.
- **Mixed-programming venues** (bars, cafes, churches) need a venue-specific music filter (`include_title`,
  `include_category`, `include_in_description`, `exclude_title_all`); the checker confirms no music night is lost.
- (2026-12-12, batch 3) Python's `urllib.robotparser` ignores `*` wildcards, so Squarespace's default `Disallow: /*?tag=*`
  (and `?format=json`, `?month=`) was never flagged. `fetch.py` now matches RFC 9309 (wildcards, `$`, longest match,
  Allow wins ties). Prefer a site's plain list URL over tag/query views.
- A Squarespace page often carries two ticket buttons: a site-wide "TICKETS" left from an old show and the event's own
  (often unlabeled) link. Dice slugs carry the date ('-18th-dec-'): use it. When the event page and the list excerpt
  both carry a link, count it once.
- Squarespace tags live as `tag-…` / `category-…` class tokens on the event article; read them from the event page.
- Doors/start in prose: 'Doors 7PM Music 8PM' (the time after "doors" is never the start), bare hours ('Doors at 6!',
  'Show starts at 7!') are evening pm; doors later than the listed start stay dropped (T8 placeholder rule).
- Many DIY-venue nights are DJ/dance nights or name acts only in prose: they are collected but few reach the map (M5, ES1).

## Genre round (2026-12-20)
- `snap` specs: no `,`, `+` or spaces anywhere (they split words, steps and jobs in the trigger line). Write `{0,40}`
  as `*`, `\d+` as `\d\d*`, spaces as `\s`.
- TicketWeb "calendar2" popups carry no lineup and no age; the /tm-event/ page does. Check which variant a tw_wp
  venue uses (requests ≈ 2 means popups only).
- Eventbrite series: the organizer list shows one listing per series; `/api/v3/series/<id>/events/?time_filter=current_future`
  (public, no token) lists every date with its own event URL. Groove went from 30 to 77 January–February shows.
- Live Nation lists tag comedy as MusicEvent; the event page's `segment` ("Music" / "Arts & Theatre") is the site's
  own classification. The list's time is often the doors; "SHOW - 8:00 PM" in `important_info` is the start.
- A string replace that finds nothing fails silently: check that an edit landed (grep) before running Actions.
- Google Calendar feeds: a repeating event with a local `DTSTART;TZID=` and a UTC `UNTIL=...Z` made dateutil refuse the rule, and
  the ical adapter silently dropped every instance (Branded Saloon's monthly music night). Fixed 2026-12-21: UNTIL is read as New York time.
- The platform inventory can be wrong about a venue: three of 17 'config-only' venues turned out to be on another platform or to
  host no music (Pine Box: Boom Calendar of comedy; Scholes: hand-built page; Lucky 13: flyers). Look at the live calendar first.
- Event-pipeline scope: 'improv' counts as a comedy word (M3), so a free-improvisation concert whose text has no other
  live-music word is dropped at emit (Soup and Sound, 2026-12-21).
- 2026-12-23: a commit to seetickets_wl was pushed with a syntax error because the commit ran after a failing pytest in the same command; chain commits with && after pytest (or check its exit code) so a failing suite stops the push.
- 2026-12-23: a shared-reader change (dice_venue v8, skipping lineup section headers) dropped real acts at venues that list each act as a timed header. After changing a shared reader, re-collect every accepted venue that uses it and diff performers and times against the previous run before accepting anything.

- 2026-12-23 (cloud): never run two scripts/run_venuesites.sh calls at the same time from one clone: both commit and pull the trigger file, and the second rebase fails ("Cannot rebase onto multiple branches"). Run jobs in sequence, or list several ids in one job.
- 2026-12-23 (cloud): Eventbrite's list minimum (organizer feed, page JSON-LD lowPrice) still counts a tier that has sold out; buyers see the on-sale price. The public /api/v3/events/<id>/ticket_classes/for_sale/ gives on_sale_status and all-in totals per class (eventbrite_org `price_for_sale`).
