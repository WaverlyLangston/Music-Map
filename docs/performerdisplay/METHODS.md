# Performer display values — methods

The user-facing values for each trusted performer: the name **as the performer styles it**, **one clean link per
site**, pointers to the best two bios, and every identifier needed to match the performer elsewhere. Identity is
settled upstream (stage 4, `docs/performers/`); this stage only portrays. Quality figures are **self-estimates**
(Claude built, reviewed and audited it).

Inputs (read-only): `data/performers/` (`performers`, `performer_names`, `performer_links`, `performer_descriptions`,
`performer_events`, `performer_registry`, `ledger/entities`, `ledger/link_observations`, `fetch/pages`,
`fetch/bio_features`, `fetch/mb`) and `data/eventdisplay/event_display.parquet` (displayable events).
Code `musicmap/performerdisplay/build.py`; outputs `data/performers/display/`; no fetching.

## Decisions taken as given (Waverly)

- Display values only for performers that are **confirmed** or **highly certain** (4+ independent sightings) in the
  ledger; `trust_tier` = `confirmed` / `highly_certain`. For highly-certain performers an event listing the same name
  with the same link counts as a good event link.
- **Name: the performer's own styling** on their own media (website, Bandcamp, Spotify, Apple Music, YouTube channel,
  SoundCloud) before listings, ticketing, press or MusicBrainz. Case, punctuation, diacritics, "&"/"and" and "The" as
  they write it.
- **Exactly one link per site** (website, Spotify, Apple Music, Bandcamp, YouTube, SoundCloud, Tidal, Deezer,
  Audiomack). Two different links on one site → **blank and flagged**, never a pick.
- Out for now: Instagram, ticketing / listing pages, genres, home base, members, images, link re-checks.
- Bios: best and second-best **pointers** only; text stays in `Music-Map-private`.

## Steps

1. **Trusted set.** All 88 confirmed performers (`performers.parquet`) plus every ledger entity with
   `confidence_level = highly certain` that is not confirmed (27). One row per `performer_id`.
2. **Verified links.** Confirmed: `performer_links` anchors. Highly certain: the entity's own link, **shown only if its
   fetched page names the performer** (exact or stylisation); otherwise blank with `link_unverified_*`. A
   highly-certain performer with no such link gets `identity_unverified` and `display_ok = false` (held off the card).
3. **Name candidates.** For each verified link's fetched page: every name string by field (`og:title`,
   `og:site_name`, `bandcamp:title`, JSON-LD names, `<title>` segments, `twitter:title`; `<h1>` only as a last resort
   and never in all caps / lowercase). Furniture stripped: "| Spotify", "- YouTube", "Official Site", "OFFICIAL",
   "Home -", a trailing "Music" / "Band" / "Official Website", a possessive "’s". A string counts only if it folds to
   one of the performer's names (variants such as "X Trio" are excluded). Each page gives one styling (name fields
   weighted over website titles); each distinct profile votes once (two links to one YouTube channel = one vote).
   Listing names: ledger observations whose link or platform ID is the performer's and whose name folds equal, counted
   per (event, source).
4. **Choose the name.** Most own-media votes wins. Ties → the styling used most in listings → profile type
   (streaming > Bandcamp/Audiomack > YouTube/SoundCloud > website) → mixed case. All caps / lowercase therefore wins
   only from a name field and only when most profiles (or the tie-break) back it. No own-media name → most-used
   listing name. `name_confidence`: **high** own profiles agree exactly; **medium** they differ only in styling;
   **low** listings only. A streaming / Bandcamp / YouTube page whose own name does not fold to the performer's is
   flagged `profile_name_differs`; an all-caps choice backed only by a website is flagged
   `case_style_from_website_only`.
