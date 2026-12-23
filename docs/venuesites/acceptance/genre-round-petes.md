# Acceptance check: Pete's Candy Store (v_5840e2cb3396)

**Verdict: NOT ACCEPTED.** One non-music event was kept. Recall and fields are perfect.

- Source: https://www.petescandystore.com/calendar. I read it through WebFetch and then read the whole page in the cloud browser; both gave the same list. The page shows no year; the weekdays match 2027.
- My independent list for Jan 1 – Feb 28, 2027 has 130 events: 84 music, 42 non-music, 4 unclear.
- The CSV has 89 rows: the 84 music events, the 4 unclear ones, and 1 non-music event. No duplicates, and no rows that aren't on the page.

## Recall
- Music events: 84 of 84 = **100%**. Each one matches on date, start time and exact title.
- Counting the 4 unclear events as music too: 88 of 88.

## Field check
I checked all 89 rows, not just a sample of 15. Date, start and title_raw match the page exactly in every row.
- performers equals title_raw in every row.
- price_min is blank in every row, which follows the convention. The page says all shows are free, with a $10 suggested donation.

## Non-music events kept (precision errors)
- **2027-01-14 19:00 "Agora"**: an AI discussion. The description says "we're sitting down with Senior AI reporter Emily Forlini". It's a talk, not music.
  - Fix: exclude it with a keyword such as "reporter", "sitting down with", or "AI is moving". A better option is a title stoplist for Pete's recurring non-music series, including "Agora".

## Music events wrongly dropped
- None.

## Unclear events (the collector keeps them; not counted as errors)
None of these has a description:
- 01-05 19:00 "The Girls Room". Its only link is an Instagram account, betsyviral. The 7pm slot is often used for comedy or talk shows.
- 01-06 22:00 "Shirley's Temple": a lesbian night, "Let's patio, dance, and drink". It's a social dance night with no DJ named. It's comparable to Hump Night, which I counted as music because it is a DJ party.
- 02-09 19:00 "Am I The Villain?". It recurs monthly at 7pm on Tuesdays and the title sounds like a comedy or storytelling show.
- 02-27 18:00 "Michael John Ciszewski: Titanic 2". The title sounds like a theatre or comedy show.

## Other notes
- The 42 dropped non-music events are all correct drops:
  - comedy: Numbskull, Loose Lips, Raspy Girls, Abelardo & Friends, Sweetooth, 100%
  - poetry and readings: Dead Pete's Society, Priyo, Pete's Reading Series, Silent Writing Happy Hour
  - trivia and talks: Trivia, Trivia Finals, Biology on Tap
  - other: Yoko Nips pop-up, I Hate My Phone workshop, Some Fun Lines, Chestnut storytelling
- The Sunday 5pm "Open Mic" is a music open mic ("music starts at 5pm"). It is excluded under the open-mic convention, so I don't count it as a recall miss.
- Hump Night has a dice.fm link, but ticket_url is blank for it. This is minor.
- February has few events because the recurring series aren't posted yet. That is a property of the source, not a collector problem.
