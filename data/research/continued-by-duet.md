# Continued by duet

This is the running "Continued by duet" section for the Project doc `claude/source-research-2026-12-29.md`. That doc
lives in the older claude.ai project, which this session can't write to, so the section is kept here on
`research-coverage`. Prompt: `claude/duet-coverage-prompt.md` (Dec 30). Browser here = the cloud browser.

## 2026-12-31, steps 1 to 3

Leads: 24 rows corrected in place (old evidence kept in `notes` as "before:"), 23 rows added, `found_by` = duet.
Samples in `samples/` (with `_overlap.csv` from `known.py file`), accuracy checks in `checks/`.

### Step 1: pages that need a browser
| Venue | Dated shows seen in window | New | Notes |
|---|---|---|---|
| Radegast Hall | 31 (Jan nearly full, Feb 3 so far) | 31 | radegasthall.com/events-2/live-music/ renders in a browser only. Wed-Fri bands, Sat brass + DJ, Sun bluegrass, no cover |
| The Green Room 42 | 27 (Dec 31-Jan 17, first page only) | 26 | thegreenroom42.venuetix.com; named acts and prices; est. ~95 in window. 5 rows are its second room, Hudson Local (Ink48) |
| Barzakh Café | 16 (to Jan 29) | 16 | Plain JSON at viewcy.com/api/o/barzakhcafe/courses; our Viewcy adapter could read it. Viewcy also lists Barbès, Close Up, Red Pavilion, Jalopy, Think Olio, Triad |
| Café Carlyle | none in Jan; Feb runs (Mizrahi Feb 2-13, Crockett Feb 14-20, Griffin Feb 23-25) | 4 of 7 sampled | est. ~19 nights; site gives date ranges |
| Basement | 8 (closed Dec 21-Jan 15) | 2 real (known.py said 4) | Lineups only on posters; RA is the better source |
| Refuge | 18 | 1 | Already covered. Site gives 366 Ten Eyck; our venue row says 55 Meadow St |
| Tomi Jazz | nightly, 2 sets, no names | 0 named | $10/$15 cover; page current (Christmas 2026 note) |
| Prohibition | Tue-Sun, opener + headliner, no names | 0 named | Lineup page now redirects to the home page |
| The Duplex | no show calendar, weekly piano-bar roster | 0 | |
| Thotyssey (Tockify) | almost all bar hours; 1 DJ item, on Long Island | 0 | Not worth a reader |
| Skinny Dennis | own domain lands on an unrelated company twice | - | Domain may have lapsed; MATO still the source |
| Refused or never loaded in the cloud browser | Duane Park, Red Rooster, Freddy's, Café Erzulie, Freehold, Sisters (and Duplex pages) | - | Recorded as `access=blocked`; Ginny's site lists private events only |

Libraries: **Brooklyn PL** filters work and show in the address; "live music" tag gives 22 events in window, 14 music
shows after dropping chorus sessions and karaoke, 13 new, 10 of them for children; performers named; times shown in
the browser's UTC clock. **NYPL**: "Performances" type and "Music" topic exist but every search returned "No events
found" in our browser. **Queens PL**: "Request Rejected" block page on calendar and programs.

### Step 2: public Instagram
Instagram showed a login wall on every profile opened (3), so nothing could be counted. 12 bars recorded as leads
(Bay Ridge 6, Sheepshead Bay 4, Brighton Beach 1, Rockaway 1) with where else their shows appear: The Rocks Billiard
(Rockaway Times column), Brooklyn Firefly and Wicked Monk (some nights on MATO), Sky Wise Lounge (promoter ticket
sites). Gulf Coast, Bay Ridge, looks closed (School of Rock at the address). No candidates found in Wakefield, Corona,
Richmond Hill, Gravesend or Bensonhurst. Reading Instagram-only bars needs a signed-in account, which is Waverly's call.

### Step 3: accuracy of the best new lists
No listing was contradicted by a venue's own page; the one wrong row is the Gowanus Dredgers Wednesday jam in the Folk
Music Society PDF (runs April to October). Most "could not check" rows are small DJ nights, bar jams and uptown
restaurant gigs with no second listing online.

