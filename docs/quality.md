# Data-quality checks
_2026-12-01 10:11 ET · venues 115 · events 347 · artists 455_

| step | check | now | previous run |
|---|---|---|---|
| match | Venue phone with a non-NYC area code | 2 | 7 |
| match | Review only: venue website on another name's domain (often a parent company) | 6 | 8 |
| match | Venue website on a government / parks / directory host | 0 | 1 |
| match | Venue name in ALL CAPS | 0 | 1 |
| match | Two venues with the same name key | 0 | 2 |
| geocode | Venue without a BIN | 1 | 1 |
| events | Event title still carries the venue name ('X @ Venue') | 0 | 7 |
| events | Event starting 5-11 a.m. (likely an a.m./p.m. error) | 0 | 2 |
| events | Event with no start time | 6 | 4 |
| events | Same title at the same time at two venues | 0 | 2 |
| events | Price above $300 or min > max | 0 | 0 |
| export | Event already over but still in the export window | 0 | 0 |
| artists | Artist name that looks like an event title | 0 | 26 |
| artists | Placeholder used as an artist (TBD, special guests...) | 0 | 3 |
| artists | MusicBrainz link on a very short or event-like name | 1 | 5 |

Examples of open issues:

- **Venue phone with a non-NYC area code**: 169 Bar / +15169867938; Hidden Lane / +12017491876
- **Review only: venue website on another name's domain (often a parent company)**: Joe's Pub / https://thepublic.nyc/JoesPubSpring; d.b.a. / http://www.drinkgoodstuff.com/ny/defaul; Apartment 5 / http://apt5ny.com/; Upright Citizens Brigade Theatre / https://ucbcomedy.com/ny-theater/
- **Venue without a BIN**: Plug Uglies / 256 3 AVENUE, New York, NY, USA
- **Event with no start time**: The Boiler Room / Gamer's Lounge; Maison Nur / JEROME; Maison Nur / SOFIA D'ANGELO; Maison Nur / HARKNESS
- **MusicBrainz link on a very short or event-like name**: EJAE / 0f0a0c02-0aa6-4fc0-aad0-bb2e9d5bcbbb
