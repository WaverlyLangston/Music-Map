# Going live with refresh-2026-12-28

**Live 2026-12-29.** Kept for the checks, the effects and the way back.

## What was tested
- `main` moved once during the check (e7b3ebe, the orb view trial). A trial merge with it has no conflicts. Check again on the day.
- This branch changes only the app's data, not its code. Same fields; no show points to a missing venue or performer.
- Type check, 133 unit tests and the production build pass with the new data.
- 134 browser checks on both versions: the same 5 fail on both (4 distinct old problems, queue d-17). Two more timed out with the new data while the machine was busy and passed when run alone. Load budget passes on both.

## The trap: triggers (closed 2026-12-29)
The jobs now start only on instruction ([processes.md](../../processes.md)), so a merge no longer starts them. What it was:

`triggers/*.txt` differ from `main`. Merging them as they are would start six collection jobs on `main`, which would fetch sites again
and commit new data there. Before merging, put `main`'s copies back:

    git fetch origin main && git checkout origin/main -- triggers/ && git rm -q triggers/ticketweb_after.txt
    git diff --stat origin/main -- triggers/      # must print nothing

## Steps
1. Finish: TicketWeb result in or out, no job running on the branch.
2. Note the commit `main` was at (0f03451): the way back. (Tags are refused from cloud sessions.)
3. Restore the triggers as above, run the tests, merge, push. The site redeploys by itself in a few minutes.
4. Run `app-checks` on the live site; look at tonight's shows.
5. Release `lock-rebuild` in docs/QUEUE.md.

**Way back:** `git checkout 0f03451 -- app/public/data/app`, commit, push. The old map returns in one deploy; the rest of the merge can stay.

## Known effects
- 369 upcoming shows lose their id; 274 of those have the same show under a new id. A star keeps its own copy of the show in the profile, but the star no longer lights up on the map for those.
- 66 of 1,906 upcoming venue nights on the live map are missing from the new data, and 786 are added.
- Zinc Bar December 29 to 31 is lost: queue row jf-6.
- One act name is a sentence: "Mary Lee Kortes is a songwriter" (Cafe Wha?, December 29); queue row jf-7.

## Second release, 2026-12-30 (TicketWeb)
Way back to the map before it: `git checkout 96ca949a -- app/public/data/app`, commit, push.
