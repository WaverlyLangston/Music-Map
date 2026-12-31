# Collector review list

Collectors that need a person or a repair, asked for by Waverly on 2026-12-29. First filled from refresh-2026-12-28.
Add a row whenever a run flags a collector; when it is settled, move the row to "Settled" with the date and what was done.
Never fix a row by getting around a block. Sites that refuse us: [blocked-sites.md](blocked-sites.md). Readers tried and turned down: [rejected.md](rejected.md).

**Priority:** 1 = shows are missing or wrong on the map now · 2 = some shows may be missing · 3 = watch, or probably correct.

## Not working
| P | Collector | Id | What happened | Next step |
|---|---|---|---|---|
| 1 | Five Spot Jazz | v_08435fd0cd15 | Site rebuilt after December 7. The old `/upcomingshows` is 404; the new `/calendar` loads its shows by script from SquadUP, whose robots.txt disallows `/api` and which answered our reader with a bot check. 14 shows → 0. NYC Jazz Record supplies 31 nights | **Needs repair; left as is for now (Waverly, 2026-12-29).** Reader off, print listing used. When picked up: ask the venue for a feed or permission (info@fivespotjazz.com), or add shows Waverly copies in. Running the page's JavaScript is not a fix: it calls the same closed SquadUP address |
| 1 | Zinc Bar | v_eeb3b10ce2d4 | HTTP 403 from Actions, as before | Ask the venue; aggregators cover it meanwhile |
| 1 | Kaufman Music Center | v_918e3aa1bee8 | Two separate causes. The site answers with a bot check on some runs (2 of the last 3). On the run it let through, a bug in our reader (a roster line overwrote the event) stopped it; fixed 2026-12-29 with a test. Five shows were also held because two names compete for the hall | Re-read 2026-12-29 (run 52461626272) met the bot check again, so the fix is untested on the live site. Do not retry around it: ask the venue, or leave it to other sources |
| 2 | Talon Bar | v_9977cb6c3fbe | 4 shows → 0, no error. Built, never accepted | Look at the site: is the calendar empty or moved? |
| 2 | Gottscheer Hall | v_cfbe73ff4553 | Calendar address is 404. Reader already rejected | Find the new calendar, or retire |
| 2 | Good Room | v_3a02f9582318 | No VenuePilot account id on the page | Find where the calendar moved |
| 3 | Roulette (second reader) | v_7e0fa4eada51 | No VenuePilot account id on the page. A duplicate: v_ffde622f68be reads Roulette correctly (21 shows) | Retire this one |

## Working, but shows can be missing
| P | Collector | Id | What happened | Next step |
|---|---|---|---|---|
| 1 | Alphaville | v_61b7b0024a4a | DICE's venue list stops at 30 events, before the end of February | Fill the rest from the general DICE source; note the last date covered |
| 1 | Public Records | v_b2857b248dec | Same 30-event cut | Same |
| 1 | Cassette | v_04af15624cf5 | Same 30-event cut | Same |
| 1 | Xanadu | v_90013d986e92 | Same 30-event cut. Kept on Waverly's instruction (DICE is the ticket seller) | Same |
| 2 | Eventbrite API | eventbrite_api | Time limit reached before the last few of about 950 organizers; 378 new organizers queued | Finish the queue next run |
| 2 | JamBase | jambase | 2026-12-30: page-by-page reading fixed in code (branch `refresh-reader-fixes-2026-12-30`), but the site answers 403 at every address, three tries, so nothing is read | Needs a free API key (`JAMBASE_KEY`) or permission. Do not retry without one |
| 2 | ISSUE Project Room | — | The February 26 show on its site was not listed by the reader | Check why it was missed |
| 2 | Red Room at KGB Bar | — | Coverage not confirmed in this run | Check a sample |
| 2 | Brooklyn Society for Ethical Culture | — | Only about the first 12 events are read | Page through the rest |
| 2 | Ace Hotel | — | HTTP 403 | Leave to other sources |
| 2 | Crown Hill Theatre, Moondog HiFi, Dream Downtown | — | Coverage not confirmed in this run | Check a sample of each |
| 3 | MusicBrainz name check | performers | Rate limited; about 510 artists unchecked, so they have no card | Run the `mbretry` job |

## Listed nothing for January–February
No error; the calendar may simply be empty. Look once at each site.

| P | Collector | Id | Note |
|---|---|---|---|
| 1 | Union Hall | v_f19f4b8179a5 | A busy venue, so an empty list is doubtful |
| 1 | Purgatory | v_a1179def54d7 | 12 shows → 6 on the map, unexplained; reader already rejected |
| 2 | Cellar Dog | v_770d41a132fd | Reads fine; its calendar stops at December 31 |
| 2 | H0l0 | v_5dc906215dc9 | |
| 2 | Starr Bar | v_6b0524b532a0 | |
| 2 | Common Ground Bar | v_6a42bf3b431b | |
| 3 | Kato Sake Works | v_cab2b1ef19c6 | Reads fine; its calendar stops at December 27 |
| 3 | St. Mazie | v_5b220cc8140e | |
| 3 | Bar Milagro | v_2e45df7926f4 | |

## Wrong or untidy details
| P | Collector | What happened | Next step |
|---|---|---|---|
| 1 | Smoke, Birdland (music filter, not the readers) | Five Smoke "Countdown" nights were held as not music; the Marilyn Maye and Kurt Elling shows at Birdland are fixed (2026-12-30) | Correct the filter |
| 2 | Drom, Night Club 101, (Le) Poisson Rouge | With TicketWeb in, three shows are held for a missing performer (Lovesong, Motion Ward, a Phish after-party) | Read the act from the title |
| 2 | IBeam | The January 2 title does not separate the performers | Add a title pattern |
| 2 | Songkick | Some entries carry 2–7 am times; now treated as untimed | Watch |
| 2 | Brooklyn Paper | Wrong address for Brooklyn Steel; the odd address is now ignored | Watch |
| 3 | Arthur's Tavern | Start times were wrong; now read from each event's address | Watch next run |
| 3 | DoNYC | Ticket links printed without their subdomain; now repaired | Watch |

## Settled
| Date | Collector | Outcome |
|---|---|---|
| 2026-12-29 | OpenStreetMap places | Geofabrik, a separate company whose copy we used, disallows automated downloads in robots.txt. We now read OpenStreetMap's own file from its open AWS copy: 8,763 places, against 8,711 on December 2 |
| 2026-12-30 | TicketWeb (all venues) | Reads every page of each venue list. Passed: 1,369 shows in both passes, recall 99.7%, no wrong field ([retest.md](../refresh/refresh-2026-12-28/retest.md)). Live 2026-12-30 |
| 2026-12-30 | Berlin, Birdland, BrownstoneJAZZ | Address guess ignored (L8), music filter corrected (VS11b, CG3), venue added (vf035). Live 2026-12-30 |
