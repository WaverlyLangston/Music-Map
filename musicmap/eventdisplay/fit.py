"""Map fit: is this an event Waverly wants on the map? Evidence from every linked observation, combined.

Features are counted per event; a logistic score with hand-set starting weights is refit on Claude's in-session
judgements (`review/fit_labels.csv`) by `calibrate.py`, which also sets the class thresholds.
"""
from __future__ import annotations

import json
import math
import re
from pathlib import Path

import pandas as pd

from musicmap.eventdisplay import signals as S
from musicmap.eventdisplay.common import MUSIC_ONLY, REVIEW
from musicmap.eventdisplay.filters import decide, set_aside_result, tags_of, untrusted

POS_TEXT = {"live_band", "ensemble", "instrument", "genre_word", "music_open_mic"}
NEG_CAT = {"comedy": "comedy", "karaoke": "karaoke", "broadway_musical": "musical", "theatre_play": "theatre",
           "dueling_pianos": "dueling pianos", "trivia": "trivia", "class_workshop": "class/workshop",
           "talk_screening": "talk/screening", "exhibition_tour": "exhibition/tour", "market": "market",
           "social_networking": "social/networking", "fitness": "fitness", "revue_strip": "other",
           "cruise_party": "other", "dj_generic": "DJ non-vinyl"}
EXCL_CAT = {"comedy": "comedy", "karaoke": "karaoke", "theatre": "theatre", "trivia": "trivia",
            "dueling_pianos": "dueling pianos", "drag": "other"}
PLATFORM_RX = re.compile(r"(songkick\.com/artists|dice\.fm/artist|bandcamp\.com|spotify\.com|ohmyrockness\.com/bands|"
                         r"donyc\.com/artists|jambase\.com/band|pid:(songkick|dice|jambase))", re.I)
BOILER_RX = re.compile(r"(tickets, set times, lineup and more nyc shows on donyc\.?|set times, lineup and venue info,? "
                       r"(plus more nyc shows )?on donyc\.?|tickets, daily lineups, set times and venue info on donyc\.?|"
                       r"free — set times, lineup and venue info on donyc\.?)", re.I)
MUSIC_ACTS: set = set()     # act keys that a music-only source lists; set by build (CG3)
COMEDY_NAMES: set = set()   # act / title-head keys seen on comedy-flagged listings in the pool; set by build (CG1)
VSTATS: dict = {}
VSTATS_DJ: dict = {}   # venue key -> (events with RA listing or DJ wording, events)   # venue key -> (events with music-only source or linked performers, events); set by build
VENUE_NEG = re.compile(r"\b(comedy|laugh|karaoke|improv|stand ?up|gotham comedy|caroline'?s|broadway theat\w*)\b", re.I)
MUSIC_CAT_RX = re.compile(r"\b(music(event)?|concert|live music|jazz|nightlife/music|performances?/music)\b", re.I)

DJ_WORD = re.compile(r"(\bdjs?\b|\bemo (night|nite)\b|\bdance party\b|\bclub night\b|\bb2b\b|all night( long)?|open[- ]to[- ]close|open decks|\(dj set\)|\bdj set\b|"
                     r"club set|residents?\b|selectors?\b|\bextended set)", re.I)
LIVE_TAG = re.compile(r"(\(live\)|\[live\]|\blive\)|\blive (set|pa|band|music|performance|jazz|show)|full band|"
                      r"\bin concert\b|\bconcert\b|\brecital\b|\bunplugged\b|\bacoustic\b|\btrio\b|\bquartet\b|"
                      r"\bquintet\b|\borchestra\b|\bbig band\b|\bensemble\b|\bchoir\b|\bsings?\b|\bplays?\b|"
                      r"\bperforms?\b|\bbands?\b|\bjam\b|\brecord release\b|\balbum release\b)", re.I)
ELEC_GENRE = re.compile(r"\b(techno|house|trance|disco|club|reggaeton|dembow|afro ?house|edm|bass|electro|dancehall|"
                        r"perreo|top 40|open format|hip-hop|ghetto tech|breakbeat|garage|drum ?(&|and) ?bass|dubstep|"
                        r"amapiano|electronic)\b", re.I)
PARTY_WORD = re.compile(r"\b(party|parrty|parties|nye|new year'?s( eve)?|rooftop|brunch|bash|takeover|nightclub|"
                        r"open bar|ball drop|celebration|gala|soir[ée]e|fridays|saturdays|ladies night|"
                        r"bottomless|happy hour|mixer|social|ball)\b", re.I)
