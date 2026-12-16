# Deeper check of the 46 side-work drafts (2026-12-16)

All 46 drafts stay marked not vetted and stay out of `config/venuesites`. Scores come from the repo's test kit
(`scrapercheck/score.py`) run on GitHub against hand-checked samples written from rendered venue pages
(how: `sidework/vet/README.md`). Two windows were scored: January to February 2027 (the project window) and
December 17 to 31, 2026 for venues whose pages list nothing later.

## Result

- 43 drafts had a page that could be read from GitHub. 32 of them had music shows to check; 11 had none on the page
  in either window (most list only talks, theatre, classes, past concerts or nothing at all).
- Every sampled show was found by its draft: __SHOWS__ shows across __VENUES__ venues, with no extra shows on the
  sampled nights.
- Core fields (start, event name, performers, price, ticket link, doors, status) were right __CORE__ of the time.
  Almost every error is a blank field the page shows, not a wrong value: ticket links (Live Nation venues,
  ISSUE, Bronx Music Hall, Klein, Crown Hill, Moondog), performers named only in blurbs (H0l0, Bronx Music Hall,
  Hostos), prices stated once for the whole venue (Arthur's no-cover, Hostos and Advent free), and three
  times missing at Moondog HiFi.
- Wrong values: Young Ethel's reads the end of a "3-6pm" slot as the start (2 of 4 sampled shows) and keeps the
  "(Music)" tag in event names; The Stephen Talkhouse prices carry the ticket fee cents ($34.05 for a $34 show); The
  Klein drops a presenter prefix ("Moxie Events Presents:"), which is arguably right.
- Not scorable from GitHub: Ace Hotel Brooklyn and St. Frances Cabrini Shrine (bot-check 403 pages, also for the
  draft itself, so it finds 0), The Gallery at Dream Downtown (the venue page now redirects to a Hyatt page that
  answers 403). The Stone Pony and First Unitarian: see the end of this file.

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

- Music filter missing (rows that are not music): Irish Repertory Theatre (73 January to February rows, all play
  performances), The RAT NYC (theatre, comedy, games), The Red Room at KGB (weekly open mic and a reading series),
  Gramercy Theatre and Irving Plaza (comedy and lectures that Live Nation tags as music), Flairmaison (comedy,
  parties). These need a decision on what counts as a show before vetting, not a selector fix.
- Dates without a year take the window's start year (`extract.parse_start`, core code, not changed). In a
  January-February window, December listings become December 2027 and drop out; that is harmless now, but a window
  that crosses a new year would mis-date January listings at about 10 drafts (Arthur's, H0l0, BSEC, Record Shop,
  Young Ethel's, Red Room, 11th St. Bar, Kvartira, Advent, Christ and St. Stephen's, Hostos).
- Reach from GitHub: Ace, Cabrini and Dream Downtown are blocked (above). The Red Room at KGB timed out in one of
  three runs, Arthur's Tavern and First Unitarian have shown bot-check pages in earlier runs.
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

Rows: one per draft. "Rows" columns count the draft's shows in each window from the scoring runs.
