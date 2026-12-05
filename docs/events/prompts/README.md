# Prompts — event pipeline

> **Only copies.** The Project copies of these prompts were removed on 2026-12-05; these files are the prompts.
> They are verbatim, so the paths inside them predate the 2026-12-05 reorganisation: `docs/<stage>/` and
> `docs/playbook/<pipeline>/` are now `docs/<pipeline>/<n>-<stage>/`, and `data/venuefix/corrections.csv` is
> `data/curated/venues.csv`. To rerun a stage, use the start messages in the top README ("How to run").

The three build prompts are verbatim copies of the Project docs (`claude/*.md` in the claude.ai "Venue App" Project).
Each was written in a planning chat from Waverly's request and answers, then run in a fresh chat with a one-line start
message. The prompts were not revised after the runs; what to change is in [../lessons-learned.md](../lessons-learned.md)
and the scope rules have moved on since (now [../music-scope.md](../music-scope.md)).

| Stage | Build prompt | Project doc | Start message |
|---|---|---|---|
| 1. Collect | [01-collection-prompt.md](01-collection-prompt.md) | `claude/nyc-events-collection-prompt.md` | `Read claude/nyc-events-collection-prompt.md and execute it end to end.` |
| 2. Dedupe | [02-dedupe-prompt.md](02-dedupe-prompt.md) | `claude/event-dedupe-prompt.md` | `Read claude/event-dedupe-prompt.md and execute it end to end.` |
| 3. Display | [03-display-prompt.md](03-display-prompt.md) | `claude/event-display-info-prompt.md` | `Read claude/event-display-info-prompt.md and execute end-to-end.` |
| 4–5. Performers | moved to [../../performers/prompts/](../../performers/prompts/README.md) | `claude/performer-dataset-prompt.md`, `claude/performer-display-prompt.md` | — |

**To start a new run:** the prompts point at December 2026 inputs and counts. For another month, either edit a copy
of the prompt (dates, counts, "Decisions already made") or simply ask: "Follow `docs/events/README.md` and
rerun the event pipeline for <month>", which uses the run order and current rules instead.

**Cleanup flagged for later (Waverly, 2026-12-03):** the messages below are quoted word for word, as in the venue
playbook; tidy or summarise them in a later pass.

## Planning-chat messages (Waverly, verbatim)

### Collection — chat "Venue data gathering process" (2026-12-02, after the venue display run)
**Request:**
> Great, thank you. Now we are going to start the next phase of work, compiling a dataset of as many future nyc music events as possible. We will pull event listings from websites dedicated to events like music calendar sites, arts organizations, ticket sales sites and any other available sources You are going to write a prompt that will set you up to go through this task in a largely automated way. Consider the following details in writing the prompt and respond with questions and suggestions before starting to write the prompt.
> - identifying possible sources happens first
> - only use free sources, we do not need to respect robots.txt for now
> - we are only interested in events that satisfy the criteria from earlier of being music oriented (not karaoke, not theatre, some djs ok, etc.)
> - capturing diy events is more important than the big ones
> - document sources attempted, how they were interacted with, and what the results were as you go
> - we are not going to venue's actual websitesor social media sites at this stage, just use existing aggregators like dice donyc, resident advisor, Eventbrite, ticketmaster, brooklynvegan, seatgeak, village voice, thestint, wnyc, wbgo, etc.
> -this is part one of a series of steps and we are interested in capturing as much data for as many observations as possible (dedupe and pairing happens later)
> - wherever possible get unique identifiers from the source for the event, performers, and venues
> - essential data: the venue details, start time, list of performers, details about the performers and/description of the show, time doors open, hours of the venue, link to purchase tickets, links to the venue website/social media, links to th performers websites/social media, genre, date of event, source from which the information is pulled
> - keep separate records even if you think you are finding information about the same event from another source, we will deal with that later

**Answers** (to Claude's questions: 1 Ticketmaster/SeatGeek, 2 free API keys, 3 full descriptions in a public repo,
4 DJs, 5 arts presenters and organizer pages, 6 window and area, 7 one run or repeated, 8 performer pages,
9 stopping and check-ins, 10 contacts):
> Phase 1 and check in is a good plan.
>
> Three linked tables is ok as long as we can still uniquely identify information as coming from one source with some kind of unique observation ID. We need to know that the venue details and performer information for an event came from one site so we can compare differences of venue, performer, and event descriptions for what we suspect is the same event across sites in the future.
>
> Make sure to identify which performer is headlining and who is opening. Headliners, if not specified, are always listed first and usually in larger font, while openers are listed after them. The last name in the list of performers at an event goes in stage first and the headliner, the first name in the list, is most important/known and performs last at the event.
>
> Don't worry about venue hours, just grab what you can.
>
> Question answers:
> 1) we can use them now.
> 2) free API keys can be used. Include in your report after phase 1 what sites offer free keys and if you can't create them. If you can, make them, if you can't I will while you work on other sources.
> 3) we want the full description text for all of this
> 4) use the same vinyl and composer rule for djs as before
> 5) do not use arts presenters for now (we will have a separate venue website/calendar specific process later.  organizers and venues pages on ticketing platforms can be used now.
> 6) for this run only gather events in NYC five boroughs in December.
> 7) one run for now while we test the process. In the future we will probably do bulk runs once a week and smaller update runs daily.
> 8) if the link to the performer pages on the ticket/event sites is available on the event page grab it but do not explore each of those pages for events also. We will do a performer oriented process later.
> 9) that is the right approach, you can pause for big issues but otherwise an hourly check-in with progress and identified issues will be enough.
> 10) download the contact information for now, we probably won't use it but sometimes that will actually be the right information for an event so we want it
>
> If there are no other questions or suggestions, write the prompt.

