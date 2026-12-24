# Acceptance check — The Brooklyn Monarch (v_acdd80b2d62d)

**Verdict: NOT ACCEPTED**

## Recall
- Universe (Jan 1 – Feb 28 2027, music, Monarch room at 23 Meadow St): 10 events = 3 on DICE + 7 sold only via the venue's KYD Labs ticketing (on thebrooklynmonarch.com/shows).
- Collector rows: 3, all matched. **Recall 3/10 = 30%** (target ≥98%). DICE-only recall 3/3 = 100%.
- Non-music kept: none. (CZW Wrestling, Jan 23, is correctly absent.)

### Misses (venue site / KYD only)
| date | title | listed time |
|---|---|---|
| 2027-01-24 | Eclipse — i:RεS 1st Anniversary Live | 16:00 |
| 2027-01-26 | Wolves In The Throne Room (w/ Stygian Bough, Spirit Possession) | 18:30, ADV $35.75 all-in |
| 2027-01-30 | Blade Rave | 23:00 |
| 2027-02-06 | Masters of techno : Go Hard or Go Hardcore - Rebekah | 23:00 |
| 2027-02-16 | Onslaught | 18:30 |
| 2027-02-27 | Escape the Fate | 18:00 |
| 2027-02-27 | Layz | 23:00 |

Ticket links: brooklynmonarch.kydlabs.com/e/<id> (venue calendar is a KYD iframe embed). Other rooms on that calendar (The Meadows 17 Meadow, The Wood Shop 21A Meadow, 20 Meadow Street, Club M2 Miami) were excluded.

## Field check (3 rows)
| row | date | start | doors | title | price_min | status | link |
|---|---|---|---|---|---|---|---|
| Reggaeton Warehouse [21+] | ok | ok 23:00 | ok 23:00 | ok | **ERROR** | ok | ok |
| THE BLACK PARADE [EMO+POP PUNK NITE] | ok | ok 23:00 | ok 23:00 | ok | ok 11.33 | ok | ok |
| Reggaeton Rave \| Brooklyn, NY [21+] | ok | ok 23:00 | ok 23:00 | ok | ok 15 | ok | ok |

No set times on any DICE page; doors 11:00 PM copied to start is correct.

