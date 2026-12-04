# Music Map event pipeline — playbook

How the NYC live-music **event** dataset was built (December 2026 test run, 2026-12-02 → 12-03), and how to build it
again or better. Start here; everything else is linked. The venue pipeline has its own playbook
([../venues/README.md](../venues/README.md)); its environment notes (Actions, triggers, tags) apply here too.

| Read | For |
|---|---|
| This page | What the pipeline is, ground rules, run order, commands, where things live, results |
| [01-collect.md](01-collect.md) · [02-dedupe.md](02-dedupe.md) · [03-display.md](03-display.md) | Each stage: steps, sources, decisions and why, commands, results |
| [../performers/](../performers/README.md) | **Performers** (dataset, name–link ledger, display values): their own playbook, run after this one's display stage |
| [music-scope.md](music-scope.md) | **What counts as a music event:** the numbered rules (M1–M10), where each is applied, history, weak spots |
| [lessons-learned.md](lessons-learned.md) | What to change next time. **Read before rerunning.** |
| [open-decisions.md](open-decisions.md) | Questions still waiting on Waverly |
| [prompts/](prompts/README.md) | The three event build prompts (verbatim) and the planning-chat messages that produced them |

## The pipeline

```
1 COLLECT  (GitHub Actions, ~4-6 h)       2 DEDUPE  (local, ~12 min)            3 DISPLAY  (Actions ~1 h + local ~4 min)
72 sources tried, 21 collected      ->    rules + cannot-links, Splink,   ->    link check of ticket/info URLs;
9,830 observations (Dec 2026)             Claude-labelled classifier,           best value per field with confidence;
one row = one event in one source         constrained clustering, merge         map fit (model + scope rules);
+ performers, + venue as listed           6,956 events (6,417 performances)     1,332 displayable events
data/events/                              data/eventdedupe/                     data/eventdisplay/
```

Each stage reads the previous stage's data and never changes it; it writes only to its own `musicmap/<stage>/`,
`data/<stage>/` and `docs/<stage>/`. Every value keeps its sources and observation ids, so later stages can re-decide
without refetching.

## Ground rules (from Waverly, event stages)
- **Scope:** live-music events only, as defined in [music-scope.md](music-scope.md). Collect broadly and tag
  evidence; drop only what is clearly out.
- **Where and when:** the five boroughs; the December 2026 test window (weekly bulk and daily update runs planned).
- **Sources:** free only. Aggregators, listing sites and ticketing platforms (incl. Ticketmaster, SeatGeek, organizer
  and venue pages *on* ticketing platforms). Not venue websites, arts presenters or social media (later stages).
  Free API keys allowed (repo secrets, signed up for by Waverly). No paid models or services.
- **Fetching:** robots.txt recorded, not enforced; honest User-Agent; ≥2 s per host; blocks (401/403/405/429,
  captcha, queue pages) are logged and never evaded.
- **Keep everything separate at collection:** one observation per event per source with a unique observation id;
  performers and venue as that source lists them; the source's own ids for event, performers and venue.
- **Billing:** stated roles win; otherwise first listed = headliner, last listed = opener.
- **Private text:** full descriptions, performer bios and contacts go to the private repo `Music-Map-private`; the
  public repo keeps ≤200-char excerpts (emails/phones redacted), lengths and hashes. Display stages commit only
  pointers, hashes and scores — never description text. Never display a private individual's contact details.
- **Quality:** a blank is better than a wrong value; displayed events need a confident date, venue, name and performers.
- **Working style:** run unattended; hourly check-ins without waiting; three-list `LOG.md` per stage (Potential
  issues, Went well, Could be improved); commit to `main` after each stage; committed files < 50 MB.

## Run order (from scratch)
```bash
pip install -r requirements.txt && pytest tests/        # local deps + smoke tests (both pipelines)

# 1 COLLECT — Actions (details, month change and secrets: 01-collect.md)
scripts/run_events.sh "keys+probe" --wait
scripts/run_events.sh "donyc ohmyrockness songkick resident_advisor nycjazzrecord nycnoise+clubfreetime+salsavida+allevents dice eventbrite jambase brooklynpaper_events amny_events classicalvoice" --wait
scripts/run_events.sh "eventbrite eventbrite_api opendate humanitix_events posh partiful venuepilot" --wait
scripts/run_events.sh "ticketmaster seatgeek" --wait   # once keys exist
scripts/run_events.sh "geocode+summary" --wait
git pull

# 2 DEDUPE — local (details: 02-dedupe.md)
bash scripts/eventdedupe_all.sh <iteration>            # prep, perfkeys, pairs, calibrate, cluster, merge, db
python -m musicmap.eventdedupe.review export <it>      # borderline pairs -> Claude labels -> rerun
python -m musicmap.eventdedupe.audit sample <it> ; python -m musicmap.eventdedupe.audit rates <it>

# 3 DISPLAY — Actions link check + local (details: 03-display.md)
python -m musicmap.eventdisplay.targets
scripts/run_eventdisplay.sh "linkcheck@0/12 … linkcheck@11/12 descscore" --wait   # all 12 shards spelled out in 03-display.md
bash scripts/eventdisplay_all.sh                       # build + report (DuckDB views event_map, event_missing, event_fit_review)
python -m musicmap.eventdisplay.review fit_sample | hard_sample ; … calibrate fit|fields ; … audit sample|rates <k>
```
The labels Claude made (pairs, fit, fields, audits) are committed under `data/eventdedupe/review/` and
`data/eventdisplay/review/` and are reused by a rebuild; a new month needs fresh audits, and new labels only where
the audit misses.

