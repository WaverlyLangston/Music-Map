# Lessons learned — event pipeline (December 2026)

Compiled from the three stage LOGs (`docs/events/LOG.md`, `docs/eventdedupe/LOG.md`, `docs/eventdisplay/LOG.md`), the
audits and the run chats. The build prompts were **not** rewritten; apply these when writing or running the next
version. The venue pipeline's lessons ([../lessons-learned.md](../lessons-learned.md)) still apply to fetching and
Actions mechanics.

## Fix or do first next time
1. **Performers are the weakest shown field** (92.8% [88.3–95.7] in the final display audit, target 97% missed).
   Error classes: collection-time title splits that turn series or programme names into acts, Songkick-only noisy
   headliners, fragments. Parse Dice lineups and RA lineup text at collection; require a second source or a link for
   a title-split act.
2. **Music-only sources aren't music-only** (Songkick/OMR list comedians, podcasts, DJs). Build the performer dataset
   (types per act) before the next display run, then add a performer-type feature to map fit.
3. **Residual duplicates 3.1%** (target 3%) — remaining cases: rows with no or "TBA" venue, date-only vs timed rows,
   one-hour clock disagreements at jazz clubs (JALC/Dizzy's, Mezzrow), and same-source reposts under different titles
   ([audit](../../eventdedupe/audit.md)). Linking events to the venue dataset would settle the venue-name ones.
4. **Month is hard-coded** (December 2026) in ~12 places — list in [01-collect.md](01-collect.md) "Before a run".
   Make it one setting before weekly/daily runs.
5. **Ticketmaster and SeatGeek** never ran (keys pending); RA and Ticketmaster block the link check. Expect big-venue
   coverage to rise once keys arrive.

## Collection (run 1, 2026-12-02 → 03)
- **Probe digests with DOM skeletons** (`probe` step, `STRUCT <href-regex>`) let parsers be written from the workspace
  without committing raw pages; keep them, and probe event *detail* pages, not just listings.
- **Inside an Actions checkout, git commands send the job's GITHUB_TOKEN** (`http.extraheader`), overriding a token in
  the URL: `git ls-remote https://x-access-token:$TOK@…` reported the private repo "not found" until run with `cwd=/`.
- Check an API's accepted parameters from its docs before the first run: the Eventbrite organizer-events endpoint
  rejects `page_size` and a combined `status` list (400 ARGUMENTS_ERROR), which cost two runs.
- **Songkick's unfiltered metro calendar thins to ~300 shows a month**; a one-day `filters[minDate]=maxDate` query lists
  them all (~45 per day).
- **Ticket links found on venue sites are mostly past events** (Eventbrite: 529 of 917 sightings out of window); the
  organizer pages they lead to are what matter (102 → 673 organizers in two passes).
- RA, Eventbrite and others block their HTML listings but answer on their own JSON endpoints (RA GraphQL) or on
  organizer/event pages; probe those before calling a source blocked.
- PDF calendars (NYC Jazz Record) need a venue list to split "act venue time price" lines: pypdf drops the tab; use the
  club directory + layout-mode column gaps.
- Delete a source's rows before re-running after a parser fix in the same stage (append-only means a new `run_id` adds
  rows next to the bad ones); the private store keeps the dev-run rows unless cleaned too.
- Long collectors must commit partial progress (now every 20 min) — the first DoNYC/Dice runs showed nothing for hours.
- Free OCR (Tesseract) on event flyers has low precision on stylised artwork; it is only usable behind a gate (name
  also in the title, or a clean read that is not ordinary English words). Keep raw candidates separately so the gate
  can be changed without re-reading images (`images.regate`).

## Dedupe (2026-12-03)
- **Hard constraints beat scores for events.** Encode "one act can't be at two venues", "one platform gives one show
  one id" and "a source lists a show once" as ordered rules and cannot-links; Splink alone over-merged dense jazz clubs.
- **Guard clusters by source.** Only explicit edges may join two clusters that both already contain the same source;
  this stopped chained merges through umbrella venue names (Smalls/Mezzrow, Elsewhere rooms).
- **Profile link keys before trusting them**: a key is identity only if it spans ≤2 nights, ≤6 observations and no
  source reuses it for another slot. Venue ticket pages and festival passes fail.
- **"Two sets" needs a source that lists two sets.** At multi-set venues, two sources each listing one set 1–2 h apart
  usually disagree on the clock (doors vs show); only call it early/late when some source lists the act twice.
- **Aggregator clock times can be placeholders** (Songkick 03:30/06:00/09:00/12:00); treat them as date-only.
- **Pass the iteration argument to every script** (`eventdedupe_all.sh <it>`); a missing argument silently relabels outputs.
- **Write label files with the csv module** — reasons contain commas.
- **Exact same-source double listings are common on Eventbrite** (organizers repost a show under a new id); Waverly's
  rule: merge on exact title + time + venue and flag for review.

## Display and map fit (2026-12-03)
- **Convert JSON-LD times before comparing.** Selling pages publish UTC or offsets; read naively they create "11 pm vs
  6 pm" conflicts and push dates to the next day. Convert to New York time and give pre-6 am starts to the previous night.
- **Collections leak geography.** City-filtered sources (Dice city pages, DoNYC's tri-state calendar) let in Berlin,
  Turin, New Jersey and Long Island events with an NYC borough; check city, coordinates and DoNYC's "in City" line.
- **Title containment is agreement.** "X Quartet" and "X Quartet with …" are the same title; group by prefix and show
  the shorter one instead of treating them as rivals.
- **Performers are the hardest field.** Collection-time title splits turn series and programme names into acts
  ("Jam in the Cafe", "Faculty Recital"); penalise event wording and verify against a second source or a link.
- **Music-only sources are not music-only.** Songkick and Oh My Rockness list comedians, podcasts and DJ nights as
  "MusicEvent"; map fit needs performer types from the performer dataset.
- **A venue's own history is the best fit prior.** The share of a venue's listings that come from curated music
  sources (and from RA/DJ listings) separated DJ clubs, jazz rooms and theatres better than any keyword.
- **Train on audits, hold out the next one.** Refitting the fit model on audit labels helped, but only a fresh audit
  measures it; the last audit is never used for training.

## Performer dataset (2026-12-03)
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

## Performer display values (2026-12-04)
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
