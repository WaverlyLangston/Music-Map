# App UI spec — "waves" (working name; "Tuned In" until 2026-12-29)

Repo copy of the Project doc `claude/app-ui-spec.md` (keep the two in sync). The single source of truth for the web
build and the app wrap. Map look: Project doc `claude/tuned-in-dusk-map-prompt.md`. Updated 2026-12-11.
When a decision changes, update this file (and the Project doc) before building on it.

## Platform plan
- **One codebase, web first.** Build a responsive web app (installable PWA), perfect it at phone width, then wrap the
  same build with Capacitor for iOS and Android. Look and features are identical; mobile web should be
  indistinguishable from the app except for native-only details (status bar, permissions dialogs, store packaging).
- **Free stack only:** TypeScript + Vite, MapLibre GL JS (tilted map), three.js custom layer (subway tubes),
  static data files and vector tiles served from GitHub Pages, Supabase free tier for accounts, NYC GeoSearch for
  addresses. No paid services.

## Definitions
- **Now / time zone:** all times are America/New_York.
- **Today:** events on the current calendar date that have not started yet, plus events that start before 6:00 am on
  the next calendar date (the pipeline's 6 am rule), so the evening is caught. Started events drop off.
- **Future events:** today (as defined) and every later date.
- **Event:** one performance from the final linked dataset (`data/linking/event_points.parquet` / core datasets).
  Only these events are shown anywhere in the app.
- **Dot:** one per venue with at least one event in range. The map shows venues only, never rooms.
- **Origin:** the point walks are measured from — the user's location, a searched point, or the fallback point.

## Navigation
- Bottom bar, three small emblems: **left = profile**, **centre = map (default page)**, **right = search**. They are
  grouped in the centre and spread well apart (the gap grows with the screen width).
- **Header (Waverly, 2026-12-29):** the word "waves" (Instrument Serif, no dot) at the top left of every page, its letters
  20 px tall, level with the search bar (44 px) to its right on the map and search pages. On phones the bar takes the whole
  row while someone types. The date control follows directly below. Desktop layout B shows the name in the top bar.
- **Menu bar (Waverly, 2026-12-29):** 42 px (was 60), icons the same size.
- Each page keeps its last state for the session (map camera and origin, open sheet, search text, filters, scroll
  position, open subpage). A new session (app closed or browser tab closed) opens every page at its default.
- Subpages (full history lists, account panels) get browser history entries, so the device back gesture works.

## Map page
### First load
1. Ask for location. If granted and inside the five boroughs, the origin is the user's location.
2. **Fallback:** if location is denied, unavailable or outside NYC, pick a random point near a cluster of venues with
   shows today (e.g. a street intersection within a short walk of 3+ such venues) and treat it exactly as if it were
   the user's location (same "you" marker, same composition). Pick a new random point each new session.
3. **Zoom rule:** sort today's events by walking distance from the origin. Fit the origin plus the venues of the
   nearest 3 events, with comfortable padding for cards. Cap the view at about a 30-minute walk (~2.4 km). If fewer
   than 3 events fall inside the cap, widen just enough to include the nearest 3. Never zoom closer than a few blocks.
   (Was the nearest 5 until 2026-12-21; same on phone and desktop. Other venues with shows stay on the map as dots.)
4. Draw the full **Dusk composition** for those events, as in `claude/tuned-in-dusk-map-prompt.md`: tilted plane,
   turned 15° clockwise (Waverly, 2026-12-29; was north up), soft static cleared along the walking routes, route streets and cross-street stubs, glossy subway tubes
   with line circles, small street labels, and one card per venue (see Map cards below).
   - **Street labels (2026-12-11, replacing the green NYC street signs):** the main streets of each route are named in
     small spaced capitals (DM Mono) after a small coral dot, set just beside the street, like a printed setlist.
     Vertical streets read bottom to top. Two alternatives can be compared with a test-only switch:
     `?labels=ticket` (an outlined ticket stub on the street) and `?labels=liner` (Instrument Serif italic).
   - **Venue addresses (Waverly, 2026-12-29):** on the cards, not on the map (they were street labels with the building
     number). Small cards: name, acts, time, street address, then walk and train on one line. Only street names are
     labelled on the map.
   - **Train line labels (Waverly, 2026-12-29):** 15 px when the route is first drawn, shrinking quickly on zooming in
     (half the size two levels in, 8 px at least), and never on top of each other at any zoom.
   - **Tubes:** one size on screen at every zoom, the size they first have when the routes are drawn (Waverly, 2026-12-23).
     12 px across (was 16); drawn above water, parks and the static so each line keeps its colour along
     its whole length (it used to turn grey under rivers, parks and dense static).
   - **Tubes closer to the street (Waverly, 2026-12-20):** 9 px across and 48 px below the street (were 12 and 150), still
     three-dimensional with their bends up into the shafts; the floor glow, halo and grid are softer, so the tube is
     less focal and the framing can zoom in further.

### Map cards (decided 2026-12-10)
- **One card per venue per night.** A venue with several shows that night keeps a single card (design: Option A,
  https://claude.ai/artifact/RwdtTYre5fpQgh9PyN7JEB). Line 1: venue name. Then **one line per show still to start**,
  in start order: start time, then up to two performers (cut short with "…"). The walk line
  (`4 min walk`, or `here`) and the train line (`or (6) 9 min`) appear **once**, at the bottom, for the venue.
- A later set of the same act (one event with several set times) gets its own fainter line: the set's time and
  "2nd set" / "3rd set", no names repeated.
- Shows that have started drop off the card, as they drop off the map. At most three show lines; more than three →
  the first three, then "+ N more tonight". A show with no time reads "time not listed" and sorts after timed shows.
- A venue with one show has one show line (same content as before: venue, acts, time, walk, train).
- The card's text comes from the app data file (each event's `show` block: card time and acts per set); the app only
  drops started shows and counts what is left.

### Choosing a night (2026-12-18)
Under the search bar, a small control shows the night on the map: "tonight" by default. Arrows step one night; tapping
the date opens the device's date picker, up to the last date with data; "tonight" returns. Changing the night keeps the
origin, closes the dot sheet and redraws the composition with that night's shows. Kept for the session.

### Moving around
- **Highlighted routes stay (Waverly, 2026-12-23):** panning or zooming never hides them. Routes, tubes, cards and labels
  move with the map (sized again after a zoom), and dots for every venue with events today light up as well. They go
  away when another venue is tapped, a place is searched, the night changes, the view is reset or the card is closed.
- **Tap a dot:** draw that venue's walking route and the subway option (changing lines when needed) when it is not
  slower than walking (Waverly, 2026-12-11) from the current origin, clear the static along it and open its detail card
  (below). The camera centres and fits **the entire route** (walk and train), with room for the card, zooming in or out as
  needed (Waverly, 2026-12-23; replaces "never zooms out"). A search fits the entire routes it draws too.
  Tapping empty map closes the card; a double tap only zooms.
- **Reset button:** small, lower right above the nav bar. Returns to the first-load view: origin back to the user's
  location (or fallback point), search cleared, full composition redrawn.

### Orb view (Waverly, 2026-12-29; on trial behind `?orbs=1`)
An alternate, non-map view opened by a small button above the map's reset button (only with `?orbs=1` until Waverly
publishes it). A misty purple main orb stands for the map's current origin (user location, fallback or searched
address; a searched *venue* doesn't move the origin, as on the map). Around it, one soft white orb per venue with a show still
to come on the night the map is on.
- **Distance** is straight-line and scaled: linear up to the 8th-nearest venue, logarithmic beyond (nearer is always
  nearer, far ones are pulled in). **Direction** is random but fixed per night and venue, with orbs kept apart.
