# Queue — all open work, shared by cloud and duet sessions

**How to use it.** Before working on an item, set its status to `checked-out <cloud|duet>, <date>`, commit and push. When
done, set `done <date>` with a one-line result (move done rows to the bottom table). Never work on a venue whose row, or
whose batch, is checked out. New work gets a row here and nowhere else.

- **Owner:** `cloud` (shell, Actions, WebFetch, checker agents) · `duet` (Waverly's desktop, built-in browser) · `waverly` (a decision or label)
- **Access:** `fetch` = WebFetch can open the site · `browser` = needs the built-in browser · `none` = scripts only
- **Status:** `open` · `checked-out <who, date>` · `done <date>` · `rejected <date>` (tried and not good enough to accept; reason and what would change it in the row and in `docs/venuesites/rejected.md`; move to the Done table's Rejected list)

Order of work: section 1, then 3 (AEG and Tockify first), then 4. Section 2 is Waverly's.

## 1. January–February 2027 run
| id | Item | Owner | Access | Status | Next step | Links |
|---|---|---|---|---|---|---|
| jf-2 | Check Blue Note, Wonderville, Freddy's Bar and Barbès after their 2026-12-17 repairs; look at Mercury Lounge's two fixed shows (January 2 Two Headed Girl, January 29 Danz CM), and check a small sample per other platform | cloud | fetch | open | The seven changed collectors are checked; save samples in `scrapercheck/samples/` | [report](janfeb-2027-report.md) |
| jf-3 | Early January re-run of late listers: the venues and sources named in the report, NYC Jazz Record first, and Eventbrite (new lineup reading, 2026-12-17); then rebuild | cloud | none | open | After January 2 | [report](janfeb-2027-report.md) |
| jf-5 | amNY and Brooklyn Paper calendars read only the first days of a month (13 and 9 rows, same in December) | cloud | none | open | Page through the rest of the calendar | [report](janfeb-2027-report.md) |

## 2. Waiting on Waverly
| id | Item | Owner | Access | Status | Next step | Links |
|---|---|---|---|---|---|---|
| w-1 | Label the venue-site vetting sheet (all tabs) | waverly | none | open | Mark `ok`, `wrong_fields`, `correction`; Claude reads it back | [sheet](https://claude.ai/artifact/3oXQsCC7keKP5nocNPPQYx) |
| w-2 | Label the event, performer, display-value and venue vetting sheets | waverly | none | open | The only independent check of those pipelines | [events](events/open-decisions.md), [performers](performers/open-decisions.md), [venues](venues/open-decisions.md) |
| w-3 | Smalls jam nights shown "Free" (one source says $40); Cafe Wha? NYE at $25.95 | waverly | none | open | Confirm, or add a row to `data/curated/events.csv` | [open-decisions.md](venuesites/open-decisions.md) 10 |
| w-4 | Venues that refuse our requests: Zinc Bar, Brooklyn Bowl, Juilliard, The Bell House, TV Eye, Brooklyn Music Kitchen | waverly | none | open | Leave to aggregators, ask the venue for a feed, or name a ticket page to read Zinc Bar, 2026-12-21: Waverly wants to come back to it later; nothing changes for now. | [blocked-sites.md](venuesites/blocked-sites.md) |
| w-5 | JALC Main Stage prices (only on a JavaScript seat map) | waverly | none | open | Worth a rendered browser run in Actions? | [open-decisions.md](venuesites/open-decisions.md) 2 |
| w-6 | Event-name conventions: "X presents", "Live Music! X", room suffixes | waverly | none | open | Keep as published, or show the bare act name? | [scrapercheck-reconcile.md](venuesites/scrapercheck-reconcile.md) |
| w-7 | Supabase project for accounts; app name; desktop layout; street-label style | waverly | none | open | Steps in the app's open decisions | [app/open-decisions.md](app/open-decisions.md) |
| w-8 | Ticketmaster and SeatGeek API keys | waverly | none | open | Add as repo secrets once approved | [events/open-decisions.md](events/open-decisions.md) 3 |
| w-9 | Tag December: cloud sessions can't push tags | waverly | none | open | `git tag december-2026 c350854 && git push origin december-2026` | [archive](../data/archive/december-2026/README.md) |
| w-14 | Genre check sheet: 50 shows and 45 venues with the genre we would show | waverly | none | open | Fill "Your genre"; Claude compares, then genre can go in the app | [sheet](https://claude.ai/artifact/DYrewf3devazhDjKpz2Xqf) |
| w-13 | Title review: 127 titles (197 shows) whose act isn't in our performer records | waverly | none | open | 8 of 127 answered. Waverly fills "Your decision" and notes as she has time; only rows she answered are applied, never the suggestions. Claude copies answers to `data/curated/title_acts.csv`, repairs the collector each note points to, and rebuilds | [sheet](https://claude.ai/artifact/Vp8UVpF6aPRR2Mf89NGa6t) |

## 3. Built but not accepted
### Open defects
| id | Item | Owner | Access | Status | Next step | Links |
|---|---|---|---|---|---|---|
| d-3 | An Beal Bocht `v_5a9f408a5be4` | cloud | fetch | open | One Square ticket link missed; re-check | same |
| d-4 | Market Hotel `v_06c461fce24c`, Trans-Pecos `v_eb5504575e94` | duet | browser | open | Built; VenuePilot widget needs a browser to check | same |
| d-5 | Hart Bar `v_351185187144` | duet | browser | open | ' X ' bills; Google Calendar embed needs a browser to check | same |
| d-6 | Madame X `v_06877e8e18b6` | duet | browser | open | No music event in December; check when it lists one | [future-work.md](venuesites/future-work.md) 10 |
| d-7 | Bar LunAtico `v_f2e9032588bb` | cloud | fetch | open | Lists no January–February night yet (run 2026-12-20: 0 in window). Re-run after it posts January, with jf-3; then doors on ticketed shows and "Group: members" roles; re-check | [acceptance](venuesites/acceptance/v_f2e9032588bb.md) |
| d-10 | The Bitter End `v_2eb63c71f7e1` | cloud | fetch | checked-out vet-venue-map-work, 2026-12-21 | Waverly 2026-12-21: split "W/FW/" lineup lines into separate acts; a line that won't split cleanly stays one string, headliner to opener; read the ticket page for lineups the widget cuts off; re-check | [acceptance](venuesites/acceptance/v_2eb63c71f7e1.md) |
| d-11 | JALC Main Stage (room of `v_f58690b5041b`) | cloud | fetch | checked-out vet-venue-map-work, 2026-12-21 | Waverly 2026-12-21 (w-5): accept with price blank and the ticket/event link shown; re-check | [acceptance](venuesites/acceptance/v_f58690b5041b.md) |
| d-12 | Five Spot NYE roles; Terra Blues co-leader roles | cloud | fetch | open | Minor gaps at accepted venues | [future-work.md](venuesites/future-work.md) 4 |
| d-13 | Deferred: Judson `v_39e3d3af48b9`, pinkFROG `v_2879aa9f522d` (Union Hall and Brooklyn Art Haus split out to d-13u, d-13b, 2026-12-21) | cloud | fetch | open | Music filters and missing sources; reasons in each config's note | `config/venuesites/` |
| d-14 | Deferred: Good Room `v_3a02f9582318`, Roulette `v_7e0fa4eada51`, Soho Live `v_5def65d87e62`, Basement `v_164b03eb6189` | duet | browser | open | Find the VenuePilot ids; find where Basement sells its nights | `config/venuesites/` |
| d-15 | SmallsLIVE prices: fetch TicketWeb pages in small slices across runs | cloud | none | open | Rule VS4; TicketWeb answers 403 after ~30 pages | [rules.md](rules.md) |
| d-16 | 123 value conflicts after VS9 | cloud | none | open | Review the list by script first | `data/eventdisplay/review/time_price_conflicts.csv` |
| d-17 | `app-checks` fails on main (13 of 74 checks) | cloud | none | open | 11 are outdated tests: the route label now names two lines ("or 6 Q 30 min") and a saved event id changed in a rebuild. Point the tests at `data/archive/december-2026/app/app.json`. 2 may be real: at 360 px the composition stays visible after a pan; on desktop a card sits over the sheet | [checks.md](app/checks.md) |

### Side collectors (drafts, not vetted)
Each needs the full standard by an agent that did not build it. Run them with `scripts/run_venuesites.sh "side,<id>"`
(output in `data/venuesites/side/`, never emitted).

| id | Venue | Owner | Access | Status | Next step | Links |
|---|---|---|---|---|---|---|
| side-2878a0 | Brooklyn Steel `v_2878a01838e8` (AEG Presents widget) | duet | browser | open | Genre check 2026-12-20 unverifiable from the cloud: the venue page is the all-regions Bowery Presents feed (Load More); check in the built-in browser | [aeg](../sidework/aeg/) |
| side-39e6f4 | Racket `v_39e6f4e3e6d2` (AEG Presents widget) | cloud | fetch | open | Genre check 2026-12-20 failed: 12/12 found; "Strings from Paris / Aaron Paris" lineup cut to one act; an author talk kept. Fix the AEG lineup reading and a music filter, two runs, re-check | [aeg](../sidework/aeg/) |
| side-75d36b | Terminal 5 `v_75d36b4d8d44` (AEG Presents widget) | cloud | fetch | open | Released from vet-drafts 2026-12-21 and handed back to the Venue App project (genre round); full acceptance; then move the config to `config/venuesites/` | [aeg](../sidework/aeg/) |
| side-34b63f | Webster Hall `v_34b63fdbb102` (AEG Presents widget) | cloud | fetch | open | Genre check 2026-12-20 failed: 15/15 found; Flatspot Records 2/6 lists 6 acts, draft has 2; 3 fashion-runway rows kept. AEG lineup and music filter, as Racket | [aeg](../sidework/aeg/) |
| side-910859 | Seeds `v_9108599545d3` (Tockify) | cloud | fetch | checked-out vet-venue-map-work, 2026-12-21 | full acceptance (channel task) | [tockify](../sidework/tockify/) |
| side-e22744 | Sunny's `v_e22744a95884` (Tockify) | cloud | fetch | open | Genre check 2026-12-20 failed on age only: 11/11 shows and fields right; "21 and older" is in the event text. Read age from the text, re-check | [tockify](../sidework/tockify/) |
| side-def0d2 | The Red Lion `v_def0d2f5a0e7` (Tockify) | cloud | fetch | checked-out vet-venue-map-work, 2026-12-21 | full acceptance (channel task) | [tockify](../sidework/tockify/) |
| side-76e0e3 | 54 Below `v_76e0e3ba076d` (WordPress (wp_cards)) | cloud | fetch | checked-out vet-venue-map-work, 2026-12-21 | full acceptance (channel task) | [wordpress](../sidework/wordpress/) |
| side-2e9991 | Ace Hotel Brooklyn `v_2e999167f9b4` (WordPress (The Events Calendar REST)) | cloud | fetch | open | Full acceptance; then move the config to `config/venuesites/` | [wordpress](../sidework/wordpress/) |
| side-37ed6b | Arthur's Tavern `v_37ed6b24d697` (WordPress (html page)) | cloud | fetch | checked-out vet-venue-map-work, 2026-12-21 | full acceptance (channel task) | [wordpress](../sidework/wordpress/) |
| side-d2ecd9 | Brooklyn Society for Ethical Culture `v_d2ecd9e6a7d9` (WordPress (Modern Events Calendar page)) | cloud | fetch | checked-out vet-venue-map-work, 2026-12-21 | full acceptance (channel task) | [wordpress](../sidework/wordpress/) |
| side-628781 | First Unitarian Congregational Society `v_628781ca0031` (WordPress (Events Manager iCal)) | cloud | fetch | open | Full acceptance; then move the config to `config/venuesites/` | [wordpress](../sidework/wordpress/) |
| side-b71fc6 | Flairmaison Bar and Lounge `v_b71fc643f8dd` (WordPress (html page)) | cloud | fetch | checked-out vet-venue-map-work, 2026-12-21 | full acceptance (channel task) | [wordpress](../sidework/wordpress/) |
| side-b7cbd9 | Kvartira Books `v_b7cbd9b92112` (WordPress (Eventin iCal)) | cloud | fetch | checked-out vet-venue-map-work, 2026-12-21 | full acceptance (channel task) | [wordpress](../sidework/wordpress/) |
| side-b45201 | St. Frances Cabrini Shrine `v_b45201d93c5f` (WordPress (The Events Calendar REST)) | cloud | fetch | open | Full acceptance; then move the config to `config/venuesites/` | [wordpress](../sidework/wordpress/) |
| side-53d7d1 | The Gallery at Dream Downtown `v_53d7d10bdd6a` (WordPress (wp_rest)) | cloud | fetch | open | Full acceptance; then move the config to `config/venuesites/` | [wordpress](../sidework/wordpress/) |
| side-1fc8ba | The Record Shop `v_1fc8ba7e8857` (WordPress (text_lines)) | cloud | fetch | checked-out vet-venue-map-work, 2026-12-21 | full acceptance (channel task) | [wordpress](../sidework/wordpress/) |
| side-a6e623 | Advent Lutheran Church `v_a6e6238f1ec0` (custom (text_lines)) | cloud | fetch | checked-out vet-venue-map-work, 2026-12-21 | full acceptance (channel task) | [custom](../sidework/custom/) |
| side-3d0bca | Black Spectrum Theater Co. `v_3d0bca5ab67c` (custom (date_lines)) | cloud | fetch | checked-out vet-venue-map-work, 2026-12-21 | full acceptance (channel task) | [custom](../sidework/custom/) |
| side-632db8 | Bronx Music Hall `v_632db850cf45` (custom (date_lines)) | cloud | fetch | open | Genre check 2026-12-20 failed: GET TICKETS (OvationTix) links blank 3/3; one doors time missed; a spoken-word night kept | [custom](../sidework/custom/) |
| side-f2847b | Christ and St. Stephen's Church `v_f2847b0a29ca` (custom (date_lines)) | cloud | fetch | checked-out vet-venue-map-work, 2026-12-21 | full acceptance (channel task) | [custom](../sidework/custom/) |
| side-6a42bf | Common Ground Bar `v_6a42bf3b431b` (Wix (wix_warmup)) | cloud | fetch | checked-out vet-venue-map-work, 2026-12-21 | full acceptance (channel task) | [custom](../sidework/custom/) |
| side-e67827 | Crown Hill Theatre `v_e67827c3d5df` (custom (date_lines)) | cloud | fetch | checked-out vet-venue-map-work, 2026-12-21 | full acceptance (channel task) | [custom](../sidework/custom/) |
| side-604ad8 | Gramercy Theatre `v_604ad8229362` (Live Nation (jsonld)) | duet | browser | open | Genre check 2026-12-20: 11/11 found, titles, dates, ticket links, lineups right; doors, start and age need a browser that opens Live Nation (blocked in the cloud browser) | [custom](../sidework/custom/) |
| side-5dc906 | H0l0 `v_5dc906215dc9` (custom (html)) | cloud | fetch | open | Released from vet-drafts (Waverly, 2026-12-20). Lists no January–February show yet (run 2026-12-20); re-run when it does, then full acceptance | [custom](../sidework/custom/) |
| side-ff3958 | Hostos Center for the Arts & Culture `v_ff395800e29b` (custom Wix repeater (card_dates)) | cloud | fetch | open | Genre check 2026-12-20: no music in January–February (one puppet show). Re-run when it lists a concert | [custom](../sidework/custom/) |
| side-375366 | ISSUE Project Room `v_3753665df3fe` (custom (date_lines)) | cloud | fetch | open | Genre check 2026-12-20 failed: ticket link (TicketSpice) and price blank on 5/5; one off-site show (Brooklyn Music School). Read event pages, drop off-site rows | [custom](../sidework/custom/) |
| side-d85aa9 | Irish Repertory Theatre `v_d85aa9a10a2c` (Spektrix (spektrix)) | cloud | fetch | checked-out vet-venue-map-work, 2026-12-21 | full acceptance (channel task) | [custom](../sidework/custom/) |
| side-ce9c59 | Irving Plaza `v_ce9c59505972` (Live Nation (jsonld)) | duet | browser | open | Genre check 2026-12-20: 18/18 found; doors, start, age need a browser that opens Live Nation; Reggaetón Y2K 1/15 shown postponed by the draft but not on the page | [custom](../sidework/custom/) |
| side-918e3a | Kaufman Music Center `v_918e3aa1bee8` (custom (month_grid)) | cloud | fetch | checked-out vet-venue-map-work, 2026-12-21 | full acceptance (channel task) | [custom](../sidework/custom/) |
| side-8516db | Lincoln Center Presents `v_8516db36f2c9` (custom (month_grid)) | cloud | fetch | checked-out vet-venue-map-work, 2026-12-21 | full acceptance (channel task) | [custom](../sidework/custom/) |
| side-628ed7 | Moondog HiFi `v_628ed7ce8d0e` (Wix site plain text (date_lines)) | cloud | fetch | checked-out vet-venue-map-work, 2026-12-21 | full acceptance (channel task) | [custom](../sidework/custom/) |
| side-389ac8 | St. Monica-St. Elizabeth of Hungary `v_389ac8c7e7e8` (Wix site plain text (text_lines)) | cloud | fetch | checked-out vet-venue-map-work, 2026-12-21 | full acceptance (channel task) | [custom](../sidework/custom/) |
| side-19ca32 | Symphony Space `v_19ca32996582` (Spektrix (spektrix)) | cloud | fetch | checked-out vet-venue-map-work, 2026-12-21 | full acceptance (channel task) | [custom](../sidework/custom/) |
| side-a5f335 | The Church of Saint Mary the Virgin `v_a5f335684ccc` (custom (text_lines)) | cloud | fetch | checked-out vet-venue-map-work, 2026-12-21 | full acceptance (channel task) | [custom](../sidework/custom/) |
| side-7b73da | The Iridium `v_7b73dadffc5e` (Wix (wix_warmup)) | cloud | fetch | open | Genre check 2026-12-20 failed: 13/17 nights; the second night of each run is skipped (config reads only the first). Read every night, two runs, re-check | [custom](../sidework/custom/) |
| side-fd2718 | The RAT NYC `v_fd27180353af` (Wix (wix_warmup)) | cloud | fetch | checked-out vet-venue-map-work, 2026-12-21 | full acceptance (channel task) | [custom](../sidework/custom/) |
| side-5fc9d2 | The Red Room at KGB `v_5fc9d2a6d86e` (custom (date_lines)) | cloud | fetch | checked-out vet-venue-map-work, 2026-12-21 | full acceptance (channel task) | [custom](../sidework/custom/) |
| side-b161cc | The Stone Pony `v_b161cc0a6ef7` (EventON (html)) | cloud | fetch | open | Full acceptance; then move the config to `config/venuesites/` | [custom](../sidework/custom/) |
| side-a4ac7c | The Urbane Arts Club `v_a4ac7ccf4ad2` (Wix (wix_warmup)) | cloud | fetch | checked-out vet-venue-map-work, 2026-12-21 | full acceptance (channel task) | [custom](../sidework/custom/) |
| side-6e3b29 | Trinity Lutheran Church `v_6e3b29884ee3` (custom (text_lines)) | cloud | fetch | checked-out vet-venue-map-work, 2026-12-21 | full acceptance (channel task) | [custom](../sidework/custom/) |
| side-f52387 | Zürcher Gallery `v_f5238798bc2f` (custom (text_lines)) | cloud | fetch | checked-out vet-venue-map-work, 2026-12-21 | full acceptance (channel task) | [custom](../sidework/custom/) |
## 4. New venues
### On platforms with a collector (config only)
Venue lists per batch: [queue-batches.csv](queue-batches.csv). Checking a batch out reserves every venue in it.

| id | Batch | Owner | Access | Status | Next step | Links |
|---|---|---|---|---|---|---|
| D1 | DICE venue pages, 10 venues: TV Eye, C'mon Everybody, Skinny Dennis… | duet | browser | open | Configs on the existing collector; confirm each venue's own calendar first; two runs; one checker | [queue-batches.csv](queue-batches.csv) |
| D2 | DICE venue pages, 10 venues: ArtSpace, Knockdown Center, Guggenheim Museum… | duet | browser | open | Configs on the existing collector; confirm each venue's own calendar first; two runs; one checker | [queue-batches.csv](queue-batches.csv) |
| D3 | DICE venue pages, 10 venues: Jolene Sound Room, Empire Stage, 5th&Mad… | duet | browser | open | Configs on the existing collector; confirm each venue's own calendar first; two runs; one checker | [queue-batches.csv](queue-batches.csv) |
| D4 | DICE venue pages, 10 venues: The Sheen Center for Thought & Culture, Virgo, Don't Tell Mama… | duet | browser | open | Configs on the existing collector; confirm each venue's own calendar first; two runs; one checker | [queue-batches.csv](queue-batches.csv) |
| D5 | DICE venue pages, 10 venues: House of Yes, 1 Hotel Brooklyn Bridge, Music For A While… | duet | browser | open | Configs on the existing collector; confirm each venue's own calendar first; two runs; one checker | [queue-batches.csv](queue-batches.csv) |
| D6 | DICE venue pages, 10 venues: Ernest Records, Nexo, UNRULY Collective… | duet | browser | open | Configs on the existing collector; confirm each venue's own calendar first; two runs; one checker | [queue-batches.csv](queue-batches.csv) |
| D7 | DICE venue pages, 10 venues: Metropolitan Pavilion, Polygon, Ivory on Park… | duet | browser | open | Configs on the existing collector; confirm each venue's own calendar first; two runs; one checker | [queue-batches.csv](queue-batches.csv) |
| D8 | DICE venue pages, 10 venues: 1 Hotel Central Park, Beverly's, Musica Club NYC… | duet | browser | open | Configs on the existing collector; confirm each venue's own calendar first; two runs; one checker | [queue-batches.csv](queue-batches.csv) |
| D9 | DICE venue pages, 10 venues: Neue Zukunft, Le Petit Village, Sexy Queen Restaurant… | duet | browser | open | Configs on the existing collector; confirm each venue's own calendar first; two runs; one checker | [queue-batches.csv](queue-batches.csv) |
| D10 | DICE venue pages, 7 venues: Green Room, Schokoladen, niku x rooftop… | duet | browser | open | Configs on the existing collector; confirm each venue's own calendar first; two runs; one checker | [queue-batches.csv](queue-batches.csv) |
| E1 | Eventbrite organizers, 10 venues: Pioneer Works, Williamsburg Music Center, Pete's Candy Store… | cloud | fetch | open | Configs on the existing collector; confirm each venue's own calendar first; two runs; one checker Reserved by vet-venue-map-work (2026-12-21), skip these: Williamsburg Music Center, Lucky 13 Saloon, Scholes Street Studio. | [queue-batches.csv](queue-batches.csv) |
| E2 | Eventbrite organizers, 10 venues: Plowshares Coffee Roasters, National Arts Club, Jouvay Night Club… | cloud | fetch | open | Configs on the existing collector; confirm each venue's own calendar first; two runs; one checker Reserved by vet-venue-map-work (2026-12-21), skip these: Jouvay Night Club. | [queue-batches.csv](queue-batches.csv) |
| E3 | Eventbrite organizers, 10 venues: Concerts on the Slope, Italian Charities of America, Art Collective Cafe… | cloud | fetch | open | Configs on the existing collector; confirm each venue's own calendar first; two runs; one checker | [queue-batches.csv](queue-batches.csv) |
| E4 | Eventbrite organizers, 10 venues: Barrow's Intense Ginger, Morris-Jumel Mansion, Partake NYC… | cloud | fetch | open | Configs on the existing collector; confirm each venue's own calendar first; two runs; one checker | [queue-batches.csv](queue-batches.csv) |
| E5 | Eventbrite organizers, 10 venues: Tenri Cultural Institute, Tropicalfete, Dixon Place… | cloud | fetch | open | Configs on the existing collector; confirm each venue's own calendar first; two runs; one checker | [queue-batches.csv](queue-batches.csv) |
| E6 | Eventbrite organizers, 10 venues: NARS Foundation, SVA Chelsea Gallery, Dream Center Harlem… | cloud | fetch | open | Configs on the existing collector; confirm each venue's own calendar first; two runs; one checker | [queue-batches.csv](queue-batches.csv) |
| E7 | Eventbrite organizers, 1 venues: Mingles NYC… | cloud | fetch | open | Configs on the existing collector; confirm each venue's own calendar first; two runs; one checker | [queue-batches.csv](queue-batches.csv) |
| S1 | Squarespace calendars, 10 venues: Anyone Comics, The Ear Inn, Sanger Hall… | cloud | fetch | open | Configs on the existing collector; confirm each venue's own calendar first; two runs; one checker Reserved by vet-venue-map-work (2026-12-21), skip these: Talon Bar, Sanger Hall, Melrose Ballroom. | [queue-batches.csv](queue-batches.csv) |
| S2 | Squarespace calendars, 10 venues: Soup and Sound, The Paris Cafe, Center for Performance Research… | cloud | fetch | open | Configs on the existing collector; confirm each venue's own calendar first; two runs; one checker Reserved by vet-venue-map-work (2026-12-21), skip these: Soup and Sound, Mama Tried, The Wolfhound. | [queue-batches.csv](queue-batches.csv) |
| S3 | Squarespace calendars, 10 venues: Focal Point Beer Co, The Church of the Holy Trinity, Soapbox Gallery… | cloud | fetch | open | Configs on the existing collector; confirm each venue's own calendar first; two runs; one checker | [queue-batches.csv](queue-batches.csv) |
| S4 | Squarespace calendars, 10 venues: Gingers Bar, Horological Society of New York, New York School of Interior Design… | cloud | fetch | open | Configs on the existing collector; confirm each venue's own calendar first; two runs; one checker Reserved by vet-venue-map-work (2026-12-21), skip these: Gingers Bar. | [queue-batches.csv](queue-batches.csv) |
| S5 | Squarespace calendars, 9 venues: Singers, Sculptors Guild, New York Irish Center… | cloud | fetch | open | Configs on the existing collector; confirm each venue's own calendar first; two runs; one checker Reserved by vet-venue-map-work (2026-12-21), skip these: Flower Cat, New York Irish Center. | [queue-batches.csv](queue-batches.csv) |
| W1 | The Events Calendar (WordPress), 10 venues: The People's Forum, The DiMenna Center for Classical Music, Gerald W. Lynch Theater… | cloud | fetch | open | Configs on the existing collector; confirm each venue's own calendar first; two runs; one checker Reserved by vet-venue-map-work (2026-12-21), skip these: Gottscheer Hall. | [queue-batches.csv](queue-batches.csv) |
| W2 | The Events Calendar (WordPress), 10 venues: Inwood Art Works, Oberon, Mark Morris Dance Center… | cloud | fetch | open | Configs on the existing collector; confirm each venue's own calendar first; two runs; one checker | [queue-batches.csv](queue-batches.csv) |
| W3 | The Events Calendar (WordPress), 10 venues: The Children's Art Carnival, Haiti Cultural Exchange, Farm.One… | cloud | fetch | open | Configs on the existing collector; confirm each venue's own calendar first; two runs; one checker | [queue-batches.csv](queue-batches.csv) |
| W4 | The Events Calendar (WordPress), 3 venues: Astoria SDA Church, Casa Banonome, Highpoint Bible Church NYC… | cloud | fetch | open | Configs on the existing collector; confirm each venue's own calendar first; two runs; one checker | [queue-batches.csv](queue-batches.csv) |
| J1 | JSON-LD pages, 10 venues: Michiko Studios, Red Rooster Harlem, The Club Room… | cloud | fetch | open | Configs on the existing collector; confirm each venue's own calendar first; two runs; one checker | [queue-batches.csv](queue-batches.csv) |
| J2 | JSON-LD pages, 10 venues: East Village Stand Up Comedy, Cannavita, Japan Society… | cloud | fetch | open | Configs on the existing collector; confirm each venue's own calendar first; two runs; one checker | [queue-batches.csv](queue-batches.csv) |
| J3 | JSON-LD pages, 8 venues: Film Forum, So & So's, Don Coqui Edgewater… | cloud | fetch | open | Configs on the existing collector; confirm each venue's own calendar first; two runs; one checker | [queue-batches.csv](queue-batches.csv) |
| G1 | iCal / Google Calendar feeds, 10 venues: Boyfriend Coop, Branded Saloon, Madison Square Garden… | cloud | fetch | open | Configs on the existing collector; confirm each venue's own calendar first; two runs; one checker Reserved by vet-venue-map-work (2026-12-21), skip these: Branded Saloon. | [queue-batches.csv](queue-batches.csv) |
| G2 | iCal / Google Calendar feeds, 1 venues: Beulah Church of the Nazarene… | cloud | fetch | open | Configs on the existing collector; confirm each venue's own calendar first; two runs; one checker | [queue-batches.csv](queue-batches.csv) |
| I1 | Inffuse (Wix) calendars, 10 venues: The Wood Shop, Sugar Mouse, Pine Box Rock Shop… | cloud | fetch | open | Configs on the existing collector; confirm each venue's own calendar first; two runs; one checker Reserved by vet-venue-map-work (2026-12-21), skip these: Pine Box Rock Shop. | [queue-batches.csv](queue-batches.csv) |
| I2 | Inffuse (Wix) calendars, 1 venues: Razor Productions… | cloud | fetch | open | Configs on the existing collector; confirm each venue's own calendar first; two runs; one checker | [queue-batches.csv](queue-batches.csv) |
| M1 | Viewcy, VenuePilot, TicketWeb, 8 venues: The Red Pavilion, Night Club 101, (Le) Poisson Rouge, Loove Labs Annex, Lucinda's, Bar Freda, Jalopy Tavern, The Woods | cloud | fetch | open | Configs on the existing collector; confirm each venue's own calendar first; two runs; one checker Reserved by vet-venue-map-work (2026-12-21), skip these: Jalopy Tavern. | [queue-batches.csv](queue-batches.csv) |
### Reserved by vet-venue-map-work
Single venues taken out of open batches for the channel's Brooklyn and Queens task (2026-12-21). The batches stay open for their other venues.

| id | Venue | Owner | Access | Status | Next step | Links |
|---|---|---|---|---|---|---|
| r-f07517 | Williamsburg Music Center `v_f075173dd134` (eventbrite_org, batch E1) | cloud | fetch | checked-out vet-venue-map-work, 2026-12-21 | Failed checker 2026-12-21: 15/15 rows right but the page's Jan 16 NYC Winter Jazzfest (VenuePilot) is missed (recall 15/16). Needs a second source for non-Eventbrite listings, or Waverly to rule festival passes out | [queue-batches.csv](queue-batches.csv) |
| r-9977cb | Talon Bar `v_9977cb6c3fbe` (squarespace_events, batch S1) | cloud | fetch | checked-out vet-venue-map-work, 2026-12-21 | Config built (music filter in config); no January-February music night listed yet (2026-12-21). Re-run when it lists one, then one checker | [queue-batches.csv](queue-batches.csv) |
| r-633db8 | Mama Tried `v_633db87e6a46` (squarespace_events, batch S2) | cloud | fetch | checked-out vet-venue-map-work, 2026-12-21 | Config built (music filter in config); no January-February music night listed yet (2026-12-21). Re-run when it lists one, then one checker | [queue-batches.csv](queue-batches.csv) |
| r-8e392c | Flower Cat `v_8e392c919523` (squarespace_events, batch S5) | cloud | fetch | checked-out vet-venue-map-work, 2026-12-21 | Config built (music filter in config); no January-February music night listed yet (2026-12-21). Re-run when it lists one, then one checker | [queue-batches.csv](queue-batches.csv) |
| r-02241f | Sanger Hall `v_02241f4bea4f` (squarespace_events, batch S1) | cloud | fetch | checked-out vet-venue-map-work, 2026-12-21 | Calendar is a Squarespace month view: needs month_api_collection with its collection id; nothing listed for January yet (2026-12-21); mixed programme needs a music filter | [queue-batches.csv](queue-batches.csv) |
### Needing new code
| id | Item | Owner | Access | Status | Next step | Links |
|---|---|---|---|---|---|---|
| c-1 | Elsewhere `v_eb0c184e86fe` | cloud | fetch | open | Build from elsewhere.club (full lineups by room); first custom collector | config note |
| c-2 | Rubulad `v_56fb5ac2ecf6`, ShapeShifter Lab and the other custom sites | cloud | fetch | open | In phase-2 rank order | [inventory](../inventory/README.md) |
| c-3 | Wix Events: 38 venues, no accepted collector | cloud | fetch | open | `wix_warmup` draft exists in side work; vet it, then batch | [inventory](../inventory/platform_summary.csv) |
| c-4 | Vetting-sheet tabs for The DL, 3 Dollar Bill and the 11 DICE venues | cloud | none | open | `python -m musicmap.venuesite.vetting build` | [future-work.md](venuesites/future-work.md) 9 |
| c-5 | Scholes Street Studio `v_de3dc7456657` | cloud | fetch | open | Hand-built page scholesstreetstudio.com/news-events (dates without years, lineups in text); not on Eventbrite as the inventory said | [inventory](../inventory/README.md) |

## Done
| id | Item | Done | Result |
|---|---|---|---|
| side-3fc10b | 11th St. Bar `v_3fc10bae2b34` | done 2026-12-21 | Accepted (vet-venue-map-work): 23/23 shows, every field right, stable across two runs; moved to `config/venuesites/` ([acceptance](venuesites/acceptance/v_3fc10bae2b34.md)) |
| d-9 | Sour Mouse `v_30b93abfc57d` | done 2026-12-21 | Accepted (vet-venue-map-work): full January–February read in a cloud browser, 47/47 nights, every field; v6/v7 fixes ([acceptance](venuesites/acceptance/v_30b93abfc57d.md)) |
| d-8 | Groove `v_e4dbe1c630bb` | done 2026-12-20 | Accepted (genre round): every Eventbrite series date (77 shows); Sunday prices fixed ([acceptance](venuesites/acceptance/v_e4dbe1c630bb.md)) |
| side-bc6ca0 | Young Ethel's `v_bc6ca0a06ebf` | done 2026-12-20 | Accepted (genre round) after the "//" bill fix; moved to `config/venuesites/` ([acceptance](venuesites/acceptance/v_bc6ca0a06ebf.md)) |
| d-1 | The Broadway `v_e0d76377327e` | done 2026-12-20 | Accepted (genre round): 4/4 shows, every field right ([acceptance](venuesites/acceptance/v_e0d76377327e.md)) |
| d-2 | Bowery Palace `v_243bc57fa4f4` | done 2026-12-20 | Accepted (genre round): event pages read; 35/35 shows, 11/11 rows right on every field ([acceptance](venuesites/acceptance/v_243bc57fa4f4.md)) |
| d-13u | Union Hall `v_f19f4b8179a5` | done 2026-12-21 | Accepted with the eventbrite_music filter (description, category and tags; M2–M6): 47/47 Jan–Feb listings, none music ([acceptance](venuesites/acceptance/v_f19f4b8179a5.md)) |
| d-13b | Brooklyn Art Haus `v_ad00b3f6578d` | done 2026-12-21 | Accepted with the eventbrite_music filter plus series expansion and its own room only: 65/65 Jan–Feb sessions, none music ([acceptance](venuesites/acceptance/v_ad00b3f6578d.md)) |
| d-13p | Purgatory `v_a1179def54d7` | rejected 2026-12-20 | No source: its Eventbrite organizer lists no shows and the site lists none itself ([rejected.md](venuesites/rejected.md)) |
| r-3db773 | Branded Saloon `v_3db77374caab` | done 2026-12-21 | Accepted (vet-venue-map-work checker): 2/2 live-music nights (the rest is drag, comedy, karaoke, trivia); ical fix for Google rules with a UTC UNTIL ([acceptance](venuesites/acceptance/v_3db77374caab.md)) |
| r-4ace4c | New York Irish Center `v_4ace4cb0aefc` | done 2026-12-21 | Accepted: 2/2 Crossroads Concerts (site category CONCERTS) ([acceptance](venuesites/acceptance/v_4ace4cb0aefc.md)) |
| r-b2ea2a | Soup and Sound `v_b2ea2a872d33` | done 2026-12-21 | Accepted: 1/1 (off-site DiMenna show dropped, squarespace_events v17 exclude_address). Note: emit drops its one show (scope M3: 'improv' in the text reads as comedy, and none of the live-music words match); needs a scope-rule look before it reaches the map ([acceptance](venuesites/acceptance/v_b2ea2a872d33.md)) |
| r-3025de | Jalopy Tavern `v_3025de347868` | done 2026-12-21 | Accepted after one fix: 29/29 shows and open mics, classes dropped; no description lineups (viewcy v6) ([acceptance](venuesites/acceptance/v_3025de347868.md)) |
| r-15831d | The Wolfhound `v_15831daefe7d` | done 2026-12-21 | Accepted after one fix: 19/19 Live Music listings incl. Trad Week (squarespace_events v18 one-night guard) ([acceptance](venuesites/acceptance/v_15831daefe7d.md)) |
| r-d17427 | Melrose Ballroom `v_d174277edec9` | done 2026-12-21 | Accepted after one fix: 5/5 concerts; comedy, fan meeting, DJ party left out ([acceptance](venuesites/acceptance/v_d174277edec9.md)) |
| r-68d5a8 | Lucky 13 Saloon `v_68d5a836fe2c` | rejected 2026-12-21 | Flyer-only calendar; shows sold by several organizers ([rejected.md](venuesites/rejected.md)) |
| r-cfbe73 | Gottscheer Hall `v_cfbe73ff4553` | rejected 2026-12-21 | No events listed; REST API 404 ([rejected.md](venuesites/rejected.md)) |
| r-8ca0a3 | Jouvay Night Club `v_8ca0a3d67072` | rejected 2026-12-21 | DJ party nights, no billed acts (M5) ([rejected.md](venuesites/rejected.md)) |
| r-12f48b | Gingers Bar `v_12f48b2213b7` | rejected 2026-12-21 | No live-music listings ([rejected.md](venuesites/rejected.md)) |
| r-22bcf3 | Pine Box Rock Shop `v_22bcf35a5c87` | rejected 2026-12-21 | Calendar is comedy, karaoke, trivia, games only ([rejected.md](venuesites/rejected.md)) |
| r-de3dc7 | Scholes Street Studio `v_de3dc7456657` | released 2026-12-21 | Not on Eventbrite: its own hand-built page lists the shows (Eventbrite only for a few artists' tickets); moved to Needing new code (c-5) |
| side-3843c6 | The Stephen Talkhouse `v_3843c614859c` | rejected 2026-12-21 | Outside the five boroughs (G6): 161 Main St, Amagansett, NY ([rejected.md](venuesites/rejected.md)) |
| side-542a8f | The Klein Memorial Auditorium `v_542a8f4e97c9` | rejected 2026-12-21 | Outside the five boroughs (G6): 910 Fairfield Ave, Bridgeport, CT ([rejected.md](venuesites/rejected.md)) |
| o-1 | START-HERE, this queue, usage log | 2026-12-16 | Old lists point here |
| jf-1 | Gather Jan–Feb 2027 through every pipeline | 2026-12-16 | 2,048 shows at 103 venues; [report](janfeb-2027-report.md) |
| jf-4 | Collectors that read only the month on screen | 2026-12-16 | JALC / Dizzy's and The Pocket read every month; The Django lists to January 25 |
| jf-6 | Eventbrite organizers read to the end | 2026-12-16 | 2,821 rows, all in the published build |
| w-10 | December nights next to Jan–Feb | 2026-12-16 | Waverly: show everything we have good data for that isn't past |
| w-11 | Not-music filter by act name | 2026-12-16 | Waverly: no such filter for now; keep a record of ruled-out events (rule ES8) |
| w-12 | Scheduled runs: `change-monitor` (daily), `eventchanges` (every 3 hours) | 2026-12-16 | Waverly: all off. Both disabled in GitHub; its data stays on branch `change-monitor` |
| o-2 | One window setting; December archived | 2026-12-16 | `config/window.json`; `data/archive/december-2026/` |
