# The Meadows (v_292d75df7d5e) — acceptance check, 2026-12-24

**Verdict: ACCEPTED**

- Recall: 9/9 events = 100% (date + title). Collector rows: 10 (Dion Timmer Jan 22 appears twice, aeg + kyd_org: one event, two sellers, expected).
- Misses: none. Non-music kept: none. Other-room rows: none.
- Field check (all 10 rows): date, start, doors (aeg row: 23:00/23:00 = Bowery "Doors 11:00 PM / Show 11:00 PM"), title,
  price_min/max (KYD all-in tiers on sale), status, links — **all match**. No errors.

## Ground truth
Venue calendar (thebrooklynmonarch.com/shows, KYD widget) rows tagged "The Meadows", Jan 1–Feb 28 2027:
Jan 9 Ross the Boss (5:30PM, $39) · Jan 9 Masters of Techno: Stan Christ (11PM, $39) · Jan 15 oomfRAVE (11PM, $22.10) ·
Jan 22 Dion Timmer (11PM, $39) · Jan 29 Amawonderland (11PM, $20.79–$25.96) · Jan 31 concealer., Withpaperwings, Gun to God's Head
(6:30PM, $19.50) · Feb 5 Ve'ondres Perfect Tour (6PM, $32.50; Ve'ondre Mitchell, singer — music) · Feb 19 Nervosa (5:30PM, $36.40) ·
Feb 19 WeTouchGrass Emo Rave (11PM, $19.50–$26.00). Next Meadows show is Mar 6 (outside window).
Bowery Presents NY list paged from Dec 31 to Mar 4: the only Meadows event is Dion Timmer (event_id 1579463).

## Notes (not errors)
1. Dion Timmer Bowery detail page body says "tonight's show ... has been postponed" (weather). Header, KYD (Tier 2 on sale) and venue
   calendar all show Jan 22 2027 as live; event id is old, so this reads as leftover text from the original date. Status scheduled
   accepted; worth watching.
2. Amawonderland price_max 25.96 is a 2-ticket "Come w/ a friend" bundle (12.98/person). Consistent with the tier-price rule as
   written; the rule may want a per-ticket refinement later.
3. Masters of Techno has a waitlist-only "Entry before midnight" tier with no price; collector correctly ignored it.
4. Excluded correctly: 20 Meadow Street rows (HARD RESET, A Scheme Records, Cestari), Wood Shop, Brooklyn Monarch, and a Club M2
   (Miami Beach) wrestling row on the shared KYD page.
