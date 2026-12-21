# Acceptance check — genre round, side drafts (Jan 1 – Feb 28, 2027)

Checker: checker agent genre round. Checked 2026-12-21 (UTC). Sources: the rendered snapshots in /home/claude/check/<id>/snapshot_0.txt, a live cloud browser (AEG event pages, Tockify, Iridium) and WebFetch (AEG data file, Live Nation, ISSUE and Hostos event pages). Live Nation is on the cloud browser's blocked-site list, and curl to AEG, Racket and Live Nation is refused by this session's proxy (HTTP 403 from the proxy, not from the sites). No bot checks came up and I did not sign in anywhere. Samples are in /home/claude/check/<id>/sample.yaml.

"Title-only performers": where a page names the act only in the title (no lineup field), I did not count a blank performers field as an error, because the config notes document that choice. I did count it as an error when the page lists the acts and the collector drops some of them.

| Venue | id | Verdict | Recall (music) | Fields checked | Errors |
|---|---|---|---|---|---|
| Racket | v_39e6f4e3e6d2 | failed | 12/12 | 13 rows × date/start/doors/title/ticket/age/status; performers | 1 + 1 non-music extra |
| Brooklyn Steel | v_2878a01838e8 | unverifiable | 2/2 visible; full list not visible | 3 rows | 0 found |
| Webster Hall | v_34b63fdbb102 | failed | 15/15 | 18 rows on list; 7 on event pages | 1 + 3 non-music extras |
| The Iridium | v_7b73dadffc5e | failed | 13/17 nights (76%) | 13 rows | 4 missing nights |
| Gramercy Theatre | v_604ad8229362 | unverifiable | 11/11 | 11 rows title/date/ticket; 3 event pages | 0 found; doors/start/age not visible |
| Irving Plaza | v_ce9c59505972 | unverifiable | 18/18 | 18 rows title/date/ticket; 2 event pages | 1 probable (status); doors/start/age not visible |
| ISSUE Project Room | v_3753665df3fe | failed | 5/5 | 5 rows | ticket_url ×5, price ×5 (2 confirmed), 1 off-site row |
| Bronx Music Hall | v_632db850cf45 | failed | 2/2 (+1 spoken word) | 3 rows | ticket_url ×3, doors ×1 |
| Hostos Center | v_ff395800e29b | failed | 0/0 (no music in window) | 1 row | age ×1; the only row is non-music |
| Sunny's | v_e22744a95884 | failed (age only) | 11/11 | 11 rows | age ×9 (from blurb) |
| Young Ethel's | v_bc6ca0a06ebf | failed | 7/7 | 7 rows | performers ×4 |

## Racket — failed
- Page format: AEG calendar list (title, support line, date, "doors: 7:00 PM", AXS link). I read show time and age from the venue's own AEG file, events/264, because detail pages render empty.
- Recall: the page shows 13 listings and the collector has 13 rows; 12 of the listings are music.
- Every date, start, door time, AXS link, age and status matches (13 of 13).
- Error: on Strings from Paris (2/18), performers is `Aaron Paris (support)`. The page shows "Strings from Paris / Aaron Paris", so the headliner is missing while the support act is kept.
- Extra non-music row: Chuck Palahniuk: Galleria w/ Eric LaRocca (1/26) is an author event.

## Brooklyn Steel — unverifiable
- The page given for this venue, bowerypresents.com/venues/Brooklyn-Steel, shows the all-regions Bowery feed with no Brooklyn Steel filter. That is true both in the snapshot and in a live browser. Without many "Load More" clicks, only La Roux (2/5) and Dinosaur Jr. (2/11) appear for Brooklyn Steel in the window, so I could not count recall. The venue's data file is 3.7 MB, too large to read through WebFetch.
- Checked: La Roux and Dinosaur Jr. 2/11 (performers and links match), and the 3BallMTY event page (doors 9:00, show 9:00, 18+, matches). No errors found.

## Webster Hall — failed
- Page formats: the /shows list (doors time) and event pages ("Doors X, Show Y", age, AXS link).
- Recall: the page shows 18 listings and the collector has 18 rows. 15 are music; the other 3 are the NYFW Titus Runway fashion shows on 2/11.
- Start and doors match on Flatspot, DakhaBrakha, Greensky Bluegrass, WONHO, Fanday, Body Ball and Womack Sisters. Age matches on the 4 event pages I opened. Ticket links match on all 18 rows.
- Error: on Twenty Years of Flatspot Records (2/6), the page lists 6 acts: Trapped Under Ice, Breakdown (Blacklisted Line-up), End It, Raw Brigade, Iron Mind, Fröthing Mad. The collector has only `Trapped Under Ice (support); End It (support)`.
- Extras: the 3 fashion-runway rows.

