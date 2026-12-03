"""Text signals for map fit, age, price, status and description quality. Only the parsed signals are ever stored."""
from __future__ import annotations

import re

# (signal, direction, regex). direction +1 = toward music/in-scope, -1 = toward out.
FIT_RX: list[tuple[str, int, re.Pattern]] = [
    ("live_band", +1, re.compile(r"\b(live (band|music|set|performance|jazz|salsa|orchestra|ensemble|act|musicians?)|"
                                 r"full band|backing band|house band|in concert|concert|recital|gig)\b", re.I)),
    ("ensemble", +1, re.compile(r"\b(trio|quartet|quintet|sextet|septet|octet|nonet|big band|orchestra|philharmonic|"
                                r"symphony|choir|chorus|chorale|ensemble|string quartet|band)\b", re.I)),
    ("instrument", +1, re.compile(r"\b(saxophon\w*|trumpet\w*|pianist|piano|guitar\w*|drummer|drums|bassist|"
                                  r"double bass|violin\w*|cello\w*|vocalist|singer|songwriter|organ(ist)?|harp\w*|"
                                  r"percussion\w*|accordion)\b", re.I)),
    ("genre_word", +1, re.compile(r"\b(jazz|blues|rock|punk|metal|hardcore|indie|folk|bluegrass|country|hip[- ]?hop|"
                                  r"rap|r&b|soul|funk|reggae|salsa|cumbia|bachata|tango|klezmer|opera|classical|"
                                  r"chamber music|baroque|gospel|americana|emo|shoegaze|noise|experimental|"
                                  r"improvis\w+|new music|afrobeat|samba|bossa|flamenco|fado|mariachi)\b", re.I)),
    ("music_open_mic", +1, re.compile(r"\b(jam session|open jam|blues jam|jazz jam|musicians'? open mic|"
                                      r"open mic for musicians|songwriters? (night|circle|showcase))\b", re.I)),
    ("vinyl_dj", +1, re.compile(r"\b(vinyl[- ]only|all[- ]vinyl|vinyl (set|night|dj|session)|45s? (night|only)|"
                                r"record collector|on wax|selector[s]? spinning (records|vinyl)|spinning (original )?vinyl)\b",
                                re.I)),
    ("composer_dj", +1, re.compile(r"\b(live (pa|hybrid set)|producer set|plays? (his|her|their) own (music|productions)|"
                                   r"original productions)\b", re.I)),
    ("dj_generic", -1, re.compile(r"\b(dj|djs|dj set|deejay|open format|bottle service|top 40|resident dj)\b", re.I)),
    ("comedy", -1, re.compile(r"\b(stand[- ]?up|comedy|comedian\w*|comic\w*|improv comedy|roast|sketch show|"
                              r"laugh\w*)\b", re.I)),
    ("karaoke", -1, re.compile(r"\bkaraoke\b", re.I)),
    ("broadway_musical", -1, re.compile(r"\b(on broadway|broadway (show|musical|hit|production|revival)|off-broadway|"
                                        r"the musical|a new musical|musical theat\w+|book and lyrics)\b", re.I)),
    ("theatre_play", -1, re.compile(r"\b(a play|new play|stage play|playwright|one[- ]woman show|one[- ]man show|"
                                    r"one-person show|immersive theat\w+|murder mystery)\b", re.I)),
    ("dueling_pianos", -1, re.compile(r"\bdu[e]?ling pianos?\b", re.I)),
    ("trivia", -1, re.compile(r"\b(trivia|quiz night|bingo)\b", re.I)),
    ("class_workshop", -1, re.compile(r"\b(workshop|masterclass|master class|class(es)?|lesson\w*|course|bootcamp|"
                                      r"training|certification|tutorial|learn to)\b", re.I)),
    ("talk_screening", -1, re.compile(r"\b(screening|film|panel discussion|book talk|lecture|book launch|reading|"
                                      r"conversation with|q&a|webinar|podcast taping)\b", re.I)),
    ("exhibition_tour", -1, re.compile(r"\b(exhibit\w*|gallery opening|walking tour|self[- ]guided|tour of|"
                                       r"museum tour|scavenger hunt|light show|lightscape|holiday lights)\b", re.I)),
    ("market", -1, re.compile(r"\b(market|bazaar|flea|craft fair|holiday fair|pop[- ]up shop|vendors)\b", re.I)),
    ("social_networking", -1, re.compile(r"\b(networking|speed dating|singles|mixer|meetup|meet-up|happy hour|"
                                         r"pub crawl|bar crawl|bottomless brunch|brunch party)\b", re.I)),
    ("fitness", -1, re.compile(r"\b(yoga|pilates|fitness|workout|run club|spin class|sound bath|meditation|"
                                r"breathwork)\b", re.I)),
    ("revue_strip", -1, re.compile(r"\b(burlesque|strip(tease| show)|male revue|chippendales|hunk-o-mania|"
                                   r"magic mike|exotic danc\w+)\b", re.I)),
    ("cruise_party", -1, re.compile(r"\b(cruise|yacht|boat party|dinner cruise)\b", re.I)),
    ("drag", 0, re.compile(r"\b(drag (show|brunch|queen|bingo)|drag)\b", re.I)),
    ("dance_party", 0, re.compile(r"\b(dance party|skate|roller disco|silent disco|ball|gala)\b", re.I)),
    ("nye_package", 0, re.compile(r"\b(new year'?s eve|nye|open bar package|countdown)\b", re.I)),
    ("worship", 0, re.compile(r"\b(mass|worship|service|vespers|evensong|liturgy|lessons and carols)\b", re.I)),
    ("dance_performance", 0, re.compile(r"\b(nutcracker|ballet|dance company|choreograph\w*)\b", re.I)),
    ("poetry", 0, re.compile(r"\b(poetry|poets?|spoken word|slam)\b", re.I)),
]

