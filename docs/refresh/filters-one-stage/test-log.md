# Test log: one filter stage on freshly collected listings

Asked by Waverly, December 31, 2026 (overnight; resume when usage resets). Test branch `refresh-filters-test`, made from `filters-one-stage`; nothing here reaches `main`.
Sources: eventbrite_api, eventbrite, resident_advisor, dice, donyc, allevents, songkick, brooklynpaper_events, amny_events, ohmyrockness, partiful, humanitix_events,
clubfreetime, and the 118 accepted venue sites. Not JamBase (it refused our reader) and not TicketWeb (5 hours, only 62 filter drops); both keep their last rows.
Then the link and description check, and the local rebuild.

Old flow for comparison: the same new listings without the ones the old rules dropped (tags `dropped_before`, `location_unknown`, venue-reader and Eventbrite tags), through main's code.

- 2026-12-31 00:55 ET: old rows of the rerun sources removed on this branch (a rerun adds to them); event sources started. next: venue sites, then eventdisplay jobs, rebuild.