- **Look (Waverly, 2026-12-29):** hazy, soft and matte, never shiny: blurred edges, no highlights, banks of plum, rose and
  ember mist hung through dark space, faint dust; far orbs smaller and mistier.
- **Opening view:** close to the main orb with the events well spread out on every side, so turning around finds them
  (about 6–7 orbs on a phone screen at a time).
- **Moving:** one finger / left drag looks around; two fingers / right drag / shift drag / trackpad slide travels; pinch
  or wheel zooms; reset returns to the opening view. After a few idle seconds the space turns slowly (not with reduced
  motion, nor while a card is open).
- **Cards** open only on a tap or click of an orb: the map's detail card for that venue plus "show route on map" (back to
  the map with that route drawn). Tapping elsewhere or moving the view closes it, and the orb turns dusty rose for the rest of
  the session (per night); reset doesn't undo that.
- The map button or the back gesture returns to the map as it was. Code `app/src/orbs/`, `app/src/logic/orbs.ts`;
  checks `e2e/orbs.spec.ts`.

### Search bar
- Floats across the top centre of the map, not attached to anything. Faint placeholder text "search". A small
  magnifying-glass indicator inside its right end submits; so does Return (`enterkeyhint="search"`, so phone
  keyboards show a search key on the web too).
- Suggestions while typing: venue names (and confirmed aliases) from the dataset first, then NYC addresses from
  NYC GeoSearch. Unknown or outside-NYC input gets a short, friendly message.
