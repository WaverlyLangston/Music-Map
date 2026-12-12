
## 2026-12-12 — performers named only in description prose; drag nights with a DJ (Waverly)
- Performers that a venue names only in an event's description prose (not in the title or a lineup list) are **not required** for acceptance: performers stay empty and the gap is noted (prose parsing risks wrong names).
- Drag / burlesque nights count as music events **when their own text bills a DJ or a dance party** (Starr Bar "Bite Me! Drag Show" with DJ Mizz Pepperz). Config key `exclude_keep_text`.

## 2026-12-12 — open decisions 11–14 (Waverly)
- **11 SmallsLIVE prices (VS4):** leave as is (no price unless the room's page or its linked TicketWeb page shows one). Future: with regular site checks, split the TicketWeb pulls into small slices across runs (noted in rules.md VS4).
- **12 Berlin "Album Listening Party":** not an album release; `event_type` stays empty ("listening party" is a different kind of event).
- **13 Five Spot NYE:** the site describes events in the first horizontal image carousel the visitor flips through; read it (see Five Spot notes).
- **14 Phase 2 ordering:** Basement and Rubulad moved to the top by hand for now (`diy.py` MANUAL_TOP).