BROADWAY_VENUE = re.compile(r"\b(gershwin|st\.? james|majestic|ambassador|minskoff|lyceum|imperial|winter garden|"
                            r"lunt-fontanne|richard rodgers|shubert|booth|broadhurst|nederlander|neil simon|"
                            r"august wilson|al hirschfeld|hudson theat|new amsterdam|marquis|belasco|barrymore|longacre|"
                            r"music box|golden theat|jacobs theat|schoenfeld|walter kerr|eugene o'?neill|lena horne|"
                            r"circle in the square|stephen sondheim|studio 54|helen hayes|samuel j\.? friedman|"
                            r"vivian beaumont|mitzi|lincoln center theat|theater center|actors temple|new world stages|"
                            r"todd haimes|hayes theat|cherry lane|lee strasberg|playwrights horizons|signature theat|"
                            r"atlantic theat|roundabout|second stage|daryl roth|westside theat|soho playhouse|"
                            r"orpheum theat|stage 42|theatre row|the public theat|new victory)\b", re.I)
from musicmap.eventscope import NON_NYC_CITY, NYC_BOX, NYC_CITY, grey_area, nyc_name as _nyc_name  # noqa: F401


def out_of_area(g) -> str | None:
    """M7: evidence the event is outside the five boroughs (cities, coordinates, DoNYC's 'at X in City, Day' line)."""
    from musicmap.eventscope import away_from_nyc
    if not len(g):
        return None
    for r in g.itertuples():
        hit = away_from_nyc(getattr(r, "city", None), getattr(r, "lat", None), getattr(r, "lon", None),
                            getattr(r, "description_excerpt", None), r.source)
        if hit:
            return hit
    return None


# starting weights (log-odds); replaced by review/fit_model.json when present
W0 = {"bias": -0.4, "music_src": 1.6, "donyc_music": 0.6, "perf_link": 0.7, "perf_any": 0.5, "ld_music": 0.6,
      "cat_music": 0.5, "genre": 0.6, "pos_text": 0.45, "vinyl": 1.4, "composer": 1.2, "dj_generic": -1.2,
      "dj_generic_alone": -1.6, "excl_comedy": -2.4, "excl_karaoke": -2.6, "excl_theatre": -1.5, "excl_trivia": -2.6,
      "excl_dueling": -3.0, "excl_drag": -0.6, "neg_text": -0.9, "neg_strong": -1.6, "ld_comedy": -1.5,
      "ld_theater": -0.8, "venue_neg": -1.0, "agg_only": -0.5, "grey": -0.3, "opera_classical": 0.9,
      "ra_club": -0.4, "dj_word": -0.6, "live_tag": 0.9, "elec_genre": -0.4, "party_word": -0.6, "dj_presumed_alone": -2.2,
      "broadway_venue": -2.0, "drag_any": -1.2, "music_src_live": 0.6, "venue_music": 1.0, "venue_known": -0.3,
      "multi_act": 0.5, "venue_dj": -1.0, "talk_word": -1.5, "single_bare": -0.3}


def model():
    p = REVIEW / "fit_model.json"
    if p.exists():
        d = json.loads(p.read_text())
        return d["weights"], d["thresholds"]
    return W0, {"fit": 0.9, "likely_fit": 0.7, "borderline": 0.4, "unlikely_fit": 0.15}


COMIC_RX = re.compile(r"\b(?:comedian\w*|comic\w*|stand[- ]?up|(?<!jazz )(?<!free )improv(?! spaces)|comedy (?:show|night|hour|club|special|tour|central)|"
                      r"sketch|roast)\b", re.I)


def comedy_only_in_bio(g, pf, music_share: float) -> bool:
    """CG3: the word comedy stands only in the act's biography ("great music, great theater, and great comedy": Marilyn
    Maye), at a room where nearly everything is music, for an act that a music-only source lists too. Nothing in the
    titles, categories or excerpts may call the act a comedian."""
    from musicmap.eventdisplay.text import key as _key
    if music_share < 0.9 or not len(g) or pf is None or not len(pf):
        return False
    head = " ".join(str(x) for c in ("title", "subtitle", "genre_raw", "tags_raw", "category_raw") for x in g[c].dropna())
    if re.search(r"\bcomed", head, re.I) or COMIC_RX.search(head + " " + " ".join(str(x) for x in g["description_excerpt"].dropna())):
        return False
    return bool({_key(n) for n in pf["name_raw"].dropna()} & MUSIC_ACTS)


def venue_share(vnames) -> float:
    from musicmap.eventdisplay.text import clean_venue, key as _key
    vs = [x for x in (VSTATS.get(_key(clean_venue(v) or "")) for v in vnames) if x and x[1] >= 3]
    k, n = max(vs, key=lambda x: x[1]) if vs else (0, 1)
    return k / n