- **On submit (Waverly, 2026-12-23):**
  - **A venue** (by name or alias), or **an address where a venue is** (same number and street, within 400 m; two venues in
    one building: the one with a show that night, soonest first): its detail card and the route to it from the user, as if
    its dot was tapped. With no event on the night shown, the route is drawn the same and the card reads "No event today"
    ("No event on Sat Jan 9"; "No more events today" once that day's shows have started). The searched venue stays when
    the night is changed.
  - Searches are independent of each other: the route always starts at the user (Waverly, 2026-12-23).
  - **Two venues at one address:** both on one card, the sooner show first. An address search shows every venue there; a tap
    or a name search adds the others that have a show that night.
  - **Without a show that night** the card has one small extra line, "next: Sat Jan 9, 8:00 PM ›", which turns the map to
    that night. **Known venues without any listed event** (`quiet` in app.json, rule A11) are found too: route and "No
    upcoming events listed".
  - Every detail card has a small "directions ↗" link after the address (Apple Maps on iPhone, else Google Maps).
  - **Any other address or place:** the origin moves there (search pin; the "you" dot stays) and the three nearest shows
    are drawn, entire routes in view.
  - The start of a venue's name counts as the venue unless it is a place of its own ("Williamsburg"). Typed addresses
    suggest the venue there.

### Detail card (Waverly, 2026-12-23; replaces the bottom sheet and the docked `?details=card` test)
There is no bottom sheet on the map. The tapped venue's own map card grows to show the details, beside its dot: about
250 px wide on a phone (290 px on desktop) and at most about a third of the screen tall, with the show list scrolling
inside. It never covers its own route or the controls when there is room. Close button, Escape, back gesture or a tap
on empty map close it. The search and profile pages keep their event sheet; test-only layouts A/B keep their panels.

Header: venue name, address in small type, walk and train. Then the venue's events today in start order, each with:
- event name, when it isn't just the performer names
- up to three performers, headliner first (then "+ N more")
- start date and time
- cover charge / ticket price ("free" when free, "price not listed" when unknown)
- link to buy tickets or to the event page
- star (save). Once starred, an **"attended?"** checkbox appears beside it; it can be ticked once the event has
  started.
- **Add to calendar:** turning a star on (anywhere) opens a popup, "Add this show to your calendar?", with **No**
  (closes) and **Yes**. Not asked when unstarring or for shows already under way. Yes: iPhone/iPad opens the show's
  .ics in the Calendar "Add Event" sheet; Android opens Google Calendar's prefilled new-event page; computers choose
  Google Calendar, Apple / Outlook app / other (.ics download) or Outlook.com. Phones then offer the other choices in
  case nothing opened. The entry: title "<event name> @ <venue>", or "<venue>: <performer, performer, …>" with no
  event name; start = listed start in New York time, end two hours later (no end time is listed); shows with no time
  are all-day on their date; location = venue and address; the description repeats event, venue, performers, date,
  time, price, the ticket or event page link and the venue website.

## Search page
- Top: a search bar styled like the map's, then filters: **venue**, **performer**, **date** (default: from today on; the chip reads "date"),
  **time** (start after / before; a note under the filters, shown while a time is set, says untimed shows are
  excluded), and a **Saved** toggle that shows only future starred events.
- The venue and performer filters are plain text boxes (no placeholder, no suggestion list).
- Free text matches venue, performer and event names. Scope: all future events. Sorted by date and start, earliest first (the default and only order). No
  result count is shown.
- **Results, one row per unique event.**
  - Wide screens: star · venue (event name below if any) · performers · date and start time · link · price.
  - Phone: three columns — (1) venue name with event name below if any; (2) performer names; (3) date/time with
    price below. A small star at the row's start. Tapping a row opens the event sheet (same layout as the dot sheet,
    one event, plus "show on map").
- Clear empty states ("no shows match", "nothing saved yet").

## Profile page
- Account button at the top right.
- **Upcoming:** starred future events, soonest first. Shows the first 5; tapping the title opens the full list.
- **Recent shows:** the five most recent past events marked attended, most recent first. Tapping the title opens a
  long-scroll history page with a back button at the top left.
- **Performers seen:** performers from attended events (trusted performer card when the performer id is known,
  otherwise the name as listed), with times seen and last seen; the 5 most recent, title opens the full list.
