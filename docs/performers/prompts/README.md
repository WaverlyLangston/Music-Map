# Prompts — performer pipeline

> **Only copies.** The Project copies of these prompts were removed on 2026-12-05; these files are the prompts.
> They are verbatim, so the paths inside them predate the 2026-12-05 reorganisation: `docs/<stage>/` and
> `docs/playbook/<pipeline>/` are now `docs/<pipeline>/<n>-<stage>/`, and `data/venuefix/corrections.csv` is
> `data/curated/venues.csv`. To rerun a stage, use the start messages in the top README ("How to run").

The build prompts are verbatim copies of the Project docs (`claude/*.md` in the claude.ai "Venue App" Project). Each
was written in a planning chat from Waverly's request and answers, then run in a fresh chat with a one-line start
message. The prompts were not revised after the runs: their paths are as they were then (stage files were
`docs/performers/README.md` / `05-performer-display.md`, data `data/performers/display/`; now
[../1-identify/playbook.md](../1-identify/playbook.md), [../3-display/playbook.md](../3-display/playbook.md), `data/performerdisplay/`). What to
change is in [../lessons-learned.md](../lessons-learned.md).

| Stage | Build prompt | Project doc | Start message |
|---|---|---|---|
| 1. Identify (+ 2. Consolidate, added mid-run) | [01-performer-dataset-prompt.md](01-performer-dataset-prompt.md) | `claude/performer-dataset-prompt.md` | `Read claude/performer-dataset-prompt.md and build the performer dataset.` |
| 3. Display | [03-performer-display-prompt.md](03-performer-display-prompt.md) | `claude/performer-display-prompt.md` | `Read claude/performer-display-prompt.md and build the performer display values.` |

**To start a new run:** "Read `claude/performer-pipeline-record.md`, then follow `docs/performers/README.md`
and update the performer dataset, ledger and display values for <month>." The prompts point at December 2026 counts;
the run order and current rules are in the playbook.

**Cleanup flagged for later (Waverly, 2026-12-03):** the messages below are quoted word for word, as in the venue and
event playbooks; tidy or summarise them in a later pass.

## Planning-chat messages (Waverly, verbatim)

### Identify — chat "Authoritative performer dataset" (2026-12-03, after the event display run)
**Request:**
> Now we are going to compile a smaller "authoritative" performer dataset. Based on the data gathered in the events search process we want to store a list of unique performers for which we are nearly certain that we have the correct information. That means we have the name correctly presented and related to the correct website links and one or several descriptions of the group. For his smaller group of performers we are certain on, unique IDs will let us relate them to events track where they have played in the past and where they will play in the future. This dataset needs the highest level of certain. In the future it will accommodate information submit by the performers and use that as the most authoritative type of info, followed by out estimated certainty. Super strong or exact link matches with performance confirmation across multiple sources are required. It is ok to be strict as this dataset will be smaller and grow over time. Provide suggestions and questions in order to write a prompt which will let you carry out this assignment.

**Answers** (to: 1 size, 2 performance proof, 3 anchor links, 4 eligibility, 5 descriptions, 6 variants, 7 fetching
and APIs, 8 which events, 9 submissions, 10 review):
> Your approach sounds good. Regarding questions:
> 1) size is not important, focus on accuracy over everything else
> 2)after a link match one performance is fine
> 3) exact Instagram, website, or streaming links count
> 4)no regional or style requirements for performers,
> 5) bios can be stored for generating others later, just like event descriptions.
> 6) keep variants separate for now
> 7) yes
> 8) only link displayable events
> 9) leave submissions for later
> 10) check all of those claimed to be a high confidence exact match yourself b

**Revision:**
> I don't have Spotify and don't want to pay for an account or API key.
>
> For question 10 I meant to say that you should review all of the performers we are claiming to have a high degree of certainty on.
>
> Revise the prompt as needed based on this.

### Consolidation — chat "Performer dataset build" (2026-12-03, during the run)
> For the current list of confirmed performer identities yes, we want a pair of links that line up with names that match and events that relate from different sources.
>
> But, we need to maintain a dataset of observed performer names and their associated  performer website and streaming links.  after this initial pass we will compare future events against this dataset and, if names and website/streaming links (and additional information when possible) align we will start assigning confidence to more performers. Basically, if we see the same performer names associated with the same links more than once, we can increase our confidence the information is unique and that our performer unique id is related to data for the same performer. Does that make sense? Ask questions and make suggestions as needed.

