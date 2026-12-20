# Deeper check of the 46 side-work drafts (2026-12-16)

All 46 drafts stay marked not vetted and stay out of `config/venuesites`. Scores come from the repo's test kit
(`scrapercheck/score.py`) run on GitHub against hand-checked samples written from rendered venue pages
(how: `sidework/vet/README.md`). Two windows were scored: January to February 2027 (the project window) and
December 17 to 31, 2026 for venues whose pages list nothing later.

## Result

- 42 of the 46 drafts had a page that could be read from GitHub. 33 of them had music shows to check; 9 had none on
  the page in either window (they list only talks, theatre, classes, past concerts or nothing at all), so there was
  nothing to score.
- Every sampled show was found by its draft: 95 of 95 sampled shows across 33 venues, with no extra shows on the
  sampled nights.
- Core fields (start, event name, performers, price, ticket link, doors, status) were right 404 of 461 times (88%): 92% in January to February, 82% in late December.
  Almost every error is a blank field the page shows, not a wrong value: ticket links (Live Nation venues,
  ISSUE, Bronx Music Hall, Klein, Crown Hill, Moondog), performers named only in blurbs (H0l0, Bronx Music Hall,
  Hostos), prices stated once for the whole venue (Arthur's no-cover, Hostos and Advent free), and three
  times missing at Moondog HiFi.
- Wrong values: Young Ethel's reads the end of a "3-6pm" slot as the start (2 of 4 sampled shows) and keeps the
  "(Music)" tag in event names; The Stephen Talkhouse prices carry the ticket fee cents ($34.05 for a $34 show); The
  Klein drops a presenter prefix ("Moxie Events Presents:"), which is arguably right.
- Not scorable from GitHub: Ace Hotel Brooklyn and St. Frances Cabrini Shrine (bot-check 403 pages, also for the
  draft itself, so it finds 0), The Gallery at Dream Downtown (the venue page now redirects to a Hyatt page that
  answers 403). The Stone Pony's page never finished loading in a browser from GitHub (two tries, 4 and 7 minutes);
  its draft reads the page fine (14 January to February shows) but has no hand check.

## Fixes made in this pass (all side files)

- 54 Below: ticket links read from the calendar (salesforce ticket page per performance). Now 16 of 16 core fields.
- Kvartira Books: the music title filter missed "chanson" / "шансон", so the December 22 French chanson evening was
  dropped. Now found.
- Music Mondays (Advent Lutheran): names broken over two lines are joined (`join_wrapped`, a new opt-in setting in the
  side `text_lines` reader; off for every other draft), and a second list's "OCT 20, 2026" lines no longer become
  shows. Both sampled concerts are now found (0 of 2 before).
- Test kit: a draft's anchored title filter (Young Ethel's `\(music\)\s*$`) was tested on the sampled titles joined
  together, so every Young Ethel's night was skipped. Each title is now tried on its own.
- Live Nation samples (Gramercy, Irving Plaza): support acts are only on event pages, so performers are marked unsure
  rather than counted against the draft.

## Still failing, and why

- Non-music rows: Irish Repertory Theatre (73 January to February rows, all play performances), The RAT NYC
  (theatre, comedy, games), The Red Room at KGB (weekly open mic and a reading series), Gramercy Theatre and Irving
  Plaza (comedy and lectures that Live Nation tags as music), Flairmaison (comedy, parties). The test kit doesn't
  count these because samples hold music shows only. How to treat them is a project decision (rule ES8 now keeps a
  record of ruled-out events rather than filtering act names); Irish Rep in particular lists no music at all.
- Dates without a year take the window's start year (`extract.parse_start`, core code, not changed). In a
  January-February window, December listings become December 2027 and drop out; that is harmless now, but a window
  that crosses a new year would mis-date January listings at about 10 drafts (Arthur's, H0l0, BSEC, Record Shop,
  Young Ethel's, Red Room, 11th St. Bar, Kvartira, Advent, Christ and St. Stephen's, Hostos).
- Reach from GitHub: Ace, Cabrini and Dream Downtown are blocked (above). The Red Room at KGB timed out in one of
  four runs and Kvartira's feed returned an error in one of four (its score is from the run that reached it).
  Arthur's Tavern and First Unitarian have shown bot-check pages in earlier runs.
- robots.txt: Ace's config reads `/wp-json/`, which acehotel.com disallows. Worth dropping that draft or switching it
  to the public events page if Ace ever becomes reachable.
- Pages that need more than one view: Tockify agenda pages and BSEC load later dates on scroll or "Load more"; the
  drafts read the calendar feeds instead, which is fine, but the hand checks could only cover the first days shown.
