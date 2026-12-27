# Unmatched displayable performances — review list (2026-12-27)

84 of 3246 displayable performances have no map point. Data: `data/linking/review_unmatched.parquet` (top 3 candidates per event in `candidates`).

## By reason

| reason | events |
|---|---|
| venue_ineligible | 45 |
| constraint_conflict | 20 |
| one_signal_only | 16 |
| no_candidate | 2 |
| ambiguous | 1 |

## Recurring event-side venues (likely missing from or weak in the venue dataset)

| event-side venue | events | reason(s) | top candidate | eligible | candidate signals |
|---|---|---|---|---|---|
| Jazz at Lincoln Center | 13 | venue_ineligible | Jazz at Lincoln Center | | False | name,location,platform |
| Chamber Music Society of Lincoln Center | 10 | venue_ineligible | Chamber Music Society of Lincoln Center | False | name,location,platform |
| David Rubenstein Atrium | 9 | constraint_conflict | David Rubenstein Atrium | True | name,location,platform,website |
| judgy baby | 5 | one_signal_only | Judgy Baby | False | name |
| big bar | 4 | one_signal_only | BIG BAR | False | name |
| Refuge | 3 | constraint_conflict | Refuge | True | name,location,platform |
| The Record Shop | 3 | venue_ineligible | The Record Shop | False | name,platform |
| Appel Room, Jazz at Lincoln Center | 3 | venue_ineligible | Jazz at Lincoln Center | | False | name,location,platform |
| ErF Studios | 2 | one_signal_only | The End Records | False | location |
| Jamaica Performing Arts Center | 2 | venue_ineligible | Jamaica Performing Arts Center | False | name,location |
| 314 Scholes | 2 | venue_ineligible | 314 Scholes | False | name,location,platform |
| David Geffen Hall | 2 | constraint_conflict, venue_ineligible | New York Philharmonic | False | name,platform |
| Jazz at Lincoln Center | | 2 | venue_ineligible | Jazz at Lincoln Center | | False | name,platform |
| the laundromat | 2 | one_signal_only | The Laundromat | False | name |
| Bolero Snort Brewery | 1 | venue_ineligible | Bolero Snort Brewery | False | name,location,platform |
| Bearsville Theater | 1 | venue_ineligible | Bearsville Theater | False | name,platform |
| David Geffen Hall, Lincoln Center | 1 | ambiguous | New York Philharmonic | False | name,location,platform |
| DIMES | 1 | one_signal_only | Dimes | True | name |
| D'Antigua | 1 | venue_ineligible | D'ANTIGUA | False | name,location |
| Brooklyn Mirage, Avant Gardner | 1 | constraint_conflict | Pacha New York | True | name,location,platform,website,phone |
| Paragon | 1 | constraint_conflict | Paragon | True | name,location,platform |
| Michiko Studios | 1 | constraint_conflict | Michiko Studios | True | name,location,platform |
| Eve Ultra Lounge | 1 | venue_ineligible | Eve Ultra Lounge | False | name,location,website |
| Bowery Ballroom | 1 | constraint_conflict | Bowery Ballroom | True | name,location,platform,phone |
| Christ Church, Cobble Hill | 1 | venue_ineligible | Christ Church | False | name,location |
| Sculpturecenter | 1 | venue_ineligible | SculptureCenter | False | name,location |
| Rorys Rooftop | 1 | venue_ineligible | Rory's Rooftop | False | name,location |
| Peoples' Symphony Concerts | 1 | constraint_conflict | The Town Hall | True | name,location,platform,phone |
| The Sultan Room | 1 | constraint_conflict | The Sultan Room | True | name,location,platform,website |
| Stern Auditorium, Carnegie Hall | 1 | one_signal_only | Carnegie Hall | True | name |
| Signal | 1 | constraint_conflict | Signal | True | name,location,platform |
| The Theater at City Tech | 1 | venue_ineligible | The Theater at City Tech - NY | False | name,location |
| bellcave | 1 | no_candidate | — | None | nan |
| barzakh café | 1 | one_signal_only | Barzakh•Café | False | name |
| Washington Irving Auditorium | 1 | venue_ineligible | Washington Irving Auditorium | False | name,location,platform |
| p.i.t. (property is theft) | 1 | no_candidate | — | None | nan |