def features(e, g, pf, matched, dfeat) -> tuple[dict, list[dict]]:
    sig = []
    f = {k: 0.0 for k in W0 if k != "bias"}
    srcs = set(g["source"]) if len(g) else set()
    ms = (srcs & MUSIC_ONLY) - {"resident_advisor"}
    if ms:
        f["music_src"] = min(2, len(ms))
        sig += [{"signal": "music-only source", "source": s, "direction": "+"} for s in sorted(ms)]
    if "donyc" in srcs:
        f["donyc_music"] = 1
        sig.append({"signal": "DoNYC music section", "source": "donyc", "direction": "+"})
    neg_counts: dict[str, int] = {}
    pos = set()
    vnames = [str(v) for v in g["venue_raw"].dropna().unique()] if len(g) else []
    ltags = [tags_of(r) for r in g.itertuples()]
    soft = mentions(g, pf, matched, dfeat, ltags, venue_share(vnames))                # FT7
    if comedy_only_in_bio(g, pf, venue_share(vnames)):                               # CG3
        soft = soft | {"comedy"}
    for r, lt in zip(g.itertuples(), ltags):
        blob = " ".join(x for x in (r.title, r.subtitle, r.genre_raw, r.tags_raw, r.category_raw,
                                    r.description_excerpt) if isinstance(x, str))
        blob = BOILER_RX.sub(" ", blob)
        for v in vnames:
            if len(v) >= 3:
                blob = blob.replace(v, " ")
        ss = set(S.fit_signals(blob))
        fd = dfeat.get(r.obs_id)
        if fd and isinstance(fd.get("signals"), str):
            ss |= set(json.loads(fd["signals"]))
        ss -= {x for k in soft for x in SOFT_TEXT.get(k, ())}
        for s in ss & POS_TEXT:
            pos.add(s)
        for s in ss:
            if s in NEG_CAT and s != "dj_generic":
                neg_counts[s] = neg_counts.get(s, 0) + 1
        if "vinyl_dj" in ss or r.dj_evidence == "vinyl":
            f["vinyl"] = 1
        if "composer_dj" in ss or r.dj_evidence == "composer":
            f["composer"] = 1
        if r.dj_evidence == "generic" or "dj_generic" in ss:
            f["dj_generic"] = 1
        if isinstance(r.category_raw, str) and MUSIC_CAT_RX.search(r.category_raw):
            f["cat_music"] = 1
        if isinstance(r.genre_raw, str) and r.genre_raw.strip():
            f["genre"] = 1
        if re.search(r"\b(opera|symphony|philharmonic|orchestra|choir|chorus|recital|quartet|messiah)\b", blob, re.I):
            f["opera_classical"] = 1
        for x in dict.fromkeys(t["tag"] for t in lt):
            if x in soft:
                continue
            k = {"comedy": "excl_comedy", "karaoke": "excl_karaoke", "theatre": "excl_theatre",
                 "trivia": "excl_trivia", "dueling_pianos": "excl_dueling", "drag": "excl_drag"}.get(x)
            if k:
                f[k] = 1
                sig.append({"signal": f"exclusion:{x}", "source": r.source, "direction": "-"})
        for s in ("grey",):
            pass
        if ss & {"drag", "dance_party", "nye_package", "worship", "dance_performance", "poetry"}:
            f["grey"] = 1
            for s in sorted(ss & {"drag", "dance_party", "nye_package", "worship", "dance_performance", "poetry"}):
                sig.append({"signal": f"grey:{s}", "source": r.source, "direction": "0"})
    # FT9: "Countdown 2027" or New Year wording is no doubt at a room where nearly everything is music and acts are billed
    if f["grey"] and len(pf) and venue_share(vnames) >= 0.9 and \
            {s["signal"] for s in sig if s["signal"].startswith("grey:")} == {"grey:nye_package"}:
        f["grey"] = 0
    f["pos_text"] = min(3, len(pos))
    sig += [{"signal": f"text:{s}", "source": "titles/descriptions", "direction": "+"} for s in sorted(pos)]
    if f["dj_generic"] and not (pos or f["vinyl"] or f["composer"] or f["music_src"] >= 1 and pos):
        f["dj_generic_alone"] = 1
    strong = {"comedy", "karaoke", "broadway_musical", "theatre_play", "dueling_pianos", "trivia", "revue_strip",
              "fitness", "class_workshop", "market"}
    for s, n in neg_counts.items():
        if s in strong:
            f["neg_strong"] += 1
        else:
            f["neg_text"] += 1
        sig.append({"signal": f"text:{s}", "source": "titles/descriptions", "direction": "-"})
    f["neg_strong"] = min(2, f["neg_strong"])
    f["neg_text"] = min(2, f["neg_text"])
    # performers
    if len(pf):
        f["perf_any"] = 1
        lk = dl = 0
        for r in pf.itertuples():
            ev = r.link_evidence
            evs = list(ev) if ev is not None and not isinstance(ev, str) else []
            if (isinstance(r.purl, str) and PLATFORM_RX.search(r.purl)) or any(PLATFORM_RX.search(x) for x in evs):
                lk += 1
                dl += any(PLATFORM_RX.search(x) and "donyc.com" not in x for x in evs + ([r.purl] if isinstance(r.purl, str) else []))
        f["perf_link"] = min(3, lk)
        if lk and not dl and len(g) and ("ticket_url" in g and g["ticket_url"].notna().any() or "nycjazzrecord" in set(g["source"])):
            dl = 1                        # a named act on sale somewhere, or in the NYC Jazz Record: a booking (YDG at SILO, DJ Tara
            #                               at Winter Jazzfest), not the bar's own DJ
        f["dj_link"] = min(3, dl)         # for the DJ rule: DoNYC makes a page for every name it lists, so that one says nothing
        if lk:
            sig.append({"signal": f"{lk} performer(s) with music-platform link", "source": "performers",
                        "direction": "+"})
    # FT10: "film", "reading", "panel" ... in the text of a night that bills two or more acts with music pages, at a music room or
    # on a music calendar, says nothing about the show ("Film Benefit Show" with four bands; the band Film and Gender)
    if neg_counts and set(neg_counts) <= {"talk_screening"} and f["perf_link"] >= 2 and pf["performer_key"].nunique() >= 2 \
            and (venue_share(vnames) >= 0.85 or f["music_src"] >= 1):
        f["neg_text"] = 0
        sig = [s for s in sig if s["signal"] != "text:talk_screening"]
    # fetched page types
    for u, tr, node, verdict, rr in matched:
        if verdict != "same" or not node:
            continue
        t = node.get("type") or ""
        if "MusicEvent" in t:
            f["ld_music"] = 1
        if "ComedyEvent" in t:
            f["ld_comedy"] = 1
        if "TheaterEvent" in t:
            f["ld_theater"] = 1
    if f["ld_music"]:
        sig.append({"signal": "page @type MusicEvent", "source": "fetch", "direction": "+"})
    if f["ld_comedy"] or f["ld_theater"]:
        sig.append({"signal": "page @type Comedy/TheaterEvent", "source": "fetch", "direction": "-"})
    vn = " ".join(x for x in g["venue_raw"].dropna()) if len(g) else ""
    if VENUE_NEG.search(vn):
        f["venue_neg"] = 1
        sig.append({"signal": "venue name: comedy/karaoke/theatre", "source": "venue", "direction": "-"})
    if srcs and srcs <= {"allevents", "eventbrite", "eventbrite_api", "amny_events", "brooklynpaper_events",
                         "clubfreetime"} and not (pos or f["perf_link"] or f["cat_music"] or f["genre"]):
        f["agg_only"] = 1
        sig.append({"signal": "general aggregator only, little music evidence", "source": ",".join(sorted(srcs)),
                    "direction": "-"})
    titles = " ".join(x for x in g["title"].dropna()) if len(g) else ""
    pnames = " ".join(x for x in pf["name_raw"].dropna()) if len(pf) else ""
    blobs = " ".join(" ".join(x for x in (r.title, r.subtitle, r.description_excerpt) if isinstance(x, str))
                     for r in g.itertuples()) if len(g) else ""
    genres = " ".join(x for x in g["genre_raw"].dropna()) if len(g) else ""
    if "resident_advisor" in srcs:
        f["ra_club"] = 1
        sig.append({"signal": "RA club listing", "source": "resident_advisor", "direction": "-"})
    if DJ_WORD.search(titles) or DJ_WORD.search(pnames):
        f["dj_word"] = 1
        sig.append({"signal": "DJ / b2b / open decks in title or lineup", "source": "titles", "direction": "-"})
    if LIVE_TAG.search(titles) or LIVE_TAG.search(blobs):
        f["live_tag"] = 1
        sig.append({"signal": "live / band / concert wording", "source": "titles/descriptions", "direction": "+"})
    if ELEC_GENRE.search(genres) or ELEC_GENRE.search(titles):
        f["elec_genre"] = 1
    if PARTY_WORD.search(titles):
        f["party_word"] = 1
        sig.append({"signal": "party / NYE / brunch title", "source": "titles", "direction": "-"})
    if BROADWAY_VENUE.search(vn):
        f["broadway_venue"] = 1
        sig.append({"signal": "theatre-district / play venue", "source": "venue", "direction": "-"})
    if f["excl_drag"] or re.search(r"\bdrag\b", titles, re.I):
        f["drag_any"] = 1
    t_nv = titles
    for v in vnames:   # a venue called "… Piano Bar" is not a piano-bar singalong
        t_nv = re.sub(re.escape(v), " ", t_nv, flags=re.I)
    gw = grey_area(t_nv)
    if gw:   # M8: grey areas stay borderline
        f["grey_rule"] = 1
        sig.append({"signal": f"grey area ({gw}): borderline at most", "source": "titles", "direction": "0"})
    djish = f["ra_club"] or f["dj_word"] or f["dj_generic"] or (f["elec_genre"] and f["party_word"])
    live = f["live_tag"] or f["vinyl"] or f["composer"] or "instrument" in pos or "ensemble" in pos
    if djish and not live:
        f["dj_presumed_alone"] = 1
        sig.append({"signal": "DJ event without live music, vinyl or composer evidence", "source": "all",
                    "direction": "-"})
    if ms and f["live_tag"]:
        f["music_src_live"] = 1
    from musicmap.eventdisplay.text import clean_venue, key as _key
    vs = [VSTATS.get(_key(clean_venue(v) or "")) for v in vnames]
    vs = [x for x in vs if x and x[1] >= 3]
    if vs:
        k, n = max(vs, key=lambda x: x[1])
        f["venue_known"] = 1
        f["venue_music"] = round(k / n, 3)
        if k / n >= 0.6:
            sig.append({"signal": f"venue mostly hosts music listings ({k}/{n})", "source": "venue", "direction": "+"})
    vd = [VSTATS_DJ.get(_key(clean_venue(v) or "")) for v in vnames]
    vd = [x for x in vd if x and x[1] >= 4]
    if vd:
        k2, n2 = max(vd, key=lambda x: x[1])
        f["venue_dj"] = round(k2 / n2, 3)
        if k2 / n2 >= 0.5:
            sig.append({"signal": f"venue mostly hosts DJ/club listings ({k2}/{n2})", "source": "venue",
                        "direction": "-"})
    if re.search(r"\b(podcast|in conversation|live taping|book (launch|signing)|q&a|panel|lecture|reading)\b",
                 titles, re.I):
        f["talk_word"] = 1
        sig.append({"signal": "podcast / talk wording", "source": "titles", "direction": "-"})
    # one act, listed only by Songkick/OMR-style feeds, no genre and no live wording (comedians and DJs hide here)
    if srcs and srcs <= {"songkick", "ohmyrockness", "jambase", "allevents"} and not (f["genre"] or f["live_tag"] or pos) \
            and (pf["performer_key"].nunique() if len(pf) else 0) <= 1:
        f["single_bare"] = 1
    if len(pf) and pf["performer_key"].nunique() >= 2 and not f["dj_word"]:
        f["multi_act"] = 1
    return f, sig


