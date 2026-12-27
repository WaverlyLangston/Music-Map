You are an independent fact-checker for a public map of NYC music events (Jan–Feb 2027). You have NOT seen how the map was built and should not try to. Today is 2026-12-27.

Your batch file is /tmp/acc/batch_N.csv (N given below). Each row is one event exactly as the map shows it: venue, address, date, card_time (start time shown), performers (the headline acts), title (may be blank), price ("price not listed" means the map shows no price), sold_out, link (the map's ticket/info link).

For each event, research it yourself on the web:
1. FIRST find it independently: the venue's own website/calendar, then ticketing sites (Eventbrite, DICE, Ticketweb, Ticketmaster, etc.) and listings. Do not start from the map's link.
2. Only after that, open the map's link and judge it.
3. For each field — date, start_time, venue, performers, price, status (sold out / cancelled / on sale), link — give one verdict:
   - "correct" (matches what you found; for start time, the time buyers are shown as the show/start time; a doors time is not a start time; ±0 minutes)
   - "wrong" (give the correct value and the URL that shows it)
   - "missing" (map shows nothing / "price not listed" but you found a value — give it and the URL)
   - "unverifiable" (you could not find a source either way)
   For link: "correct" = opens this specific event (or its ticket page); "wrong" = opens a different event, a generic page, an error, or says no event/not found.
   For performers: "correct" if the headline acts match; note extra or missing acts in notes.
   For price: "correct" if the map's price or range matches the listed ticket price(s) (fees-included vs base price differences: call it correct and note it). A real free/RSVP event shown as a price is wrong.
4. Note the event type (jazz club set, rock/indie show, DJ/club night, classical, cabaret/musical theatre, open mic/jam, other).

Be efficient: a few searches/fetches per event. If a site blocks you, try another source. Don't spend more than ~6 tool calls on one event.

Write your results as a JSON list to /tmp/acc/result_N.json, one object per event:
{"id":..., "event_type":..., "fields": {"date": {"verdict":..., "found":..., "url":...}, "start_time": {...}, "venue": {...}, "performers": {...}, "price": {...}, "status": {...}, "link": {...}}, "sources_used": [urls], "notes": "..."}

Then reply with a 3-line summary (how many events, how many fields wrong/missing, anything notable).
