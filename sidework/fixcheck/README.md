# fixcheck: trying the title review's five collector fixes

Side work (vet-venue-map-work), branch `fixcheck` only. Nothing here is wired into the pipeline or merged to main.

The title review (Dec 18) proposed five collector fixes. `fixes.py` writes each as a plain function over one saved event
page, so they can be scored before anyone changes a collector:

1. F1 names from DICE's Lineup block, the page's structured performer list and the full description
2. F2 performers from the title: main's `title_acts()` plus extra series words, with a looser gate than ES12
3. F3 show time over doors time; price from DoNYC's "Tickets:" line, "free" and "suggested donation"
4. F4 the Eventbrite API's own event address kept as the ticket link; a structured performer that is exactly the venue dropped
5. F5 each night of a run as its own event

Scoring:
- `sheet_eval.py`: the 127 sheet rows (`truth.csv`: Waverly's rows and the page-checked "Claude's version" tab), on the
  pages saved by sidework/titlecheck on Dec 18.
- `venues_eval.py`: the other Jan–Feb events at the same venues (`pages.json`), against what the map shows and what other
  sources record for the same event.
- `data_eval.py`: F4 and F5 over every stored event.

Run: put `all` (save pages, then score) or `evaluate` (score only) on the first line of `run.txt` and push to `fixcheck`.
Outputs land on the `fixcheck-out` branch.

Caution: F1–F3 were adjusted while looking at the sheet's pages, so their sheet scores flatter them; the other events
are the fairer test.
