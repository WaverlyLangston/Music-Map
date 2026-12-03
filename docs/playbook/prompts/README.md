# Prompts

Every prompt used from the pivot onward, in order. The three build prompts are verbatim copies of the Project docs
(`claude/*.md` in the claude.ai "Venue App" Project). Each was written in a planning chat from Waverly's request and
answers, then run in a fresh chat with a one-line start message.

| Stage | Build prompt | Start message |
|---|---|---|
| 1. Collect | [01-collection-prompt.md](01-collection-prompt.md) | `Read the project doc claude/nyc-venue-collection-prompt.md and execute it end to end. The GitHub repo is WaverlyLangston/Music-Map. Begin now.` |
| 2. Dedupe | [02-dedupe-prompt.md](02-dedupe-prompt.md) | `Read claude/venue-dedupe-prompt.md and execute it end to end.` |
| 3. Display | [03-display-prompt.md](03-display-prompt.md) | `Read claude/venue-display-info-prompt.md and execute it end to end.` |
| 4. Events | [04-events-prompt.md](04-events-prompt.md) | `Read claude/nyc-events-collection-prompt.md and execute it end to end.` |
| 6. Event display | [06-event-display-prompt.md](06-event-display-prompt.md) | `Read claude/event-display-info-prompt.md and execute end-to-end.` |

The prompts were not revised after the runs. What to change next time is in [../lessons-learned.md](../lessons-learned.md).

## Planning-chat messages (Waverly, verbatim)

### Chat "Music Map data quality revision" (2026-12-01)
The chat opened on the LES pilot (`Read the project doc claude/venue-app-build-prompt.md and execute it end to end…`,
then `Revise the current version focusing on improving data quality and compile a concise document that outlines what
data sources are used in each step and what is pulled from each.`). That work is archived; the pivot follows.

**Pivot (turn 8):**
> Alright, slight pivot. All of this work is great but I want to switch to looking for all venues in NYC.
>
> The first step is to create the dataset of venues (ignore events and artists for now). Pull from donyc, resident advisor, dice, ohmyrockness, bandsintown, NY business database, liquor licenses, food licenses, event/capacity permits, Brooklyn vegan,wnyc, wbgo,  and any other major sources of music events in NYC.
>
> This step will not have to be repeated often so the focus should be in being robust and gathering as much information relevant to locating, uniquely identifying, communicating with, and finding event information from Venues into our venue  dataset as possible. Where a venue is observed capture the information.
>
> You will write a revised prompt so that I can start a new chat and send you off in this automated quest to create as robust of a dataset as possible (dedupe and validation will wait for next steps).
>
> Ask clarifying questions and offer suggestions before starting on the prompt.

**Answers (turn 10):**
> Yes, use any source you can access easily, receiving good information for free but do not use ticketmaster and SeatGeek, I don't want to use their data. Keep track of the venues and information gained from each source.
>
> I only want venues that host events that are oriented around live music, no comedy, no karaoke, no Broadway, no dueling pianos, no plays, no trivia, and only vinyl or composer djs. If the venue offers live music at all it is of interest. It is ok to focus on smaller and diy venues first.
>
> Let's skip API keys for now and see what can happen without it.
>
> For now grab everything from permits, even if public, private, parks, street events, or something else. We want to find where music is happening.
>
> Use the same public repo.
>
> Stop the existing pipeline from running, we may change all of it at some point.
> Government sites are great, pull whatever you can from wherever you can.
> This does not need to be run regularly. The goal right now is to compile a massive database that we can later clean and use for other parts of this project. We will only repeat this part of the process infrequently.
>
> Skip blocked or paid sites.
>
> Run autonomously but keep a concise list tracking  potential issues, things that go well, and what could be improved.
>
> Before you start, suggest what a reasonable stopping point should be, review my responses and and remind me what robots.txt is/does.

**Answers (turn 12):**
> Agreed, pull as much as you can and we will filter later. For now, obey robots.txt.
>
> You do not have to archive all pages, the information that can be extracted is the important part.
>
> Delete the diminishing returns and benchmark coverage portions of the stopping rules. Go until you can't find anything or 24 hours has passed. Check in at whatever intervals make sense for you but do not stop to wait for my response.
>
> If all of that makes sense and you have no further questions proceed with writing the prompt and tell me how to prompt you to utilize it.

What "Agreed" accepted (Claude's turn-11 proposals): collect broadly and tag music evidence instead of filtering at
collection time; keep raw pages out of the public repo (Actions cache only); a check-in after phase 1.

### Chat "NYC venue dedupe prompt" (2026-12-02, after the collection run)
> Great, keep a record of this outcome so that we can repeat and improve upon it in the future.
>
> Now, write a prompt that will have you engage in the deduplication stage. This seems like something AI is well suited for. Identify the best methods according to the data we have available and then go through the process to arrive at a new deduplicated venue dataset that has all of the information captured across the different sources. When there are different values for the same datapoint for venues that has beed determined to be the same, keep all pieces of information (we will validate later).
>
> This can be an iterative process and draw on other sources if useful. To start aim for 95%or higher confidence that a venue does not have a duplicate in the final dataset. The prompt should instruct you to run largely unsupervised and produce a concise report at the end but it is ok to prompt me for input periodically.
>
> Before proceeding with the prompt ask me any important questions and provide feedback on the plan.

Answers (multiple choice): one business = one venue (rooms are attributes; different businesses in one building stay
separate; successors linked); scope = everything, not only music candidates; borderline pairs judged by Claude
in-session (no API key); validation = self-check only. These are written into the prompt under "Decisions already made".
The "record of this outcome" became the Project doc `claude/citywide-collection-record.md`.

### Chat "Venue dedupe prompt" (2026-12-02, after the dedupe run)
> Great now help me write a prompt that will have you do the next step of this process, identifying the "best" information for each of these to use in our map. For each record a best name, address, phone number, and website.  Some of this will be the information the user sees when interacting with the map.
>
> Ask questions and make suggestions if important before starting.

Answers (multiple choice): music candidates only; a light homepage check; the venue's own name style; hide weak values
below a calibrated threshold. Written into the prompt under "Decisions already made". The open question from the
pilot (single-source out-of-area phones) was settled there: hidden.

### Chat "Display info" run and this playbook (2026-12-02)
Start message as in the table above. The playbook was then requested with:
> …concisely collect all of the steps, source info, reasoning, prompts, analytical results, code and anything else that will be required to perform this work again. Ignore everything from the first pilot we tried and keep everything from when we started fresh by just downloading lists of venues…

and answers: venue pipeline only; tag the commit; don't write revised prompts, keep lessons learned instead; organise
the repo around the process and archive or delete the pilot.

### Event dedupe run (2026-12-03)
Start message: "Read claude/event-dedupe-prompt.md and execute it end to end." Prompt copied verbatim to
[05-event-dedupe-prompt.md](05-event-dedupe-prompt.md). Mid-run instruction from Waverly (applied in iteration 4):
> From now on, even if the event IDs are different in the same source, if the two events share the exact-same-title, same-time, and same-venue pairs despite different ids, that can be considered a match but it should be flagged for review.
>
> Also, do not forget to incorporate exact external links as a matching tool. Most compelling is link to ticket sales but if performer or venue websire links match in addition to name that is a very strong indicator.
