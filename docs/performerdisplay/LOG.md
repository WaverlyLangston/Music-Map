# Performer display values — LOG (December 2026 run, 2026-12-04)

## Potential issues
- 2026-12-04 — All 27 highly-certain performers come from one source family (DoNYC repeat listings); 15 have no link whose page names them, and at least two links are plainly another act's site ("Trio" → stephan-remmler.de, "the Konstellations" → theconstellationsofficial.com). Highly certain ≠ verified.
- 2026-12-04 — Website-only all-caps styling (JON McLAUGHLIN, CRENSHAW) wins under the stated rule but may be a design choice; flagged for Waverly.
- 2026-12-04 — Tie-breaks between two own profiles fall back to listing usage, i.e. other parties' styling decides between the performer's own forms (Jim James, The Suicide Machines).
- 2026-12-04 — Atreyu's website now redirects to a merch store; kept because the domain carries the name.
- 2026-12-04 — One YouTube link (Roberta Piket) stays in legacy /user/ form because its page was never fetched.
- 2026-12-04 — Only 3 Spotify links and no Apple Music / SoundCloud links are verified: streaming coverage depends on the next performer-stage run.

## Went well
- 2026-12-04 — Every fetched YouTube page carries its own channel ID, so legacy links became canonical and three "two YouTube links" cases turned out to be one channel each (no false blanks).
- 2026-12-04 — Name candidates restricted to strings that fold to the performer's own names avoided picking album titles, taglines ("BB3", "Le fan club…") or band variants.
- 2026-12-04 — Incremental merge tested both ways: a new Spotify styling replaced the name with history; a dropped performer stayed as stale; an unchanged rerun wrote nothing.
- 2026-12-04 — Whole stage runs in ~3 s from committed data; no fetching.

## Could be improved
- 2026-12-04 — Ask Waverly whether held highly-certain performers should appear name-only, and whether website-only caps should yield to a mixed-case listing form.
- 2026-12-04 — Fetch YouTube channel pages for unfetched anchors next performer run so every YouTube link can be canonical.
- 2026-12-04 — Use Spotify / Apple Music profiles linked one-way from verified sites once the performer stage decides on one-way links; they are the best styling evidence.
- 2026-12-04 — Read Waverly's vetting-sheet labels back into `review/display_labels.csv` and turn any wrong verdict into a rule.
- 2026-12-04 — Bio pointers for highly-certain performers are mostly listing text; their own-site paragraphs were not fetched for bios.
