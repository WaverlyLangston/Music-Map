# NYC Authoritative Performer Dataset (December 2026) — Build Prompt

You are building a small, **authoritative performer dataset**: performers whose identity you are nearly certain of, each with a stable ID, correctly presented name, verified links, stored bios, and links to the displayable events they play. **Accuracy matters more than anything else, size included.** A performer left out is fine; a wrong performer, a wrong link or a wrong event link is not. The dataset starts small and grows with each run. Work largely unsupervised.

## Background
- **Input:** the event stages in the repo `WaverlyLangston/Music-Map`. Read `docs/playbook/events/README.md`, `docs/eventdedupe/` and `docs/eventdisplay/` (METHODS, audit, LOG) first, and the Project doc `claude/event-pipeline-record.md` (performers are the weakest field: 92.8% correct when shown).
  - `data/eventdisplay/event_display.parquet` and `display_fields.parquet`: displayable events (1,332 in December) and their chosen performers.
  - `data/eventdedupe/performer_keys.parquet`: performer observations → `performer_key`, with link evidence and name variants.
  - `data/eventdedupe/event_values_performers.parquet`, `links.parquet`.
  - Raw performer observations: `data/events/observations/performers/` (names, roles, billing, platform IDs, URLs).
  - Bios and full descriptions live only in the private repo `WaverlyLangston/Music-Map-private`.
- **Leave the inputs alone:** do not modify `data/events/`, `data/eventdedupe/`, `data/eventdisplay/` or the venue stages' data. New code in `musicmap/performers/`, new data in `data/performers/`, docs in `docs/performers/`.

## Decisions already made by Waverly
- **Accuracy over size.** Be strict. There is no minimum count.
- **Identity anchors:** only **exact** matches of these links count as identity evidence:
  - the performer's **Instagram** profile;
  - the performer's **official website**;
  - **streaming** profiles: Spotify, Apple Music, Bandcamp, SoundCloud, YouTube channel, Tidal, Deezer, Audiomack.
  Platform artist pages (Songkick, RA, Dice, Ticketmaster, Eventbrite, Bandsintown) and MusicBrainz IDs are **supporting** evidence only: they can corroborate, they cannot admit a performer by themselves.
- **Performance confirmation:** after an identity link match, **one** performance at a **displayable** event is enough.
- **Event links:** link only **displayable** events (`displayable = true`). Non-displayable events are not linked for now.
- **Eligibility:** no regional, genre or style requirements. Any performer at a displayable event can qualify.
- **Variants stay separate:** "X", "X Trio", "X Quartet", "X (DJ set)" and side projects are separate performers for now. Do not merge them and do not build band–member relations.
- **Bios:** store bios and descriptions for generating original text later, exactly as event descriptions are handled: full text only in the private repo, read inside Actions; the public repo gets pointers, hashes, lengths, scores and source only. Nothing is displayed yet.
- **Performer submissions:** out of scope for now. Keep the provenance tier field (below) so they can be added later without a schema change.
- **Review:** you personally review **every performer in this dataset**. Nothing is admitted on automatic scoring alone: every performer the pipeline proposes as a high-certainty match is checked by you in-session, and only those you judge correct are admitted.
- **No paid accounts or API keys.** Do not use the Spotify Web API or any service that needs a paid account or key. Spotify links are verified like other links: by fetching the public artist page (`open.spotify.com/artist/<id>`) and reading the artist name from its title or meta tags. Free, keyless sources are fine: the MusicBrainz API, public profile pages, official websites.
- **Fetching:** allowed within the fixed rules below.

