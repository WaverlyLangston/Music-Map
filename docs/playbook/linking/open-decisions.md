# Linking — open decisions (for Waverly)

Options to raise coverage without losing accuracy, roughly by events gained per unit of risk.

1. ~~Fix the Smalls/Mezzrow/JazzCultural event merge~~ — **done 2026-12-04** (umbrella label fixed from ticket pages).
2. ~~Fix the venue duplicates and the Saint Vitus move~~ — **done 2026-12-04** (`data/venuefix/corrections.csv`).
   Still open: Dizzy's Club / Jazz at Lincoln Center addresses (10 events).
3. **Loosen eligibility for venues whose only failure is "address not shown"** when the event's own stated address
   matches the venue's stored address (≈15 events: Jazz at Lincoln Center, CMS, Ernest Records, Seeds, The Record
   Shop). The pin would come from the venue's stored coordinates, not a shown address.
4. **Decide on "possibly closed" venues that still have December events** (14 events: Cassette 8, The Wood Shop 5,
   The Green Room 42): events are strong evidence the venue is open; clearing the flag would map them.
5. **Name-only listings and the ledger.** The ledger maps an event-side venue key to a venue: a platform venue id
   (`donyc:<slug>`, `omr:<slug>`, `ra:<id>`, `dice:<slug>`) or, when a listing has none, `source|name|address`.
   A confirmed entry from an earlier run counts as one signal during scoring (stage 2), never alone. Keys built from
   the name do not count beside that same name (the same fact twice; fixed in code 2026-12-04). The option: accept
   name + a confirmed *name* key for listing sources that only ever give names (NYC Noise, NYC Jazz Record lines with no
   directory entry) once that key was confirmed through co-listed events in earlier months. Gains ≈30 events a month
   (Cafe Wha?, The Laundromat, Scholes Street Studio…); risk: a name reused by another place.
6. **Light verification fetching** (ticket-page JSON-LD, venue contact page) for review cases, to add a location
   signal where the listing had none.
7. **Add missing venues** surfaced by the review list (The Club Room, P.I.T., Blank Forms on Lafayette, Juna, Casa
   Clara, Supr Omen) to the venue dataset.
