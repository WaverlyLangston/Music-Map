# Acceptance check — Drom & Shrine (genre round)

Checked 2026-12-23 by checker agent. Samples: `v_e29c290a6778/sample.yaml`, `v_c849c26e50fa/sample.yaml`.

## Drom (v_e29c290a6778): REJECTED
- **Recall: 25/25 = 100%.** The DICE venue page (dice.fm/venue/drom-megw) shows every event in one list. There is no "Load more". It has 25 events from Jan 8 to Feb 21; the Dec 31 NYE events and the March events fall outside the window. There are no extra rows.
- **Fields checked:** 12 event pages: Jan 8 LET IT HAPPEN; Jan 10 Brooklyn Music Lab; Jan 12 Silver Arrow; Jan 13 Ara Dinkjian; Jan 17 Med Jazz Fest; Jan 18 Fanoos; Jan 18 Mireya Ramos; Jan 26 Vilnius; Jan 28 LHR Project; Feb 4 DIRTY FUN; Feb 6 ALTOS; Feb 21 Burlesque.
  - These fields all matched: date, title, price_min (all-in), free, age (21+), status (all scheduled).
  - Four rows were fully correct: LET IT HAPPEN, Med Jazz Fest, ALTOS and Mireya's price/performer. Mireya's start is still wrong (see below).
- **Errors (page vs collector). The bug is systematic:** DICE's "Lineup" block often holds a generic slot label with a time (`Performance 7:00 PM`, `Show 7:00 PM`, `SHOW 8:00 PM`). The collector does two things wrong with it:
  1. **It puts the label in as a performer.** 15 of 25 rows have performers = `Performance`, `Show; Janis Siegel` or `SHOW`. The 7 checked rows with this error:
     - Brooklyn: page [] vs `Performance`
     - Silver Arrow 1/12: page [] vs `Performance`
     - Ara: page [] vs `Performance`
     - Vilnius: page [] vs `Performance`
     - LHR: page [Janis Siegel] vs `Show; Janis Siegel`. Page order is Janis Siegel, then Show.
     - DIRTY FUN: page [] vs `SHOW`
     - Burlesque: page [] vs `Performance`
  2. **It ignores the slot or artist time and sets start = doors.**
     - Brooklyn: start 19:00 vs 18:00
     - Silver Arrow: 19:30 vs 19:00
     - Ara: 19:00 vs 18:30
     - Mireya Ramos: 21:30 (artist time) vs 21:00
     - Vilnius: 19:00 vs 18:30
     - LHR: 19:00 vs 18:30
     - DIRTY FUN: 20:00 vs 19:00
     - Burlesque: 20:00 vs 19:00
     - The doors values themselves are right.
     - The same error is likely in all 15 label rows.
  3. **Fanoos (Jan 18):** the page shows only "Doors open 5:30 PM", so the convention gives start = 17:30. The collector has start 18:00 and doors 17:30. The 18:00 probably came from the description text or dromnyc.com, which lists 6:00 PM.
- **Minor, not counted:** free events have price_min blank. Free=True is correct; 0 would be more consistent.
- **Fix:** treat a lineup item with no artist link and a generic label (Performance / Show / SHOW, case-insensitive) as a time slot, not a performer. Use the earliest lineup time as start, and fall back to doors only when there is no lineup time.
- **dromnyc.com/events/ has public Jan–Feb shows that are not on DICE.** These are not collector misses; its Buy Tickets links go to dromnyc.com/event/ pages.
  - Jan 9: Mert Firat "Sevdigimiz Sarkilar"
  - Jan 14: Brazil Music Club (Winter Jazz Fest)
  - Jan 15: Winter Jazzfest Manhattan Marathon
  - Jan 29 and Feb 5: GRIPIN
  - Feb 19: Lovesong (Cure/Depeche Mode tributes)
  - Feb 20: Evrencan Gündüz
  - Feb 20: Blinding Lights (Weeknd party)
  - There is also a Jan 21 PRIVATE EVENT.
  - The venue site lists doors times only, for example Brooklyn at 6:00 PM.

## Shrine (v_c849c26e50fa): REJECTED
- **Recall: 27/80 = 34% strict** (date per the late-set convention + title). If the late-set date error is ignored, it is 34/80 = 42.5%. There is 1 extra row, the Jan 2 cell's Dj Birane dated 01-02; it belongs on 01-03.
- **Main surprise: the page ignores `cYear`/`cMonth`.** `calendar_main.php?cYear=2027&cMonth=1` always shows a rolling grid starting today, Dec 23 to Jan 23. Later dates need the Year/Month/Day selects plus "Start Date" (a POST).
- **February is NOT empty.** It has 20 sets: Feb 1, 2, 4, 5, 6, 7, 11, 12, 13 (×2), 18, 19 (×2), 20 (×2), 23, 25, 26, 27 (×2). The window has 60 January sets (including the Dec 31 cell's 12am DJ Alino, which is Jan 1 00:00) and 20 February sets, 80 in total. The Green Room calendar is empty.
- **Missed sets (47):**
  - Everything from Jan 24 on: 21 Jan 24–31 sets, plus all of February. The collector's output stops at Jan 23, the end of the default grid.
  - All entries whose separator after the time is " - " or a bare space, not ": ". Examples: "7pm-8pm - ELIA Collective - Brazilian Jazz", "8pm-10pm Secret Handshake- Blues", "9pm-10pm - The Blinded Tigers - Rock".
  - Several plain-paragraph (non-link) entries: Thomas Milovac, ASL Night, Base10.
  - Missed sets before Jan 24:
    - Jan 1 00:00 DJ Alino
    - Jan 3 ELIA Collective
    - Jan 6 Sophia Lucia and JT Horne
    - Jan 7 Rock'n'Roll Johnny and East River Blues Band
    - Jan 10 Thomas Milovac
    - Jan 13 The Grey Scales
    - Jan 14 Secret Handshake
    - Jan 15 Justin Royal
    - Jan 17 Noumoucounda
    - Jan 19 Base10
    - Jan 20 ASL Night
    - Jan 21 The Blinded Tigers
  - The Jan 10 00:00 DJ Alino (Jan 9 cell) is also effectively missed, because of the date shift below.
- **Fields checked:** all 34 collector rows. Title and performer matched on every row that was correctly matched.
- **Errors in those fields:**
  1. **Late 12am sets are dated on the cell day instead of the next day (9 rows).** Examples: the Jan 2 cell's "12am-3:45am: Dj Birane" is 01-02 in the collector but should be 01-03. The Jan 3 cell's 12am DJ Dakar is 01-03 but should be 01-04. The same off-by-one applies to Profit the DJ, both DJ Awesome sets, DJ Alino, DJ Willimbo and DJ Alino again.
  2. **end is blank on every row.** The page gives an end time for every range, e.g. 8pm-10pm → 22:00 and 12am-3:45am → 03:45; 29 checked rows have one.
  3. **Jan 23 "10-12am: LIC Groove":** start is 10:00 but should be 22:00. It is a 10pm-to-midnight set.
- Prices, ticket links and ages are blank, which is correct: the page shows none.
- **Fixes:**
  - Drive the Start Date form, or POST it, to cover Jan 24–Feb 28.
  - Accept ": ", " - " and space as separators, and non-link paragraphs.
  - Shift sets starting 12am–5am to the next day.
  - Fill end times.
  - Infer pm for "10-12am".
