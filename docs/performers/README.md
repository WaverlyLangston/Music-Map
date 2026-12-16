# Performer pipeline

A small, authoritative performer dataset that grows over time: stable ids, the performer's own name styling and links,
and confidence that rises each time independent sources repeat the same name with the same link. Built December 2026
(2026-12-03 → 12-04). Run instructions for all pipelines: [top README](../../README.md#how-to-run).

Confidence comes in stages, as in the venue and event pipelines: every name–link sighting is kept (ledger) →
repeated independent sightings raise an entity from single to probable, very likely and highly certain → confirmed
performers pass the strict identity check and Claude's review → Waverly's checks (`data/curated/performers.csv`,
vetting sheets) are the top tier. Until this dataset covers more performers, the map mostly shows performers as the
event pipeline lists them.

| Read | For |
|---|---|
| This page | What the pipeline is, ground rules, run order, commands, where things live, results |
| [1-identify/playbook.md](1-identify/playbook.md) · [methods](1-identify/methods.md) · [audit](1-identify/audit.md) · [log](1-identify/log.md) · [source families](1-identify/source-families.md) | Stage 1: candidates from event observations, fetching, the admission rule, Claude's review → confirmed performers |
| [2-consolidate/playbook.md](2-consolidate/playbook.md) | Stage 2: the name–link ledger, performer entities, one ID for life, confidence levels (the performer "dedupe") |
| [3-display/playbook.md](3-display/playbook.md) · [methods](3-display/methods.md) · [audit](3-display/audit.md) · [log](3-display/log.md) | Stage 3: the values the app shows: the performer's own name styling, one link per site, bio pointers, identifiers |
| [checks.md](checks.md) | Every review, audit and test command, and how to read Waverly's vetting-sheet labels back in |
| [lessons-learned.md](lessons-learned.md) | What to change next time. **Read before rerunning.** |
| [open-decisions.md](open-decisions.md) | Questions still waiting on Waverly |
| [prompts/](prompts/README.md) | The build prompts (verbatim) and the planning-chat messages that produced them |

## The pipeline

```
EVENT PIPELINE (stages 1-3) -> displayable events + their performers + raw performer observations
        |
1 IDENTIFY (local + Actions ~1.5 h)   2 CONSOLIDATE (local, seconds)       3 DISPLAY (local, ~3 s)
performer links from observations ->  every name <-> link sighting   ->    confirmed + highly certain:
fetch anchors and profiles they       -> performer entities, one id for     own name styling, one link per
link to; MusicBrainz; strict rule     life; confidence by independent       site, bio pointers, identifiers;
+ Claude reviews every proposal       sightings (2 / 3 / 4+)                incremental with history
data/performers/  88 confirmed        data/performers/ledger/ 805 entities  data/performerdisplay/ 100 on the card
```

Each stage reads the previous stages' data and never changes it: stage 1 writes `data/performers/` (outside
`ledger/`), stage 2 writes `data/performers/ledger/`, stage 3 writes `data/performerdisplay/`. Event data
(`data/events/`, `data/eventdedupe/`, `data/eventdisplay/`) is read only. Every value keeps its sources and
observation ids, and every check its evidence, so a later run can re-decide without refetching.

## Ground rules (Waverly)
- **Accuracy over everything, size included.** The dataset is small and grows over time. A performer left out is
  fine; a wrong performer, link or event link is not. Blank and flagged beats a guess.
- **Identity:** names plus the performer's **own website and streaming links** (Instagram, website, Spotify, Apple
  Music, Bandcamp, SoundCloud, YouTube channel, Tidal, Deezer, Audiomack), matched exactly. Labels, agents and members
  change too often to key on. Platform artist pages (Songkick, RA, Dice, Ticketmaster, Eventbrite, Bandsintown,
  DoNYC, JamBase) and MusicBrainz IDs are **supporting** only — keep every one of them, to borrow other sites' dedupe.
- **Confirmed** = strict link match (reciprocity or two source families) + name on the page + one performance at a
  displayable event + no conflicts + Claude's review. Only displayable events are linked.
- **Confidence from repetition** (ledger): independent sightings (separate events or source families, not repeats) of
  the same name with the same link: 2 probable, 3 very likely, 4+ highly certain. Once highly certain, an event listing
  the same name with the same link is a good event link.
