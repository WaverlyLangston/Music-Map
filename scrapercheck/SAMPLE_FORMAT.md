# Hand-checked sample format

One YAML file per collector: `scrapercheck/samples/<collector_id>.yaml` (the id of the config in
`config/venuesites/`). Every value is what a person saw on the venue's own live page, never what a scraper produced.

```yaml
collector: v_1205f1b20c0b          # config id
name: Bar Bayeux
checked_at: "2026-12-14T00:40Z"     # UTC, when the pages were read
checked_by: claude-hand-check       # who read the pages
pages:                              # pages opened for this sample
  - https://www.barbayeux.com/jazz
notes: "free text: how the page shows things, anything odd"
nights:                             # nights on which EVERY event the page lists was recorded (lets the
  - date: "2026-12-17"              #   scorer count missed and extra events); room only for multi-room sites
    room: null
events:
  - date: "2026-12-17"              # the night (America/New_York); a 1 AM set belongs to the night before
    starts: ["20:00", "21:30"]      # every set time the page shows, 24h local; [] if it shows no time
    room: null                      # room / stage name on multi-room sites, as the page shows it
    page: https://...               # page where these values were read
    event_url: https://...          # the event's own page link on the site, or null
    title_raw: "THURS 8 & 9:30 Billy Mintz w/Adam Kolker, Roberta Piket, Jeremy Stratton"
    event_name: "Billy Mintz w/Adam Kolker, Roberta Piket, Jeremy Stratton"   # title without a leading day/date/time
    performers: [Billy Mintz, Adam Kolker, Roberta Piket, Jeremy Stratton]    # listed order
    performers_from: title          # lineup (a list or lineup field on the page) | title (names only in the title)
    price: {free: true, min: null, max: null, text: "No cover"}
    ticket_url: null                # purchase link the page gives; null = none shown
    doors: null                     # "19:00" or null
    status: scheduled               # scheduled | cancelled | postponed | sold_out
    age: null                       # "21+", "18+", "all ages" or null
    performer_links:                # optional: links the page gives per performer
      Billy Mintz: {website: https://...}
    unsure: []                      # fields recorded but too ambiguous to score
    music: false                    # optional: the checker judged this a non-music night (not scored as a miss)
    note: ""
```

Rules
- A key that is **missing** was not checked and is not scored. A key set to **null** means the page shows nothing for
  it, so the scraper should leave it empty.
- Record only what you confirmed on the venue's own page (or the ticket page it links/embeds). Anything ambiguous goes
  in `unsure` with a note, never a guess.
- Times are the venue's local clock. If a page renders times in the browser's time zone, convert and say so in `note`.
- `price.min`/`max` are the numbers shown (advance and door: min is the lowest, max the highest); `free: true` only when
  the page says free / no cover; `text` is the price text as shown.
- Samples expire: an event whose date has passed is skipped (the site usually drops it), and a sample with no future
  events left is reported as expired and needs a new hand check.
- Nights outside the scrape window (`VENUESITE_START`–`VENUESITE_END`, December 2026 by default) are skipped.
- Nights the collector's own config drops on purpose (its `exclude_title_all` / `exclude_title` filters, or a
  title-only `include_title` music filter) are listed as "not scored" rather than counted as misses. Mark a night
  `music: false` when you judge it non-music but the config can't tell from the title (e.g. a DICE food pop-up).
