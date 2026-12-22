# Sour Mouse (v_30b93abfc57d) — browser check and acceptance, 2026-12-21

Collector `v_30b93abfc57d` (inffuse, config v7). Verdict: **accepted**. Config set to `status: accepted`.
Checked by: a checker agent that did not build or fix the collector, reading the rendered widget in a cloud browser
(vet-venue-map-work channel, QUEUE d-9). Earlier failure (2026-12-11): the checker could not see the calendar
(script-drawn Inffuse widget; the Google Calendar's public iCal returns 404).

## What the page is
sourmousenyc.com/events embeds the Inffuse "Eventcal" widget (iframe, "Upcoming events" list). Each item: title, date,
start-end time, a "Show more" description (Eventbrite RSVP link, sometimes "21+"). The calendar mixes music with
foosball, comedy (Sunday Sqool), speed dating, Art Battle, a startup mixer. The widget mirrors a Google Calendar and an
Eventbrite organizer; the collector reads the same feeds through the widget's broker (`broker.eventscalendar.co`).

## Fixes before the check (fixer's own full read of Jan 1 – Feb 28)
The Dec 16 run (v5) had 46 of 47 nights; a fresh run picked up Jan 1 (Star69) and the current Eventbrite links.
- v6: titles ending "- FREE" / "| Free!" are free and the word leaves the act name (Brass Meets World Jan 16);
  Wednesday house jam now "Jazz Quartet and Jam with Russ Nolan" (pattern took only "Trio"); an Eventbrite link wrapped
  in a Google redirect is cut clean (adapter v3).
- v7: "X Cover Band" titles name the act X (Scaries, Feb 26).

## Result
- Recall: 47/47 music nights (25 January, 22 February); no collector row missing from the page.
- Fields (all 47): date, start, end, event_name, performers, free, price text, ticket_url, age — 47/47 each.
- Stability: runs 50720585386 vs 50720778552: 47/47 slots, no field changed.
- Not counted: "TK Live Lounge" (Thu Jan 7, Feb 4, 20:30-23:00), no description, no act, no music word. Judged
  non-music / placeholder by both readers. If the venue starts naming acts there, the title filter needs a look.
- Emit: 45 kept. Jan 1 (Star69) and Jan 2 (Scaries) are "Cover Band & Live Karaoke" nights, dropped by scope rule M2
  (karaoke is out even with live music).

Sample: `scrapercheck/samples/v_30b93abfc57d.yaml` (all 47 nights as read on the page). Score: 47/47 shows, 329/329 core fields.

## Watch
The broker is an undocumented API behind a third-party widget (user/project ids from the widget's own calls). If
Inffuse changes it, or the venue swaps or re-creates the widget, the collector returns 0 rows without an error. A
re-check after any run where Sour Mouse falls to 0 in-window rows is the safeguard.

## v8 re-check (2026-12-22, vet-venue-map-work)
Change: weekly nights whose ticket link was one Eventbrite series page now take the link of the series date on their
own day (inffuse v4, `eventbrite_series: true`), so the link check confirms each night's date. Runs 51172142727 and
51172574661, 47 rows each, identical.
- Independent checker read each link page (fetched in Actions as snaps): 34/34 series-date links match the night's
  date and start time; all at Sour Mouse, 110 Delancey.
- Three links pointed at series with no date on that night and are now dropped: Feb 5 Brass Meets World (series
  Oct 3 2025–Jan 2 2027), Jan 8 Zan Harrold (series Sep 11–Nov 14 2026), Feb 28 Jorei Jazz and Jam (series ends Feb 21).
  The nights stay (they are on the venue's own calendar).
- All other fields unchanged from the v7 check. Verdict: accepted.