Three changes Claude made in the prompt (Waverly then set up the private repo and token): full descriptions, bios and contacts go to a **private repo**
(`Music-Map-private`) with only ≤200-char excerpts and hashes public; API keys are signed up for by Waverly, not
Claude; robots.txt is recorded but not enforced, while active blocks are never evaded.

### Images — chat "NYC events collection prompt" (2026-12-03, during the collection run)
> In the future the event dataset creation step may need to get information from images. Where there are no performers listed in events on Dice, all of the details are probably in an image on the event page. What is the b st way of extracting that kind of information? Is that infrequent enough that it could be processed by ai without consuming too many resources? This is potentially also an issue when we start seeking information via Instagram and other social media sites.

> I don't want to pay for anything but want to incorporate some image checking into the download process we designed and ran earlier. Incorporate the free suggestions you just made for dealing with images into the event data download pipeline for event observations that seem to have no or very little data available, especially if they don't have performer information. Next time we run this I want the image analysis to kick in on those few remaining records.

Result: line-up text first, then free Tesseract OCR of flyers behind a gate (`musicmap/events/images.py`), run
automatically at the end of every collector. No paid vision model.

### Dedupe — same chat (2026-12-03, after the collection run)
**Request:**
> Great, thank you. Now write a prompt that will support you in deduplicating the dataset of events we have just created. Overlapping venue, date, time, performers, are among the strongest identifiers of a unique event because the same performers cannot occupy multiple values at once or play too frequently close together in time.  Consider known best methods for deduplicating this kind of information and identify the best approach for our dataset. We don't need to focus on location data now because we will link with our venue dataset later on. The goal here is to  identify all the unique events in our data so that we can later identify the best values available to represent each event (same as the process we went through with venues). Note and questions and suggestions prior to write the prompt to direct automating your deduplication of events data.

**Answers** (to: 1 early/late sets, 2 festivals, 3 venue evidence, 4 recurring nights, 5 targets ≤3% / ≤1%, 6 scope):
> Also use the identical links check to run through and identify where dates might have been misrepresented.
>
> In general, when links to specific websites are provided that is worth considering as an excellent way of confirming different mentions of performers, venues, or events refer to the same things. Incorporate that when possible (sufficient links in events being compared).
>
> Clarify what you mean by this: start-time gap, treating doors vs show time as close
>
> Early and late sets are two different events for this purpose.
>
> If I didn't specify an answer or comment proceed with your defaults
>
> Yes, use parent child for established groups of performances like festivals. Treat recurring events the same way.

**Mid-run instruction** (chat "Event dedupe matching rules", applied in iteration 4):
> From now on, even if the event IDs are different in the same source, if the two events share the exact-same-title, same-time, and same-venue pairs despite different ids, that can be considered a match but it should be flagged for review.
>
> Also, do not forget to incorporate exact external links as a matching tool. Most compelling is link to ticket sales but if performer or venue websire links match in addition to name that is a very strong indicator.

### Display — chat "Event dedupe matching rules" (2026-12-03, after the dedupe run)
**Request:**
> Great thank you. Now write a prompt that will allow you to automatically go through a process of selecting the best fields to use for each now identifies unique event. Fields to select a value for include: event name, performers, event time, event date, venue name, event description, ticket purchase link, event information link (to the source with the best information. Best values should be selected for each unique event from among all of the different versions of the datapoint that came from different sources. This will likely be very similar to what we did when selecting the best values for the venues. Note questions or suggestions before starting.

**Answers** (to: 1 description text and copyright, 2 fetching, 3 scope, 4 event name style, 5 venue name):
> 1) use the text as is to decide which is the best description field to use but also pick which text field is second best for that event. For now we will not use either but in the future we may generated an abbreviated description based on both to avoid legal issues.
> 2) ok, no restrictions needed.
> 3) for now treat all unique events to the same process and find the best fields for all of them.
> 4) favor a clean title but when there is consensus (or nearly) among the different sources, use that most popular version of the name.  If we can't confidently show venue, event, and performers we will not display that data so no need to do any sort of "headliner with support" fluff.
> 5). Yes, please keep that separate.
>
>
> Show status makes sense but only needs updating if the value is atypical (sold out, delayed, etc.)
>
> Rather than saying TBA, simply flag any ecords for which we don't have sufficient data to confirm the date. We will not display those events.
>
> It would be also nice to have some sort of reporting on how many of the events are mixing xy it z datapoints.
>
> Price and age policy should also be confirmed for an event by looking at the different sources that describe that event.  They should be disllay fields also.
>
> If there is nothing else to be asked or suggested, proceed with writing the prompt.

("mixing xy it z" was read as "missing x, y or z": the missing-field combinations report.)

**Map fit added:**
> Edit the prompt so that something is added to convey the confidence in each event being something that I would consider appropriate for my map (same idea as in the past: music event, non theater, only vinyl or composer dj, etc.).

### This playbook (chat of the display run, 2026-12-03)
> …just like we did for our work with venues, you will concisely collect all of the steps, source info, reasoning, prompts, analytical results, code and anything else that will be required to perform the download, deduplication, and best data identification for events again. Still ignore everything from the first pilot we tried and ignore our data visualization work for now. … Structure this however makes the most sense but it would be good to have something I can easily direct you to for future attempts at performing and improving this data gathering and cleaning process. It would be good to be approximately consistent with the structure and formatting of the location stage of the project wherever possible. We don't need to make copies of the actual data for now but need to be able to start from scratch using the same steps and processes to download new event data in the future. …

Answers: a separate events playbook like the venue one; keep the code on December for now (document how to change
the month); make the proposed scope calls rules and keep them in one list to improve over time
([music-scope.md](../music-scope.md)); quote the planning messages verbatim but flag that for cleanup; document the
weekly/daily runs only.
