# Stage 6 — Event display info (December 2026)

Chooses the value the map shows for every display field of every deduplicated event, scores whether the event belongs
on the map at all, and decides which events are displayable. Code `musicmap/eventdisplay/`, data
`data/eventdisplay/`, docs `docs/eventdisplay/` ([METHODS](../eventdisplay/METHODS.md),
[audit](../eventdisplay/audit.md), [LOG](../eventdisplay/LOG.md), [missing](../eventdisplay/missing.md)).
Prompt: [prompts/06-event-display-prompt.md](prompts/06-event-display-prompt.md).

## Decisions and why
| Choice | Why |
|---|---|
| Displayable = date, venue, name and performers shown **and** fit class `fit`/`likely_fit` (Waverly) | A blank beats a wrong value; users act on what they see |
| Light link check of every candidate ticket/info URL in Actions (`eventdisplay` workflow), 2 s per host, blocks logged | The selling page is the best evidence for date, time, price and status |
| JSON-LD times converted to New York time; starts before 6 am belong to the previous night | Selling pages publish UTC; raw clocks produced "11 pm vs 6 pm" conflicts |
| Source-trust support with measured clock reliability (DoNYC 0.96 … NYC Jazz Record 0.88) | Same approach as venue display; reliability measured in the dedupe stage |
| Title variants grouped by containment, shortest shown | "X Quartet" and "X Quartet with sidemen" agree; the headline is the clean title |
| Performer penalties for title-split event wording and Songkick-only names | The two largest error classes in review |
| Map fit = logistic model on Claude's labels + hard rules (outside NYC, karaoke/dueling pianos/trivia, stand-up) | Many weak signals; a venue's share of curated-music and DJ listings is the strongest |
| Outside NYC → `out` (Claude's default) | The collection let in Berlin, Turin, NJ and Long Island events; the map is NYC-only |
| DJ-led club nights → out unless vinyl / composer / live evidence (collection rule) | Removes most RA and many Dice club listings — Waverly's call if that is too strict |
| Descriptions scored in Actions; only pointers, hashes and features committed | Private-text rule |

## Commands
```bash
python -m musicmap.eventdisplay.targets       # candidate URLs → link_targets.parquet; then Actions (triggers/eventdisplay.txt)
python -m musicmap.eventdisplay.build         # ~3 min
python -m musicmap.eventdisplay.calibrate fit # refit map fit from review/fit_labels.csv + audits
python -m musicmap.eventdisplay.report        # DuckDB views event_map / event_missing / event_fit_review, missing.md
python -m musicmap.eventdisplay.audit sample 4 ; … show 4 0 50 ; … rates 4
```

## Results (2026-12-03; quality figures are Claude's self-estimates)
- **6,956 events → 1,332 displayable** (1,330 performances, 2 festival parents). Not displayable: missing performers
  and/or name (largest), fit below `likely_fit`, 374 `date_unconfirmed` (316 series parents + 58 with conflicts).
- **Map fit:** fit 1,430 · likely_fit 771 · borderline 1,442 · unlikely_fit 2,369 · out 944. Out/unlikely
  categories: DJ non-vinyl 503, outside NYC 201, comedy 200, class/workshop 171, theatre 110, other 1,808.
- **Shown coverage:** date 94.6%, venue 86.1%, info link 77.8%, start 70.4%, name 64.9%, performers 53.6%, ticket
  link 50.1%, price 31.0%, age 14.0%, doors 11.0%, status 121 events (104 sold out, 10 rescheduled, 4 postponed, 3 cancelled).
- **Link check:** 11,628 URLs — 7,121 live, 2,954 redirected, 395 dead, 1,115 blocked (RA, Ticketmaster, some
  TicketWeb/AXS/SeeTickets), 43 errors; 5,224 links confirmed same event, 48 same name other date, 5 another event.
- **Final audit (237 events):** name 99.5% [97.3–99.9], date 100% [98.4–100], start 100% [97.7–100], venue 100%
  [98.3–100], ticket 100% [96.8–100], info 100% [97.8–100], price 100% [94.1–100]; **performers 92.8% [88.3–95.7]
  (target missed)**; map fit (displayable truly in scope) 98.3% [95.2–99.4]; 3 of 189 in-scope events missed.
