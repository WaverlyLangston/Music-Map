# Performer dataset — LOG (December 2026 run, 2026-12-03)

## Potential issues
- 2026-12-03 — Only two sources carry identity links (DoNYC artist socials, Eventbrite performer URLs) and each observation carries one anchor, so admission rests almost entirely on mutual reciprocity found by fetching; one source's attribution error (wrong act's site) would be invisible to the rule.
- 2026-12-03 — DoNYC attaches artist sites by name: in review, "Mel" (a fragment of local act "Mel and The Tall Boys") carried a German artist's site, and "Sarah King" (Brooklyn jazz singer) carried a Vermont folk singer's site. Both were caught in review, not by the gate.
- 2026-12-03 — MusicBrainz name searches were heavily rate-limited (503) despite ≤1 req/s; two retry passes were needed and a name without a completed search is treated as unknown, not as collision-free (MB 503s should back off longer).
- 2026-12-03 — Big Shrimp was judged correct in review but fell back to candidates once the MB retry found two exact-name artists and the site did not map to one MB entry (strict collision rule).
- 2026-12-03 — Event-stage issues seen while linking: Cinder Well's Dec 10 show exists twice (Saint Vitus vs Saint Vitus Bar, a residual duplicate); Magnolia Boulevard's Dec 17 show is listed at Groove but Songkick says Bleecker Bell.
- 2026-12-03 — Instagram blocks unauthenticated profile pages after a few requests, so Instagram never ties anything back; 42 single-source candidates link only to Instagram.
- 2026-12-03 — Site-builder and CDN hosts (wixapps, squarespace-cdn, shopify) appear as outbound "websites" on fetched pages; they never matched a performer but inflate hop-2 fetching.

## Went well
- 2026-12-03 — The Actions fetch (3,473 pages) and MusicBrainz jobs ran without a single evasion or login; blocks were logged and hosts skipped after 8 blocks.
- 2026-12-03 — Mutual reciprocity (site ↔ YouTube channel / Bandcamp naming the performer) proved a strong identity signal: the audit of all admitted performers found no wrong identity.
- 2026-12-03 — Bandcamp locations and venue mentions on performer sites (Mezzrow, Smalls, Saint Vitus, Union Pool…) gave independent confirmation that the site's act is the one playing NYC.
- 2026-12-03 — Variant names stay separate automatically: event links require the billed name to equal the admitted name, so "X Trio" / "X Quartet" billings are logged as possible events.

## Could be improved
- 2026-12-03 — Genres come only from Songkick artist rows (124 of 805 entities) and event genres; ask MusicBrainz for tags and keep Dice/RA lineup genres next run.
- 2026-12-03 — Platform IDs are joined through the event dedupe's performer keys, which partly key on names; treat them as supporting until a link confirms them.
- 2026-12-03 — Get a second link source: Bandsintown / Songkick artist APIs (free keys) or Ticketmaster attraction links would give two-family agreement without reciprocity.
- 2026-12-03 — Decide whether a one-way link from the performer's own site to a streaming profile showing the same name counts as reciprocity: it would make 145 more candidates eligible for review.
- 2026-12-03 — Fetch YouTube "about" link lists and Spotify artist pages more deeply (Spotify renders social links client-side), and parse Linktree pages as profile hubs.
- 2026-12-03 — Platform artist pages (Dice, Songkick, JamBase) carried no artist links in static HTML; drop them from the fetch next time or read their embedded JSON.
- 2026-12-03 — Back off longer on MusicBrainz 503s (respect Retry-After) so one pass completes.