def category(f, sig) -> str | None:
    order = [("excl_karaoke", "karaoke"), ("excl_dueling", "dueling pianos"), ("excl_comedy", "comedy"),
             ("ld_comedy", "comedy"), ("excl_trivia", "trivia")]
    for k, c in order:
        if f.get(k):
            return c
    negs = [s["signal"].split(":", 1)[1] for s in sig if s["direction"] == "-" and s["signal"].startswith("text:")]
    for s in ("broadway_musical", "theatre_play", "class_workshop", "talk_screening", "exhibition_tour", "market",
              "social_networking", "fitness", "revue_strip", "cruise_party", "comedy", "karaoke", "trivia",
              "dueling_pianos"):
        if s in negs:
            return NEG_CAT[s]
    if f.get("excl_theatre") or f.get("ld_theater"):
        return "theatre"
    if f.get("dj_generic_alone") or f.get("dj_presumed_alone"):
        return "DJ non-vinyl"
    if f.get("grey_rule"):
        return "grey area"
    if f.get("drag_any"):
        return "other"
    return "other"


LISTENING_RX = re.compile(r"\b(?:vinyl|album|record|playback)?\s*listening (?:series|party|session|event)\b", re.I)
VS_DOUBT = ("excl_comedy", "excl_theatre", "excl_drag", "drag_any", "neg_text", "neg_strong", "ld_comedy", "ld_theater",
            "venue_neg", "grey", "grey_rule", "dj_generic", "dj_word", "ra_club", "dj_presumed_alone", "party_word",
            "broadway_venue", "talk_word")


