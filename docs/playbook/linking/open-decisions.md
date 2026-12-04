# Linking — open decisions (for Waverly)

Options to raise coverage without losing accuracy, roughly by events gained per unit of risk.

1. **Fix the Smalls/Mezzrow/JazzCultural event merge** in the event dedupe (≈93 events). No rule change here; most
   would then map cleanly. *Recommended.*
2. **Fix the venue duplicates and the Saint Vitus move** in the venue dedupe/display (≈20–30 events: Saint Vitus 12,
   Bowery Palace 3, Pianos 2, Dizzy's Club / Jazz at Lincoln Center addresses 13).
3. **Loosen eligibility for venues whose only failure is "address not shown"** when the event's own stated address
   matches the venue's stored address (≈15 events: Jazz at Lincoln Center, CMS, Ernest Records, Seeds, The Record
   Shop). The pin would come from the venue's stored coordinates, not a shown address.
4. **Decide on "possibly closed" venues that still have December events** (14 events: Cassette 8, The Wood Shop 5,
   The Green Room 42): events are strong evidence the venue is open; clearing the flag would map them.
5. **Add a name + same-source-history signal** for name-only listings (NYC Noise, NYC Jazz Record lines without a
   directory entry: Cafe Wha? 13, The Laundromat 8, Scholes Street Studio 4…): once a ledger key is confirmed in one
   month, a later month could accept name + ledger. Currently the ledger is never a second signal on its own by
   design; this would change that rule.
6. **Light verification fetching** (ticket-page JSON-LD, venue contact page) for review cases, to add a location
   signal where the listing had none.
7. **Add missing venues** surfaced by the review list (The Club Room, P.I.T., Blank Forms on Lafayette, Juna, Casa
   Clara, Supr Omen) to the venue dataset.
