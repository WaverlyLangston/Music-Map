# Performer dataset — methods

A small **authoritative** set of performers: identity nearly certain, a stable `performer_id`, the performer's own
name styling, verified identity links, bio pointers and links to the displayable events they play. Accuracy over
size: a performer left out is fine, a wrong performer, link or event link is not. Every admitted performer was
reviewed by Claude in session. Quality figures are **self-estimates** (Claude built the pipeline, reviewed and
audited it).

Inputs (read-only): `data/eventdisplay/` (1,332 displayable events and their chosen performers),
`data/eventdedupe/performer_keys.parquet`, `links.parquet`, `event_values_performers.parquet`, raw performer
observations `data/events/observations/performers/`. Code `musicmap/performers/`, data `data/performers/`, docs here.
Bios and fetched page text live only in the private repo `Music-Map-private` (`performers/bios/`, plus the listing
bios in `events/bios/`).

## Decisions taken as given (Waverly)

- Accuracy over size; no minimum count. No paid accounts or API keys (no Spotify Web API).
- **Identity anchors** (exact match after normalisation): Instagram profile, official website, Spotify, Apple Music,
  Bandcamp, SoundCloud, YouTube channel, Tidal, Deezer, Audiomack. Songkick, RA, Dice, Ticketmaster, Eventbrite,
  Bandsintown pages and MusicBrainz IDs are **supporting** only.
- One performance at a **displayable** event confirms; only displayable events are linked.
- Variants stay separate ("X", "X Trio", "X (DJ set)"); no band–member relations.
- Bios are handled like event descriptions: text private, pointers / hashes / lengths / scores public.
- `performer_submitted` tier reserved; every value carries tier and source.

## Pipeline

```
targets.py   raw performer observations -> classified links (urls.py) -> fetch targets (anchors + platform pages)
families.py  source overlap -> source families (source_families.md)
actions.py   Actions `performers` workflow: fetch (hop 1 + hop 2), MusicBrainz (url rels, artist rels, name search),
             bio features (private text in, features out)
gate.py      candidate per performer key -> every check -> proposals / failures; event billing basis
review.py    review packets; Claude's labels in review/performer_labels.csv
build.py     admitted performers -> all output tables + DuckDB views
audit.py     fresh audit sample and rates
```

1. **Link classification (`urls.py`)**: scheme, `www`, tracking parameters, trailing slashes and locale paths dropped
   (shared `canon_url`); Instagram handle lower-case; Spotify / Apple / Tidal / Deezer artist IDs from any URL form
   (incl. `/embed/artist/`, `intl-xx`); Bandcamp subdomain; SoundCloud and Audiomack user; YouTube channel ID,
   `@handle`, `/c/`, `/user/` (and `subscription_center?add_user=`). **Official website** = the site root (or one
   home / language segment); deeper pages, social networks, link-in-bio roots, hosting / store builders, ticketing
   and listing platforms and known venue hosts are never websites. Generic links (platform homepages, track / album /
   playlist URLs, search URLs, bare `bandcamp.com`, Instagram `/p/` posts) are blacklisted.
2. **Who is a candidate**: every performer key shown on a displayable event whose own observation (named in a
   performer / artists field, not split from a title, not flyer OCR) carries an identity anchor.
3. **Fetch (Actions)**: each anchor once (status, final URL, names on page from `<title>`, `og:title`,
   `og:site_name`, JSON-LD Person / MusicGroup names, `<h1>`, Bandcamp title; outbound profile links from anchors,
   iframes, JSON-LD `sameAs` and URLs inside scripts; Bandcamp location; venue-name and NYC mentions; parked / for-sale
   pages; one tour / shows page per website). Then **hop 2**: the profiles found on those pages (≤8 per performer),
   fetched the same way. Dice, Songkick and JamBase artist pages were fetched too. Honest User-Agent, ≥2 s per
   registrable domain, blocks logged and never evaded (Instagram blocks after 8 tries → unverified-by-fetch).
   MusicBrainz at ≤1 request/s with a contact User-Agent: URL-relation lookup per anchor (URL variants), artist
   lookups with url-rels, exact-name searches for collision checks (a retry pass for rate-limited searches).
4. **Admission rule (gate.py)** — all must hold:
   1. **Identity link match**: an anchor attached by **two source families**, or by one and tied back by a fetch:
      - *attached reciprocity*: two anchors attached by sources link to each other (site ↔ Spotify), or
      - *mutual reciprocity*: the attached anchor's page links to a profile whose own page links back to the
        attached anchor (site → Bandcamp / YouTube channel → site), and that partner page shows the performer's name.
      A one-way link (site → Spotify / Instagram with no way back) does **not** count.
   2. **Name on page**: a fetched anchor page shows the name exactly or as a documented stylisation (case,
      diacritics, leading "The", "&"/"and", punctuation); title segments split on `| – — - : · •` and stripped of
      "Official site", "Home", "Instagram photos and videos" etc.
   3. **Performance confirmed**: billed at a displayable event by an observation that carries the matched anchor,
      a supporting ID tied to it, or the selling platform's own lineup (Dice / Eventbrite / RA with the ticket on that
      platform), **under the same name** (variant names are not linked).
   4. **No disqualifier**: two links of one type; an anchor shared with other names in the data; generic links;
      dead / parked anchor pages; names from OCR / title splits only; short or common-word names without
      reciprocity; an unfinished MusicBrainz name search (`collision_check_incomplete`); MusicBrainz name collisions (≥2 exact-name artists) unless the matched link resolves to one
      MusicBrainz artist; comedian / host rows.
   5. **Claude's review**: every proposal judged correct / wrong / unsure with a reason; only `correct` is admitted.