# ---- comedy guard and widened music rules (Waverly 2026-12-25/26: comedy guard + options A and B)
COMEDY_RX = re.compile(r"\b(?:comedy|comedian|stand-?up|roast|improv|sketch show|podcast|live taping|fashion show|"
                       r"speed dating|museum tour|book talk|book club|in conversation|selected shorts|reading series|lecture|"
                       r"basketball|league|wrestling|boxing|tournament|game night)\b|\bfest\b.*\bcomed", re.I)
THEME_PARTY_RX = re.compile(
    r"\b(?:emo|tribute|night of|90'?s|00'?s|2000'?s|80'?s|decades?|y2k|throwback|mash-?ups?|sing-?along|taylor|swift|beyonc|"
    r"britney|bad bunny|drake|rihanna|abba|disney|broadway|brunch|bingo|karaoke|anthems|nostalgia|pop[- ]punk|"
    r"boy ?bands?|eras|slow jams|ladies night|silent disco|playlist|vs\.?|hookah|bottle|2-for-1|open bar|"
    r"happy hour|table service)\b", re.I)
# venues whose linked DJ listings are bar-party promos (DJ check 2026-12-26: San Antonios 55 of 272 additions)
PARTY_PROMO_VENUES = ("san antonios",)
MUSIC_SIGNALS = ("music_src", "perf_link", "ld_music", "genre", "pos_text", "donyc_music")