AGE_RX = re.compile(r"(?<![\w$])(21\s?\+|21 and (over|up)|over 21|18\s?\+|18 and (over|up)|all[- ]ages|16\s?\+|"
                    r"under 21 with (a )?(parent|guardian)|minors? with (a )?(parent|guardian))(?!\w)", re.I)
STATUS_RX = [
    ("cancelled", re.compile(r"\b(cancel+ed|canceled|this event (has been|is) cancel+ed)\b", re.I)),
    ("postponed", re.compile(r"\bpostponed\b", re.I)),
    ("rescheduled", re.compile(r"\brescheduled\b", re.I)),
    ("moved", re.compile(r"\b(moved to|new venue|venue change)\b", re.I)),
    ("sold out", re.compile(r"\bsold[- ]?out\b", re.I)),
    ("low tickets", re.compile(r"\b(low tickets|few tickets left|almost sold out|selling fast|final tickets)\b", re.I)),
    ("delayed", re.compile(r"\bdelayed\b", re.I)),
]
SETTIME_RX = re.compile(r"\b(\d{1,2}(:\d\d)?\s?(am|pm)|doors|set times?|showtime)\b", re.I)
PRICE_RX = re.compile(r"(\$\s?\d+|\bfree\b|\bno cover\b|\bcover charge\b|\bsuggested donation\b)", re.I)
BOILER_RX = re.compile(r"\b(refunds?|no refunds|all sales final|terms (and|&) conditions|privacy policy|"
                       r"by purchasing|for (more info|inquiries|bookings?) (contact|email|call)|follow us on|"
                       r"tickets? (are|is) non[- ]refundable|bottle service|vip tables?|keywords?:|#\w+ #\w+ #\w+)\b",
                       re.I)
TRUNC_RX = re.compile(r"(\.\.\.|…|\w{3,})\s*$")


def fit_signals(text: str | None) -> list[str]:
    if not text:
        return []
    return [s for s, _, rx in FIT_RX if rx.search(text)]


def age_of(text: str | None) -> str | None:
    if not text:
        return None
    m = AGE_RX.search(text)
    if not m:
        return None
    t = m.group(0).lower()
    if "21" in t and ("under" in t or "minor" in t):
        return "under-21 with guardian"
    if "21" in t:
        return "21+"
    if "18" in t:
        return "18+"
    if "16" in t:
        return "16+"
    if "minor" in t:
        return "under-21 with guardian"
    return "all ages"


def status_of(text: str | None) -> list[str]:
    if not text:
        return []
    return [s for s, rx in STATUS_RX if rx.search(text)]


def desc_features(text: str | None) -> dict:
    """Quality features of one description (no text kept)."""
    t = text or ""
    n = len(t)
    return {"len": n,
            "n_setime": len(SETTIME_RX.findall(t)),
            "n_price": len(PRICE_RX.findall(t)),
            "has_age": bool(AGE_RX.search(t)),
            "n_boiler": len(BOILER_RX.findall(t)),
            "truncated": bool(n >= 120 and (t.rstrip().endswith(("...", "…")) or
                                            (t.rstrip()[-1:].isalnum() and n in (140, 150, 160, 200, 250, 300, 500)))),
            "signals": fit_signals(t)}