5. **Format links.** `https`, no tracking or locale, canonical patterns: website = root of the final URL after
   redirects (keeps `www.` only if the site does); `https://open.spotify.com/artist/<id>`,
   `https://music.apple.com/us/artist/<id>`, `https://<sub>.bandcamp.com/`, `https://soundcloud.com/<user>`,
   `https://tidal.com/artist/<id>`, `https://www.deezer.com/artist/<id>`, `https://audiomack.com/<user>`. YouTube:
   every fetched channel page carries its own channel ID (first `/channel/UC…` in its outbound links; 88/88 correct on
   known channels), so `/user/` and `/c/` links become `https://www.youtube.com/channel/<id>`, and an `@handle` the
   performer links is kept with its own capitals. Links resolving to the same profile are one link. Dead / parked
   websites → blank; a website redirecting to another domain is kept only if that domain carries the performer's name
   (flagged `website_redirects_to_other_domain`), else blank.
6. **Bios.** Confirmed: stage-4 `performer_descriptions` scores; highly certain: the same score formula on
   `bio_features` of their page and listing bios. Candidates with a negative score (very short, navigation text) are
   dropped; the rest ranked usable (score ≥ 0.35) first, then own site > streaming / Bandcamp / YouTube > platform
   page > listing, then score. Pointer = JSON of source, field, ref (URL or observation id), hash, length,
   private path. A best bio below 0.35 is flagged `bio_weak`.
7. **Identifiers** (`performer_ids.parquet`, one row each): anchor `url_norm`s, resolved forms (YouTube channel IDs,
   redirected website hosts), platform IDs (DoNYC, Songkick, Dice, JamBase, RA) from `performer_links` and ledger
   `platform_ids`, MusicBrainz IDs from URL relations of anchors, ledger `entity_key`s, stage-4 `performer_key`s.
   Summarised on each `performer_display` row (`anchor_url_norms`, `platform_ids`, `musicbrainz_id` when single,
   `entity_keys`, `performer_keys`).
8. **Incremental merge.** Every run recomputes all candidates, then compares with the stored `display_fields`: a
   different value replaces the stored one and the old value goes to `display_history` with the new reason; an
   unchanged value keeps its `chosen_at`; a value whose inputs disappeared (no candidate at all), or a performer that
   left the trusted set, is kept and marked `stale`. A blank chosen *by a rule* (two links, dead site) does replace.
   `performer_id` is never changed. Tested: adding a Spotify page styled "VALERIE JUNE" replaced the name and wrote
   both changes to history; dropping a performer kept its rows as stale. A rerun on unchanged inputs writes nothing.
9. **Review holds.** `review/display_labels.csv` (Claude's in-session labels) — a `performer` row with verdict `hold`
   keeps the performer off the card (`held_in_review`).

## Outputs (`data/performers/display/`)

| File | Rows (Dec) | What |
|---|---|---|
| `performer_display.parquet` | 115 | one per performer: tier, name, confidence, one column per site, bio pointers, `display_ok`, flags, identifiers, `updated_at` |
| `display_fields.parquet` | 1,380 | performer × field: value, `value_norm`, source, alternatives (with sources), confidence, reason, basis, `chosen_at`, `stale` |
| `display_history.parquet` | 0 | replaced values (append-only) |
| `performer_ids.parquet` | 723 | performer → identifier |
| `performer_display_events.parquet` | 214 | performer → displayable event (confirmed: stage-4 links; highly certain: same name + same link) |
| `review/display_labels.csv` | — | Claude's review labels |
| `performerdisplay.duckdb` (gitignored) | — | tables above + views **`performer_card`** (what the app reads: `display_ok` performers, name, links, upcoming count, next date, upcoming event ids) and **`performer_schedule`** |

Types are Postgres-portable (VARCHAR, BOOLEAN, INTEGER, DATE, TIMESTAMP; lists stored as JSON text).

## Run

```bash
python -m musicmap.performerdisplay.build     # ~3 s; rerun after every performer-stage update
python -m pytest -q tests/test_performerdisplay.py
```