def title_head(t: str) -> str:
    t = re.split(r"\s*(?::|\||–|—|\s-\s|\bpresents\b|\blive\b|\btour\b|\bwith\b|\(|,)\s*", str(t or ""), maxsplit=1, flags=re.I)[0]
    from musicmap.eventdisplay.text import key as _key
    return _key(t)


def comedy_names(obs: pd.DataFrame, perf: pd.DataFrame) -> set:
    """CG1: names whose listings are mostly comedy-flagged (an exclusion signal, or a comedy category / genre / tag)."""
    from musicmap.eventdisplay.text import key as _key
    blob = (obs["category_raw"].fillna("").astype(str) + " " + obs["genre_raw"].fillna("").astype(str) + " "
            + obs["tags_raw"].fillna("").astype(str))
    # the word comedy counts in a title or category, or beside "comedian", "stand-up" ...; not in a description (FT8)
    # when the text also has music words
    text = obs["title"].fillna("").astype(str)
    if "description_excerpt" in obs:
        text = text + " " + obs["description_excerpt"].fillna("").astype(str)
    flag = blob.str.contains(r"\bcomedy\b", case=False) | obs["title"].astype(str).str.contains(r"\bcomedy\b", case=False) \
        | (obs["exclusion_signals"].astype(str).str.contains("comedy")
           & (text.str.contains(COMIC_RX) | ~text.map(lambda t: bool(set(S.fit_signals(t)) & POS_TEXT))))
    # a listing's names: its title head and its acts. A musician whose show once mentions improv or comedy is not a
    # comedian: most of the listings that name the act must be comedy (2026-12-28: Wendy Eisenberg, Nate Wooley)
    pairs = [(o, title_head(t)) for o, t in zip(obs["obs_id"], obs["title"]) if isinstance(t, str)]
    if len(perf):
        pairs += [(o, _key(n)) for o, n in zip(perf["obs_id"], perf["name_raw"]) if isinstance(n, str)]
    d = pd.DataFrame(pairs, columns=["obs_id", "name"]).drop_duplicates()
    d["comedy"] = d.obs_id.isin(set(obs.loc[flag, "obs_id"]))
    share = d[d.name.str.len() >= 5].groupby("name").comedy.mean()
    return set(share.index[share > 0.5])


def comedy_guard(g, pf) -> str | None:
    """CG1/CG2: the act or title head appears on comedy listings elsewhere, or the title names a comedy-ish format."""
    from musicmap.eventdisplay.text import key as _key
    titles = [str(t) for t in g["title"].dropna()] if len(g) else []
    for t in titles:
        m = COMEDY_RX.search(t)
        if m:
            return f"title: {m.group(0)}"
    heads = {title_head(t) for t in titles}
    acts = {_key(n) for n in pf["name_raw"].dropna()} if pf is not None and len(pf) else set()
    hit = (heads | acts) & COMEDY_NAMES
    if hit and comedy_only_in_bio(g, pf, venue_share([str(v) for v in g["venue_raw"].dropna().unique()])):     # CG3
        return None
    return f"act on comedy listings: {sorted(hit)[0]}" if hit else None


def music_room(g) -> int:
    """1 when the venue is on the documented list of rooms with music every night (venuesite/rank.py DAILY_ROOMS)."""
    from musicmap.venuesite.rank import DAILY_ROOMS
    v = [re.sub(r"[^a-z0-9]+", " ", x.lower()).strip() for x in g["venue_raw"].dropna()] if len(g) else []
    return int(any(re.fullmatch(rf"(?:the )?{d}(?: jazz club| at .*)?", x) for x in v for d in DAILY_ROOMS))


_RULED_OUT: dict | None = None


def ruled_out(pf, day) -> str:
    """Kind of act ('comedy' ...) when this one event was read and ruled out by hand (config/ruled_out_events.csv), else
    ''. Matched by date and act, so the same act on any other date is judged afresh: it is a list of decisions, not a
    filter (Waverly, 2026-12-16)."""
    global _RULED_OUT
    from musicmap.eventdisplay.text import key
    if _RULED_OUT is None:
        fn = Path(__file__).resolve().parents[2] / "config/ruled_out_events.csv"
        _RULED_OUT = {(str(r.date), key(r.act)): r.kind for r in pd.read_csv(fn).itertuples(index=False)} if fn.exists() else {}
    names = {key(n) for n in pf["name_raw"].dropna()} if pf is not None and len(pf) else set()
    kinds = [_RULED_OUT.get((str(day)[:10], n)) for n in sorted(names)]
    return kinds[0] if kinds and all(kinds) else ""


READER_DOUBT: set = set()          # shows whose venue reader set its own listing aside (FT3); filled by build.py
SOFT_TEXT = {"comedy": ("comedy",), "karaoke": ("karaoke",), "trivia": ("trivia",), "dueling_pianos": ("dueling_pianos",),
             "theatre": ("theatre_play", "broadway_musical"), "drag": ()}


