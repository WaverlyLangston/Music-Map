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

## Known gaps

- tockify.com/robots.txt disallows `/api/` for all agents. Venue collection reads robots.txt but does not enforce it
  (decision 2026-12-10, VS5), so every feed request and the events it feeds are flagged `robots_disallowed`.
- The feed gives only the first ~400 characters of each description, so long bios are cut (flagged
  `description_truncated`).
- No prices: none of the three feeds carries one (The Red Lion's page states a weekend cover only).
- Titles joined with "and" / "&" / "featuring", jams, karaoke, holiday titles and possessives ("Smokey's Roundup")
  get no performers: blank beats a guessed split.
- Broadway United Church of Christ was tagged Tockify in the inventory, but its page only loads Tockify's script with
  no calendar, so it is not included.
