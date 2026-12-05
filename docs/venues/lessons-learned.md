# Lessons learned (run 1, 2026-12-01 → 12-02)

Compiled from the three stage LOGs, audits and run records. The prompts were deliberately **not** rewritten; apply
these when writing the next version. Ordered by priority within each section.

## Fix first (bugs and known errors in the current data)
0. **Done 2026-12-04 (linking Step 0):** the `UNIT_RX` address bug below is fixed in `musicmap/dedupe/norm.py`
   (tests `tests/test_norm_address.py`); measured impact: no venue had been merged across streets, so no rerun. Venue
   display errors found while linking: Jazz at Lincoln Center records show 3 Columbus Circle / 10 Lincoln Center Plaza
   (it is 10 Columbus Circle); duplicates Cellar Dog, Village Vanguard (7th Ave vs 7th Ave S), Brooklyn Paramount
   (1 University Plaza); Saint Vitus moved to 428 Troutman St; Kato Sake Works old address (5 Central Ave); Smalls
   carries "Mezzrow" as an alias; Terminal 5 still holds Music Hall of Williamsburg. See
   `docs/linking/lessons-learned.md`.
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

Event-pipeline lessons are in [events/lessons-learned.md](../events/lessons-learned.md).
## From the LES pilot (Nov 2026; code removed, last at commit `ec24ebd`)

Only these carry over to the venue pipeline or to a future events stage:

- **Splink alone over-trusts shared buildings** (pilot E2): links from Splink only needed name similarity ≥ 60.
  The citywide dedupe solved the same problem with one ordinal location comparison and name rules.
- **Write parsers per platform** (E3): JSON-LD, the `tw-*` WordPress ticketing plugin, WordPress event cards,
  Ticketweb, Dice `__NEXT_DATA__` (prices in cents), Squarespace, VenuePilot. These live on in `musicmap/parsers.py`.
- **Targeted lookups beat blind crawling** (E6): look up names already known on DoNYC / OMR / Dice venue pages.
- **Data-quality pass** (E7): name links need a near-exact whole-name match (token-set similarity matched "Heaven",
  a London club, to Lucinda's licence alias "HEAVEN CAN WAIT"); split multi-DBA aliases; drop legal-entity names from
  the name index; choose phones by vote across sources and drop single-source out-of-area numbers; prefer a
  mixed-case spelling from another source; show "time TBA" rather than guessing an implausible a.m. start.
- **Blocked in the pilot and still blocked:** Eventbrite (405), Resident Advisor (403), Bandsintown (403),
  OMR shows API (401), Hot House (JS-rendered).
