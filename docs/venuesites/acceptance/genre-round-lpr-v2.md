# LPR (v_432126b281da) acceptance check — 2026-12-23

**Verdict: NOT ACCEPTED.** Recall is 38/39 (97.4%), under the 98% target, and ticket_url is wrong on all 38 rows.

## Reference list
The reference is the lpr.com homepage list, rendered in the cloud browser and scrolled to the end. It holds 39 LPR events in Main Space between Jan 1 and Feb 28, 2027. The feed pages (1–2, slugs only) were used to cross-check.

Six events at other venues are correctly left out:
- Messer Chups, 1/12, Littlefield
- Dan and Peggy Reeder, 2/19, The Town Hall
- Holy Ghost, 2/24, Holy Trinity Lutheran Church
- Conor Oberst, 2/27, Miami Beach Bandshell
- JODOKCELLO, 2/27, The Town Hall
- Jungle Brothers, 2/28, Littlefield

Conor Oberst on 3/1 (Colby Temple) is outside the window.

## Recall
38/39 = 97.4%. One event is missing:
- **2027-01-28 Odezenne** — Main Space, show 20:00, doors 19:00, $20, 16+, https://kyd.to/5SkBVBZv, https://lpr.com/lpr_events/odezenne26nyc/

Its slug ends in "26nyc" and is not on feed pages 1–2. It is probably on a later feed page, or it is being dropped by a filter on the slug or publish year. The CSV has no extra rows that the site lacks.

## Field check
I checked 14 event pages (13 in the CSV, plus Odezenne): hhjan27nyc, breaks27nyc, jmb27nyc, wjfm27nyc, yh01e27nyc, ollabelle27nyc, svjan27nyc, pearl27nyc, cn27nyc, vday27nyc, grg27nyc, bnet12661, sw27nyc.

These fields match on every checked row: date, start (Show Time / clock box), doors, room, price_min, price_max, age, title and status.
- Age: the page says "All Ages" and the CSV says "allages". That is a normalisation, not an error.
- Status: every row is "scheduled". No event is marked sold out, cancelled or postponed on the homepage cards or the event pages. The waitlist text on the pages is the generic FAQ.

**Error — ticket_url, all 38 rows.** Every row has `https://kydlabs.com/b/BUa85947af-248a-4302-b26f-4f9d26e6b965`, which is the site-wide "LPR Presents" link in the menu. Each event page has its own "purchase tickets" link:

| Event | Page | Collector |
|---|---|---|
| hhjan27nyc | https://kyd.to/EQbxTtGd | generic link |
| breaks27nyc | https://kyd.to/sXBYQm8W | generic link |
| jmb27nyc | https://kyd.to/zncRIijd | generic link |
| wjfm27nyc | https://nycwjf.com/uuKN1 (not KYD) | generic link |
| yh01e27nyc | https://kyd.to/ryfSA2Zy | generic link |
| ollabelle27nyc | https://kyd.to/mSoYsc58 | generic link |
| svjan27nyc | https://kyd.to/01iJBsXN | generic link |
| pearl27nyc | https://kyd.to/Q2BDQ2NA | generic link |
| cn27nyc | https://kyd.to/MkFHR31L | generic link |
| vday27nyc | https://kyd.to/LAu9vzkb | generic link |
| grg27nyc | https://kyd.to/zMjs0nyx | generic link |
| bnet12661 | https://kyd.to/7mwAhpYz | generic link |
| sw27nyc | https://kyd.to/Fot3nXwo | generic link |

Fix: take the href of the "purchase tickets" button (the same link wraps the event image) and ignore links in the site menu.

## Conventions and surprises
- The time on a homepage card is the doors time. The clock box on the event page is the show time. The collector's start and doors values are correct.
- The event page heading can differ from the listing title. For grg27nyc the page heading is "galdive & rum.gold: A Friend Tour" and the CSV has "galdive & rum.gold:". For sw27nyc the page heading is "Leap Life Tour - In The Round" and the CSV has "Saul Williams". The CSV uses the listing title, which is acceptable.
- Prices are the advance "Event Ticket" range. Some pages also list a separate "Day of Show" price (yh01e27nyc, ollabelle27nyc, grg27nyc), and the collector correctly ignores it.

## Rows that are not music
- 2027-01-24 Sasha Velour's NightGowns — drag revue
- 2027-02-14 Filthy Gorgeous Burlesque Valentine's Day Spectacular! — burlesque
- 2027-02-20 Beyond Vaudeville — variety/comedy (judged from title and poster; page not checked)
- 2027-01-30 and 2027-02-27 Matinee Social Club: 90s vs. 00s Decade Battle — themed party with performances and competitions; borderline

Most of the other late-night items are DJ or dance parties (Jams, Y2K, Golden Age of EDM, Gimme Gimme Disco, Heated, Club Countess, Rammor, $ome $exy $ongs, Rewind). Count them as music.

## Gaps
- I read only feed pages 1–2, and only their slugs, because curl to lpr.com is blocked by the proxy. The homepage was the reference list.
- I spot-checked two feed slugs that are not on the homepage, sj27nyc and tf0227nyc. Both are outside the window: May 2027 at Littlefield and Apr 2027 in Main Space. I did not open the other feed-only slugs (sa27nyc, ta27nyc, sml0227nyc, km0127nyc, km0227nyc and others), so a hidden in-window event is possible but unverified.
- Beyond the 13 rows above, the other 25 CSV rows were checked against the homepage cards only (date, title, room, doors). Their event pages were not opened.