## Events

| date | event | event-side venue | reason | detail | top candidate |
|---|---|---|---|---|---|
| 2027-01-22 | Gražinytė-Tyla Conducts Shostakovich, Elgar & Britten | David Geffen Hall, Lincoln Center | ambiguous | next v_7f5e08a03cc8 name,location,platform score 10.0 | New York Philharmonic |
| 2027-01-09 | Eli Escobar | Signal | constraint_conflict | event sources disagree on venue: dice:Signal @ 175 Morgan Avenue, Brooklyn, New York 11237, United States, New York; res | Signal |
| 2027-01-09 | PIT//STOP Paragon TAKEOVER | Paragon | constraint_conflict | borough Manhattan vs Brooklyn | Paragon |
| 2027-01-16 | Nicole Moudaber | Brooklyn Mirage, Avant Gardner | constraint_conflict | event sources disagree on venue: allevents:Pacha New York @ 618 W 46th St, New York, NY / dice:Pacha New York @ 140 Stew | Pacha New York |
| 2027-01-17 | Lew Tabackin | Michiko Studios | constraint_conflict | event sources disagree on venue: dice:Michiko Studios @ 15 West 39th Street, New York City, New York 10018, United State | Michiko Studios |
| 2027-01-17 | Tribute to Pablo Casals feat. ESPRESSIVO! PIano Quartet | Peoples' Symphony Concerts | constraint_conflict | another source names a different venue: donyc:Peoples' Symphony Concerts | The Town Hall |
| 2027-01-17 | globalFEST | David Geffen Hall | constraint_conflict | sources name two venues: v_8516db36f2c9 (name,location) also matches by its shown name | David Geffen Hall |
| 2027-01-22 | Refuge Friday: Doc Martin & Mark Farina | Refuge | constraint_conflict | event sources disagree on venue: allevents:Refuge @ 366 Ten Eyck, Brooklyn, NY; resident_advisor:Refuge @ 366 Ten Eyck S | Refuge |
| 2027-01-22 | Joe Bataan | David Rubenstein Atrium | constraint_conflict | event sources disagree on venue: donyc:Lincoln Center Presents @ 61 West 62nd Street, New York, NY 10023; venue_site:Dav | David Rubenstein Atrium |
| 2027-01-23 | Nina Lee | David Rubenstein Atrium | constraint_conflict | event sources disagree on venue: donyc:Lincoln Center Presents @ 61 West 62nd Street, New York, NY 10023; venue_site:Dav | David Rubenstein Atrium |
| 2027-01-28 | Noah Pope | David Rubenstein Atrium | constraint_conflict | event sources disagree on venue: donyc:Lincoln Center Presents @ 61 West 62nd Street, New York, NY 10023; venue_site:Dav | David Rubenstein Atrium |
| 2027-01-29 | Samantha Crain | David Rubenstein Atrium | constraint_conflict | event sources disagree on venue: donyc:Lincoln Center Presents @ 61 West 62nd Street, New York, NY 10023; songkick:David | David Rubenstein Atrium |
| 2027-01-29 | Refuge Friday: Simon Doty & Andrew Azara | Refuge | constraint_conflict | event sources disagree on venue: allevents:Refuge @ 366 Ten Eyck, Brooklyn, NY; resident_advisor:Refuge @ 366 Ten Eyck S | Refuge |
| 2027-01-30 | Daisy the Great | David Rubenstein Atrium | constraint_conflict | event sources disagree on venue: donyc:Lincoln Center Presents @ 61 West 62nd Street, New York, NY 10023; venue_site:Dav | David Rubenstein Atrium |
| 2027-02-04 | Nour Harkati | David Rubenstein Atrium | constraint_conflict | event sources disagree on venue: donyc:Lincoln Center Presents @ 61 West 62nd Street, New York, NY 10023; venue_site:Dav | David Rubenstein Atrium |
| 2027-02-05 | Victoria Canal | David Rubenstein Atrium | constraint_conflict | event sources disagree on venue: donyc:Lincoln Center Presents @ 61 West 62nd Street, New York, NY 10023; venue_site:Dav | David Rubenstein Atrium |
| 2027-02-06 | River Whyless | David Rubenstein Atrium | constraint_conflict | event sources disagree on venue: donyc:Lincoln Center Presents @ 61 West 62nd Street, New York, NY 10023; venue_site:Dav | David Rubenstein Atrium |
| 2027-02-15 | Nemzzz | Bowery Ballroom | constraint_conflict | event sources disagree on venue: allevents:Mercury Lounge - NY @ 217 East Houston Street, New York, NY / donyc:Bowery Ba | Bowery Ballroom |
| 2027-02-18 | Burnt Sugar The Arkestra Chamber | David Rubenstein Atrium | constraint_conflict | event sources disagree on venue: donyc:Lincoln Center Presents @ 61 West 62nd Street, New York, NY 10023; venue_site:Dav | David Rubenstein Atrium |
| 2027-02-20 | Dubfire | Refuge | constraint_conflict | event sources disagree on venue: allevents:Refuge @ 366 Ten Eyck, Brooklyn, NY / songkick:Refuge NYC @ 315 Ten Eyck St., | Refuge |
| 2027-02-25 | Dame Atlas | The Sultan Room | constraint_conflict | sources name two venues: v_90013d986e92 (name,location,platform) also matches by its shown name | The Sultan Room |
| 2027-01-02 | Perfect Nails, Noise Nomads, Charmaine Lee | p.i.t. (property is theft) | no_candidate | no venue shares a key or sits nearby | nan |
| 2027-01-13 | Aaron Pond, Nick Dunston, Sunjay Jayaram & Jeremiah Cossa | bellcave | no_candidate | no venue shares a key or sits nearby | nan |
| 2027-01-03 | Matthew Shipp + Daniel Carter | judgy baby | one_signal_only | best has name only | Judgy Baby |
| 2027-01-03 | Eyal Maoz Band | big bar | one_signal_only | best has name only | BIG BAR |
| 2027-01-09 | Katy Pinke, Jetties, Oli D Remembers, the Star Family Singer | the laundromat | one_signal_only | best has name only | The Laundromat |
| 2027-01-10 | Jonathon Haffner Band | big bar | one_signal_only | best has name only | BIG BAR |
| 2027-01-10 | Myra Melford + Lesley Mok | judgy baby | one_signal_only | best has name only | Judgy Baby |
| 2027-01-15 | Heart of Glass (Disco Meets New Wave) | DIMES | one_signal_only | best has name only | Dimes |
| 2027-01-16 | pO6Xe2027 x eEe | ErF Studios | one_signal_only | best has location only | The End Records |
| 2027-01-17 | A Different Jonathon Haffner Band | big bar | one_signal_only | best has name only | BIG BAR |
| 2027-01-20 | Cleveland Orchestra | Stern Auditorium, Carnegie Hall | one_signal_only | best has name only | Carnegie Hall |
| 2027-01-22 | EsoTek - Warehouse Session | ErF Studios | one_signal_only | best has location only | The End Records |
| 2027-01-24 | Joey Van Leeuwen & Co, alana amore colvin, Andy Thielen | barzakh café | one_signal_only | best has name only | Barzakh•Café |
| 2027-01-24 | Erika Dohi + iiisa | judgy baby | one_signal_only | best has name only | Judgy Baby |
| 2027-01-31 | Dan Tepfer + Kevin Sun | judgy baby | one_signal_only | best has name only | Judgy Baby |
| 2027-02-05 | Marc Edwards & Slipstream Time Travel, Dylan DelGiudice, Aar | the laundromat | one_signal_only | best has name only | The Laundromat |
| 2027-02-07 | James Carney + Michaël Attias | judgy baby | one_signal_only | best has name only | Judgy Baby |
| 2027-02-07 | Peter Evans, Aaron Dugan Trio (w/ Reid Taylor, Mike Pride) | big bar | one_signal_only | best has name only | BIG BAR |
| 2027-01-02 | Off the Record N.Y.N.P | Rorys Rooftop | venue_ineligible | venue_ineligible: name_not_shown | Rory's Rooftop |
| 2027-01-03 | The Carry Nation: They Went On Forever | 314 Scholes | venue_ineligible | venue_ineligible: name_not_shown | 314 Scholes |
| 2027-01-07 | Wynton Marsalis | Jazz at Lincoln Center | venue_ineligible | venue_ineligible: address_not_shown | Jazz at Lincoln Center | |
| 2027-01-08 | Wynton Marsalis | Jazz at Lincoln Center | venue_ineligible | venue_ineligible: address_not_shown | Jazz at Lincoln Center | |
| 2027-01-09 | Wynton Marsalis | Jazz at Lincoln Center | venue_ineligible | venue_ineligible: address_not_shown | Jazz at Lincoln Center | |
| 2027-01-13 | POSTPONED: James Tonic: The Safety Tour | The Theater at City Tech | venue_ineligible | venue_ineligible: name_not_shown | The Theater at City Tech - NY |
| 2027-01-14 | Beethoven Piano Sonatas IV | Chamber Music Society of Lincoln Center | venue_ineligible | venue_ineligible: address_not_shown | Chamber Music Society of Lincoln Center |
| 2027-01-15 | Beethoven Piano Sonatas IV | Chamber Music Society of Lincoln Center | venue_ineligible | venue_ineligible: address_not_shown | Chamber Music Society of Lincoln Center |
| 2027-01-16 | THE THING + Lee Ho Fooks | The Record Shop | venue_ineligible | venue_ineligible: address_not_shown | The Record Shop |
| 2027-01-20 | First Day Back, Rainer Maria | Bearsville Theater | venue_ineligible | venue_ineligible: name_not_shown | Bearsville Theater |
| 2027-01-21 | Folk, Blues, and Spirituals | Jazz at Lincoln Center | venue_ineligible | venue_ineligible: address_not_shown | Jazz at Lincoln Center | |
| 2027-01-22 | Folk, Blues, and Spirituals | Jazz at Lincoln Center | venue_ineligible | venue_ineligible: address_not_shown | Jazz at Lincoln Center | |
| 2027-01-22 | Los Marcianos | D'Antigua | venue_ineligible | venue_ineligible: not_music_candidate | D'ANTIGUA |
| 2027-01-23 | Folk, Blues, and Spirituals | Jazz at Lincoln Center | venue_ineligible | venue_ineligible: address_not_shown | Jazz at Lincoln Center | |
| 2027-01-26 | Beethoven Piano Sonatas V | Chamber Music Society of Lincoln Center | venue_ineligible | venue_ineligible: address_not_shown | Chamber Music Society of Lincoln Center |
| 2027-01-27 | Beethoven Piano Sonatas V | Chamber Music Society of Lincoln Center | venue_ineligible | venue_ineligible: address_not_shown | Chamber Music Society of Lincoln Center |
| 2027-01-28 | Daniel Phillips, violin | Chamber Music Society of Lincoln Center | venue_ineligible | venue_ineligible: address_not_shown | Chamber Music Society of Lincoln Center |
| 2027-01-29 | Elio Villafranca: Florentina | Jazz at Lincoln Center | venue_ineligible | venue_ineligible: address_not_shown | Jazz at Lincoln Center | |
| 2027-01-29 | Elio Villafranca: Florentina | Jazz at Lincoln Center | | venue_ineligible | venue_ineligible: address_not_shown | Jazz at Lincoln Center | |
| 2027-01-30 | Elio Villafranca: Florentina | Jazz at Lincoln Center | venue_ineligible | venue_ineligible: address_not_shown | Jazz at Lincoln Center | |
| 2027-01-30 | Sandee + Ferinds | The Record Shop | venue_ineligible | venue_ineligible: address_not_shown | The Record Shop |
| 2027-01-30 | Elio Villafranca: Florentina | Jazz at Lincoln Center | | venue_ineligible | venue_ineligible: address_not_shown | Jazz at Lincoln Center | |
| 2027-01-30 | Juilliard String Quartet | Washington Irving Auditorium | venue_ineligible | venue_ineligible: name_not_shown | Washington Irving Auditorium |
| 2027-02-03 | Grieg's Quartet in G minor for Strings, Op. 27 | Chamber Music Society of Lincoln Center | venue_ineligible | venue_ineligible: address_not_shown | Chamber Music Society of Lincoln Center |
| 2027-02-05 | Portraits of Bards, Titans, and Legends | Jazz at Lincoln Center | venue_ineligible | venue_ineligible: address_not_shown | Jazz at Lincoln Center | |
| 2027-02-06 | Portraits of Bards, Titans, and Legends | Jazz at Lincoln Center | venue_ineligible | venue_ineligible: address_not_shown | Jazz at Lincoln Center | |
| 2027-02-10 | Mozart's Quartet in D minor for Strings, K. 421 | Chamber Music Society of Lincoln Center | venue_ineligible | venue_ineligible: address_not_shown | Chamber Music Society of Lincoln Center |
| 2027-02-11 | Thursday Night Jazz Presents: Vanisha Gould | Jamaica Performing Arts Center | venue_ineligible | venue_ineligible: not_music_candidate | Jamaica Performing Arts Center |
| 2027-02-12 | Dianne Reeves | Jazz at Lincoln Center | venue_ineligible | venue_ineligible: address_not_shown | Jazz at Lincoln Center | |
| 2027-02-12 | Modeselektor | 314 Scholes | venue_ineligible | venue_ineligible: name_not_shown | 314 Scholes |
| 2027-02-12 | Luke Stewart | The Record Shop | venue_ineligible | venue_ineligible: address_not_shown | The Record Shop |
| 2027-02-13 | Ground Loop Hum | Sculpturecenter | venue_ineligible | venue_ineligible: address_not_shown | SculptureCenter |
| 2027-02-13 | Dianne Reeves | Jazz at Lincoln Center | venue_ineligible | venue_ineligible: address_not_shown | Jazz at Lincoln Center | |
| 2027-02-17 | Mozart's Quintet in E-flat major for Horn, Violin, Two Viola | Chamber Music Society of Lincoln Center | venue_ineligible | venue_ineligible: address_not_shown | Chamber Music Society of Lincoln Center |
| 2027-02-19 | Rouvali Conducts Carmina burana | David Geffen Hall | venue_ineligible | venue_ineligible: address_not_shown | New York Philharmonic |
| 2027-02-20 | Louie DeVito | Eve Ultra Lounge | venue_ineligible | venue_ineligible: address_not_shown | Eve Ultra Lounge |
| 2027-02-23 | Mozart and the Piano | Chamber Music Society of Lincoln Center | venue_ineligible | venue_ineligible: address_not_shown | Chamber Music Society of Lincoln Center |
| 2027-02-24 | Riddim Section Presents: William Cepeda | Jamaica Performing Arts Center | venue_ineligible | venue_ineligible: not_music_candidate | Jamaica Performing Arts Center |
| 2027-02-24 | Mozart's Fantasia in C minor for Piano, K. 475 | Chamber Music Society of Lincoln Center | venue_ineligible | venue_ineligible: address_not_shown | Chamber Music Society of Lincoln Center |
| 2027-02-26 | Emmet Cohen and Friends | Jazz at Lincoln Center | venue_ineligible | venue_ineligible: address_not_shown | Jazz at Lincoln Center | |
| 2027-02-26 | Emmet Cohen | Appel Room, Jazz at Lincoln Center | venue_ineligible | venue_ineligible: address_not_shown | Jazz at Lincoln Center | |
| 2027-02-27 | Emmet Cohen | Appel Room, Jazz at Lincoln Center | venue_ineligible | venue_ineligible: address_not_shown | Jazz at Lincoln Center | |
| 2027-02-27 | Brooklyn Classical Guitar Studio Winter Recital | Christ Church, Cobble Hill | venue_ineligible | venue_ineligible: not_music_candidate | Christ Church |
| 2027-02-27 | Sweet Pill | Bolero Snort Brewery | venue_ineligible | venue_ineligible: address_not_shown | Bolero Snort Brewery |
| 2027-02-27 | Emmet Cohen | Appel Room, Jazz at Lincoln Center | venue_ineligible | venue_ineligible: address_not_shown | Jazz at Lincoln Center | |
