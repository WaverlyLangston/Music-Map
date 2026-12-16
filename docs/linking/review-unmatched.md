# Unmatched displayable performances — review list (2026-12-16)

76 of 2125 displayable performances have no map point. Data: `data/linking/review_unmatched.parquet` (top 3 candidates per event in `candidates`).

## By reason

| reason | events |
|---|---|
| constraint_conflict | 42 |
| venue_ineligible | 17 |
| one_signal_only | 12 |
| ambiguous | 3 |
| no_candidate | 2 |

## Recurring event-side venues (likely missing from or weak in the venue dataset)

| event-side venue | events | reason(s) | top candidate | eligible | candidate signals |
|---|---|---|---|---|---|
| Dizzy's Club | 38 | constraint_conflict | Dizzy's Club | True | name,location,platform |
| Chamber Music Society of Lincoln Center | 10 | venue_ineligible | Chamber Music Society of Lincoln Center | False | name,location,platform |
| judgy baby | 5 | one_signal_only | Judgy Baby | False | name |
| big bar | 4 | one_signal_only | BIG BAR | False | name |
| Jazz at Lincoln Center | 3 | venue_ineligible | Jazz at Lincoln Center | | False | name,location,platform |
| the laundromat | 2 | one_signal_only | The Laundromat | False | name |
| 314 Scholes | 1 | venue_ineligible | 314 Scholes | False | name,location,platform |
| Bowery Ballroom | 1 | constraint_conflict | Bowery Ballroom | True | name,location,platform,phone |
| David Geffen Hall, Lincoln Center | 1 | ambiguous | New York Philharmonic | False | name,location,platform |
| Jamaica Performing Arts Center | 1 | venue_ineligible | Jamaica Performing Arts Center | False | name,location |
| Elsewhere | 1 | ambiguous | Pioneer Works | True | name,location,platform,phone |
| David Rubenstein Atrium at Lincoln Center | 1 | ambiguous | David Rubenstein Atrium | True | name,location,platform |
| The Sultan Room | 1 | constraint_conflict | The Sultan Room | True | name,location,platform,website |
| Peoples' Symphony Concerts | 1 | constraint_conflict | The Town Hall | True | name,location,platform,phone |
| Michiko Studios | 1 | constraint_conflict | Michiko Studios | True | name,location,platform |
| The Theater at City Tech | 1 | venue_ineligible | The Theater at City Tech - NY | False | name,location |
| bellcave | 1 | no_candidate | — | None | nan |
| barzakh café | 1 | one_signal_only | Barzakh•Café | False | name |
| Washington Irving Auditorium | 1 | venue_ineligible | Washington Irving Auditorium | False | name,location,platform |
| p.i.t. (property is theft) | 1 | no_candidate | — | None | nan |

## Events

