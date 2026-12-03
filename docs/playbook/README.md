# Music Map venue pipeline — playbook

How the NYC live-music venue dataset was built (2026-12-01 → 12-02), and how to build it again or better.
Start here; everything else is linked.

| Read | For |
|---|---|
| This page | What the pipeline is, run order, commands, where things live |
| [01-collect.md](01-collect.md) · [02-dedupe.md](02-dedupe.md) · [03-display.md](03-display.md) · [04-events.md](04-events.md) · [05-event-dedupe.md](05-event-dedupe.md) · [06-event-display.md](06-event-display.md) | Each stage: steps, sources, decisions and why, results |
| [lessons-learned.md](lessons-learned.md) | What to change next time, ordered by priority. **Read before rerunning.** |
| [open-decisions.md](open-decisions.md) | Questions still waiting on Waverly |
| [prompts/](prompts/README.md) | The build prompts (incl. [04-events-prompt.md](prompts/04-events-prompt.md), [05-event-dedupe-prompt.md](prompts/05-event-dedupe-prompt.md), [06-event-display-prompt.md](prompts/06-event-display-prompt.md)) (verbatim) and the planning-chat messages that produced them |
| [pilot-appendix.md](pilot-appendix.md) | The few lessons from the archived LES pilot that still apply |

## The pipeline

```
1 COLLECT  (GitHub Actions, ~15 h)        2 DEDUPE  (local, ~10 min/rebuild)     3 DISPLAY  (local ~5 min + Actions ~45 min)
94 sources probed, 41 collected     ->    roles, keys, Splink, rules,      ->    name/address/phone/website per
559k observations, append-only            Claude review, constrained            music candidate; source-trust
one row = one sighting in one source      clustering, merge                     confidence; shown above threshold
data/collect/                             data/dedupe/  215,735 venues          data/display/  30,400 venues
                                          (30,400 music candidates)
```

Each stage leaves its inputs alone and writes only to its own `musicmap/<stage>/`, `data/<stage>/`, `docs/<stage>/`.
Every stage keeps provenance: every value carries its sources and observation ids, so later stages can re-decide
without refetching.

## Event collection (stage 4)
December 2026 test run of raw event collection — separate rules (robots recorded not enforced, Ticketmaster/SeatGeek
and free API keys allowed, private repo for descriptions/contacts). See [04-events.md](04-events.md).

## Event deduplication (stage 5)
December events deduplicated into one row per performance, with siblings, parents, series and every source value
kept. Rules + cannot-links first, Splink and a classifier on Claude labels for the rest. See [05-event-dedupe.md](05-event-dedupe.md).

## Ground rules (from Waverly; apply to venue stages 1–3)
- Venues = places that host live music at all. Out: comedy, karaoke, Broadway, plays, dueling pianos, trivia;
  DJs only if vinyl or composer. Collect broadly and tag evidence; filter later.
- Obey robots.txt (every host, including APIs, and every redirect hop); ≥2 s per host (3 s for venue sites).
- No Ticketmaster or SeatGeek data, not even as a cross-check. No API keys, no paid sources.
- Blocked (401/403/405/429, captcha, login) = log and skip; never evade. No social-media scraping (URLs only).
- Facts plus ≤200-char evidence excerpts. No images. Raw pages only in the Actions cache, never in the repo.
- No private individuals' names or contacts. Withheld addresses ("DM for address", DOS rows) stay withheld.
- Run unattended; check in without waiting; keep a three-list LOG.md per stage; commit to `main` after each stage.

## Environment facts that shape everything
- The Claude workspace shell reaches only package registries and GitHub. **All fetching runs in GitHub Actions**;
  compute (DuckDB, Splink, scoring) runs locally in the workspace.
- Workflows are triggered by pushing the first line of `triggers/<workflow>.txt` (or *Run workflow* in the Actions tab).
  Job syntax: space-separated jobs run in parallel; `+` chains steps inside one job; `name@i/n` is shard *i* of *n*.
  Jobs commit their outputs back to `main`; run `git pull` after.