> Agreed more than once should be independent events not repeats.
>
> I'm not sure different id systems makes sense, it might make it more difficult tracking over time when an id changes. Wouldn't another field of yes/no confirmed and/or another field of confidence level with the accurate uniqueness. Or, do you mean that all observations have a unique id and when a confirmation of hhgh enough level is made a new uniqueid is made compiling all of the information determined to be accurate to that performer and out in a new dataset? That might make sense.
>
> For confirmed later let's increase in a scale with two sources or separate eventsbeing probable, 3 being very likely, and four being highly certain.
>
> Add them to open items, we will probably attempt another cleaner version of this task soon.
>
> Labels, agents, and members change more often than group/performer names so let's stick with performer names, affiliated links to their devoted website and streaming sites, as the highest quality signals. Definitely keep track of all the unique id that other websites use for the performers so we can use their deduplication efforts to support our own. We definitely want genre information whenever it is available.

Result: one `performer_id` per entity for life, with `confirmed` and `confidence_level` as fields (Claude's reading of
the two options), `data/performers/ledger/`.

### Display — same chat (2026-12-03, after the ledger)
**Request:**
> Once a performer is on the highly certain list, if there is an event with the correct name and link listed we will consider that a good link, we just want to generate some confidence in the correct links going with names in our dataset first.
>
> Now, just like we did with venues and events, write a prompt to evaluate our new cleaner dataset of most likely correct performer-datapoints to select from the different versions of each performer's data points to pick the best values to use in the user facing portion of the map. This is the best format of name, best links (socials, websites, and steaming), and best genre, buo, and ot r descriptive information. This should be easier than the venues and events because we have fewer records to work with and probably less variation since we're already confident in the data selected. Questions and suggestions before proceeding with writing the prompt please.

**Answers** (to: 1 which performers, 2 one-off or rerunnable, 3 name styling, 4 links, 5 genre, 6 bio, 7 other fields,
8 freshness, 9 quality bar, 10 output):
> 1) just confirmed and highly certain for now
> 2) well do a run now on what we have but will eventually need a version to apply to the dataset as it is updated over time. Confirmed matches might locate better data values for a performer in the future and we will want to retrieve that information to improve our dataset.
> 3) use the styles that the performer seems to prefer to use for themselves on their profiles. We defer to their style on their media prior to other parties representing them.
> 4) there should only ever be one linked per site for each performer, that's how we know it is the performer we think it is. Keep Instagram and ticketing sites out of this for now.
> 5) skip genres for now
> 6) just pick the best two bios, nothing needs to be done with them yet
> 7) don't add any of that for now
> 8) skip all of this for now too
> 9) we already know this information is appropriately assigned so it is more just confidence in portraying the name the way the performer wants and the cleanest link format
> 10) just make sure we have the unique identifiers so we can match easily

### This playbook — chat of the display run (2026-12-03)
> Great, thank you. We will develop the performer database over time, focusing on accuracy, and AI will contribute 100% accurate information from the artists themselves over down the road. When we have that kind of high quality data we will improve our map event listings with better information if we can be sure the match is right and our information is better. More often, however, we will represent the events on our map as they come in through our download, deduplicated, and display selection process. Now, as we've done with the venue and event work, consolidate the last performer data focused steps (this and last two chats or so) so that we can incorporate it into the workflow. Materials should be similarly structured and compatible with the test of the materials in the repo. All of the information needed to repeat these steps and rerun checks for performer information, deduplication and consolidation of performers, and selection of the best values for representing performers should be portrayed in this material. Also, make sure the repo is staying organized in a way that we can clearly identify and utilize all of these different processes going forward. Give notes and questions before you begin.

> Go with your defaults and update README.md to say where the files moved to.

Defaults taken: a separate performer playbook; the venue playbook moved to `docs/venues/README.md/` with
`README.md` as the index of all three; display data moved to `data/performerdisplay/` (outputs
byte-identical after the move); split performer ids documented, not fixed; a Project run record
`claude/performer-pipeline-record.md`; verbatim quotes.
