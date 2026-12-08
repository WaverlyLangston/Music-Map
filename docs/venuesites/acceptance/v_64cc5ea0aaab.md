# Blue Note (v_64cc5ea0aaab) — acceptance, 2026-12-08, checker-2

Collector `v_64cc5ea0aaab` (bespoke `bluenote`: month calendar + event pages). Verdict: **failed**
(performers 28/30 < 0.97). Config status unchanged.

## Stability
Runs 48000371726 vs 48001603854: 64/64 future slots identical, no field changed.

## Recall (live rendered `/nyc/shows/?calendar_view&month=12&yr=2026`, built-in browser)
The month calendar shows all of December (Dec 1–7 past included): 80 sets ("8:00 PM & 10:30 PM" = two slots).
Captured 80/80 (titles, dates, set times identical; Dec 13/20/27 matinee times 13:00/17:00/19:30 and NYE 22:00 right).

## Field precision (30 random latest-run rows, seed 7; event pages read in the browser)
- date/time 30/30
- price 30/30 (no ticket price on the site; "$20 Minimum Per Person" goes to extras)
- performers **28/30**
- ticket 30/30 (all 44 Chris Botti sets compared: every TicketWeb id equals the per-set BUY TICKETS link; Gospel
  Choir, Dizzy, Mach-Hommy ids match; passed sets have no link on the page any more → empty, correct)
- name 30/30

Chris Botti's lineup with date qualifiers is right on every night: Fernando Varela Dec 10–18 only, Chrissi Poland
Dec 19, Veronica Swift from Dec 20, Mark Whitfield / Taylor Eigsti from Dec 21, Barry Stephenson from Dec 28; listed
order kept.

### Misses
| date | show | live | ours |
|---|---|---|---|
| 2026-12-06 20:00 | Cindy Blackman Santana | lineup "Aurelien Budynek – Guitar / Marc Cary – Keyboards / Benny Rietveld- Bass / Emilio Modeste – Saxophone 12/4 & 12/5 / JD Allen – Saxophone 12/5 & 12/6" | empty |
| 2026-12-06 22:30 | Cindy Blackman Santana | same | empty |

The lineup parser only reads "Instrument: Name (dates)" lines; the "Name – Instrument m/d & m/d" form is skipped
(all 6 Cindy Blackman Santana rows Dec 4–6 are empty). Fix: also accept "Name – Instrument" lines (en dash / hyphen)
with trailing "12/4 & 12/5" date qualifiers.

Minor (not counted): the contract says a minimum is kept in `price_raw`; here "$20 Minimum Per Person" is only in
extras (it is a food/drink minimum, not admission, so price stays empty either way).