- Status without auth: `scripts/collect_status.sh` or `api.github.com/repos/WaverlyLangston/Music-Map/actions/runs`.
- Actions jobs are capped at 6 h; every step checkpoints and resumes. Keep committed files < 50 MB.
- The session cannot push git tags (proxy returns 403; don't retry). Create tags yourself (below).

## Run order (full rebuild)
```bash
pip install -r requirements.txt && pytest tests/          # local deps + smoke tests

# 1 COLLECT — Actions. Order that worked (see 01-collect.md for job lines):
scripts/run_collect.sh "catalog+explore" --wait            # probes / source discovery
scripts/run_collect.sh "<same-host sources chained with +> <listing sources, one job each>" --wait
scripts/run_collect.sh "geocode@0/2 geocode@1/2" --wait
scripts/run_collect.sh "venue_sites@0/16 … venue_sites@15/16" --wait
scripts/run_collect.sh "geocode+geoapply+summary" --wait   # geocode new addresses, apply, sources table
python -m musicmap.collect summary                         # local DuckDB data/collect/collect.duckdb

# 2 DEDUPE — local
bash scripts/dedupe_all.sh <iteration>                     # prep, keys, splink, pairs, calibrate, cluster, merge
python -m musicmap.dedupe.db                               # data/dedupe/dedupe.duckdb (venue_best, venue_conflicts)
python -m musicmap.dedupe.audit sample|showr|showf|rates   # self-audit

# 3 DISPLAY — local + Actions
python -m musicmap.display targets                         # URLs to check -> data/display/site_targets.parquet
#   push "sitecheck@0/8 … sitecheck@7/8" as line 1 of triggers/display.txt, wait (~45 min), git pull
python -m musicmap.display build                           # ~4.5 min; needs data/dedupe/work/recs.parquet (from dedupe prep)
python -m musicmap.display review | calibrate | audit:<k> | vetting
```

## Repo map
| Path | What |
|---|---|
| `musicmap/fetch.py`, `config.py`, `parsers.py` | Shared: robots-aware fetcher with per-host interval, settings and User-Agent, JSON-LD / Next.js / platform parsers |
| `musicmap/collect/` | `registry.py` (sources), `gov.py` (A), `opendata.py` (B), `listings.py` (C), `sites.py` (D), `geo.py` (GeoSearch cache), `catalog.py`/`explore.py` (discovery), `schema.py`, `summary.py` |
| `musicmap/dedupe/` | `prep`, `norm`, `keys`, `splinkstage`, `pairs`, `review`, `calibrate`, `cluster`, `merge`, `audit`, `db` |
| `musicmap/display/` | `candidates`, `addr`, `names`, `score`, `sitecheck`, `build`, `review`, `audit`, `vetting` |
| `.github/workflows/collect.yml`, `display.yml` | The two fetching workflows |
| `triggers/collect.txt`, `display.txt`, `explore.txt` | Trigger lines; URLs for the explore step |
| `scripts/` | `run_collect.sh`, `collect_status.sh`, `dedupe_all.sh` |
| `docs/collect/` | `sources.md` (one row per source: status, counts, robots, notes), `LOG.md` |
| `docs/dedupe/`, `docs/display/` | `METHODS.md` (full method + iterations), `audit.md`, `LOG.md` |
| `tests/test_smoke.py` | Imports, collector registry, address parsing, name style, phone formatting |
| `archive/les-pilot/` | Pointer to the removed pilot |

## Versions
- **Data and code of the first full run:** commit `ec24ebdd8957e17a0bf2af57b7db452f16e5738a` (also the last commit
  with the LES pilot). The repo reorganisation that added this playbook changed no data.
- **Tags to create** (the session could not push them):
  ```bash
  git fetch origin
  git tag -a les-pilot-final ec24ebd -m "LES pilot, last state"
  git tag -a citywide-v1 "$(git log -1 --format=%H origin/main -- docs/playbook/README.md)" -m "Citywide venue pipeline v1 + playbook"
  git push origin les-pilot-final citywide-v1
  ```
  Or GitHub → Releases → *Draft a new release* → choose a tag name and the commit.

## Results of run 1 (all quality figures are Claude's self-estimates, not checked by a person)
| Stage | Output | Quality |
|---|---|---|
| Collect | 558,986 observations; 94 sources: 41 done, 24 blocked, 14 skipped, 14 empty, 1 partial | Address 73%, geocoded/BIN 48%, phone 23%, website 19%, music evidence 10% |
| Dedupe | 215,735 venues (138.5k business, 62.1k event location, 7.9k civic, 7.2k org-only); 30,400 music candidates | Residual duplicates 5.6% [3.6–8.7], false merges 2.3% [1.0–5.2]; targets ≤5% / ≤2% upper bound **not met** |
| Display | Shown for music candidates: name 55.9%, address+pin 20.6%, phone 14.6%, website 16.4%; 1,499 possibly closed | Precision (unclear = wrong): name 93.2%, address 92.9%, phone 94.4%, website 91.2%; target 97% / LB 93% **not met**; decided errors 4 of 385 |

Human checks still pending: the display vetting sheet (100 venues) — see [open-decisions.md](open-decisions.md).
