# City Winery NYC (v_1e562402154d) — acceptance check

**Verdict: NOT ACCEPTED**

Recall came in under the 98% target, and the collector kept one event that looks like non-music.

## How the check was done
- The site's events JSON (`awsapi.citywinery.com/events?location=New York City&skip=0..128`) was read in the cloud browser, because the host is blocked for curl. It has the same 170 events as the rendered calendar at citywinery.com/pages/events/new-york-city.
- I built my own list of every Main Stage / Loft event from Jan 1 to Feb 28, 2027, in New York time: 80 events, 51 music and 29 non-music. The list is in /home/claude/check/cw_work/site.tsv and in sample.yaml.
- The Winery, City Vineyard and Oto Miru were excluded. So were NYE shows that start before midnight Dec 31 (they fall on Jan 1 in UTC).

## Recall: 49/51 = 96.1% (target ≥98%)
Missed music events:
- 2027-01-01 18:00 Main Stage — Chrisette Michele (sold out, $57.60), slug chrisette-michele-axtk11
- 2027-01-01 21:00 Main Stage — Chrisette Michele ($57.60), slug chrisette-michele-jrexmc

Cause: the site's seoSettings.tags for both shows say "Comedy", but `attributes.primary_genre` is R&B-Soul and Chrisette Michele is an R&B singer. The collector's comedy filter acts on the bad tag. Fix: prefer `primary_genre`/`secondary_genre` over the seo tags, or only drop on "Comedy" when `primary_genre` is also non-music.

## Non-music kept: 1 (borderline)
- 2027-02-03 The Loft — "The Soundcheck Diaries with Nitebob & Rich Nesin: Touring Tales, Truths & Teachings LIVE". This is a moderated storytelling/talk show about touring, not a performance. Its secondary_genre is Podcast; its seo tags are Rock/Pop.

Other borderline call: Adam Pally & The Nate Lang Band (Jan 23, Loft) is an improvised musical-comedy jam. The site tags it Comedy (primary_genre Rock). I count it as non-music, which agrees with the collector dropping it, so it does not change recall.

## Field check
- **All 50 rows checked against the site JSON:** date, start (UTC converted to NY), room, title, price_min (= startingPrice) and status (saleStatus soldOut → sold_out). **0 mismatches.** Every ticket_url slug equals the JSON `url`.
- **Ticket pages opened** (cloud browser): Trey Daniels (Main Stage, 01/05 7:30 PM), Joseph Arthur (Loft, 01/02 7:30 PM) and Raina Sokolov-Gonzalez (Loft, 01/18 7:00 PM). Each opened the right event, with matching date, time, room and title.
- **Price as a buyer sees it:** Joseph Arthur's Loft GA checkout shows "General Admission - Advanced $30.00" with fees listed separately ("Additional fees may apply after taxes"). So price_min is the face price **excluding fees**. Seated checkouts (Main Stage, and Raina in the Loft) need WebGL and would not render, so I could not see the buyer price for seated shows.
- **Shortfall vs the 15-row target:** only 3 ticket pages were opened. The field check across both rooms rests on the site's own JSON (all 50 rows), not on 15 ticket pages.

## Conventions and notes
- The status value is `sold_out` (underscore) in the CSV. sample.yaml uses "sold out".
- startingPrice 0 is written as null. The only case in the CSV is Boy Band Brunch, whose price is hidden.
- The site's Fred Hammond and Take Me to the River titles have trailing spaces. The CSV trims them, which is fine.
- The JSON timezone field says America/Detroit (same offset as New York). Description text sometimes has wrong weekdays (e.g. Gadan "Wednesday, February 19th"). The start timestamp is correct.

## Errors
1. Recall miss: 2 Chrisette Michele shows on Jan 1, caused by the site's mis-tag.
2. Non-music kept: Soundcheck Diaries on Feb 3 (borderline judgement).
