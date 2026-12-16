# December 2026 (frozen 2026-12-16)

The December outputs as the app and map last read them. Nothing here is rebuilt. Source commit:
`c350854ae4cc971b3f89cea13587e756ab6e5ce4` (every stage's full December data and code, including the files not copied here).

| File | What |
|---|---|
| `app/app.json` | the app's data file: 1,728 events, 158 venues |
| `linking/event_points.parquet`, `.geojson` | map points: 1,730 performances |
| `core/*.parquet` | core venues, events, performers, aliases |
| `eventdisplay/event_display.parquet` | every event's display values |
| `events/observations/`, `events/stats/`, `events/sources.parquet` | raw event observations per source, run stats, source table |

**Still in use:** until January 1 the app's export adds the December nights that haven't passed from `app/app.json`
(`scripts/export_app_data.py`), and the event collectors read organizer and venue links from `events/observations/`.

**To reproduce December:** check out the commit above, or run any step of the current code with
`MUSICMAP_START=2026-12-01 MUSICMAP_END=2026-12-31` (checked 2026-12-16: `venuesite emit` and the app export give the
same content as this folder).
