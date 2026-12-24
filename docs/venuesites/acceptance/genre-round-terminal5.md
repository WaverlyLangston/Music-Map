# Acceptance check — Terminal 5 (v_75d36b4d8d44)

Checked 2026-12-24T05:53Z (UTC) in the cloud browser. Window: Jan 1 – Feb 28, 2027.

## Verdict: NOT ACCEPTED (1 non-music event kept)

- Recall: 10/10 = 100% against my list from the calendar (terminal5nyc.com/calendar redirects to the Bowery NY Metro list; I paged it with Load More and filtered to Terminal 5). The CSV also has Song Dongye (Jan 29), a real show the list leaves out. That makes 11/11 known events.
- Non-music kept: 1. **2027-02-05 "4th Annual International Battle of the Badges"** (event_id 1749687) is boxing. Its details read "FDNY Bravest Boxing Club take on the toughest First Responders from around the world for charity. 1st bout 8:00 PM Sharp". It must be dropped or flagged as non-music. Nothing in the title says "boxing", so a keyword filter on the title will not catch it. The filter needs the event description, or an exclusion for this title.
- Field errors: 0. I opened every event's detail page. Each row matches on date, show time, doors, title, age, status (all scheduled), the AXS ticket link and the event link. Price is blank.

## Notes
- The list leaves out events whose button says "Get Tickets" (here, Song Dongye). The collector catches them from the AEG JSON.
- IMRAN KHAN LIVE IN NEW YORK (Jan 30, 22:00/22:00, 18+) is a concert by the Dutch-Pakistani singer, so it counts as music. Jess Lee (Feb 26) is a Mando-pop concert.
- Once the Battle of the Badges row is removed, every remaining row passes.
