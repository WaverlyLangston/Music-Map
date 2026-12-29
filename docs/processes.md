# Data processes: what each name means and how it starts

**Rule (Waverly, 2026-12-29): a data process runs only when Waverly instructs it.** She can name one process or a group.
- A name covers that process and nothing else: no neighbours, no "while we're at it" reruns.
- A group covers the processes in its row, in that order, and nothing else.
- An instruction covers one run. Repeats, retries on another day and schedules need their own instruction.
- Collecting is not publishing: going live is always its own instruction. If a request could mean two things, ask.

**How it is enforced:** nothing has a schedule. The Actions jobs start only by hand (Actions tab), or from a commit named
`trigger <process>@<branch>: <jobs>` pushed to that branch, which the scripts below make. Merges, rebases and ordinary
commits start none of them, even when they change `triggers/*.txt` (the run shows as "skipped"). Local steps run only when
someone runs the command. Test: `tests/test_processes_on_instruction.py`.

## Single processes
| Name | What it does | Start with |
|---|---|---|
| venue records (`collect`) | Reads venue sources: OpenStreetMap, licences, open data | `scripts/run_collect.sh "<jobs>"` |
| venue display check (`display`) | Checks venues' websites | `scripts/run_display.sh "<jobs>"` |
| event sources (`events`) | Reads aggregators and ticket sites | `scripts/run_events.sh "<sources>"` |
| venue sites (`venuesites`) | Reads venues' own calendars | `scripts/run_venuesites.sh "collect,<ids>"` |
| link check (`eventdisplay`) | Opens event and ticket links | `scripts/run_eventdisplay.sh "<jobs>"` |
| performers (`performers`) | Reads artist pages, MusicBrainz, bios | `scripts/run_performers.sh "<jobs>"` |
| map base files (`app-assets`) | Streets, walking routes, subway | commit `triggers/app-assets.txt` as `trigger app-assets@main: …` |
| design sketch data (`design`) | Streets for design drafts | commit `triggers/design.txt` as `trigger design@main: …` |
| venue matching | Rebuilds the venue list | `scripts/dedupe_all.sh` |
| event matching | Merges listings into shows | `scripts/eventdedupe_all.sh 4` |
| event display | Picks the values to show | `scripts/eventdisplay_all.sh` |
| linking | Puts shows on venues, writes the app file | `scripts/run_linking.sh` |
| change monitors (`change-monitor`, `eventchanges`) | Track edits to listings | Actions tab only; both are switched off |

One source or venue inside a process ("run TicketWeb", "run Zinc Bar") means only that source or venue.

## Groups
| Group | Processes, in order |
|---|---|
| venues | venue records, venue matching, venue display check |
| events | event sources, venue sites |
| rebuild | event matching, event display, linking |
| performers | performers, then linking |
| full refresh | everything in [REFRESH.md](REFRESH.md), in its order, on its own branch |

`app-checks`, `scrapercheck` and `pages` are not data processes: the first two only test, by hand; `pages` publishes the site whenever
`app/**` changes on `main`.