- Fields the readers can't take yet without a reader change: ticket links at the `date_lines` and `jsonld` venues,
  venue-wide prices (no cover, free), Young Ethel's time ranges.

## Reflection on the per-site drafting process

What made sites slow or error-prone when the drafts were written (from `sidework/*/SITES.md`) and what this pass
found:

1. Finding where the dates really live took most of the time per site (page text, a day cell, an iCal feed, ACF
   fields, JSON-LD with wrong time zones). The readers themselves were quick. Recording that choice in each config's
   note paid off in this pass: every fix above took minutes because the note said what the page looks like.
2. The quick check compared the draft with the same page it was built from, on the same day, so it could not catch
   errors in what the draft chose to read. The errors found now are of that kind: titles broken over lines, a
   filter word missing, a fee folded into a price, an end time read as a start. A second, independently read page
   (a different month, or the event page) at draft time would catch most of them.
3. Music filters were deferred at about 10 sites. Deciding them at draft time, while the page is open, is cheaper
   than later: the person drafting already knows what the venue books.
4. Dates without years are the biggest silent risk and were noted per site but not tested. A draft-time check that
   runs the config with a window spanning New Year would show it at once.
5. Sites that answer GitHub with bot checks (Arthur's, First Unitarian, Cabrini, Ace) should be flagged at draft time
   as "may fail from the runner" and checked across two or three runs before any more work goes into them.
6. Hand checks from a rendered page (this pass) were far better than reading raw HTML: they show what a visitor sees,
   including bot pages, redirects and empty JavaScript shells. The snapshot workflow can be reused for the next
   batch of drafts at little cost.

What to do differently next time: write the sample from a second page view before the config, add the music filter
and a cross-year window test to the draft checklist, and try each new site from GitHub two or three times before
drafting.

## Per-draft scores

One row per draft with a sample (42). Not in the table: Ace Hotel Brooklyn, St. Frances Cabrini Shrine and The
Gallery at Dream Downtown (blocked from GitHub) and The Stone Pony (page never loaded in a browser). The last two
columns count the draft's shows in each window in the final scoring runs (Jan-Feb run 49863237319, late-December
run 49866168572; Kvartira's score is from run 49863644960).

| venue | draft | window scored | result | extra shows | main errors | Jan-Feb rows | late-Dec rows |
|---|---|---|---|---|---|---|---|
| 11th St. Bar | `v_3fc10bae2b34` | Jan-Feb | 4/4 shows, 24/24 core fields | 0 |  | 23 | 8 |
| 54 Below | `v_76e0e3ba076d` | Jan-Feb | 4/4 shows, 16/16 core fields | 0 |  | 113 | 26 |
| Advent Lutheran Church (Music Mondays) | `v_a6e6238f1ec0` | Jan-Feb | 2/2 shows, 8/10 core fields | 0 | price missing x2 | 2 | 0 |
| Arthur's Tavern | `v_37ed6b24d697` | Dec | 4/4 shows, 24/28 core fields | 0 | price missing x4 | 0 | 38 |
| Black Spectrum Theater Co. | `v_3d0bca5ab67c` | Jan-Feb | 1/1 shows, 4/4 core fields | 0 |  | 1 | 0 |
| Bronx Music Hall | `v_632db850cf45` | Jan-Feb + Dec | 3/3 shows, 12/20 core fields | 0 | ticket_url missing x3, performers missing x2, doors missing x2 | 1 | 4 |
| Brooklyn Society for Ethical Culture | `v_d2ecd9e6a7d9` | - | nothing to check (no music listed) | 0 |  | 0 | 0 |
| Brooklyn Steel | `v_2878a01838e8` | Jan-Feb | 2/2 shows, 8/8 core fields | 0 |  | 16 | 2 |
| Christ and St. Stephen's Church | `v_f2847b0a29ca` | Jan-Feb + Dec | 2/2 shows, 9/11 core fields | 0 | price missing x1, doors missing x1 | 1 | 1 |
| Common Ground Bar | `v_6a42bf3b431b` | - | nothing to check (no music listed) | 0 |  | 0 | 1 |
| Crown Hill Theatre | `v_e67827c3d5df` | Dec | 2/2 shows, 6/8 core fields | 0 | ticket_url missing x2 | 0 | 2 |
| First Unitarian Congregational Society | `v_628781ca0031` | Dec | 4/4 shows, 12/12 core fields | 0 |  | 0 | 4 |
| Flairmaison Bar and Lounge | `v_b71fc643f8dd` | - | nothing to check (no music listed) | 0 |  | 2 | 2 |
| Gramercy Theatre | `v_604ad8229362` | Jan-Feb | 4/4 shows, 16/20 core fields | 0 | ticket_url missing x4 | 30 | 4 |
| H0l0 | `v_5dc906215dc9` | Dec | 3/3 shows, 18/21 core fields | 0 | performers missing x3 | 0 | 5 |
| Hostos Center for the Arts & Culture | `v_ff395800e29b` | Dec | 3/3 shows, 11/14 core fields | 0 | price missing x2, performers missing x1 | 1 | 4 |
| Irish Repertory Theatre | `v_d85aa9a10a2c` | - | nothing to check (no music listed) | 0 |  | 73 | 26 |
| Irving Plaza | `v_ce9c59505972` | Jan-Feb | 4/4 shows, 8/12 core fields | 0 | ticket_url missing x4 | 18 | 3 |
| ISSUE Project Room | `v_3753665df3fe` | Jan-Feb | 3/3 shows, 9/12 core fields | 0 | ticket_url missing x3 | 5 | 1 |
| Kaufman Music Center | `v_918e3aa1bee8` | Jan-Feb | 4/4 shows, 12/12 core fields | 0 |  | 27 | 2 |
| Kvartira Books | `v_b7cbd9b92112` | Dec | 1/1 shows, 4/6 core fields | 0 | price missing x1, ticket_url missing x1 | 0 | 1 |
| Lincoln Center Presents | `v_8516db36f2c9` | Dec | 1/1 shows, 3/3 core fields | 0 |  | 21 | 2 |
| Moondog HiFi | `v_628ed7ce8d0e` | Dec | 3/3 shows, 12/18 core fields | 0 | start missing x3, ticket_url missing x3 | 0 | 4 |
| Racket | `v_39e6f4e3e6d2` | Jan-Feb | 3/3 shows, 14/14 core fields | 0 |  | 13 | 3 |
| Seeds | `v_9108599545d3` | Dec | 2/2 shows, 10/10 core fields | 0 |  | 0 | 2 |
| St. Monica-St. Elizabeth of Hungary | `v_389ac8c7e7e8` | - | nothing to check (no music listed) | 0 |  | 0 | 0 |
| Sunny's | `v_e22744a95884` | Jan-Feb | 3/3 shows, 18/18 core fields | 0 |  | 11 | 8 |
| Symphony Space | `v_19ca32996582` | - | nothing to check (no music listed) | 0 |  | 0 | 0 |
| Terminal 5 | `v_75d36b4d8d44` | Jan-Feb | 3/3 shows, 12/12 core fields | 0 |  | 10 | 1 |
| The Church of Saint Mary the Virgin | `v_a5f335684ccc` | Jan-Feb | 2/2 shows, 8/8 core fields | 0 |  | 3 | 0 |
| The Iridium | `v_7b73dadffc5e` | Jan-Feb | 4/4 shows, 8/8 core fields | 0 |  | 13 | 0 |
| The Klein Memorial Auditorium | `v_542a8f4e97c9` | Jan-Feb + Dec | 2/2 shows, 9/12 core fields | 0 | ticket_url missing x2, event_name mismatch x1 | 4 | 1 |
| The RAT NYC | `v_fd27180353af` | - | nothing to check (no music listed) | 0 |  | 4 | 16 |
| The Record Shop | `v_1fc8ba7e8857` | Jan-Feb | 3/3 shows, 20/20 core fields | 0 |  | 3 | 1 |
| The Red Lion | `v_def0d2f5a0e7` | Jan-Feb | 6/6 shows, 30/30 core fields | 0 |  | 195 | 46 |
| The Red Room at KGB | `v_5fc9d2a6d86e` | Dec | 1/1 shows, 6/6 core fields | 0 |  | 8 | 6 |
| The Stephen Talkhouse | `v_3843c614859c` | Dec | 4/4 shows, 18/20 core fields | 0 | price mismatch x2 | 10 | 9 |
| The Urbane Arts Club | `v_a4ac7ccf4ad2` | - | nothing to check (no music listed) | 0 |  | 0 | 0 |
| Trinity Lutheran Church | `v_6e3b29884ee3` | Dec | 1/1 shows, 3/6 core fields | 0 | start missing x1, price missing x1, ticket_url missing x1 | 0 | 1 |
| Webster Hall | `v_34b63fdbb102` | Jan-Feb | 3/3 shows, 11/11 core fields | 0 |  | 18 | 3 |
| Young Ethel's | `v_bc6ca0a06ebf` | Jan-Feb | 4/4 shows, 21/27 core fields | 0 | event_name mismatch x4, start mismatch x2 | 7 | 11 |
| Zürcher Gallery | `v_f5238798bc2f` | - | nothing to check (no music listed) | 0 |  | 0 | 0 |
