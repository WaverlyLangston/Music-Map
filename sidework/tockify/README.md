# Tockify calendar collector (side work, vet-venue-map-work)

## Status: not vetted — do not add to the venuesites workflow yet

These three collectors (Seeds, The Red Lion, Sunny's) were built and checked in the side channel only. They have
**not** been through the Venue App project's acceptance process (`docs/venuesites/playbook.md` section 6,
`musicmap/venuesite/accept.py`, `data/venuesites/acceptance.csv`). A checker who did not build them has to run that
process before anyone copies the settings into `config/venuesites/`, sets `status: accepted`, or lets the venuesites
workflow collect them. Waverly will tell the venue project when to pick this up.

## What it is

- Adapter: `musicmap/venuesite/plat/tockify.py`, shared by all three venues. Each venue's page embeds a Tockify
  calendar (`data-tockify-calendar="<name>"`); the adapter reads Tockify's public event feed for that calendar
  (`tockify.com/api/ngevent`, no key or sign-in), pages through December, and turns each occurrence into an item.
- Per-venue settings: `sidework/tockify/configs/<venue_id>.yaml` (calendar name, calendar page, title pattern or
  lineup rule).
- Tests: `tests/test_sidework_tockify.py` with a hand-made fixture.
- Test runs: `.github/workflows/sidework-tockify.yml`, started only by a push that changes `sidework/tockify/run.txt`
  on the `tockify-collector` branch (`probe` or `collect`). Outputs go to `sidework/tockify/out/` on that branch.

| Venue | venue_id | Tockify calendar | Performers |
|---|---|---|---|
| Seeds | v_9108599545d3 | seeds.calendar | from the description's "Name - Instrument" lines; a player named in the title is the headliner |
| The Red Lion | v_def0d2f5a0e7 | redlionnyc | the title, when it is a plain act name (one act per set) |
| Sunny's | v_e22744a95884 | sunnysmusic | the title, when it is a plain act name |

## What was checked here (2026-12-14)

- Collect run in Actions (branch only): Seeds 12 December shows, The Red Lion 98 sets, Sunny's 24 shows; no errors.
- Hand check in a browser of the Tockify calendars as each venue's page shows them, scored with scrapercheck
  (`sidework/tockify/samples/`): 27/27 sampled shows found, 105/105 core fields right, no extra shows on the nights
  read in full (Red Lion Dec 17, 22, 27, 31; Sunny's and Seeds Dec 15–31). Ten performer values were marked unsure
  or left by design (joined titles, jams, karaoke) and are not counted.
- The whole December list was compared with the calendar for all three venues: every set the calendar shows was
  collected, and "Closed 4 Christmas" was dropped.

Gaps against the acceptance process:
- Built and checked by the same agent; acceptance needs a separate checker.
- 27 shows in total (Seeds only 4 future shows), below the ~30 per venue that `accept.py sample` draws.
- No `accept.py stability` comparison between two clean runs.
- Nothing recorded in `data/venuesites/acceptance.csv` or `docs/venuesites/acceptance/`.

## Known gaps

- tockify.com/robots.txt disallows `/api/` for all agents. Venue collection reads robots.txt but does not enforce it
  (decision 2026-12-10, VS5). Each run's stats count the feed request as robots-disallowed (one per venue per run);
  the events themselves carry no flag, because the venue's own calendar page is allowed. The acceptance check
  should decide whether that is acceptable for this platform.
- The feed gives only the first ~400 characters of each description, so long bios are cut (flagged
  `description_truncated`).
- No prices: none of the three feeds carries one (The Red Lion's page states a weekend cover only).
- Titles joined with "and" / "&" / "featuring", jams, karaoke, holiday titles and possessives ("Smokey's Roundup")
  get no performers: blank beats a guessed split.
- Broadway United Church of Christ was tagged Tockify in the inventory, but its page only loads Tockify's script with
  no calendar, so it is not included.