## The Iridium — failed
- Page format: Wix list with day text such as "7th-8th" or "22nd & 23rd". Event pages show a date range and a Buy Tickets link, which is TicketWeb (sometimes a TicketWeb search URL; that is the site's own link). The start time appears only in the flyer image.
- Recall: of 17 nights, 13 are collected. Missing are the second nights of 4 runs: Mark Lettieri 1/8, Albert Lee 1/23, Steve Forbert 1/30 and Jeff Lorber 2/13. The config says it reads "only the first night".
- Fields checked (Mark Lettieri: 8:30 PM, ticket link, event link) match.

## Gramercy Theatre — unverifiable
- Page formats: the Live Nation venue list, plus event pages read through WebFetch.
- Recall: 11 of 11 music shows. Four shows are listed twice: a Ticketmaster listing and a TicketWeb copy of the same show (Almost Queen, Tell Me Lies, Brass Against, The Rikkies). Collapsing each pair to one row is correct.
- 18 non-music listings are correctly absent: comedy, theatre, lecture and multimedia. One of them, Off Book: The Improvised Musical, is labelled comedy.
- Dates, titles, Ticketmaster links and lineups match (lineups checked on Kur, Caskets and Tell Me Lies).
- Why unverifiable: the event pages as fetched show only one unlabelled time, with no DOORS, SHOW or age lines. Caskets shows 6:30 PM, while the collector has doors 18:30 and start 19:30. Tell Me Lies shows 7:00 PM, while the collector has doors 19:00 and start 20:00. Those time blocks are probably drawn by JavaScript. Live Nation is blocked in the cloud browser, so I could not see them.

## Irving Plaza — unverifiable
- Recall: 18 of 18 (the Flaming Lips 2-day pass is left out, as intended). Titles, dates and links match.
- Probable error: Reggaetón Y2K (1/15) has status `postponed`, but neither the event page nor the venue list shows any postponed or cancelled text. Please confirm this in a browser that can open Live Nation.
- Doors, start and age cannot be seen, as at Gramercy. For example, Blameless shows "7 PM" on the page, while the collector has doors 17:45 and start 19:30.
- Blameless is labelled RELIGIOUS on the list. I could not see its segment.

## ISSUE Project Room — failed
- Page formats: upcoming list ("Friday, January 29, 2027 - 8:00 pm", location, More + Tickets links) and event pages, which show price ranges.
- Recall: 5 of 5. Dates and start times match.
- Error: ticket_url is blank on all 5 rows, but the page links each show to TicketSpice.
- Error: price is blank, but event pages show prices. Butch Morris shows "($22 - 14)" and L'Rain shows a $27 top price.
- Living Sound Lab (2/26) is at Brooklyn Music School Playhouse, not at ISSUE. It is a location error, or else an extra row.
- event_url is also blank, though the page links each show's own page.

## Bronx Music Hall — failed
- Page format: home page list ("JANUARY 15, 2027 · 7:30 PM", blurb, GET TICKETS to an OvationTix production).
- Recall: 3 of 3 listings. The Word on 163rd is spoken word; there are 2 music shows. Dates and start times match.
- Error: ticket_url is blank on all 3 rows, but each has a GET TICKETS link (OvationTix production 1299423, 1298877, 1299441).
- Error: The Word on 163rd has blank doors, but the page says "Doors open at 6:30 pm".
- Fewer than 3 shows in the window; it would fail anyway.

## Hostos Center — failed
- No music in the window. The only row, Layer the Walls Part II (1/23 2:00 PM, a puppetry show), is non-music.
- Its date, time and ticket link are right. Age is blank, but the event page says "FOR ALL AGES".

## Sunny's — failed (on age only)
- Page format: Tockify agenda. I used "load more" in a live browser to reach Feb 28.
- Recall: 11 of 11. These are only the Saturday Tone's Bluegrass Jam and the monthly Edith's Agnostic Gospel Jam. Dates, start times and event links match.
- Error: all 9 Tone's Bluegrass Jam rows say "All welcome, 21 and older." on the page, but age is blank. The age is in the blurb text, not in a separate field. If blurb ages are out of scope for this collector, Sunny's passes.

## Young Ethel's — failed
- Page format: day blocks with "TITLE (Music)" lines. The listings end Mon 1/4.
- Recall: 7 of 7. The "(Music)" filter and "3-6pm" → 15:00 work. Draglesque, open mic and other non-music lines are correctly absent.
- Error: performers is blank on all 4 "//" bills (Que Lindas / Karen Hudson River Band, Raymond Bally / Green City Trees / The Majesties, The James Rocket / Poppy, A Cosmic Wingspan / Lead In Bone). The config's title_performers pattern needs the trailing `(Music)`, and the v2 `strip` setting seems to remove that tag before the pattern runs. As a result, no names are pulled from any title.
