# Stage 1 — Identify and confirm performers

Build prompt: [prompts/01-performer-dataset-prompt.md](../prompts/01-performer-dataset-prompt.md) (Project doc
`claude/performer-dataset-prompt.md`). Methods, audit, log and source families: [methods.md](methods.md), [audit.md](audit.md), [log.md](log.md), [source-families.md](source-families.md).

## What it makes
**Confirmed performers**: identity nearly certain, every one reviewed by Claude. `data/performers/`:
`performers` (one row per performer: `performer_id`, display name, act type, tier, provenance), `performer_names`
(display, stylisations, variants), `performer_links` (anchors and supporting IDs, with how each was verified),
`performer_events` (displayable events, role, billing order, basis), `performer_descriptions` (bio pointers; text
private), `performer_evidence` (every check, incl. `possible_event` for name-only billings), `performer_candidates`
(everyone who nearly passed and why), `performer_registry` (performer key / anchor link → `performer_id`);
`performers.duckdb` (gitignored) with views `performer_profile` and `performer_schedule`.

## Inputs (read-only)
- `data/eventdisplay/event_display.parquet` and `display_fields.parquet`: displayable events and their chosen performers.
- `data/eventdedupe/performer_keys.parquet`, `event_values_performers.parquet`, `links.parquet`.
- Raw performer observations `data/events/observations/performers/` (names, roles, billing, platform IDs, URLs).

## Steps
1. **Classify every link** on raw performer observations (`urls.py`): anchor (own site / streaming / Instagram),
   supporting (platform artist IDs, MusicBrainz), other, generic (homepages, tracks, playlists, link-in-bio roots,
   site builders). Official website = the site root only. `python -m musicmap.performers.targets`.
2. **Candidates:** every performer key billed on a displayable event whose own observation (performer field, not a
   title split, not flyer OCR) carries an anchor. Fetch targets: those anchors (+ Dice / Songkick / JamBase artist pages).
3. **Source families** (`families.py` → `docs/performers/1-identify/source-families.md`): sources that copy each other count once.
4. **Fetch in Actions** (`scripts/run_performers.sh "fetch+bioscore mb"`, then `mbretry`): each anchor once (status,
   final URL, names by field, outbound profile links, Bandcamp location, venue / NYC mentions, parked pages), then
   **hop 2**: the profiles those pages link to (≤8 per performer). MusicBrainz URL relations, artist relations and
   exact-name searches at ≤1 request/s. Bio text goes to `Music-Map-private/performers/bios/`; only features are public.
5. **Gate** (`python -m musicmap.performers.gate`), all must hold:
   1. identity link: an anchor attached by two source families, **or** one family plus **reciprocity** (two attached
      anchors link to each other, or the attached anchor's page links to a profile whose page links back and shows
      the name). One-way links do not count;
   2. the name is on a fetched anchor page (exactly or as a stylisation);
   3. a backed billing at a displayable event under the same name (matched anchor, tied platform ID or the seller's
      own lineup);
   4. no disqualifier: two links of one type, a link shared with other names, generic or dead / parked anchors,
      OCR-only names, short / common names without reciprocity, an unfinished or colliding MusicBrainz name search,
      comedian / host rows.
6. **Claude's review of every proposal** (`review export <batch>` → `review/performer_labels.csv`): correct / wrong /
   unsure with a reason; only correct is admitted.
7. **Build** (`python -m musicmap.performers.build`): ids `pf_<12 random hex>` never derived from the name and never
   reused; event links; bio pointers (score: trust own site > streaming > listing, length, names the performer,
   biographical wording, minus navigation / truncation / repeats). Then Claude reviews every event link
   (`review events <batch>` → `review/event_labels.csv`) and the build runs again.

## Decisions and why
- Only DoNYC artist socials and Eventbrite performer URLs carry performer links (one per observation, no Instagram);
  Dice / Songkick / JamBase artist pages list none. So two-family agreement was impossible in December and admission
  ran on **mutual reciprocity** (site ↔ YouTube channel / Bandcamp) — strict but proven: no identity error in the audit.
- One-way site → Spotify / Instagram links are **not** reciprocity (145 candidates wait on that decision).
- MusicBrainz collisions disqualify unless the matched link maps to one MusicBrainz artist; an unfinished search
  counts as unchecked, not as clear.
- Event links need the **same billed name**: variants ("X Trio") are logged as `possible_event`, not linked.
- The registry keys on anchor links, so a later run attaches events only by exact link match.

## Results (December 2026, self-estimated)
2,011 performers on displayable events → 464 candidates → 90 proposed → 88 confirmed (51 solo, 37 band). 190 identity
links (website 87, YouTube 63, Bandcamp 37, Spotify 3); 111 links on 103 displayable events (109 by matched link,
2 by Dice's lineup); bio pointers for 78. Review rejected "Mel" (a German artist's site on a fragment of "Mel and The
Tall Boys") and "Sarah King" (a Vermont singer's site on a Brooklyn jazz singer). Audit of all 88: identity 100%
[95.8–100], anchor links 99.47% → 100% after one fix, event links 100% [96.7–100]. Funnel and reasons:
[../../performers/audit.md](audit.md).