### Error: Reggaeton Warehouse (2027-01-09) price/free
- CSV: price_min empty, free=True.
- DICE shows "From free"; ticket list: FREE RSVP | Before 11:30pm — Free; GA (Enter ANYTIME) $20; Buy 2 Get 1 FREE $13.33 (min 3); Door $40 (on sale Jan 10 03:45 UTC).
- Not $0-only, so under our rules free should be false and price_min = 0 (DICE's lowest shown price); price_max 40 (or 20 for tiers currently on sale).

## Errors summary
1. Recall 30%: 7 Monarch-room music events sold via KYD, not DICE, are missing. The collector needs a second source (venue calendar / KYD) filtered to venue "The Brooklyn Monarch".
2. Jan 9 Reggaeton Warehouse wrongly flagged free with null price_min (should be free=false, price_min 0).

## Notes
- WebFetch of thebrooklynmonarch.com/shows was blocked (permission timeout); the page was read in the cloud browser. curl to kydlabs.com is blocked by the proxy; only the Wolves KYD page was opened in the browser.
# Re-check: The Brooklyn Monarch (v_acdd80b2d62d), collector_output_v3.csv, KYD rows only

**Verdict: NOT "fields correct".** Date, start, title and status are correct on all 8 KYD rows. Prices are correct on 7 of 8. The failures:
1. **Eclipse (Jan 24), price_max 42.90.** KYD shows no such price. The VIP tier is on a waitlist and its price is hidden. The highest price a buyer sees is $23.40.
2. **Doors on 3 rows (Eclipse 15:45, Masters of Techno 22:00, Onslaught 18:00).** No KYD page shows a doors time to a buyer: not the event page, not the bio list, not the venue-site calendar embed. These values come from the hidden embedded field `display_doors_at` (kyd_org.py, `DOORS_RX`). For Onslaught, the KYD poster image says "FEBRUARY 16TH 2027 – DOORS 6:30", which contradicts doors 18:00.

How I checked: each KYD event page was opened in the cloud browser on 2026-12-23. Every price on KYD is labelled "All-In Pricing. No surprises later." / "All-In price", so **fees are included** in the prices shown.

## Rows (ours vs KYD)

| # | ours: date / start / doors | KYD shows | ours: title | KYD title | ours: min–max | KYD tiers shown (all-in) | status | result |
|---|---|---|---|---|---|---|---|---|
| 1 | 2027-01-16 / 23:00 / 23:00 | Sat, Jan 16 at 11:00PM; no doors shown | The Black Parade (Emo + Pop Punk Nite) | same | 13.00–13.00 | ADV $13.00 (on sale) | scheduled ✓ | ✓ (doors = start, nothing else shown) |
| 2 | 2027-01-24 / 16:00 / **15:45** | Sun, Jan 24 at 4:00PM; no doors shown | Eclipse — i:RεS 1st Anniversary Live | same | 14.30–**42.90** | VIP: waitlist, no price shown; GA $23.40; Livestream $14.30 (on sale) | scheduled ✓ | ✗ price_max (KYD shows 23.40 at most); doors not shown on KYD |
| 3 | 2027-01-26 / 18:30 / 18:30 | Tue, Jan 26 at 6:30PM; no doors shown | Wolves In The Throne Room | "Wolves In The Throne Room", subtitle "with Stygian Bough, Spirit Possession" | 35.75–35.75 | ADV $35.75 | scheduled ✓ | ✓ |
| 4 | 2027-01-30 / 23:00 / 23:00 | Sat, Jan 30 at 11:00PM | Blade Rave | same | 19.50–19.50 | Early Bird $19.50 | scheduled ✓ | ✓ |
| 5 | 2027-02-06 / 23:00 / **22:00** | Sat, Feb 6 at 11:00PM; no doors shown | Masters of techno : Go Hard or Go Hardcore - Rebekah | same | 26.00–65.00 | Early Birds $26.00, Ga 1 $40.30, GA 2 $49.40, Final Tier $65.00 (all with +/- controls) | scheduled ✓ | price ✓; doors 22:00 not shown on KYD |
| 6 | 2027-02-16 / 18:30 / **18:00** | Tue, Feb 16 at 6:30PM; poster: "DOORS 6:30" | Onslaught | "Onslaught", subtitle "with Profanatica, VOID" | 39.00–39.00 | ADV $39.00 | scheduled ✓ | ✗ doors: not shown on KYD and contradicted by the poster (6:30) |
| 7 | 2027-02-27 / 18:00 / 18:00 | Sat, Feb 27 at 6:00PM | Escape the Fate | "Escape the Fate", subtitle "with The Word Alive, Eyes Set to Kill, The Haunt, Renesans" | 39.00–39.00 | ADV $39.00 | scheduled ✓ | ✓ |
| 8 | 2027-02-27 / 23:00 / 23:00 | Sat, Feb 27 at 11:00PM; poster: "ENTRY 11PM" | Layz | "Layz", subtitle "with Samplifire, Mvrda" | 31.85–31.85 | GA 2 $31.85 | scheduled ✓ | ✓ |

Venue on every page: The Brooklyn Monarch, 23 Meadow St, Brooklyn NY 11206. No row is sold out: every row has at least one tier on sale.

## Jan 16 Black Parade: DICE vs KYD
These are the same event sold by two sellers. Both listings are Sat Jan 16, 11:00 PM, at The Brooklyn Monarch (23 Meadow St), 21+. The DICE title is "THE BLACK PARADE [EMO+POP PUNK NITE]" and the KYD title is "The Black Parade (Emo + Pop Punk Nite)", presented by Vampire Freaks & Cheeky Entertainment. The prices differ by seller (DICE 11.33 vs KYD $13.00 all-in). The two rows should be merged downstream as one event, not counted as two.

## Notes
- The collector takes price_min/price_max from every `display_price` in the embedded JSON, so it picks up hidden tiers such as the Eclipse VIP at $42.90. It also takes doors from `display_doors_at`, which KYD does not show to a buyer. To follow the "as KYD displays them" rule, it should use only tiers that show a price, and it should not report doors that differ from the displayed time unless KYD shows them.
- Eclipse price_min 14.30 is a **Livestream** tier, not in-person admission. It is displayed, so it passes the letter of the rule, but the lowest in-person price is $23.40. Flagged for a policy decision.
- I could not read the raw embedded JSON (curl to kydlabs.com is blocked and the browser does not expose page source), so I could not confirm the hidden values directly.
