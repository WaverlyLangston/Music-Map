# Performer display values — review and audit (December 2026)

All figures are **self-estimates**: Claude built the stage, reviewed every performer in session and labelled the
results (`data/performers/display/review/display_labels.csv`). Unclear counts as wrong.

## Coverage

| | Confirmed | Highly certain | Total |
|---|---|---|---|
| Performers with display values | 88 | 27 | 115 |
| On the card (`display_ok`) | 88 | 12 | 100 |
| Held (`identity_unverified`: no link whose page names them) | 0 | 15 | 15 |

Held: Augie Bello, Carlos Abadie, John Merrill, Miss Maybell, Pablo Menares, Steve Nelson, the Konstellations, Trio,
Yago Vázquez (link never loaded / not fetched); Joseph Lepore (blank page title), Marc Devine (a French fan-club page
titled "MARCDEVINE"), Steve Wilson ("Steve Wilson plays:"), JR MACK BAND (page says "JR MACK"); Mack (dead site);
Rev. Vince Anderson (Bandcamp is "Rev. Vince Anderson & The Love Choir", a different billing). "Trio" →
stephan-remmler.de and "the Konstellations" → theconstellationsofficial.com look like DoNYC name-attribution errors.

## Names (100 on cards)

- From own media 100 (confirmed 88, highly certain 12); from listings only 15 (all held).
- Confidence: high 84, medium 16 (own profiles differ only in styling), low 15 (held).
- **3 differ from the confirmed dataset's `display_name`:** "A Boogie Wit da Hoodie" (YouTube channel styling beats
  the website's "Da" on the profile-type tie-break), "Bunny X" (website "BUNNY X" vs YouTube "Bunny X"; listings break
  the tie), "JON McLAUGHLIN" (his only own profile, the website, uses it in every name field; flagged).
- Styling ties seen: all-caps website vs mixed-case profile (Jim James, Valerie June, Cinder Well, Rosie Tucker,
  Touchdown Jesus, Turbo Goth, Dos Santos, Cut The Kids In Half, John Raymond), lowercase website (Mallory Hawk,
  The Dare), "The" dropped on YouTube (The Suicide Machines). Kept caps where most profiles use it (MASSA NERA,
  ROZES, ILUKA); "Luna" over YouTube's "LUNA" 3–1.
- Review: **100 / 100 correct** → 100% [Wilson 95% 96.3–100]. Target ≥99%: met. JON McLAUGHLIN and CRENSHAW are
  correct by the stated rule but flagged for Waverly.

## Links (197 shown, all on cards)

| Site | Shown | Blank because two links |
|---|---|---|
| Website | 99 | 0 |
| YouTube | 60 | 0 (Pink Martini, Ari Hoenig, April Varner each had two links resolving to one channel) |
| Bandcamp | 35 | 1 (April Varner: aprilvarner + aprilvarnermusic) |
| Spotify | 3 | 0 |
| Apple Music, SoundCloud, Tidal, Deezer, Audiomack | 0 | 0 |

- YouTube: 45 shown as `channel/<id>` (19 of them rewritten from legacy `/user/` or `/c/` links), 14 as the `@handle` the performer links, 1 legacy.
- Review: **196 / 197 correct**, 1 unclear (Roberta Piket's `youtube.com/user/rpiket`: the page was never fetched, so
  no channel ID; works, but not the canonical form) → 99.5% [97.2–99.9]. Target ≥99%: met on the point estimate.
- Flagged but kept by rule: Atreyu's site now redirects to atreyumerch.com (own-name store domain).

## Bios

Best pointer for 91 performers (87 on cards), second for 46. Best from own site 71, streaming / Bandcamp / YouTube 2,
listing text 18. 12 best bios fall below the 0.35 quality floor (`bio_weak`); 5 performers had only junk candidates
(a few characters of listing text), which are no longer pointed to; 19 have no bio candidate at all.

## Identifiers

723 identifier rows: 217 anchor `url_norm`s, 33 resolved forms, 116 DoNYC / 75 Songkick / 14 Dice / 5 JamBase IDs,
56 MusicBrainz IDs (one per performer for 56 performers), 119 entity keys, 88 performer keys.

## Vetting sheet

https://claude.ai/artifact/MmHbs18JfzRWSvDnunV9gv — every performer with the chosen name, the name variants and their
sources, each link, correct / wrong / unclear dropdowns for name and links; 20 flagged rows first.