## Fixed rules
- **Fetching** runs in Actions through the `events` workflow (or a new `performers` workflow with the same rules): honest User-Agent, ≥2 s per host (MusicBrainz ≤1 request/s with a contact User-Agent), blocks never evaded and logged. No logins, no scraping behind walls. If a platform's public page can't be read without a login or key (Instagram often can't), record it as unverified-by-fetch; it can still count through source agreement or reciprocity from another fetched page.
- **Privacy:** store only public performer information. Never store a private individual's personal email, phone or home address; booking/management contacts stay only in the private repo.
- **Bios** are copyrighted text: private repo only, never committed publicly or displayed.
- **Compute** runs locally with DuckDB. Commit to `main` after each stage; committed files under 50 MB.

## Admission rule
A performer is admitted to `performers` (tier `verified_auto`) only if **all** of these hold:
1. **Identity link match.** At least one identity-anchor link, after URL normalisation, is attached to this performer name by **two or more independent sources**, **or** by one source and confirmed by a fetch that ties it back (reciprocity: the official website links to the same Instagram or streaming profile, or a streaming/Bandcamp/SoundCloud/YouTube profile links to the same website or Instagram).
   - **Independent** means different source families: group sources that syndicate or copy each other (measure overlap of identical text, IDs and links in the December data; document the families in `docs/performers/source_families.md`).
2. **Name confirmed.** A fetched anchor page shows the performer's name (exact, or a documented stylisation: case, diacritics, "The", "&"/"and"). The display name is the performer's own styling from their website or streaming profile.
3. **Performance confirmed.** The performer is billed at one or more displayable events, and the billing on that event is backed by a source that carries the matched link or performer ID, or by the selling platform's own lineup.
4. **No conflicts.** None of the disqualifiers below applies.
5. **Your review.** You reviewed it in-session and judged it correct (see "Review").

### Disqualifiers (send to candidates, not to performers)
- Two different links of the same type for one name (two Spotify artist IDs, two Instagram handles) with no resolution.
- An anchor link shared by several different performer names in the data (a venue's or promoter's Instagram or website given as a performer link), or a link that profiling shows on many unrelated events.
- Generic links: platform homepages, linktr.ee/linkin.bio roots without a handle, label or venue pages, playlist or track URLs instead of artist profiles, search URLs.
- A fetched anchor page that is dead, private, parked, or names someone else.
- Names that came only from flyer OCR, noisy headliner rows ("Name @ Venue") or names split from titles without a link.
- Short or common-word names ("Luna", "Echo") unless the anchor match is exact and reciprocated.
- Name collisions: two distinct acts with the same name in the data, in MusicBrainz, or visible on a fetched platform page, unless the link resolves which one.
- Comedian or host rows on music bills: leave them out.

## Output data model
Stable `performer_id`: random or hash-based, **not derived from the name**, never reused. Merges and splits later keep a redirect table.

1. **`data/performers/performers.parquet`:** one row per admitted performer: `performer_id`, `display_name`, `name_norm`, `act_type` (band, solo, ensemble, DJ vinyl/composer, choir/orchestra, other; with basis), `home_base` (only if stated by an anchor page), `tier` (`verified_auto`; `performer_submitted` reserved), `confidence`, `admitted_at`, `reviewed_by` (`claude`), `review_note` (≤200 chars), `first_seen`, `last_seen`, `n_events`, `n_sources`.
2. **`performer_names.parquet`:** `performer_id`, `name`, `name_norm`, `kind` (display, variant, stylisation), `sources`.
3. **`performer_links.parquet`:** `performer_id`, `link_type`, `url`, `url_norm`, `role` (anchor / supporting), `sources`, `n_sources`, `reciprocal` (bool), `fetch_status`, `name_on_page`, `last_checked`, `verified_by` (source_agreement, reciprocity, claude).
4. **`performer_descriptions.parquet`:** pointers only: `performer_id`, `source`, `obs_id` or fetched URL, `field`, `length`, `hash`, `quality_score`, `reason`. Text in the private repo (`performers/`).
5. **`performer_events.parquet`:** `performer_id`, `event_id` (displayable only), `role` (headliner, support, other), `billing_order`, `sources`, `basis`, `date` — past and future events alike, so the history grows with each run.
6. **`performer_evidence.parquet`:** the full admission record: every check, its result and source, and your review judgement.
7. **`performer_candidates.parquet`:** everyone who reached the candidate stage but was not admitted: `performer_key`, names, links found, `failed_checks`, `closest_to_admission` score, `reason`. This is the growth pool for later runs.
8. **`performer_registry.parquet`:** `performer_key` and anchor `url_norm` → `performer_id`, used to attach new events in later runs **only through an exact anchor-link match**, never a name alone.
9. **DuckDB:** `data/performers/performers.duckdb` (gitignored) with views `performer_profile` (one row with names, anchor links, event counts) and `performer_schedule` (past and upcoming displayable events). Postgres-portable types.
10. **Field provenance:** every value stores its tier and source so that `performer_submitted` values can later override `verified_auto` without restructuring.
11. **Docs:** `docs/performers/METHODS.md`, `audit.md`, `LOG.md` (three lists: Potential issues, Went well, Could be improved; one dated line per item), `source_families.md`.

## Method
0. **Profile.** For performers on displayable events: how many have any link, which link types, how many links come from two or more source families, how many names collide, how many links are shared by several names. Send this as the first check-in.
1. **Normalise URLs** as in the dedupe stage (scheme, `www`, tracking and affiliate parameters, trailing slashes, locale paths), plus profile-specific rules: Instagram handle lower-case and no query; Spotify/Apple artist IDs from any URL form; Bandcamp subdomain; YouTube channel ID or handle; SoundCloud username. Profile link frequencies and blacklist generic or shared links.
2. **Candidates.** Group performer observations by exact anchor link; join supporting evidence (platform IDs, MusicBrainz).
3. **Fetch and verify** (Actions): each anchor link once — live status, final URL, name on the page, outbound links to other profiles (for reciprocity), bio text to the private repo. MusicBrainz lookups by URL relation (free, no key). Spotify via the public artist page only.
4. **Score and gate.** Apply the admission rule; anything failing a check goes to candidates with the reason. Everything passing becomes a proposal for your review.
5. **Your review** (below). Only reviewed-and-correct proposals are admitted.
6. **Link events.** Attach each admitted performer to every displayable event where a source carrying the matched link or ID bills them, or the selling platform's lineup does; name-only billing on another event is attached only if the event also shares a supporting ID, otherwise it is logged as `possible_event`, not linked.
7. **Bios.** Choose and score descriptions as in the event display stage (performer's own site > streaming bio > platform artist page > listing text); store best and second-best pointers.

## Review and audit
- **Review every performer in the dataset yourself.** For each proposed performer, look at the name, every anchor and supporting link with its fetch result, the reciprocity evidence, the name on each page, and the linked events. Judge `correct` / `wrong` / `unsure` with a reason. Only `correct` is admitted; `wrong` and `unsure` go to candidates with your reason. Work in batches of 50–100. There is no sampling here: every admitted performer has a review record.
- **Event links:** review every performer–event link for admitted performers.
- **Audit after the review:** a fresh random sample of ≥100 admitted performers (or all if fewer) re-checked from scratch against the fetched pages: identity, display name, each anchor link, each event link. Targets: performers correct ≥99.5% with Wilson 95% lower bound ≥98%; anchor links correct ≥99.5%; event links correct ≥99%. Unclear counts as wrong. If a target is missed, classify errors, tighten the rules, rerun. Stop after 3 iterations or 12 hours. Rates are self-estimates.
- **Vetting sheet:** a Sheet of every admitted performer (highest-risk first: short names, single reciprocity match, collisions, unfetchable anchors) with name, anchor links, linked events and a correct/wrong/unclear dropdown, for Waverly to label.

## How to work
- **Start:** short plan and task list; profile; check-in; continue without waiting.
- **Ask Waverly only** for decisions that would change what is admitted; continue with the strictest default meanwhile.
- **Check-ins:** after the fetch and after each review/audit, with counts.
- **If a turn must end:** use scheduled wake-ups so the work continues.

## When you finish
- **Concise final report:** performers on displayable events → candidates → proposed → admitted, with the main reasons for rejection at each step; admitted by act type and link type; share admitted by source agreement vs reciprocity; performer–event links (past/upcoming); bios stored; review and audit results with intervals (self-estimates); the largest candidate groups closest to admission and what would admit them; top LOG items; vetting-sheet link; next steps (performer submissions, variant/member relations, weekly runs, using act types in map fit).
- **Update the docs:** README ("Performer dataset" section), `docs/performers/*`, the playbook (`docs/playbook/events/` stage file, this prompt verbatim under `docs/playbook/prompts/`, lessons in `lessons-learned.md`), and the Project docs `claude/venue-app-pilot-status.md`, `claude/music-map-playbook.md` and `claude/event-pipeline-record.md` (open items).
