# Event pipeline

Every NYC live-music event in a month, one row per performance, with the best values to show and a "displayable"
flag. December 2026 test run (2026-12-02 → 12-03). Run instructions for all pipelines: [top README](../../README.md#how-to-run);
the venue pipeline's [environment notes](../venues/README.md#environment-facts-that-shape-everything) (Actions,
triggers) apply here too.

| Read | For |
|---|---|
| 1 collect: [playbook](1-collect/playbook.md) · [methods](1-collect/methods.md) · [log](1-collect/log.md) | Sources, steps, decisions, results |
| 2 dedupe: [playbook](2-dedupe/playbook.md) · [methods](2-dedupe/methods.md) · [audit](2-dedupe/audit.md) · [log](2-dedupe/log.md) · [date reliability](2-dedupe/date-reliability.md) · [venue-id accuracy](2-dedupe/venue-id-accuracy.md) | Same event across sources → one event; the event-site venue id ledger |
| 3 display: [playbook](3-display/playbook.md) · [methods](3-display/methods.md) · [audit](3-display/audit.md) · [log](3-display/log.md) · [missing](3-display/missing.md) | Best value per field, map fit, displayable flag; Waverly's checked values (`data/curated/events.csv`) on top |
| [../performers/](../performers/README.md) | Performers run after this pipeline's display stage |
| [music-scope.md](music-scope.md) | **What counts as a music event:** the numbered rules (M1–M10), where each is applied, history, weak spots |
| [lessons-learned.md](lessons-learned.md) | What to change next time. **Read before rerunning.** |
| [open-decisions.md](open-decisions.md) | Questions still waiting on Waverly |
| [prompts/](prompts/README.md) | The three event build prompts (verbatim) and the planning-chat messages that produced them |
| [../sources.md](../sources.md) | Master source list: every source, the fields it gives, and how it performs in each process |

## The pipeline

```
1 COLLECT  (GitHub Actions, ~4-6 h)       2 DEDUPE  (local, ~12 min)            3 DISPLAY  (Actions ~1 h + local ~4 min)
72 sources tried, 21 collected      ->    rules + cannot-links, Splink,   ->    link check of ticket/info URLs;
9,830 observations (Dec 2026)             Claude-labelled classifier,           best value per field with confidence;
one row = one event in one source         constrained clustering, merge         map fit (model + scope rules);
+ performers, + venue as listed           6,956 events (6,417 performances)     1,332 displayable events
data/events/                              data/eventdedupe/                     data/eventdisplay/
```

Each stage reads the previous stage's data and never changes it. Every value keeps its sources and observation ids,
so later stages can re-decide without refetching.

**Event-site venue ids** (DoNYC, Dice, RA, Oh My Rockness, Eventbrite venue ids) are event data: collected with each
listing, kept per event in `data/eventdedupe/event_values_venue.parquet`, and tracked over time in the ledger
`data/eventdedupe/venue_id_ledger/` (1 single · 2 probable · 3 very likely · 4+ highly certain; an id seen at two
venues is a `conflict` and never trusted). The ledger is updated at the end of each linking run, the only point where
an event is known to sit at a confirmed venue; Waverly can confirm or reject an id in `data/curated/source_venue_ids.csv`.

## Ground rules (from Waverly, event stages)
- **Scope:** live-music events only, as defined in [music-scope.md](music-scope.md). Collect broadly and tag
  evidence; drop only what is clearly out.
- **Where and when:** the five boroughs; the December 2026 test window (weekly bulk and daily update runs planned).
- **Sources:** free only. Aggregators, listing sites, ticketing platforms (incl. Ticketmaster, SeatGeek, organizer
  and venue pages *on* ticketing platforms) and NYC government event data with future dates (permitted events, NYC
  Parks events; added 2026-12-05). Not venue websites, arts presenters or social media (later stages).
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
- **Working style:** run unattended; hourly check-ins without waiting; three-list `log.md` per stage (Potential
  issues, Went well, Could be improved); commit to `main` after each stage; committed files < 50 MB.

## Run order (from scratch)
```bash
pip install -r requirements.txt && pytest tests/        # local deps + smoke tests (both pipelines)

# 1 COLLECT — Actions (details, month change and secrets: 1-collect/playbook.md)
scripts/run_events.sh "keys+probe" --wait
scripts/run_events.sh "donyc ohmyrockness songkick resident_advisor nycjazzrecord nycnoise+clubfreetime+salsavida+allevents dice eventbrite jambase brooklynpaper_events amny_events classicalvoice" --wait
scripts/run_events.sh "eventbrite eventbrite_api opendate humanitix_events posh partiful venuepilot" --wait
scripts/run_events.sh "ticketmaster seatgeek" --wait   # once keys exist
scripts/run_events.sh "nyc_permitted_events nycgovparks_events" --wait   # NYC government event data
scripts/run_events.sh "geocode+summary" --wait
git pull

# 2 DEDUPE — local (details: 2-dedupe/playbook.md)
bash scripts/eventdedupe_all.sh <iteration>            # prep, perfkeys, pairs, calibrate, cluster, merge, db
python -m musicmap.eventdedupe.review export <it>      # borderline pairs -> Claude labels -> rerun
python -m musicmap.eventdedupe.audit sample <it> ; python -m musicmap.eventdedupe.audit rates <it>

# 3 DISPLAY — Actions link check + local (details: 3-display/playbook.md)
python -m musicmap.eventdisplay.targets
scripts/run_eventdisplay.sh "linkcheck@0/12 … linkcheck@11/12 descscore" --wait   # all 12 shards spelled out in 3-display/playbook.md
bash scripts/eventdisplay_all.sh                       # build, curated values (data/curated/events.csv), report
python -m musicmap.eventdisplay.review fit_sample | hard_sample ; … calibrate fit|fields ; … audit sample|rates <k>
```
The labels Claude made (pairs, fit, fields, audits) are committed under `data/eventdedupe/review/` and
`data/eventdisplay/review/` and are reused by a rebuild; a new month needs fresh audits, and new labels only where
the audit misses.

**Then the performer pipeline** (confirmed performers, ledger, display values) runs on these outputs:
[../performers/README.md](../performers/README.md).

## Code
`musicmap/eventscope.py` (rules M1–M10), `musicmap/events/` (collection: `collectors.py` one function per source,
`schema.py` row builder and filters, `ld.py`, `images.py` flyer OCR, `geo.py`, `summary.py`), `musicmap/eventdedupe/`,
`musicmap/eventdisplay/`, `musicmap/curated.py`. Workflows `events.yml`, `eventdisplay.yml`. Private text (descriptions,
bios, contacts) lives only in the private repo `WaverlyLangston/Music-Map-private`, under the same ids.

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

**2026-12-05:** NYC government event data collected (`nyc_permitted_events` 13, `nycgovparks_events` 5 December
events). They are in `data/events/observations/` and enter dedupe, display and linking at the next event run.

Human check still pending: the 100-event vetting sheet — see [open-decisions.md](open-decisions.md).
