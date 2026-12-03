# Lessons learned (run 1, 2026-12-01 → 12-02)

Compiled from the three stage LOGs, audits and run records. The prompts were deliberately **not** rewritten; apply
these when writing the next version. Ordered by priority within each section.

## Fix first (bugs and known errors in the current data)
1. **Dedupe address bug.** `musicmap/dedupe/norm.py` `UNIT_RX` has no word boundary after the unit keyword, so
   "Steinway St" normalises to "st" and "Flatbush Ave" to "ave" (also Sterling, Stewart, Flushing, Florence…).
   Address keys and same-address rules may have merged different venues on such streets. Fix the regex, rerun the
   dedupe, then rerun display. (Display already re-parses addresses in `display/addr.py`, so only display's
   *inputs* are affected.)
2. **Jacob Riis Beach** (locationless listing) is attached to the Riis Houses NYCHA venue via name containment.
   Containment attach should reject when the extra tokens name a place type (beach, park, pier, garden).
3. **Dedupe false merges visible in display:** Terminal 5 with Music Hall of Williamsburg, two UN missions, hotel
   outlets. Display can't split a venue; fix in dedupe.
4. **Orphan site-only venues:** crawled sites the dedupe didn't attach to their venue become venues named from the
   site itself. Attach them back in the dedupe.
5. **Hidden-phone tie order** is not deterministic across rebuilds (13 rows). Add a final sort key.

## Collection
- Check robots.txt for **every** host, including APIs. Overpass, MusicBrainz ws/2, Wikipedia api.php and Wikidata
  SPARQL all disallow bots; use Geofabrik, the MetaBrainz JSON dump and `/wiki/` pages.
- Never shard one host across parallel jobs; shard only cross-host work (venue websites).
- Skip sites with robots Crawl-delay > 20 s (values in the thousands stalled jobs for hours); abandon in-flight sites
  at the job deadline.
- Socrata: deep offsets return 503 → page by year with 5xx backoff; read columns from `/api/views/<id>.json`
  (sample rows omit nulls).
- `git add` with a missing pathspec fails silently; commit after every step and check the commit landed.
- DOB certificate-of-occupancy datasets have no occupancy group or load. Assembly use comes from BIS job filings.
  No capacity source was found; look for one.
- Foursquare OS Places now needs a Hugging Face account; the public bucket is empty.
- **Keep the final URL after redirects** in the venue-site crawl (display had to re-learn it).
- Apply a **private-person filter at collection** for licence sources (DCWP individuals, SLA "ATTN: <person>",
  sole proprietors named after the owner).
- Clean schedule-text names (Big Apple Jazz) at collection; carry the park name on parks permit areas.
- Tighten the Overture category filter (clinics, gyms, every "CAFE LLC" got in); treat DOS rows as a lookup table.
- Listing pages that give only a name (OMR venues without shows, Time Out) need name matching downstream.
- Commit partial progress from long jobs. Explore new sources with WebFetch rather than committed digests.
- Several listing sites sit behind Cloudflare (NIVA, BrooklynVegan, Eventworld, Mood) → blocked; don't retry.

## Dedupe
- Add an **outlet/room rule**: a business with a parent at the same premises (hotel bar, aquarium cafeteria,
  CVS Photo, casino service bars) attaches as a room. Largest remaining residual class.
- Broaden the additional-bar regex ("(BASEMENT ADD BAR)" missed).
- Same normalised name + same source + same address = match (cheap near-copies).
- Audit music candidates as their own stratum with their own targets — they're what the app shows.
- Train Splink m/u with a second EM pass on borderline pairs or more labels (key links lean easy).
- Use an independent sampling seed per audit iteration.
- `venue_values.parquet` is ~76 MB (GitHub warns > 50 MB, rejects > 100 MB): split by field group or use LFS.
- Overture lists Broadway shows and theatre companies as separate places at theatre addresses → several pins per
  theatre. Status is unknown for 71% of venues.
- Merge step dominates runtime and ran out of memory once; it now streams.

## Display
- Lapsed domains keep the brand in the title (SEO blogs, gambling, condo sales): a name match alone is weak; require
  phone/address on the page or two independent sources. Domain age or Wayback history would be better.
- Count a venue's own site **once**, whether from the crawl or the fresh check.
- Multi-tenant hosts (nypl.org, nycgovparks.org) need checks matched by exact URL, not host.
- Ticketing redirects (kingstheatre.com → ATG) must keep the venue's own domain.
- Chain homepages and foreign ccTLDs are not the venue's site; country/region tokens ("Luxembourg") cause false name matches.
- Name fixes that mattered: licence placeholders, legal names, address-like names, show names at theatres ("X at the Y"),
  sub-areas, person-name over-firing, casing borrowed from mixed-case variants ("iPic", "Avenue Y", "PS148Q"),
  don't strip "Company", IRS 35-char truncation, NYSCA leading "The".
- Fetch contact/about pages when the homepage lacks phone/address — lifts website and phone coverage.
- Calibrate thresholds per entity kind (civic places show a name for only 17.5%) and per source mix.
- Add neighbourhood (NTA) for withheld addresses instead of borough only.
- Post-audit fixes (tagline split, "Avenue Y", directory names, ticketing redirects) were not re-audited.

## Process
- **All quality figures are self-estimates**: the same model built the rules and judged the samples. A person
  labelling the vetting sheet is the only independent check.
- Small per-field samples cap the Wilson bound: with zero errors, a 93% lower bound needs ~51 shown values in a field.
- Hard-case review before calibration found most systematic errors before any audit — keep it.
- Keeping every value with sources and obs ids made later stages cheap and let thresholds change without refetching.
- The session can't push git tags (proxy 403). Create tags by hand.
- `add_repo` may need re-approval; the repo root registered at `/home/claude/music-map` (lowercase) needed a symlink
  to the clone at `/home/claude/Music-Map`.

## Event collection (stage 4, run 1, 2026-12-02 → 03)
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

## Event deduplication (stage 5, 2026-12-03)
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

## Event display info (stage 6, 2026-12-03)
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