| Source | Checked: right / wrong / can't check | In window | New | Origin | Reuse terms |
|---|---|---|---|---|---|
| jazz.report | 12 / 0 / 3 | est. ~1,700 | est. ~440 (42 of 160 sampled) | 33 venue scrapers, NYC Jazz Record copy, jazz-nyc.com, 156 "residency" pattern rows | No terms page; API page: free read-only JSON, "please be gentle"; robots allows all |
| Boletos Express | 2 / 0 / 13 | 138 | 25, mostly DJ | Promoters list their own | Terms forbid robots, data mining and copying |
| KEYED UP! | 4 / 0 / 11 | 15 counted, est. ~195 | 12 (est. ~178) | First-hand: the program funds the gigs | None found; robots blocks the month view. OffCity runs only the first three Thursdays |
| Folk Music Society PDF | 4 / 1 / 10 | est. ~202 | est. ~180 | Organizers' notices | Copyright footer only; no January issue posted yet |
| Ckord | 7 / 0 / 8 | 67 | ~49-58 | Not stated; links to venue sites, DICE, Eventbrite, RA | Terms page failed to load; robots allows all |
| Hypebot | 7 / 0 / 3 | 49 | ~5 (known.py said 10; 5 are on the map under other names) | Copy of Bandsintown | Bandsintown terms forbid scraping |
| NY Classical Review | 7 / 0 / 8 | 105 | 54 | Editor-compiled | All rights reserved; crawl-delay 10. 24 rows are staged Met operas, 23 already held |
| NoMAA | 1 / 0 / 7 | 9 (calendar shows to Jan 2) | 9 | Community submissions | None found; later weeks load by script |