- **One `performer_id` for life.** Confirmation and confidence are fields, never a new id.
- **Variants stay separate** ("X", "X Trio", "X (DJ set)"); no band–member relations yet.
- **Display:** only confirmed and highly-certain performers; the name **as the performer styles it on their own
  media**, before any other party; **exactly one link per site** (two different links → blank and flagged);
  Instagram, ticketing / listing pages, genres and other descriptive fields out for now; best and second-best bio
  pointers only.
- **Bios and page text** stay in the private repo `Music-Map-private`; the public repo keeps pointers, hashes,
  lengths and scores.
- **No paid accounts or API keys** (no Spotify API). Honest User-Agent, ≥2 s per host, blocks logged and never evaded.
- **Future direction:** information the performers submit (or confirm) becomes the most authoritative tier
  (`performer_submitted`, reserved). Performer data will improve event listings **only** where the match is certain
  and the information is better; otherwise the map shows events as the event pipeline downloads, dedupes and selects
  them. See [open-decisions.md](open-decisions.md).

## Run order (after the event pipeline's display stage)
```bash
# 1 IDENTIFY (details: 1-identify/playbook.md)
python -m musicmap.performers.targets && python -m musicmap.performers.families
scripts/run_performers.sh "fetch+bioscore mb" --wait          # Actions ~1.5 h (fetch anchors + hop 2, MusicBrainz)
scripts/run_performers.sh "mbretry" --wait                     # repeat until rate-limited name searches finish
git pull
python -m musicmap.performers.gate                              # every check -> proposals / candidates
python -m musicmap.performers.review export <batch>             # Claude reviews every proposal -> review/performer_labels.csv
python -m musicmap.performers.build                             # confirmed tables, registry, performers.duckdb
python -m musicmap.performers.review events <batch>             # Claude reviews every event link -> review/event_labels.csv; rebuild

# 2 CONSOLIDATE (details: 2-consolidate/playbook.md)
python -m musicmap.performers.ledger                            # sightings, pairs, entities, confidence (append per run)

# 3 DISPLAY (details: 3-display/playbook.md)
python -m musicmap.performerdisplay.build                       # display values, merged with the stored ones

# CHECKS (details: checks.md)
python -m musicmap.performers.audit sample <k> ; python -m musicmap.performers.audit rates <k>
pytest tests/
```
Claude's labels (reviews, audits, display review) are committed under `data/performers/review/` and
`data/performerdisplay/review/` and are reused by a rebuild; new proposals and a new month need fresh review.
A build saves its window's confirmed tables in `data/performers/confirmed/<window>/` and merges the earlier windows, so
nobody confirmed before is dropped.

## Code
`musicmap/performers/` (stages 1–2: `urls`, `names`, `targets`, `families`, `actions` for Actions fetching, `gate`,
`review`, `build`, `ledger`, `audit`), `musicmap/performerdisplay/` (stage 3). Workflow `performers.yml`. Fetched page
texts and bios live only in the private repo `Music-Map-private`. Waverly's overrides (`data/curated/performers.csv`:
set a value, hide, mark vetted) are applied wherever display values are read (final map dataset, `data/core/`), never
written into the stage's stored values.

## Versions
- Performer dataset as audited: commit `39159ff`; ledger entities and confidence scale: `ede7128`; display values:
  `7a16cc2`; this playbook and the repo reorganisation: see `git log -- docs/performers/README.md/`.
- Tag (the session cannot push tags): `git tag -a performers-dec2026-v1 39159ff -m "Performer dataset, December 2026"
  && git push origin performers-dec2026-v1`.

## Results of the December 2026 run (Claude's self-estimates, not yet checked by a person)
| Stage | Output | Quality |
|---|---|---|
| Identify | 2,011 performers on displayable events → 464 candidates → 90 proposed → **88 confirmed** (51 solo, 37 band); 190 identity links; 111 event links | Identity 100% [95.8–100]; anchor links 100% after one fix (99.47% before); event links 100% [96.7–100] |
| Consolidate | 10,433 sightings → 6,286 name–link pairs → 805 entities: single 654, probable 89, very likely 32, highly certain 30 | Counts only; 7 names split across two ids (see 2-consolidate/playbook.md) |
| Display | 115 performers (88 confirmed + 27 highly certain) → **100 on the card**; 197 links; name confidence high 84 / medium 16 | Names 100/100 [96.3–100]; links 196/197 [97.2–99.9] |

Vetting sheets (unlabelled): performers https://claude.ai/artifact/VAAA3C6sKtrmwFgSbXWj4P, display values
https://claude.ai/artifact/MmHbs18JfzRWSvDnunV9gv.
