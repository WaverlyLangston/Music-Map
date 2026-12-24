# Acceptance check: Chelsea Table & Stage (v_323cb0428732)

Checked 2026-12-23 ~23:40 UTC. Pages read: the Eventbrite organizer page (cloud browser, all 36 upcoming cards loaded) and the event pages (with their date pickers) for Shake, Rattle & Roll Dueling Pianos, All the Things You Are, Paris Bossa Nova and Kersten Stevens.

## Verdict: REJECTED

- **Recall of music events: 22/32 = 68.8%.** The target is ≥98%.
- **Non-music events kept: 0.** Joe Fenti standup comedy (Jan 16), PLANT BINGO BRUNCH (Feb 13) and Wright Way Coaching Winter Intensive (Feb 27) were all dropped correctly.
- **Field errors:** price_min is wrong on 2 of 22 rows.

## Missed music events (10)

The organizer page lists a multi-date series only once, under its next date (the card says "… and N more"). The collector does not expand these series.

1. **Shake , Rattle & Roll Dueling Pianos.** All 9 window dates are missing: Sat Jan 2, 9, 16, 23, 30 and Feb 6, 13, 20, 27. It runs at 10 PM for $33.85, and all dates are on one series URL: https://www.eventbrite.com/e/shake-rattle-roll-dueling-pianos-tickets-1978766734570.
   - The date picker shows every Saturday as available.
   - The page describes it as an all-request rock and pop dueling-piano concert, so it counts as music. Its listing does not match the comedy filter.
   - The card is dated Dec 26 (outside the window), which is probably why the collector never saw these dates.
   - I took the 10 PM start from the organizer card and did not open each date.
2. **All the Things You Are: Love, Laughter, and Music of Jerome Kern, Tue Feb 2 at 7:00 PM.** The collector kept only the Jan 19 date. The date picker shows both dates.

## Field check (22 rows checked)

Date, start, title, ticket/event link and status were checked for all 22 rows against the organizer cards. Price was checked against the event-page header for 3 rows (Paris Bossa Nova, Kersten Stevens, Jerome Kern) and against the organizer cards for the other 19.

- **Date, start, title and URL:** all 22 match.
- **Status:** RENESITO AVICH (Jan 22) shows Sold Out, and the CSV has `sold_out`, so it matches. The value is written as `sold_out` rather than "sold out", which is a minor format point. All other rows are scheduled.
- **Price errors:**
  - Paris Bossa Nova (Jan 7): the event page shows **$33.85**; the CSV has 23.18.
  - Kersten Stevens (Jan 17): the event page shows **From $33.85**; the CSV has 23.18.
  - Both may be stale (a cheaper tier may have sold out since the collector ran), but they do not match what the page shows now.
- **Other prices:** the remaining 20 rows match. The Jerome Kern event page header shows From $28.52, which matches the CSV.

## Fixes needed

1. Expand multi-date series, either through the event's date or child events or by reading each series event's dates. Also include a series whose first card date falls before the window.
2. Re-read prices when the collector runs, or check the lowest ticket tier that is still on sale.

## Notes

- The organizer `showmore` JSON endpoint returns 403 to the browser, and plain curl to eventbrite.com is blocked by this environment's proxy. Only the rendered organizer page worked.
