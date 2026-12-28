# Live map as of 2026-12-27 (frozen before refresh-2026-12-28)

The app data file and every stored read and result behind the live map, copied from `main` at the commit in
`SOURCE_COMMIT`, before the refresh. It sits in `data/snapshots/`, not `data/archive/`, because the app export reads
every folder in `data/archive/`: this way the two runs never mix.

Used only (1) to compare the refresh against, and (2) as a list of Eventbrite organizer page addresses to visit
(`musicmap/events/collectors.py`, `_collect_platform_urls(archived=True)`). No show, value or link is taken from here.
