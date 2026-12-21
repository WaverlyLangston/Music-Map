# v_e4dbe1c630bb — acceptance, 2026-12-20, checker agent (genre round)

Stability: runs 50686508320 vs 50688222411, identical slots and fields.

## Groove `v_e4dbe1c630bb`: failed

**Page formats covered:**
- the Eventbrite organizer list (today's snapshot, plus live series pages)
- single event pages
- series pages, using the "Check availability" date picker and the time list
- child event URLs. A child URL such as `…-2004684721968` opens the parent series page and works.

The club's own `/music-calendar` widget renders nothing in the snapshot.

**Recall:**
- **Single shows:** all 22 Jan–Feb single shows on the organizer list are in the collector output with the right dates and times. 1 Hit Summer Sun Jan 3 at 7:00 pm was confirmed in its date picker.
- **Series dates confirmed live in the picker:**
  - Black Soul Experience, Friday series: Jan 1 at 21:30 and 23:30
  - Black Soul Experience, Sunday series: Jan 3, 10, 17, 24 and 31 at 21:00 and 23:00, with no Sundays in February
  - Sonic Bullet: Jan 2, 9 and 30, Feb 6 and 20
  - Knockouts: Jan 8, Feb 5 and Feb 19 (the other date is Mar 19)
  - Sugar Park: Jan 29 and Feb 12 (the other date is Mar 5)
- **Series counts consistent with the organizer list's "and N more" set counts:** Throwback Thursday (8 sets), Femmes (4), Purple Gravy (2), Michael Williams (2) and Bonafide Crew (2).
- **Not opened:** UNLTD. The organizer list says 8 sets and the collector has 4 (Jan 22 and Feb 26). Every other series' leftover dates turned out to be in March, so there may well be no miss here, but I did not check it.

No invented dates were found. Recall is ≥98% on everything I checked.

**Field precision** (13 rows):

| field | correct / checked |
|---|---|
| date | 13/13 |
| start | 11/11 (Sonic Bullet set times not read: the picker's time list did not load) |
| doors | 13/13 (18:00 / 14:00 where the agenda shows doors; empty for series) |
| price | **9/12** (see E1) |
| performers | 10/12 (2 blanks where the page has a lineup or act name; see N2) |
| ticket_url | 13/13 (the Eventbrite page itself) |
| event_name | 13/13 |
| age | not scored: the page text is conditional ("21+ from 9PM onwards") and the collector leaves it blank, which is acceptable |

**Errors:**
- **E1. Price on the Sunday Black Soul Experience rows is wrong.** This affects 10 rows: Jan 3, 10, 17, 24 and 31, each at 21:00 and 23:00.
  - Page: ticket price "Free". The description says "$10 music charge at the door for Fridays, Saturdays, and holiday Sundays".
  - Collector: price_raw is that sentence, with price_min = price_max = 10 and free empty.
  - On ordinary Sundays there is no $10 charge, so price_min/max 10 is a wrong value. Expected: Free/0, or a blank price. Checked: Jan 3 at 21:00 and 23:00, and Jan 31.
  - Jan 17 (the Sunday before Martin Luther King Jr. Day) might count as a "holiday Sunday". That one is ambiguous.

**Notes (not counted against precision, but worth fixing):**
- **N1. Michael Williams, Feb 13.** Price is blank, but the page shows ticket "Free" and its description has no cover text. Blank is acceptable, but Free is available. This is from today's snapshot, not a live check.
- **N2. Performers left blank where the page names the act.**
  - Seven Teller (Phish at MSG Pre-Party): the page's Lineup section says "Seven Teller", but the "party" exclusion in the title pattern drops it.
  - 1 Hit Summer: the "summer" exclusion drops it.
  - Blank is better than a wrong value, but the Eventbrite Lineup block could fill these.
- **N3. Trojan Horns.** The Lineup section reads "Trojan Horns Brass Band" (headliner), while the collector has "Trojan Horns" from the title. The price_max of 32.22 was not verified, because the ticket tiers were not opened.
- **N4. Knockouts series.** The page price range is "$0 - $25.95" (reservation or table tiers), and the collector records the "$10 cover charge at the door" from the description. That is a defensible reading of what the site states.
- **N5. Free reservation pages as ticket_url.** On Free Groove series, the Eventbrite page is a general-admission reservation ("This is a general admission reservation…"). Under the rule that reservation links are not ticket links, this is arguable. I left it unscored because it is the venue's own booking channel and the contract accepted it in earlier rounds. The coordinator should decide.
- **N6. Brass Queens, Jan 16.** All three acts are marked "headliner". The Lineup section lists them without roles, so co-headlining is acceptable.


## Re-check 2026-12-20 (after config v6, eventbrite_org v8): accepted
Fixes confirmed 3/3 (Sunday prices blank; Seven Teller and 1 Hit Summer performers); Friday Black Soul Experience,
Sonic Bullet, Siibii, Michael Williams right on every field; UNLTD dates match its picker. Runs 50707675350 /
50708353257 stable. Notes: [genre-round-recheck.md](genre-round-recheck.md).