| date | event | event-side venue | reason | detail | top candidate |
|---|---|---|---|---|---|
| 2027-01-22 | Gražinytė-Tyla Conducts Shostakovich, Elgar & Britten | David Geffen Hall, Lincoln Center | ambiguous | next v_7f5e08a03cc8 name,location,platform score 10.0 | New York Philharmonic |
| 2027-01-29 | Samantha Crain | David Rubenstein Atrium at Lincoln Center | ambiguous | next v_8516db36f2c9 name,location,platform score 10.0 | David Rubenstein Atrium |
| 2027-02-06 | Tara Clerkin Trio | Elsewhere | ambiguous | next v_eb0c184e86fe name,location,platform score 11.5 | Pioneer Works |
| 2027-01-02 | Dan Nimmer Trio | Dizzy's Club | constraint_conflict | another source names a different venue: donyc:Jazz at Lincoln Center | Dizzy's Club |
| 2027-01-03 | Dan Nimmer Trio | Dizzy's Club | constraint_conflict | another source names a different venue: donyc:Jazz at Lincoln Center | Dizzy's Club |
| 2027-01-05 | Salsa Meets Jazz | Dizzy's Club | constraint_conflict | another source names a different venue: donyc:Jazz at Lincoln Center | Dizzy's Club |
| 2027-01-06 | A Tribute to Jazz from Detroit: David Janeway Quintet | Dizzy's Club | constraint_conflict | another source names a different venue: donyc:Jazz at Lincoln Center | Dizzy's Club |
| 2027-01-07 | Robert Hurst Quartet feat. Special Guests | Dizzy's Club | constraint_conflict | another source names a different venue: donyc:Jazz at Lincoln Center | Dizzy's Club |
| 2027-01-08 | Robert Hurst Quartet feat. Special Guests | Dizzy's Club | constraint_conflict | another source names a different venue: donyc:Jazz at Lincoln Center | Dizzy's Club |
| 2027-01-09 | Robert Hurst Quartet feat. Special Guests | Dizzy's Club | constraint_conflict | another source names a different venue: donyc:Jazz at Lincoln Center | Dizzy's Club |
| 2027-01-10 | Robert Hurst Quartet feat. Special Guests | Dizzy's Club | constraint_conflict | another source names a different venue: donyc:Jazz at Lincoln Center | Dizzy's Club |
| 2027-01-11 | Future of Jazz Orchestra | Dizzy's Club | constraint_conflict | another source names a different venue: donyc:Jazz at Lincoln Center | Dizzy's Club |
| 2027-01-13 | Ertegun Jazz Hall of Fame: Celebrating Willie “The Lion” Smi | Dizzy's Club | constraint_conflict | another source names a different venue: donyc:Jazz at Lincoln Center | Dizzy's Club |
| 2027-01-14 | Spilata Live! | Dizzy's Club | constraint_conflict | another source names a different venue: donyc:Jazz at Lincoln Center | Dizzy's Club |
| 2027-01-17 | Lew Tabackin | Michiko Studios | constraint_conflict | event sources disagree on venue: dice:Michiko Studios @ 15 West 39th Street, New York City, New York 10018, United State | Michiko Studios |
| 2027-01-17 | Tribute to Pablo Casals feat. ESPRESSIVO! PIano Quartet | Peoples' Symphony Concerts | constraint_conflict | another source names a different venue: donyc:Peoples' Symphony Concerts | The Town Hall |
| 2027-01-18 | Matthew Whitaker | Dizzy's Club | constraint_conflict | another source names a different venue: donyc:Jazz at Lincoln Center | Dizzy's Club |
| 2027-01-18 | Leon Foster Thomas | Dizzy's Club | constraint_conflict | another source names a different venue: donyc:Jazz at Lincoln Center | Dizzy's Club |
| 2027-01-19 | Mark Sherman's Project 5 | Dizzy's Club | constraint_conflict | another source names a different venue: donyc:Jazz at Lincoln Center | Dizzy's Club |
| 2027-01-20 | Sachal Vasandani with Special Guest Geoffrey Keezer | Dizzy's Club | constraint_conflict | another source names a different venue: donyc:Jazz at Lincoln Center | Dizzy's Club |
| 2027-01-21 | Sachal Vasandani with Special Guest Geoffrey Keezer | Dizzy's Club | constraint_conflict | another source names a different venue: donyc:Jazz at Lincoln Center | Dizzy's Club |
| 2027-01-26 | Jihye Lee Orchestra | Dizzy's Club | constraint_conflict | another source names a different venue: donyc:Jazz at Lincoln Center | Dizzy's Club |
| 2027-01-27 | Anderson Brothers Play Early Ellington | Dizzy's Club | constraint_conflict | another source names a different venue: donyc:Jazz at Lincoln Center | Dizzy's Club |
| 2027-01-28 | James Carter | Dizzy's Club | constraint_conflict | another source names a different venue: donyc:Jazz at Lincoln Center | Dizzy's Club |
| 2027-01-29 | James Carter, Cyrus Chestnut, Reginald Veal, Ali Jackson | Dizzy's Club | constraint_conflict | another source names a different venue: donyc:Jazz at Lincoln Center | Dizzy's Club |
| 2027-01-30 | James Carter, Cyrus Chestnut, Reginald Veal, Ali Jackson | Dizzy's Club | constraint_conflict | another source names a different venue: donyc:Jazz at Lincoln Center | Dizzy's Club |
| 2027-01-31 | James Carter, Cyrus Chestnut, Reginald Veal, Ali Jackson | Dizzy's Club | constraint_conflict | another source names a different venue: donyc:Jazz at Lincoln Center | Dizzy's Club |
| 2027-02-01 | Ted Nash Big Band | Dizzy's Club | constraint_conflict | another source names a different venue: donyc:Jazz at Lincoln Center | Dizzy's Club |
| 2027-02-03 | Antonio Hart Quartet | Dizzy's Club | constraint_conflict | another source names a different venue: donyc:Jazz at Lincoln Center | Dizzy's Club |
| 2027-02-05 | Charlie Spulveda & The Turnaround | Dizzy's Club | constraint_conflict | another source names a different venue: donyc:Jazz at Lincoln Center | Dizzy's Club |
| 2027-02-06 | Charlie Spulveda & The Turnaround | Dizzy's Club | constraint_conflict | another source names a different venue: donyc:Jazz at Lincoln Center | Dizzy's Club |
| 2027-02-07 | Charlie Spulveda & The Turnaround | Dizzy's Club | constraint_conflict | another source names a different venue: donyc:Jazz at Lincoln Center | Dizzy's Club |
| 2027-02-08 | Trombocalist Big Band | Dizzy's Club | constraint_conflict | another source names a different venue: donyc:Jazz at Lincoln Center | Dizzy's Club |
| 2027-02-09 | Fat Tuesday with Alphonso Horne and the Gotham Kings | Dizzy's Club | constraint_conflict | another source names a different venue: donyc:Jazz at Lincoln Center | Dizzy's Club |
| 2027-02-10 | Ben Markley Big Band | Dizzy's Club | constraint_conflict | another source names a different venue: donyc:Jazz at Lincoln Center | Dizzy's Club |
| 2027-02-15 | Kalí Rodríguez-Peña & The New Cuban Masters with Godwin Loui | Dizzy's Club | constraint_conflict | another source names a different venue: donyc:Jazz at Lincoln Center | Dizzy's Club |
| 2027-02-15 | Nemzzz | Bowery Ballroom | constraint_conflict | event sources disagree on venue: allevents:Mercury Lounge - NY @ 217 East Houston Street, New York, NY / donyc:Bowery Ba | Bowery Ballroom |
| 2027-02-16 | University of Miami | Dizzy's Club | constraint_conflict | another source names a different venue: donyc:Jazz at Lincoln Center | Dizzy's Club |
| 2027-02-17 | Russell Hall and The East Side Pirates present: “The Wildcar | Dizzy's Club | constraint_conflict | another source names a different venue: donyc:Jazz at Lincoln Center | Dizzy's Club |
| 2027-02-18 | Turn the Music Up: The Azar Lawrence Experience Celebrates J | Dizzy's Club | constraint_conflict | another source names a different venue: donyc:Jazz at Lincoln Center | Dizzy's Club |
| 2027-02-19 | Turn the Music Up: The Azar Lawrence Experience Celebrates J | Dizzy's Club | constraint_conflict | another source names a different venue: donyc:Jazz at Lincoln Center | Dizzy's Club |
| 2027-02-20 | Turn the Music Up: The Azar Lawrence Experience Celebrates J | Dizzy's Club | constraint_conflict | another source names a different venue: donyc:Jazz at Lincoln Center | Dizzy's Club |
| 2027-02-22 | Joe Block Big Band | Dizzy's Club | constraint_conflict | another source names a different venue: donyc:Jazz at Lincoln Center | Dizzy's Club |
| 2027-02-23 | NYU Wayne Shorter Ensemble | Dizzy's Club | constraint_conflict | another source names a different venue: donyc:Jazz at Lincoln Center | Dizzy's Club |
| 2027-02-25 | Dame Atlas | The Sultan Room | constraint_conflict | sources name two venues: v_90013d986e92 (name,location,platform) also matches by its shown name | The Sultan Room |
| 2027-01-02 | Perfect Nails, Noise Nomads, Charmaine Lee | p.i.t. (property is theft) | no_candidate | no venue shares a key or sits nearby | nan |
| 2027-01-13 | Aaron Pond, Nick Dunston, Sunjay Jayaram & Jeremiah Cossa | bellcave | no_candidate | no venue shares a key or sits nearby | nan |
| 2027-01-03 | Matthew Shipp + Daniel Carter | judgy baby | one_signal_only | best has name only | Judgy Baby |
| 2027-01-03 | Eyal Maoz Band | big bar | one_signal_only | best has name only | BIG BAR |
| 2027-01-09 | Katy Pinke, Jetties, Oli D Remembers, the Star Family Singer | the laundromat | one_signal_only | best has name only | The Laundromat |
| 2027-01-10 | Jonathon Haffner Band | big bar | one_signal_only | best has name only | BIG BAR |
| 2027-01-10 | Myra Melford + Lesley Mok | judgy baby | one_signal_only | best has name only | Judgy Baby |
| 2027-01-17 | A Different Jonathon Haffner Band | big bar | one_signal_only | best has name only | BIG BAR |
| 2027-01-24 | Joey Van Leeuwen & Co, alana amore colvin, Andy Thielen | barzakh café | one_signal_only | best has name only | Barzakh•Café |
| 2027-01-24 | Erika Dohi + iiisa | judgy baby | one_signal_only | best has name only | Judgy Baby |
| 2027-01-31 | Dan Tepfer + Kevin Sun | judgy baby | one_signal_only | best has name only | Judgy Baby |
| 2027-02-05 | Marc Edwards & Slipstream Time Travel, Dylan DelGiudice, Aar | the laundromat | one_signal_only | best has name only | The Laundromat |
| 2027-02-07 | James Carney + Michaël Attias | judgy baby | one_signal_only | best has name only | Judgy Baby |
| 2027-02-07 | Peter Evans, Aaron Dugan Trio (w/ Reid Taylor, Mike Pride) | big bar | one_signal_only | best has name only | BIG BAR |
| 2027-01-07 | Wynton Marsalis | Jazz at Lincoln Center | venue_ineligible | venue_ineligible: address_not_shown | Jazz at Lincoln Center | |
| 2027-01-13 | POSTPONED: James Tonic: The Safety Tour | The Theater at City Tech | venue_ineligible | venue_ineligible: name_not_shown | The Theater at City Tech - NY |
| 2027-01-14 | Beethoven Piano Sonatas IV | Chamber Music Society of Lincoln Center | venue_ineligible | venue_ineligible: address_not_shown | Chamber Music Society of Lincoln Center |
| 2027-01-15 | Beethoven Piano Sonatas IV | Chamber Music Society of Lincoln Center | venue_ineligible | venue_ineligible: address_not_shown | Chamber Music Society of Lincoln Center |
| 2027-01-21 | Folk, Blues, and Spirituals | Jazz at Lincoln Center | venue_ineligible | venue_ineligible: address_not_shown | Jazz at Lincoln Center | |
| 2027-01-26 | Beethoven Piano Sonatas V | Chamber Music Society of Lincoln Center | venue_ineligible | venue_ineligible: address_not_shown | Chamber Music Society of Lincoln Center |
| 2027-01-27 | Beethoven Piano Sonatas V | Chamber Music Society of Lincoln Center | venue_ineligible | venue_ineligible: address_not_shown | Chamber Music Society of Lincoln Center |
| 2027-01-28 | Daniel Phillips, violin | Chamber Music Society of Lincoln Center | venue_ineligible | venue_ineligible: address_not_shown | Chamber Music Society of Lincoln Center |
| 2027-01-30 | Juilliard String Quartet | Washington Irving Auditorium | venue_ineligible | venue_ineligible: name_not_shown | Washington Irving Auditorium |
| 2027-02-03 | Grieg's Quartet in G minor for Strings, Op. 27 | Chamber Music Society of Lincoln Center | venue_ineligible | venue_ineligible: address_not_shown | Chamber Music Society of Lincoln Center |
| 2027-02-05 | Portraits of Bards, Titans, and Legends | Jazz at Lincoln Center | venue_ineligible | venue_ineligible: address_not_shown | Jazz at Lincoln Center | |
| 2027-02-10 | Mozart's Quartet in D minor for Strings, K. 421 | Chamber Music Society of Lincoln Center | venue_ineligible | venue_ineligible: address_not_shown | Chamber Music Society of Lincoln Center |
| 2027-02-12 | Modeselektor | 314 Scholes | venue_ineligible | venue_ineligible: name_not_shown | 314 Scholes |
| 2027-02-17 | Mozart's Quintet in E-flat major for Horn, Violin, Two Viola | Chamber Music Society of Lincoln Center | venue_ineligible | venue_ineligible: address_not_shown | Chamber Music Society of Lincoln Center |
| 2027-02-23 | Mozart and the Piano | Chamber Music Society of Lincoln Center | venue_ineligible | venue_ineligible: address_not_shown | Chamber Music Society of Lincoln Center |
| 2027-02-24 | Riddim Section Presents: William Cepeda | Jamaica Performing Arts Center | venue_ineligible | venue_ineligible: not_music_candidate | Jamaica Performing Arts Center |
| 2027-02-24 | Mozart's Fantasia in C minor for Piano, K. 475 | Chamber Music Society of Lincoln Center | venue_ineligible | venue_ineligible: address_not_shown | Chamber Music Society of Lincoln Center |
