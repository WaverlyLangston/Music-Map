# sidework/vet: deeper check of the side-work collector drafts

Side work (vet-venue-map-work). Checks the 46 rough drafts under `sidework/{aeg,tockify,wordpress,custom}/configs`
with the repo's test kit (`scrapercheck/`). Every draft stays marked not vetted and stays out of `config/venuesites`.
Nothing here runs on main or on a schedule.

How it works (all on GitHub, branch `vet-drafts`, workflow `.github/workflows/sidework-vet.yml`):

1. `pages.yaml` lists the page a person would read for each venue.
2. `snapshot.py` opens each page in a real browser (Playwright, project User-Agent, robots.txt honoured), scrolls,
   and saves the visible text and links. One process per venue, each with a hard time limit.
3. Hand-checked samples (`samples/<venue_id>.yaml`, format in `scrapercheck/SAMPLE_FORMAT.md`) are written from those
   snapshots only, never from the collector's output. Each sample has 2 to 4 music shows over a few nights,
   January to February 2027 where the venue lists them, otherwise late December 2026. Anything the page does not
   show plainly is left out or marked unsure.
4. `collect` runs the drafts in the runner (`python -m musicmap.venuesite side`) for a given window and scores them
   with `score_side.py`, a thin wrapper that points the test kit at these samples and the side output.

Start a run by committing one line to `run.txt` on `vet-drafts`:

    snapshot [venue ids]                      # page snapshots (all venues in pages.yaml if no ids)
    collect <ids|all> [window=START:END]      # run the drafts, then score
    score [ids] [window=START:END]            # score output already on the branch

Outputs go to the `vet-out` branch (one commit per run, `runs/<UTC stamp>-<run id>/`) and to the run's artifact.
Snapshots used for the samples are in vet-out commits a57ba37 (run 49748338957), 96457e3 (run 49759163156) and 16fa16c (run 49863736343).

Use a window inside one calendar year: dates printed without a year take the window's start year (see REPORT.md).