**Then the performer pipeline** (confirmed performers, ledger, display values) runs on these outputs:
[../performers/README.md](../performers/README.md).

## Repo map
| Path | What |
|---|---|
| `musicmap/eventscope.py` | Music-event rules M1–M10 (geography M7, grey areas M8) used by collection and map fit |
| `musicmap/events/` | Collection: `collectors.py` (one function per source), `registry.py`, `schema.py` (row builder, filters, scope tags, billing roles), `ld.py` (JSON-LD), `images.py` (line-up text + OCR), `geo.py`, `probe.py` + `probe_urls.txt`, `summary.py`, `__main__.py` (job runner) |
| `musicmap/eventdedupe/` | `prep`, `norm`, `perfkeys`, `pairs` (keys, blocking, Splink, rules), `calibrate`, `review`, `cluster`, `merge`, `audit`, `db` |
| `musicmap/eventdisplay/` | `targets`, `actions` (link check, description scoring in Actions), `common`, `text`, `linkinfo`, `signals`, `fit`, `build`, `calibrate`, `review`, `audit`, `report` |
| `.github/workflows/events.yml`, `eventdisplay.yml` | Fetching workflows (triggers: first line of `triggers/events.txt`, `triggers/eventdisplay.txt`) |
| `scripts/` | `run_events.sh`, `events_status.sh`, `eventdedupe_all.sh`, `run_eventdisplay.sh`, `eventdisplay_all.sh` |
| `docs/events/` | `METHODS.md`, `sources.md` (one row per source), `LOG.md` |
| `docs/eventdedupe/` | `METHODS.md` (incl. incremental design), `audit.md`, `date_reliability.md`, `LOG.md` |
| `docs/eventdisplay/` | `METHODS.md`, `audit.md` (incl. vetting-sheet link), `missing.md`, `LOG.md` |
| `tests/test_events_smoke.py` | Imports, collector registry, scope rules, billing roles, time-zone handling |
| `WaverlyLangston/Music-Map-private` | `events/descriptions|bios|contacts` (private text, same ids) |

## Versions
- **December 2026 run (data + code as audited):** commit `2e97035` on `main`. The playbook reorganisation and
  scope rules v2 followed (see [music-scope.md](music-scope.md) for their effect).
- Tag it like the venue tags (the session cannot push tags): `git tag -a events-dec2026-v1 2e97035 -m "Event
  pipeline, December 2026 run" && git push origin events-dec2026-v1`, or GitHub → Releases → Draft a new release.

## Results of the December 2026 run (quality figures are Claude's self-estimates, not checked by a person)
| Stage | Output | Quality |
|---|---|---|
| Collect | 9,830 event observations when the dedupe ran (9,974 after the Eventbrite API pass finished), ~13,000 performer rows, 19 sources with rows; 72 sources tried: 21 done, 19 blocked, 18 skipped, 8 empty, 6 need a key | Venue geocoded 78% (BIN 76%); 65% list performers; dropped 3,975 outside December, 293 outside NYC, 462 clearly out of scope |
| Dedupe | 6,956 events: 6,417 performances, 316 series, 80 festivals, 143 listing-only; 27% seen by 2+ sources | Residual duplicates 3.1% [1.8–5.3] (target 3%, narrowly missed); false merges 0.45% [0.08–2.5] (met) |
| Display | 1,332 displayable; shown: date 94.6%, venue 86.1%, start 70.4%, name 64.9%, performers 53.6%, ticket 50.1%, price 31.0% | Date, start, venue, links, price 100%; name 99.5%; **performers 92.8% [88.3–95.7] (target 97% missed)**; displayed events in scope 98.3% [95.2–99.4] |

Human check still pending: the 100-event vetting sheet — see [open-decisions.md](open-decisions.md).