NO_COMICS = {"nycjazzrecord", "nycnoise", "classicalvoice"}      # music calendars that don't list comedians


def mentions(g, pf, matched, dfeat, ltags, music_share: float) -> set:
    """FT7: kinds (comedy, karaoke, theatre ...) named only in descriptions of a show that is plainly music. Then the word
    is about something else ("karaoke after the set", "mixes storytelling and comedy") and says nothing about the show.
    Plainly music = acts are billed, the texts name an ensemble, instrument, genre or live band, the room mostly hosts
    music or a music calendar without comedians lists the show, and no page is typed as comedy or theatre. For comedy, no text may call the act a comedian either."""
    kinds = {t["tag"] for lt in ltags for t in lt if t["tag"] in SOFT_TEXT}
    if not kinds or pf is None or not len(pf) or not (music_share >= 0.7 or set(g["source"]) & NO_COMICS):
        return set()
    kinds -= {t["tag"] for lt in ltags for t in lt if t.get("where") in ("title", "category")}
    if any(v == "same" and n and re.search("ComedyEvent|TheaterEvent", n.get("type") or "") for _, _, n, v, _ in matched):
        return set()
    text = " ".join(str(x) for c in ("title", "subtitle", "description_excerpt") for x in g[c].dropna())
    ss = set(S.fit_signals(text))
    for o in g["obs_id"]:
        fd = dfeat.get(o)
        if fd and isinstance(fd.get("signals"), str):
            ss |= set(json.loads(fd["signals"]))
    if not ss & {"ensemble", "instrument", "genre_word", "live_band"}:
        return set()
    if COMIC_RX.search(text):
        kinds -= {"comedy"}
    return kinds


