# Curated facts — what a person has checked

These files are the most authoritative input to the pipelines: a row here beats every automatic value. Add a row
only when you are sure, and cite how you know (`evidence`). Ids come from the core datasets (`data/core/`) or the
vetting sheets. Columns shared by every file: `id` (any unique label, e.g. `w001`), `action`, `reason`, `evidence`,
`decided` (date), `by` (`waverly` or `claude`). Check your edits with `python -m musicmap.curated check`.

| File | Row = | Actions | Applied |
|---|---|---|---|
| `venues.csv` | `venue_id`, `target_id`, `value`, `obs_ids` | `merge` (venue_id is the same business as target_id), `relink_obs` (listed observations belong to target_id), `successor` (target_id took over the premises), `set_status` (target_id = `open` / `closed`), `add` (a new venue; venue_id = a new id, value = JSON with name, address, borough, zip, bin, lat, lon), `set_field` (target_id = `name` / `address` / `phone` / `website` / `coords`, value = what to show; coords as `lat,lon`), `vetted` | `python -m musicmap.venuefix apply` (also after every venue dedupe/display build and first in linking) |
| `events.csv` | `event_id`, `field`, `value` | `set` (show value for a field of `event_display`: name, performers, date, start, doors, end, venue_name, room, ticket_url, info_url, price, age_policy, status), `hide` (never display), `show` (display although a rule held it back), `vetted` | end of `bash scripts/eventdisplay_all.sh` |
| `performers.csv` | `performer_id`, `field`, `value` | `set` (display_name or a `<site>_url` column), `hide` (no card), `vetted` | whenever display values are read (linking, core) |
| `title_acts.csv` | `title` as in `data/eventdisplay/review/title_review.csv` | `decision` = `act` (show the names in `performers`, separated by "; "), `genre` or `name` (show the title, no performers: a genre night, or a title that is fine on its own) or `hold` (keep off the map, stop asking). `date` (optional): the answer is for that night only | `eventdisplay/build.py` (rule ES12) |
| `genres.csv` | `kind` (`event`, `performer` or `venue`), `id` (event_id, performer_gid or venue_id), `genre` | the genre to use | `python -m musicmap.genre assign` (rules GN1–GN6) |
| `aliases.csv` | `venue_id`, `name`, `kind` (`room` / `alias`) | `add` (confirmed at once), `reject` (never confirmed) | linking (rooms/aliases ledger and venue names) |
| `source_venue_ids.csv` | `pid` (`platform:id`, e.g. `donyc:123`), `venue_id` | `confirm` (highly certain), `reject` (never used) | linking (event-site venue id ledger) |

Example rows:
```
venues.csv:      w001,set_field,v_e13234d876be,address,"428 Troutman St, Brooklyn, NY 11237",,Moved Sept 2026,venue site,2026-12-06,waverly
events.csv:      w002,hide,<event_id>,,,Private party not open to the public,venue Instagram,2026-12-06,waverly
aliases.csv:     w003,add,<venue_id>,The Mezzanine,room,Upstairs room of Pianos,venue site,2026-12-06,waverly
```
