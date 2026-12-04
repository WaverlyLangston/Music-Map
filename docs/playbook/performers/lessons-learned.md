# Lessons learned — performer pipeline

What to change next time, most important first. The event playbook's lessons on collecting performers
([../events/lessons-learned.md](../events/lessons-learned.md), "Performers are the weakest shown field") come first
in practice: better line-ups at collection mean more performers to confirm.

## Fix first (next cleaner run)
1. **Get a second link source.** Only DoNYC and Eventbrite carry performer links, one per observation; two-family
   agreement is impossible without Bandsintown / Songkick artist APIs or Ticketmaster attractions (free keys).
2. **"Highly certain" needs more than repetition.** Weight independent families above repeat events from one family,
   and require a page that names the performer before showing anything.
3. **Join split entities** (same name, website vs Spotify) with a redirect table, not new ids.
4. **Respect MusicBrainz Retry-After**; skip Dice / Songkick / JamBase artist-page fetches (no artist links); fetch
   YouTube channel pages for every YouTube anchor (canonical channel IDs).
5. **Decide one-way links** (site → Spotify): more candidates and the best name-styling evidence.

## Identify and consolidate (2026-12-03)
- **Only two sources carry performer links** (DoNYC artist socials, Eventbrite performer URLs), one link per
  observation, never Instagram. Two-source agreement is impossible with today's sources; add Bandsintown / Songkick
  artist APIs or Ticketmaster attractions (free keys) to get a second family.
- **Mutual reciprocity works**: the source's site and a YouTube channel / Bandcamp page that link to each other and
  both show the name; no identity error in the audit. Dice, Songkick and JamBase artist pages list no artist links.
- **Name-matched site attribution is the real risk**: DoNYC attached a German artist's site to a fragment "Mel" and a
  Vermont folk singer's site to a Brooklyn jazz singer. Collision checks and review caught both; keep them.
- **MusicBrainz rate-limits** even at ≤1 req/s: respect Retry-After; treat an unfinished name search as unchecked.
- **Re-normalise fetched links** with the current classifier at gate time (a YouTube subscribe link was stored as an
  anchor until the classifier was fixed).
- **Keep a ledger, not just the confirmed set** (Waverly): record every name ↔ link sighting per run so confidence can
  grow from repeated, independent sightings.

## Display values (2026-12-04)
- **"Highly certain" is repetition, not verification.** All 27 came from DoNYC repeat listings; 15 had no page showing
  their name and at least two links were another act's site. Require a page that names the performer before showing
  any link.
- **Fetched YouTube pages carry their own channel ID** (first `/channel/UC…` link): use it to canonicalise legacy
  links and to tell "two links" from "one channel linked twice".
- **Name candidates must fold to the performer's own names**; website titles are full of taglines, album titles and
  design caps. Vote once per profile; break ties with listings, then profile type.
- **Distinguish "blank by rule" from "inputs vanished"** in incremental merges: the first replaces the stored value,
  the second keeps it as stale.
- Streaming coverage is thin (3 Spotify links): one-way links from verified sites would add the best styling evidence.