### Ranking after steps 1-3
1. jazz.report: open API, accurate, about a quarter new (Roxy Bar, Winnie's, Tomi Jazz, Club Room, Café Carlyle). Not an
   independent second source for NYC Jazz Record rows. Ask before building.
2. Radegast Hall, Green Room 42, Barzakh Café (Viewcy): own calendars, nearly all new, named acts.
3. KEYED UP! and Folk Music Society: many weekly nights, accurate where checkable, but projected forward.
4. NY Classical Review, Ckord: good second sources; reuse terms limit building.
5. Boletos Express and Hypebot: manual second source only (terms).

### Left
Steps 4 to 7. Also: Green Room 42 after Jan 17, Radegast Jan 31 on, exact Carlyle nights, Folk Music Society January
issue, NoMAA later weeks.

## 2026-12-31, steps 4 and 5

### Step 4: weekly nights (138 rows whose `events_basis` began `est.`)
| Result | Rows | Notes |
|---|---|---|
| Confirmed from a venue or organizer page, or a dated listing from Nov 2026 on | 56 | e.g. Rock House, Mingles, Eve's Lounge, Iona, Fred's, Hartley's, Grace's, Dead Rabbit (now 6-10pm), An Béal Bocht, Paddy Reilly's, Nublu, Henrietta Hudson, Terraza 7, Bar Bas (Tue 8:30-11pm), Mount Morris (Thu only, $30) |
| Confirmed only by the Folk Music Society December newsletter | 30 | A standing list the venues didn't re-check: weaker. It still lists the Gowanus Dredgers jam, which ends in October |
| Not confirmed (newest evidence and its date are in each row) | 40 | All the Irish sessions in batch B (newest evidence March 2026), Mona's, Marie's Crisis, Ear Inn, Club Cumming, Jazkaya, Bronx Burger House, The Canary, Laurels, Rambling House |
| Ended for the season | 1 | Gowanus Dredgers Wednesday jam (April to October) |
| Duplicates set to 0 | 3 | 408 = 343, 415 = 359, 449 = 349; row 400 counts Saturdays only (352 has Fridays) |
| JamBase rows, not opened | 2 | rows 363 and 497 |
- Saint Tuesday says its music is paused through December, with no restart date.
- Weekday counts fixed: the window has 8 Mondays, Tuesdays and Wednesdays and 9 of each other day.
- Lists still publishing in-window dates, re-estimated: happeningnext 137, Tixel 480, Partiful ~65, Posh 17. WBGO calendar now shows only stale repeats (0).
- New lead: Brooklyn Traditional Slow Jam medium-speed Sunday sessions at Freddy's Bar (Jan 24 and Feb 28, 2pm, $10 donation).
- An Béal Bocht's calendar runs to Feb 27 with about 26 dated music nights besides the Sunday session.

### Step 5: performers' own sites (25 performers)
- 12 of 25 have a usable current gig page; 3 stale, 7 none, 3 Squarespace sites timed out.
- 44 NYC shows in the window; `known.py` called 21 new, but 9 were sideman gigs we hold under the leader's name and 1 a held record. **11 truly new**, all from three jazz players (Ray Gallon 7, Pasquale Grasso 3, Roberta Piket 1). Indie, folk and Latin added 0.
- New shows are at Arturo's, Roxy Bar and Ai Fiori (not in our data), Saint Tuesday (dataset only), Café Ornithology (1 show collected), Cellar Dog and the Django (after our data for them ends).
- **Verdict:** a general performer-site reader isn't worth building. At most a short allow-list of 10-20 NYC jazz players on Bandzoogle, Wix or WordPress; adding Arturo's and Saint Tuesday as venues is probably cheaper. jazz.report already reads Roxy Bar and Café Ornithology.
- lipcritic.com looks hijacked (torrent links, crypto addresses); not read.

## 2026-12-31, steps 6 and 7

### Step 6: thin areas and scenes
| Area or scene | Best find | Dated shows seen | New | Sure? |
|---|---|---|---|---|
| Listening bars | Kissa Kissa, kissakissa.us/upcoming (plain HTML; CORE venue, nothing collected) | 29 | 29 | High. Recorded music: mark dj; guest selectors mostly named |
| Upper East Side | 92NY concerts, bigseason.92ny.org/concerts | 5 | 4 | High. Our data has Denk Jan 30; 92NY says Feb 13. Bemelmans: nightly pianist and trio, no dates |
| Tango (dj) | danceus.org NYC tango calendar | 7 (Dec 31-Jan 5) | 7 (est. ~55 in window) | Medium: looks only ~6 days ahead. No live-orchestra milonga found |
| Flamenco | Flamenco Vivo calendar (iCal) | 3 ("Brujas", Baruch PAC, Jan 22-24) | 3 | High |
| Gospel | Fever "Gospel Wednesday", 420 W 145th (Convent Ave Baptist in our data) | 1 (est. 9) | 1 | Medium |
| Canarsie | Bethesda Healing Center Praise Fest, Jan 30 | 1 | 1 | Low: aggregator only |
| Staten Island, Washington Heights/Inwood | St. George and uptown shows | 9 | 1 | Already covered |
| Southern Brooklyn, East Flatbush, Chinatown, East Harlem, Wakefield, City Island, Parkchester | nothing dated and new | - | 0 | Venues there don't post dated listings (Instagram/MATO only); City Island looks seasonal; Camaradas El Barrio site stale |
| African, Brazilian, reggae/dub, Greek, Russian, Chinese, hip hop open mics | Afropop calendar (row 229) still best for African; Bar Goyana samba Jan 23 (1 new) | few | 2 | Little found. Master Theater (Brighton Beach) site now a domain-sale page; venue not confirmed closed. Flushing Town Hall: 4 new, none Chinese |
- Off-scene: Orquesta Broadway (salsa, band + DJ) at Empire Mambo, Jan 9, new. dice.fm refused the Shyboy Hi-Fi page.
- known.py matched "249 City Island Ave" to Rumpus Room on Eldridge St by mistake; The Artist recorded as ABSENT.

### Step 7: newsletters (16 newsletters, 22 rows; duplicates set to 0)
84 shows in the window across them, **11 new** after a hand check (known.py overcounts multi-night New Year's events and renamed venues).
- Bklyn Sounds / Dada Strain: weekly, newest Dec 26 (WebFetch had served stale copies); 33 rows in window, ~90% held or mapped, 1 new. Good second source.
- The Skint (3 new of 14), menna (3 of 11), Astoria Live (2 of 5). Cordial, Good Time Mystery Vision, Night After Night (copies The Stone): 0 new.
- GUNK: ~200 shows a month, but only as images; January list not out. Needs Waverly: image reading or ask the editors for text.
- Dormant: Heads Know (Nov 20), The Shell (Oct 25), Tri-State Cheat Sheet (Jun 2026), ListenUpNYC, Researching Ridgewood (2025).
- Email only: Nonsense NYC (archive needs a subscriber login; not subscribed).
- Not opened yet (named on Night After Night): All Ears, Concert Net, Lament for a Straight Line, New Music Calendar, ODEA.

## Final ranking (2026-12-31)

**New venues or shows**
| # | Lead | Real new shows (window) | How sure | Effort to read |
|---|---|---|---|---|
| 1 | jazz.report API | est. ~440 (42 of 160 sampled), mostly Roxy Bar, Winnie's, Tomi Jazz, Club Room, Café Carlyle | High: 12/15 right, 0 wrong | Low (open JSON). Ask permission first |
| 2 | Green Room 42 (venuetix) | 26 seen to Jan 17; est. ~95 | High | Medium (browser) |
| 3 | KEYED UP! weekly jazz | 12 seen; est. ~178 | Medium: projected; 4/4 checkable right | Medium; robots blocks month view |
| 4 | Folk Music Society sessions | est. ~180 | Medium: 1 wrong of 5 checkable; standing list | Low (monthly PDF) |
| 5 | Radegast Hall | 31 | High | Medium (browser) |
| 6 | Kissa Kissa (dj) | 29 | High | Low |
| 7 | Barzakh Café (Viewcy JSON) | 16 | High | Low: existing adapter |
| 8 | NY Classical Review | 54 (24 staged Met operas, mostly held) | High: 7/7 checkable | Low; all rights reserved |
| 9 | Tango calendar (dj) | 7 seen; est. ~55 | Medium | Low, but needs frequent reads |
| 10 | Café Carlyle Feb runs | est. ~19 nights | Medium | Low |
| 11 | Confirmed weekly bar nights | 56 confirmed, 30 by newsletter only | Medium | Hand entries, not a reader |
| 12 | Brooklyn PL "live music" tag | 13 (10 for kids) | High | Medium |
| 13 | 92NY | 4 | High | Low |
| - | Performer sites | 11 from 25 performers | High | Not worth a general reader |

**Second sources that confirm shows we already hold**
Boletos Express (110 held; terms forbid copying: manual only), Hypebot/Bandsintown (39 held or mapped; terms forbid scraping), Bklyn Sounds (~90% held), Ckord (7/7 checkable right; links to venue pages), Refuge's own site (17 of 18 held), Basement (RA is better), The Skint, Cordial.

**Needs Waverly**
- Permission or feed requests: jazz.report (no terms; "please be gentle"), Ckord (terms page didn't load), GUNK (text copy of its image list).
- Instagram-only bars (southern Brooklyn, Rockaway): reading them needs a signed-in account.
- Newsletter inbox: Nonsense NYC is email only.
- Decisions: nightly rooms with no named act (Tomi Jazz, Prohibition, Bemelmans); weekly nights confirmed only by the Folk Music Society newsletter; listening-bar and tango DJ nights under the new DJ rule.
- Data fixes seen: Refuge address (site 366 Ten Eyck vs our 55 Meadow St); 92NY Denk date; Skinny Dennis domain may have lapsed; lipcritic.com looks hijacked.

**Left for later**
Refused in the cloud browser: Duane Park, Red Rooster, Freddy's, Café Erzulie, Freehold, Sisters, Duplex pages; Queens Library (blocked) and NYPL (no results). Green Room 42 after Jan 17, Radegast Feb, exact Carlyle nights, Folk Music Society January issue, NoMAA later weeks, KEYED UP! weekly re-reads, 40 unconfirmed weekly nights, the five newsletters named above.
