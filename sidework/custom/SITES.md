# Custom venue sites: per-site log (rough drafts, not vetted)

Waverly's plan (2026-12-14, repeated 2026-12-15): a quick draft per site that gets the right information most of the
time, a quick check, then the next site. A deeper check comes later. Each entry: time spent, approach, what was hard,
quick-check result. Pages were fetched from GitHub's runners (`run.txt`: `fetch`) and the configs run offline against
them with `sidework/wordpress/local.py`, then live in one `collect` run.

## Summary (2026-12-15)
- 29 drafts in about 2 hours of work (17:20 to 18:45 UTC, plus the earlier set), including fetch runs (pages
  fetched from GitHub's runners, since this side work can't reach venue sites directly). Six new readers:
  `month_grid`, `date_lines`, `spektrix`, `wix_warmup`, `card_dates`, `next_data`; the rest reuse the repo's readers
  or the side-work ones from `sidework/wordpress`.
- Quick checks: every draft found all the December shows its page listed when checked (one partial: Young Ethel's
  read one afternoon show's time as its end time).
- Live `collect` runs (GitHub Actions, 2026-12-15 18:34 and 18:40 UTC): 158 December shows across 27 venues, plus
  70 Irish Repertory Theatre performances (mostly play nights). Black Spectrum had 0 because its only December
  concert (Dec 12) has left the page; the reader still matches the page. The Red Room's site timed out in one run
  and answered in the next.
- Known gaps for the vetting pass: no prices or performer splits on most sites (The Stephen Talkhouse has prices);
  times missing at Moondog HiFi, St. Monica, Trinity Lutheran, St. Mary the Virgin and Zürcher; music filter missing
  at The RAT NYC, The Urbane Arts Club, Gramercy Theatre, Bronx Music Hall, Lincoln Center Presents, Hostos, The
  Klein, The Red Room, The Stephen Talkhouse and Irish Rep; one-night-only reads for Iridium multi-night runs;
  Wix component ids in the Hostos selectors.

## 1. Kaufman Music Center (v_918e3aa1bee8), kaufmanmusiccenter.org
- Time: about 10 minutes, including a small new reader, `musicmap/venuesite/plat/month_grid.py` (new file): month-grid
  calendars whose day cells show only the day number; the month comes from the URL the page was opened for.
- Approach: `/kc/calendar/{year}/{mm}/`, the whole-building calendar (Merkin Hall and the school halls). One link per
  event with time and title. "Holiday Break - Closed" cells dropped.
- Hard parts: none. Performers are not split from titles; prices are on the event pages only.
- Quick check (page fetched 2026-12-15): 15 of 15 December events became shows with the right day, time and title.

## 2. Zürcher Gallery (v_f5238798bc2f), galeriezurcher.com
- Time: about 5 minutes. Existing `text_lines` reader on the Concerts page, which is plain text, one line per concert
  with the year ("December 10, 2026 Bahar Badiei & Niloufar Shiri"). Squarespace site, but not a Squarespace events
  collection, so the repo's `squarespace` reader does not apply.
- Hard parts: none. No times or prices on the page; each title is the list of players, split on commas, "&" and "and".
- Quick check: 2 of 2 December concerts (Dec 5 Yacouba Sissoko, Dec 10 Bahar Badiei & Niloufar Shiri).

## 3. The Church of Saint Mary the Virgin (v_a5f335684ccc), stmvirgin.org
- Time: about 5 minutes. Existing `text_lines` reader on the 2026-2027 Concerts & Events page: a "December 5, 2026 -"
  line, then the presenter on the next line.
- Hard parts: no times on the page (rental concerts; times are on the presenters' sites). "Offerings" is a series whose
  programme isn't named. A play in February is dropped.
- Quick check: 7 of 7 December lines became shows.

## 4. 11th St. Bar (v_3fc10bae2b34), 11thstbar.com
- Time: about 8 minutes. Existing `html` reader on the SpotHopper events page: each event's add-to-calendar block gives
  start and end in New York time. No SpotHopper collector exists; Mehanata, The Laurels, Fandi Mata and Margarita
  Island also use SpotHopper and may take the same settings.
- Hard parts: the bar lists football matches, "Open for Christmas Eve" and closures as events; those are dropped by
  title. Weekly nights (Monday jazz, Sunday Irish session) appear only once, at their next date.
- Quick check: 10 of 10 music events from Dec 15 to Dec 31 became shows with the right start time.

## 5. H0l0 (v_5dc906215dc9), h0l0.nyc
- Time: about 8 minutes. Existing `html` reader on the home page (Next.js, rendered on the server): h2 title, then
  "Fri, Dec 18 10:00pm", then a lineup, and a Resident Advisor ticket link.
- Hard parts: the first card has a style tag between title and date, so the date selector is "the first p after the
  h2". The page has no year, and the selectors use MUI class names that can change on a redeploy. Club nights: the DJ
  rule (M5) is left to the event pipeline. Lineups are not split into performers yet.
- Quick check: 5 of 5 December nights (Dec 17, 18, 19, 30, 31).

## 6. Christ and St. Stephen's Church (v_f2847b0a29ca), csschurch.org
- Time: about 8 minutes, including a small new reader, `musicmap/venuesite/plat/date_lines.py` (new file): text pages
  where the title is the line before the date line. It drops script and style text before reading lines.
- Approach: "Upcoming Music Events" page: title, then "Monday, December 14 — 7:30 PM".
- Hard parts: the admission price is in the blurb and not read yet.
- Quick check: 2 of 2 December events (Dec 14 An Enchanted Christmas 7:30 pm, Dec 20 Family Carol Sing-Along 3 pm).

## 7. Young Ethel's (v_bc6ca0a06ebf), youngethels.com
- Time: about 8 minutes. Existing side-work `wp_cards` reader (it works on any site): one block per day
  ("FRI 12/18"), then a time and "TITLE (Category)" per event.
- Hard parts: the bar books comedy, readings, drag, trivia and open mics too, so only "(Music)" lines are kept and
  "TBA" music slots dropped. Bills separate acts with "//". Titles still carry the "(Music)" tag.
- Quick check: 7 of 7 named music events from Dec 16 to Dec 21 found, acts split right. One time is wrong: "1-4pm"
  on Dec 20 was read as 4:00 pm (the end of the range), so 6 of 7 times are right.

## 8. Crown Hill Theatre (v_e67827c3d5df), crownhilltheatre.com
- Time: about 5 minutes. New `date_lines` reader on the Calendar page: title, then "December 18, 2026", then a
  Tickets or RSVP button.
- Hard parts: no times on the list (only on the Eventim/SeeTickets pages). An event space: pop-ups and socials are
  dropped by title; parties named for a music style (Afrobeat, Soca) are kept for the event pipeline to judge.
- Quick check: 2 of 2 December events kept (Dec 18, Dec 27); the Dec 19 pop-up market dropped on purpose.

## 9. ISSUE Project Room (v_3753665df3fe), issueprojectroom.org
- Time: about 8 minutes. `date_lines` on the Events page, which lists upcoming shows ("Saturday, December 19, 2026 -
  8:00 pm") and the season's past shows ("Sat 12 Dec, 2026, 6pm", one line per set). The reader now steps over a
  second date line so both sets of a show get the title. v_08e0331147cf is the same venue ranked twice; one config.
- Hard parts: "Sold Out!" stays in the title; a few shows are off-site (MITU580, Brooklyn Music School) and the location
  line isn't checked yet (none in December).
- Quick check: 4 of 4 December sets (Dec 5, Dec 12 at 6 and 8 pm, Dec 19) with the right times.

## 10. Black Spectrum Theater Co. (v_3d0bca5ab67c), blackspectrum.net
- Time: about 4 minutes. `date_lines` on the Concert Series page: title, then "Saturday, December 12th, 2026".
- Hard parts: the show time is in the blurb ("Show: 7PM"); every listed concert says 7PM, so 7 pm is set as the default
  rather than read per show. Theatre productions are on other pages and not read.
- Quick check: 1 of 1 December concert (Dec 12, Kirk Whalum & The Holiday Divas, 7 pm).

## 11. Advent Lutheran Church (v_a6e6238f1ec0), musicmondays.org
- Time: about 5 minutes. Existing `text_lines` on the Music Mondays home page (the free monthly series held at
  Advent Lutheran): "DEC 7: Cantus Vocal Ensemble".
- Hard parts: some names are broken over two lines on the page, so a few season titles are cut short ("Pacifica
  Quartet &"); no year and no times on the list.
- Quick check: 1 of 1 December concert (Dec 7, Cantus Vocal Ensemble). Cut-short titles in other months need a fix.

## 12. Symphony Space (v_19ca32996582), symphonyspace.org (Spektrix)
- Time: about 15 minutes, including a new reader, `musicmap/venuesite/plat/spektrix.py` (new file). The site's
  listing is drawn in the browser, but Spektrix serves it from a public API with no key: instances for the window,
  then each event's name and genre. Should work for other Spektrix venues too (Irish Repertory Theatre, a theatre).
- Approach: keep only events whose Spektrix genre is Music (talks, film, comedy and theatre dropped); one show per
  event and start time (some performances are listed twice).
- Hard parts: no event page links in the API (the field is empty), so shows point back to the events page. The
  instance records carry the venue's internal sales fields; the reader ignores them.
- Quick check (API read 2026-12-15): 3 of 3 December music performances (Hot Sardines Dec 10, Queer Big Apple Corps
  Dec 12 and 13). Nothing is listed after Dec 14.

## 13. Gramercy Theatre (v_604ad8229362), venue.thegramercytheatre.com (Live Nation)
- Time: about 4 minutes. The Live Nation venue page has one schema.org MusicEvent per show, so the repo's `jsonld`
  reader works with no new code.
- Hard parts: Live Nation marks comedy nights as MusicEvent too; they are kept for now. Irving Plaza's Live Nation
  page has no JSON-LD (see the skipped list).
- Quick check: 6 of 6 upcoming December shows (Dec 15 to 23), right day, time and title, with livenation.com links.

## 14. Bronx Music Hall (v_632db850cf45), bronxmusichall.org
- Time: about 4 minutes. `date_lines` on the home page's "Upcoming Events" list, where the date line ("December 18,
  2026 · 7:45 PM") comes before the title.
- Hard parts: the listed time can be VIP doors (Grand Slam: 7:45 VIP, show 8:15). A poetry slam and a family event are
  in the list; the music filter is left for the vetting pass.
- Quick check: 4 of 4 December events.

## 15. Lincoln Center Presents (v_8516db36f2c9), lincolncenter.org
- Time: about 8 minutes. `month_grid` on the campus calendar, which has one block per day ("Dec 1", then "2"...).
- Approach: only cards tagged `lincoln-center-presents`; the resident companies (Jazz at Lincoln Center, Met Opera,
  Philharmonic, Juilliard, Chamber Music Society, film) are left to their own venue entries.
- Hard parts: the page shows the current month only; no URL for later months was found yet. Some cards are talks or
  family shows; no genre filter yet.
- Quick check: 21 of 21 Lincoln Center Presents cards for December, right day, time and title.

## 16. Irving Plaza (v_ce9c59505972), livenation.com venue page (Live Nation)
- Time: about 3 minutes. Same as Gramercy, but the venue's own page (venue.irvingplaza.com) draws its list in the
  browser, so the config reads Live Nation's venue page for it, which has the JSON-LD.
- Quick check: 4 of 4 upcoming December shows (Dec 16 to 20), all with location Irving Plaza.

## 17–20. Wix sites: The RAT NYC (v_fd27180353af), The Iridium (v_7b73dadffc5e), The Urbane Arts Club (v_a4ac7ccf4ad2), Common Ground Bar (v_6a42bf3b431b)
- Time: about 20 minutes for the four, including a new reader, `musicmap/venuesite/plat/wix_warmup.py` (new file).
  A Wix page carries its app data in a `wix-warmup-data` JSON block, so one plain fetch is enough. Two shapes:
  the Wix Events app (RAT, Urbane, Common Ground) and a Wix CMS collection behind a repeater (Iridium).
- Hard parts: the earlier inventory's "Wix Events" tag was loose; of 10 Wix sites fetched, only these four had
  readable event data (Moondog HiFi and St. Monica use plain text blocks, entries 21 and 22). The Iridium's records
  carry one start time even for two-night runs, so only the first night is read. Some RAT events hide their event
  page, so they link to the list. Urbane's December events are readings and book fairs, and the RAT's are mostly
  comedy and theatre; no music filter yet.
- Quick check (pages fetched 2026-12-15): RAT 18 of 18 events in the page data for Dec 16–31; Iridium 1 of 1 December
  show (Dec 15; the site lists nothing else until Jan 7); Urbane 5 of 5; Common Ground 1 of 1 (NYE; undated bar
  specials skipped).

## 21. Moondog HiFi (v_628ed7ce8d0e), moondoghifi.com
- Time: about 4 minutes. `date_lines`: "Tuesday, December 15, 2026", then the title.
- Hard parts: the times on the page don't match the blurbs (a 5 pm night shows "2:00 PM"), so only dates are read.
  The page lists the next six nights only.
- Quick check: 6 of 6 listed December nights, date and title right.

## 22. St. Monica-St. Elizabeth of Hungary (v_389ac8c7e7e8), stelmo79.org
- Time: about 5 minutes. `text_lines` on the concert series page: one line per concert.
- Hard parts: the time sits before the dash in the line and is not read yet (date only).
- Quick check: 1 of 1 December concert (Dec 11, The Annual Christmas Concert).

## 23. The Stone Pony (v_b161cc0a6ef7), stoneponyonline.com (EventON)
- Time: about 6 minutes. The repo's `html` reader with EventON selectors: each `div.eventon_list_event` carries
  hidden microdata (name, startDate in the venue's wall clock, endDate, event page link). No new code.
- Hard parts: the page's JSON-LD has broken dates ("2026-12-18T19-19-00-00"); the `jsonld` reader turned them into
  times 5 hours early, so the microdata is used instead. Same selectors should fit other EventON sites.
- Quick check: 6 of 6 December shows, day, time and title match the visible list.

## 24. Hostos Center for the Arts & Culture (v_ff395800e29b), hostoscenter.org
- Time: about 10 minutes, including a small new reader, `musicmap/venuesite/plat/card_dates.py` (new file): cards
  with a title box and a date box that can hold one line per show. The inventory tag "Wix Events" was wrong; the
  events page is a Wix repeater.
- Hard parts: titles run over three lines with a kicker ("FOR SCHOOLS & DAYTIME GROUPS", "FREE ADMISSION"), which a
  skip pattern drops; one card holds two daytime shows; selectors use Wix component ids, which change if the page is
  rebuilt. Exhibitions ("On View" date ranges) are skipped. Tickets go through tickets.com (no collector).
- Quick check: 4 of 4 December shows (Dec 18 at 11:00 and 12:30, Dec 20, Dec 27), day, time and title right.

## 25. Trinity Lutheran Church (v_6e3b29884ee3), trinitylutheransi.org
- Time: about 4 minutes. `text_lines` on the Music and Arts page: one line per concert ("Wonder & Light - Saturday,
  December 19 at 4pm"). Inventory tag "Wix Events" was wrong here too.
- Hard parts: the time is in the date part of the line and is not read yet (date only).
- Quick check: 1 of 1 December concert.

## 26. The Red Room at KGB (v_5fc9d2a6d86e), redroomnyc.com
- Time: about 4 minutes. `date_lines` on the home page's "All Events" list ("December 19th | 10:00 PM", then the
  title). The site loaded today from GitHub's runners after failing in an earlier batch.
- Hard parts: none; event pages are not read, so no prices or performer splits. "Easy Paradise Open Mic @ Private
  Curtain" may be held in another room or place; left for the vetting pass.
- Quick check: 7 of 7 December listings (Dec 15 to Dec 29), day, time and title right.

## 27. The Klein Memorial Auditorium (v_542a8f4e97c9), theklein.org (Bridgeport, CT)
- Time: about 6 minutes. `date_lines` on the home page's list of headings (title, then "SATURDAY, DECEMBER 19,
  2026", then "7:30PM"), with a small addition to `date_lines`: `time_offset`, for a time typed on its own line.
- Hard parts: some titles run over two headings and only the second is read; two-show days read the first time;
  weekend runs typed on one line ("SATURDAY, MARCH 13 & SUNDAY, MARCH 14, 2027") are not read. Tickets via Fever and
  others, not read.
- Quick check: 1 of 1 December show (Dec 19, Greater Bridgeport Symphony, 7:30 PM).

## 28. The Stephen Talkhouse (v_3843c614859c), stephentalkhouse.com (Tixr)
- Time: about 8 minutes, including a small new reader, `musicmap/venuesite/plat/next_data.py` (new file): event
  lists inside a Next.js page's `__NEXT_DATA__` data. The calendar looked browser-drawn, but the page data holds the
  whole Tixr list with title, date, hour, buy link and prices. Should fit other Next.js venue sites.
- Hard parts: the list's "start" field is marked UTC but holds the local time, so the date and hour fields are used
  instead. Off-site and non-music nights (Guild Hall, karaoke, parties) are kept for the vetting pass.
- Quick check: 9 of 9 December shows, day, time and title right.

## 29. Irish Repertory Theatre (v_d85aa9a10a2c), irishrep.org (Spektrix)
- Time: about 3 minutes; same `spektrix` reader and settings as Symphony Space, client `irishrep`.
- Hard parts: a theatre, and its Spektrix events carry no genre, so there is no music filter: 70 December rows,
  nearly all performances of three plays; "Emerald Strings: A Winter Journey" (Dec 12, two shows) is the music.
  How to treat play runs is a question for the vetting pass.
- Quick check: the live run read 70 performances for 6 events, matching the instances list fetched earlier.

## Looked at and skipped (2026-12-15)
- Did not load from GitHub's runners (no response, 403 or 521): The Living Gallery, Tea Bar Brooklyn (tbabrooklyn),
  KGB Bar (Trumba calendar), 92NY, DTUT, Downtown Music Gallery, Otto's Shrunken Head, Sisters,
  National Jazz Museum in Harlem, Sid Gold's, Tarrytown Music Hall, Future Space, City Vineyard, Baryshnikov Arts
  Center, The Wellmont Theater, The Folly, Superfine, Electric Room. Signal (ssiiggnnaall.com) gave no response.
  Carnegie Hall's calendar sits behind a queue page. None of these were retried around a block.
- Listing drawn in the browser only, nothing in the page: Light & Sound Design, Café Carlyle, Book Club Bar, Irish
  Arts Center, Queens Theatre (Spektrix, not checked further), Church of St Luke & St Matthew and Redeemer Downtown
  (Church Center needs its own API work).
- No public show list, or not music: Cobra Club (weekly blog posts), Ergot Records (label blog), Lucky Tiger, Capitale
  (one DJ party), Holy Trinity and Saint Ignatius (services), Exit 9, Mehanata ("updating our events"), The Laurels
  (two holiday parties), The Collectors Bar (one Christmas party), Braata Productions (a theatre company), Dia (gallery programs), Cork Wine Bar, Wild Goose, Lot45 (flyers only), The Garret,
  Printers Alley, Spiga, Threes Brewing, Pisticci, Laissez Faire, Bar Bedford, Metropolitan (weekly DJ nights in
  prose), Lovejoys, Filthy Diamond, Unlisted, Honey's, The Ditty (movie nights), The Rabbit Books & Bar (readings),
  Common Country (watch parties), Lehman Center (one party), Gabriela and Outer Heaven (Resident Advisor links),
  Jupiter Disco and Silence Please (Resident Advisor widgets), Daddy Rabbit, King Killer Studios, The Windjammer,
  Row House, HK Hall, Church of the Incarnation, Casa CeCe (no events in the page).
- Wix sites tagged "Wix Events" in the inventory with no December list in the page: San Antonio's, Out of Ordinary,
  Loudmouth Brooklyn, Seven House, Nefer Bookcafe, Vue180, The Chelsea Bell, Angel of Harlem. Manhattan Center's
  pages had no show list either.
- Second batch (2026-12-15 ~18:40 UTC) with no December list in the page: Albert's Bar and The Gem Saloon
  (BentoBox restaurant sites), Joyface, Secret Room, All Saints Episcopal, CODE Astoria, the Willow Place concert
  page (semensemble.org). The
  inventory gives queenstheatre.org (Queens Theatre, a Spektrix site) for The Corona Plaza Theatre, which looks like
  a different venue, so it was left out.
- Third batch (~18:30 UTC) with no December list: Bar 13 (cachelifeny), Pier 81, Trinity House (music page is a
  widget), Shorefront Y, Up One, St. Barnabas, Iron Bar, Blend Williamsburg, The Puffin Foundation, Premiere
  Performing Arts, True Story Records. Nexus Lounge and Aaron Davis Hall gave no page; American Whiskey answered 403
  (not retried). The Paley Center lists talks and workshops, not music.
- New York Philharmonic: the calendar is drawn in the browser and the ticketing data sits behind a waiting-room page,
  so it was left alone. Andrew Freedman Home, Shillelagh Tavern, Good Shepherd and Queens Palace did not load
  (526, 404, 403, no answer). Time Out Market, Brooklyn Recording, Pacific BK, Gospël, Tavern 29, Bar Bonobo,
  Perseus Gallery and Miracle Event Venue had no December list.
- Last batch (~18:40 UTC), probe-failed venues tried once more: Trinity Church Wall Street and MTS Productions (Made
  In Mexico, Level Astoria) answered 403; Vybz Astoria, Smoke & Mirrors, ReVision Lounge, 239 Arts, The Bomb
  Shelter, Old Stone House and Horse Trade (Under St Marks) gave no page. None retried further. The Theatre at
  Westbury sells through Ticketmaster, which the repo rules leave out.
- Left alone on purpose: venues ranked under 50 (Rubulad, Main Drag, Baby's All Right, National Sawdust, Hotel
  Chantelle, Arlene's Grocery, ShapeShifter Lab), so this stays out of the Venue App project's way.
- Readers that would cover more venues later: `spektrix` (Queens Theatre uses it, on its own ticket domain), the EventON selectors
  in entry 23 (Hammerstein Ballroom's events page returned 404 today).
