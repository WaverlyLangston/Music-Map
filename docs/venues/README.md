# Venue pipeline

Every NYC place that hosts live music, one row per business, with the best name, address, pin, phone and website to
show. Built 2026-12-01 → 12-04; rerun rarely (venues change slowly). Run instructions for all pipelines are in the
[top README](../../README.md#how-to-run); this page has the detail.

| Stage | Detail | What it does | Output |
|---|---|---|---|
| 1 collect | [playbook](1-collect/playbook.md) · [log](1-collect/log.md) | Government records, open data, music listings and venue websites; one row per sighting | `data/collect/` 559k observations |
| 2 dedupe | [playbook](2-dedupe/playbook.md) · [methods](2-dedupe/methods.md) · [audit](2-dedupe/audit.md) · [log](2-dedupe/log.md) | Same business across sources → one venue, every value kept with provenance; **curated corrections** (`data/curated/venues.csv`) on top | `data/dedupe/` 215,735 venues (30,400 music candidates) |
| 3 display | [playbook](3-display/playbook.md) · [methods](3-display/methods.md) · [audit](3-display/audit.md) · [log](3-display/log.md) | Best value per field, shown only above a calibrated confidence; Waverly's `set_field` / `vetted` rows win | `data/display/` → core venues `data/core/venues.parquet` (5,310) |

Also: [lessons-learned.md](lessons-learned.md) (read before rerunning) · [open-decisions.md](open-decisions.md) ·
[prompts/](prompts/README.md) (the build prompts, verbatim) · sources: [master list](../sources.md).

## Ground rules (Waverly)
- Venues = places that host live music at all. Out: comedy, karaoke, Broadway, plays, dueling pianos, trivia;
  DJs only if vinyl or composer. Collect broadly and tag evidence; filter later. One business = one venue (rooms are
  attributes; different businesses in one building stay separate).
- Finding open venues and their current addresses matters more than tracking moves and closures.
- Obey robots.txt (every host and redirect hop); ≥2 s per host (3 s for venue sites). No API keys, no paid sources,
  no Ticketmaster or SeatGeek data in the venue stages. Blocked = log and skip, never evade. No social-media scraping.
- Facts plus ≤200-char evidence excerpts; no private individuals' names or contacts; withheld addresses stay withheld.

## Environment facts that shape everything
- The Claude workspace reaches only package registries and GitHub, so **all fetching runs in GitHub Actions**;
  compute (DuckDB, Splink, scoring) runs locally.
- A workflow runs when the first line of `triggers/<workflow>.txt` is pushed (`scripts/run_<workflow>.sh "<jobs>" --wait`
  does it and waits), or from the Actions tab. Space-separated jobs run in parallel; `+` chains steps in one job;
  `name@i/n` is shard *i* of *n*. Jobs commit results to `main`; `git pull` after.
- Jobs are capped at 6 h; every step checkpoints (`data/collect/checkpoints/`) and resumes. Committed files < 50 MB.
- The session can't push git tags; create them yourself if wanted.

## Run order (full rebuild)
```bash
pip install -r requirements.txt && pytest tests/

# 1 COLLECT — Actions (~15 h in total; job lines in 1-collect/playbook.md)
scripts/run_collect.sh "catalog+explore" --wait
scripts/run_collect.sh "<same-host sources chained with +> <listing sources, one job each>" --wait
scripts/run_collect.sh "venue_sites@0/16 … venue_sites@15/16" --wait
scripts/run_collect.sh "geocode+geoapply+summary" --wait      # also refreshes docs/sources.md
# 2 DEDUPE — local, ~10 min
bash scripts/dedupe_all.sh <iteration>                        # ends with python -m musicmap.venuefix apply
python -m musicmap.dedupe.audit sample|rates                  # self-audit
# 3 DISPLAY — local + Actions
python -m musicmap.display targets
#   push "sitecheck@0/8 … sitecheck@7/8" as line 1 of triggers/display.txt (Actions, ~45 min), then git pull
python -m musicmap.display build                              # ~4.5 min; re-applies curated corrections at the end
python -m musicmap.display review | calibrate | audit:<k> | vetting
```
Curated corrections only (no rebuild): edit `data/curated/venues.csv`, then `python -m musicmap.venuefix apply`.

## Code
`musicmap/collect/` (`gov.py` government A, `opendata.py` open data B, `listings.py` music listings C, `sites.py` venue
websites D, `geo.py` GeoSearch cache, `summary.py`), `musicmap/dedupe/`, `musicmap/display/`, `musicmap/venuefix/`
(curated corrections); shared `musicmap/fetch.py`, `config.py`, `parsers.py`. Workflows `collect.yml`, `display.yml`.

## Results of run 1 (Claude's self-estimates, not checked by a person)
| Stage | Output | Quality |
|---|---|---|
| Collect | 558,986 observations; 94 sources: 41 done, 24 blocked, 14 skipped, 14 empty, 1 partial | Address 73%, geocoded/BIN 48%, phone 23%, website 19%, music evidence 10% |
| Dedupe | 215,735 venues (138.5k business, 62.1k event location, 7.9k civic, 7.2k org-only); 30,400 music candidates; 17 curated corrections | Residual duplicates 5.6% [3.6–8.7], false merges 2.3% [1.0–5.2]; targets ≤5% / ≤2% **not met** |
| Display | Shown for music candidates: name 55.9%, address+pin 20.6%, phone 14.6%, website 16.4%; 5,310 core venues | Precision: name 93.2%, address 92.9%, phone 94.4%, website 91.2%; target 97% **not met** |

Versions: first full run at commit `ec24ebd` (also the last commit with the LES pilot, which was removed).