def score_event(e, g, pf, matched, dfeat, rec) -> dict:
    # FT2-FT6: listings that are not music shows are set aside first; the show is judged on the rest
    reader_doubt = e.event_id in READER_DOUBT
    if len(g):
        keep, why = decide([tags_of(r) for r in g.itertuples()], list(g["source"]))
        if why:
            return set_aside_result(why)
        if not all(keep):
            g = g[keep]
            pf = pf[pf["obs_id"].isin(set(g["obs_id"]))] if len(pf) else pf
    W, T = model()
    f, sig = features(e, g, pf, matched, dfeat)
    away = out_of_area(g)
    if away:
        sig.insert(0, {"signal": f"outside NYC ({away})", "source": "venue/location", "direction": "-"})
        return {"fit_confidence": 0.01, "fit_class": "out", "fit_category": "outside NYC",
                "fit_reasons": f"− outside NYC ({away})"[:200], "fit_signals": json.dumps(sig[:30]),
                "method": "rule", "features": json.dumps(f)}
    z = W.get("bias", 0) + sum(W.get(k, 0) * v for k, v in f.items())
    p = 1 / (1 + math.exp(-z))
    # hard rules on top of the model (ids: musicmap/eventscope.py, docs/events/music-scope.md)
    f["ruled_out"] = ruled_out(pf, e.date)
    f["music_room"] = music_room(g)
    # DJ rule (Waverly 2026-12-26, replaces the vinyl/composer-only test for named selectors): a DJ night listed on
    # Resident Advisor or with a linked DJ, without a theme-party title and not at a bar-party promoter, is an
    # artistic DJ booking (blind check: 78% artistic, 12% theme party, 2% not music)
    _titles = " ".join(str(t) for t in g["title"].dropna()) if len(g) else ""
    _vn = " ".join(str(v).lower() for v in g["venue_raw"].dropna()) if len(g) else ""
    djish = f.get("dj_presumed_alone") or f.get("dj_generic_alone") or f.get("dj_word") or f.get("ra_club")
    # an RA listing with no billed act counts only at a room that mostly hosts DJ nights (2026-12-27: an antiques fair
    # at the Park Avenue Armory came in as an act-less RA listing)
    _named = f.get("perf_any") or f.get("perf_link") or f.get("venue_dj", 0) >= 0.5
    if djish and (f.get("ra_club") or f.get("dj_link")) and _named and not THEME_PARTY_RX.search(_titles) \
            and not any(v in _vn for v in PARTY_PROMO_VENUES):
        f["dj_artistic"] = 1
    forced = None
    # M2: a title or category that says karaoke, trivia or dueling pianos was set aside above (FT5). What is left names
    # it in a description only and has no plain music evidence (FT7): borderline at most
    if f.get("excl_karaoke") or f.get("excl_dueling") or f.get("excl_trivia"):
        p = min(p, T["likely_fit"] - 0.001)
        sig.insert(0, {"signal": "karaoke / dueling pianos / trivia named in the description", "source": "rule", "direction": "-"})
    if (f.get("dj_presumed_alone") or f.get("dj_generic_alone")) and not (f.get("dj_link") or f.get("ld_music")
                                                                          or f.get("dj_artistic")):  # M5
        p, forced = min(p, 0.04), "out"
        sig.insert(0, {"signal": "DJ event without vinyl, composer or live evidence (out)", "source": "rule",
                       "direction": "-"})
    elif f.get("ruled_out"):                                                   # M3, M4, M6
        p, forced = min(p, 0.04), "out"
        sig.insert(0, {"signal": f"ruled out by hand ({f['ruled_out']})", "source": "config/ruled_out_events.csv",
                       "direction": "-"})
    elif f.get("excl_comedy"):                                                     # M3
        p = min(p, 0.3 if not f.get("live_tag") else 0.6)
    elif len(g) and any(s == "venue_site" and not untrusted(tags_of(r)) for s, r in zip(g["source"], g.itertuples())) \
            and f.get("perf_any") \
            and not any(f.get(k) for k in VS_DOUBT if not (
                # a musician's biography that mentions theatre is no doubt at a room where nearly everything is music
                k == "excl_theatre" and f.get("venue_music", 0) >= 0.9
                and not re.search(r"theat(?:er|re)|musical|play\b", " ".join(g["title"].dropna()), re.I))) \
            and not LISTENING_RX.search(" ".join(g["title"].dropna())):                        # VS11
        # an accepted collector's own music filter was checked by an independent checker; with acts billed and nothing
        # pointing elsewhere, that is enough for likely_fit at any venue (Waverly, 2026-12-25: option 1; before, the
        # room also had to score venue_music >= 0.5 or be on DAILY_ROOMS)
        if p < T["likely_fit"]:
            p = T["likely_fit"]
            sig.insert(0, {"signal": "on the accepted music calendar of a music venue", "source": "venue_site",
                           "direction": "+"})
    guard = comedy_guard(g, pf)
    if guard:
        f["comedy_guard"] = 1
    dj_doubts = ("dj_word", "dj_generic", "ra_club", "dj_presumed_alone", "party_word")
    doubt = any(f.get(k) for k in VS_DOUBT if not (f.get("dj_artistic") and k in dj_doubts)) or f.get("grey_rule")
    nsig = sum(1 for k in MUSIC_SIGNALS if f.get(k))
    doubt = doubt or reader_doubt or f.get("excl_karaoke") or f.get("excl_dueling") or f.get("excl_trivia")
    if not forced and not guard and not doubt and p < T["likely_fit"]:
        if f.get("venue_music", 0) >= 0.7:                                          # FA: music room, nothing against
            p = T["likely_fit"]
            sig.insert(0, {"signal": "venue mostly hosts music, no doubt signal (A)", "source": "rule", "direction": "+"})
        elif f.get("dj_artistic"):                                                    # FD: artistic DJ night
            p = T["likely_fit"]
            sig.insert(0, {"signal": "named DJ on RA or with a music link, no theme-party title (DJ rule)",
                           "source": "rule", "direction": "+"})
        elif nsig >= 2 and any(f.get(k) for k in ("music_src", "perf_link", "ld_music")):   # FB: two signals, one strong
            p = T["likely_fit"]
            sig.insert(0, {"signal": f"{nsig} independent music signals, no doubt signal (B)", "source": "rule",
                           "direction": "+"})
    if forced:
        cls = forced
    elif p >= T["fit"]:
        cls = "fit"
    elif p >= T["likely_fit"]:
        cls = "likely_fit"
    elif p >= T["borderline"]:
        cls = "borderline"
    elif p >= T["unlikely_fit"]:
        cls = "unlikely_fit"
    else:
        cls = "out"
    if guard and cls in ("fit", "likely_fit"):                                     # CG: comedy guard
        cls, p = "borderline", min(p, T["likely_fit"] - 0.001)
        sig.insert(0, {"signal": f"comedy guard ({guard}): borderline at most", "source": "rule", "direction": "-"})
    if f.get("grey_rule") and cls in ("fit", "likely_fit"):                        # M8
        cls, p = "borderline", min(p, T["likely_fit"] - 0.001)
    cat = category(f, sig) if cls in ("unlikely_fit", "out", "borderline") else None
    pos = [s["signal"] for s in sig if s["direction"] == "+"][:4]
    neg = [s["signal"] for s in sig if s["direction"] in ("-", "0")][:4]
    reasons = ("+ " + "; ".join(pos) if pos else "") + (" | − " + "; ".join(neg) if neg else "")
    return {"fit_confidence": round(p, 3), "fit_class": cls, "fit_category": cat,
            "fit_reasons": reasons.strip(" |")[:200] or "no music or exclusion evidence",
            "fit_signals": json.dumps(sig[:30]), "method": "model" if (REVIEW / "fit_model.json").exists() else "rule",
            "features": json.dumps(f)}