- On phones, lists use the same three-column row pattern as search results.
- **"Did you go?" prompt:** the first time the app opens on a day after a starred event's night (6 am rule), a small
  popup asks "Did you go to [event] at [venue]?" — Yes / No / Ask me later. Several pending events are shown one after
  another. Yes/No set the attended record; each event is asked once unless "ask me later".
- **Account menu:** the account button opens a panel of options down the right side, pushed over the right sixth of
  the page (with a minimum width so labels fit). Options for now: Profile, App settings, Account settings, Sign in /
  Sign out, About & data. Choosing one pushes out a second panel covering about half of the underlying page (on
  phones, widen it as needed to stay readable). Contents are placeholders except Sign in / Sign out.

## Accounts and privacy
- **Guest mode** works fully: stars, attended marks and prompt state stay on the device. Signing in is optional;
  on sign-in, device data merges into the account.
- **Supabase Auth** (email magic link first; Google / Apple later). Table `user_events(user_id, event_id, starred_at,
  attended, attended_set_at, prompt_state, snapshot)` with row-level security so each user reads and writes only
  their own rows. Only the public anon key appears in client code; no service key in the repo or the app.
- Location is used on the device only and never stored or sent anywhere except the geocoder query the user types.
- Each saved row keeps a small snapshot (venue, event name, performers, start) so history survives if an event later
  leaves the dataset.
- Payments / subscription: out of scope; leave a placeholder in the account menu.

## Data
- **Export:** a script turns the core datasets into **one file**, `app.json` (venues, performers, events), public
  fields only (nothing from `Music-Map-private`). It runs at the end of every linking run. Each event carries the
  exact text the app shows (name, performers, card lines, time, price, link); the app does no choosing (rules A1–A10,
  repo `docs/rules.md`). Performer order = headliner first where the source gives it, otherwise listing order.
- **Basemap:** lean NYC vector tiles built from OpenStreetMap in GitHub Actions (streets with names and class, water,
  parks, subway routes with line colours, stations) as one PMTiles file, small enough for GitHub Pages (target ≤50 MB).
- **Walking routes:** a compact NYC pedestrian graph (trunk roads dropped) built from the same OSM extract; A* in a
  web worker at 80 m/min. Train option per the design doc's rule (walk to station + 3 min wait + 1.8 min per stop +
  4 min per change of line, at most two changes + walk out). Shown only where it is not slower than walking (first
  load, search and tapped venues alike). The card lists one line bullet per line ridden.
- The data covers December 2026 to February 2027. Empty days must look intentional. A test-only URL override
  (`?now=2026-12-12T19:00`) sets "now".

## Look
- Dusk palette and type from the design doc: background `#1C1824`, cards `rgba(36,31,46,.92)` with 6 px radius,
  Instrument Serif names, DM Mono details and street labels, coral `#F2917E` "you" dot.
- UI chrome (nav bar, search bar, sheets, panels, tables) uses the same dark plum card style. Dark theme only.
- Gentle fades; respect reduced motion. Tap targets ≥44 px; text contrast WCAG AA.

## Desktop (open)
Waverly hasn't settled desktop proportions. Provisional: the map fills the window; sheets and panels are about
phone width, anchored bottom left; search and profile are a centred column (max ~960 px) using the full table columns;
the bottom bar stays, its emblems grouped in the centre. The build shows two alternative desktop layouts for Waverly to
choose from (test-only URL switch): `?layout=a` — split view, slim left nav rail and a persistent left column (search,
profile, dot sheet) beside an always-visible map; `?layout=b` — map-centred, top bar (name, map search, tabs) with
search, profile and sheets as a stack of right-hand panels.

## Out of scope for now
Genre and event type; payments; push notifications; dedicated venue and performer pages; sharing; automatic
attendance detection.

## Open decisions
Desktop proportions · account menu contents · app name · how attendance is confirmed beyond self-report.
Planned features not yet designed (accomplishments, secondary map view): `open-decisions.md`, "Feature ideas".

## Build decisions (2026-12-07, from the data check)
- Events with no start time (36%) count as today for their whole listing date, sort after timed events and read
  "time not listed"; doors time is used when it is the only time.
- No headliner field in the data: performers keep listing order.
- Cancelled and postponed events are hidden; "sold out" is shown as a tag.

## Build decisions (2026-12-07, M8)
- **Search keeps "at least 3":** after a search, if the kept home span would hold only one or two venues with shows,
  it widens just enough to include the nearest 3 (by walking distance) — the same rule as the first load.
- **Framing:** the composition (origin, venues, routes, tubes with their shafts, room for cards) is centred in the
  free area between the search bar and the nav bar; the origin may sit lower than a third of the way down.