5. **Event links (build.py)**: every displayable event where the admitted performer's billing is backed by the
   matched anchor, a tied supporting ID, or the seller's lineup, under the admitted name. Name-only billings and
   variant names are recorded as `possible_event` in `performer_evidence`, not linked. Role: headliner (first in the
   displayed lineup or stated) / support / other; billing order from the displayed lineup.
6. **Bios**: candidates are the fetched anchor texts (Bandcamp bio, JSON-LD description, meta description, page
   paragraphs) and listing bios (DoNYC). Score = 0.35·trust (own site 1.0 > streaming / Bandcamp 0.85 > listing 0.5)
   + 0.25·length (to 800 chars) + 0.15·names the performer + 0.1·biographical wording − cookie / navigation text −
   truncation − text repeated across performers − very short. Best and second-best pointers stored; all others kept
   as `other`.
7. **IDs**: `performer_id = pf_<12 random hex>`, never derived from the name and never reused; the registry maps
   `performer_key` and every anchor `url_norm` to it, so a later run attaches new events **only by an exact anchor
   match** and keeps IDs stable. Merges and splits later get a redirect table.

## What the December data allowed (measured)

- Identity anchors on displayable-event performers come from just two sources: DoNYC artist socials (websites,
  Bandcamp, SoundCloud, YouTube) and Eventbrite performer URLs (Spotify). One anchor per observation; no
  (name, link) pair in two families. Instagram never appears as a source link.
- Dice (197), Songkick (642) and JamBase (40) artist pages carry **no artist-profile link section**: their outbound
  links are venue sites of listed shows and the platforms' own accounts. They are therefore not used as link sources
  (`ATTACH_PLATFORM_LINKS = False` in `gate.py`).
- So admission runs almost entirely on **mutual reciprocity** (site ↔ Bandcamp / YouTube channel) plus two cases of
  DoNYC site + Eventbrite Spotify cross-linking.

## Name–link ledger (Waverly, 2026-12-03)

The confirmed `performers` table is strict; the ledger is the wider memory it grows from. Highest-quality signals are
**performer names** and their **own website and streaming links**; labels, agents and members change too often to
key on.

- `ledger/link_observations.parquet`: every sighting of a name with a link (own site / streaming = anchor; platform
  artist IDs = supporting), with source, family, event, name quality and run. Append-only per run.
- `ledger/name_link_pairs.parquet`: per (name, link): events, sources, families, runs, name on the fetched page,
  conflicts, `independent_sightings`, `confidence_level`.
- `ledger/entities.parquet`: one row per performer entity (normalised name + own website / streaming link) with
  **one `performer_id` for life**. Confirmation does not change the id: `confirmed` (passed the strict rule and
  Claude's review) and `confidence_level` are fields, and `performers.parquet` is the confirmed, compiled view of the
  same ids. Also every **platform ID** other sites use for the performer (DoNYC, Songkick, Dice, RA, JamBase; from all
  observations of the same performer key under the same name; supporting only, since the event dedupe partly keys on
  names) and **genres** (`genres_performer` from Songkick artist genres; `genres_event` from the events they play,
  weaker). `ledger/entity_registry.parquet` keeps entity → id, append-only.
- **Confidence scale:** independent sightings = distinct (event, source family) pairs where the same name carries the
  same link. A source relisting one event counts once; separate events or a second source family each add one.
  1 = single, 2 = probable, 3 = very likely, 4+ = highly certain. December entities: 805 → single 654, probable 89,
  very likely 32, highly certain 30.

## Outputs

`data/performers/`: `performers`, `performer_names`, `performer_links`, `performer_descriptions` (pointers only),
`performer_events`, `performer_evidence`, `performer_candidates`, `performer_registry` (parquet), `fetch_targets`,
`fetch/` (pages, MusicBrainz, bio features — no text), `review/` (Claude's labels and audits), and the gitignored
`performers.duckdb` with views `performer_profile` and `performer_schedule`. Field provenance:
`performers.field_provenance` (tier + source per value), `tier` on names and links.

## Rebuild

```bash
python -m musicmap.performers.targets && python -m musicmap.performers.families
scripts/run_performers.sh "fetch+bioscore mb" --wait        # Actions, ~1.5 h (then "mbretry" if rate-limited)
python -m musicmap.performers.gate
python -m musicmap.performers.review export <batch>          # Claude reviews -> review/performer_labels.csv
python -m musicmap.performers.build
python -m musicmap.performers.audit sample <k> ; python -m musicmap.performers.audit rates <k>
```
