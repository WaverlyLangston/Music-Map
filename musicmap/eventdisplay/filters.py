"""The one place that decides which listings are not music shows (rules FT1-FT8, Waverly 2026-12-30).

Collection keeps every listing in New York and in the window, with tags (musicmap/eventscope.py `text_tags`,
events/eventbrite_tags.py, venuesite/tagging.py). Here:

1. `listing_verdict` sets single listings aside: the title or category says karaoke / trivia / dueling pianos (M2) or
   comedy (M3), Eventbrite's own filing says comedy, theatre or dance (EB), or the venue's own reader says so (VF).
2. fit.score_event judges the show on the listings that are left, so one listing's wording can't take a show away that
   other listings describe as music. When none is left the show is out, and the listing's reason is the show's.
3. `mentions` finds words that stand only in a description of a show with clear music evidence; they don't count.

Every listing's tags and verdict go to data/eventdisplay/filter_log.parquet, and `python -m musicmap.eventdisplay.filters`
(last step of scripts/run_linking.sh) counts, per rule, what was set aside and what reached the map.
"""
from __future__ import annotations

import json
import re

import pandas as pd

from musicmap.events.eventbrite_tags import ACT, of_category
from musicmap.eventscope import text_tags

HEAD = {"title", "category"}
MUSIC_CALENDARS = {"songkick", "ohmyrockness", "nycnoise", "nycjazzrecord", "jambase"}
ALWAYS = {"karaoke", "trivia", "dueling_pianos"}
# "Musical" and "Opera" hold open mics and concerts as well as shows, so those filings alone set nothing aside
EB_OUT = re.compile(r"^(M2_|M3_comedy$|M4_filed_as_(?!musical|opera)|M4_M6_|by_hand$)")
VENUE_SAYS_NO = {"exclude_title_all", "exclude_title", "exclude_genres", "exclude_categories", "exclude_presented_by"}
# improvised music, not improv comedy; "Improv Spaces" presents concerts (Rock City Falls Trio at DiMenna Center)
IMPROV_MUSIC = re.compile(r"\b(?:jazz|free) improv\b|\bimprov spaces\b", re.I)
CATEGORY = {"karaoke": "karaoke", "trivia": "trivia", "dueling_pianos": "dueling pianos", "comedy": "comedy",
            "theatre": "theatre", "drag": "other"}


def _s(x) -> str:
    return x if isinstance(x, str) else ""


def tags_of(r) -> list[dict]:
    """The listing's tags. Listings collected before 2026-12-30 have none stored: they are read from the public fields;
    a word known only from the full description (exclusion_signals) counts as standing in the description."""
    raw = getattr(r, "filter_tags", None)
    if isinstance(raw, str) and raw:
        tags = json.loads(raw)
        if IMPROV_MUSIC.search(_s(getattr(r, "subtitle", None)) + " " + _s(getattr(r, "description_excerpt", None))):
            tags = [t for t in tags if not (t["tag"] == "comedy" and t.get("where") == "description" and _s(t.get("match")).lower() == "improv")]
        if any(t["tag"] == "dj_generic" for t in tags):
            from musicmap.eventdisplay.fit import THEME_PARTY_RX
            m = THEME_PARTY_RX.search(_s(r.title))
            if m:                        # the DJ rule needs to see a theme party's title, so this listing stays in
                tags.append({"rule": "M5", "tag": "theme_party", "where": "title", "match": m.group(0).lower()})
        return tags
    cat = " ".join(_s(getattr(r, c, None)) for c in ("genre_raw", "tags_raw", "category_raw"))
    desc = _s(getattr(r, "subtitle", None)) + " " + _s(r.description_excerpt)
    tags = text_tags(_s(r.title), cat, desc, _s(getattr(r, "venue_raw", None)))
    have = {t["tag"] for t in tags}
    try:
        old = json.loads(r.exclusion_signals) if _s(r.exclusion_signals) else []
    except json.JSONDecodeError:
        old = []
    for x in old:
        if x not in have:
            # "plays" used to count as theatre: when it is the only trace, it is a musician playing
            if x == "theatre" and re.search(r"\bplays?\b", _s(r.title) + " " + desc, re.I):
                continue
            if x == "comedy" and IMPROV_MUSIC.search(desc):
                continue
            tags.append({"rule": {"comedy": "M3", "theatre": "M4", "drag": "M8"}.get(x, "M2"), "tag": x,
                         "where": "description", "match": None})
    for t in tags:
        t.setdefault("live", True)       # the old collection stage kept a flagged listing only with a live-music word
        t.setdefault("music_source", True)
    if _s(r.source).startswith("eventbrite"):
        f = of_category(_s(r.category_raw))
        if f["category"].lower() != "music" and \
                re.search(r"\b(theatre|theater|dance|comedy)\b", f["subcategory"], re.I) and not ACT.search(_s(r.title)):
            tags.append({"rule": "EB", "tag": "M4_filed_as_" + f["subcategory"].lower().replace(" ", "_"),
                         "where": "category", "verdict": "drop", "match": f["subcategory"]})
    return tags


def online_copy(t: dict | None) -> bool:
    """The venue's listing of the online stream of a show in its room ("LIVESTREAM | A Singer"): it goes, the show stays."""
    return bool(t) and t["rule"] == "VF" and bool(re.match(r"live\s?stream", _s(t.get("match")), re.I))


def listing_verdict(tags: list[dict]) -> dict | None:
    """The tag that sets this listing aside, or None."""
    for t in tags:
        if t["rule"] == "VF" and t.get("verdict") == "drop":
            return t                                                         # FT3: the venue's own reader
    for t in tags:
        if t["tag"] in ALWAYS and t.get("where") in HEAD:
            return t                                                         # FT5
    for t in tags:
        if t["rule"] == "EB" and t.get("verdict") == "drop" and EB_OUT.search(t["tag"]):
            return t                                                         # FT4
    for t in tags:
        if t["tag"] in ("comedy", "drag") and t.get("where") in HEAD and not t.get("live") and \
                (t["tag"] == "comedy" or not t.get("music_source")):
            return t                                                         # FT6
    return None


def silent(tags: list[dict], sure: bool = False) -> bool:
    """No live-music word, and a comedy mention or a bare DJ mention: this listing alone says nothing for or against a
    show that other listings describe."""
    if not sure and any(t["tag"] == "theme_party" for t in tags):
        return False
    return any(not t.get("live", True) and (t["tag"] == "dj_generic" or (t["tag"] == "comedy" and t.get("where") == "description"))
               for t in tags)


def decide(tags: list[list[dict]], sources: list[str]) -> tuple[list[bool], dict | None]:
    """One show's listings -> (which ones it is judged on, the reason when none is left)."""
    named = [next((t for t in tt if t["tag"] in ALWAYS and t.get("where") in HEAD), None) for tt in tags]
    n = sum(t is not None for t in named)
    # FT5: the venue's own title, or at least half of the listings, say karaoke / trivia / dueling pianos
    if n and (2 * n >= len(tags) or any(t and s == "venue_site" for t, s in zip(named, sources))):
        return [False] * len(tags), next((t for t, s in zip(named, sources) if t and s == "venue_site"),
                                         next(t for t in named if t))
    # FT3: the venue's own title or category rule says this night is not music: it outweighs other sites' copies.
    # Weaker signs (no word from its music list, DICE's tags, a word in the text) only take the listing out and leave a doubt
    for t in (x for tt in tags for x in tt):
        if t["rule"] == "VF" and t["tag"] in VENUE_SAYS_NO and not online_copy(t):
            return [False] * len(tags), t
    verd = [listing_verdict(t) for t in tags]
    if verd and all(verd):
        return [False] * len(tags), verd[0]
    # FT4: Eventbrite's filing decides only for shows no other site lists; beside others it stays as evidence
    keep = [v is None or (v["rule"] == "EB" and s != "venue_site") for v, s in zip(verd, sources)]
    # two music calendars list the act: one seller's "open bar" title is a package around a concert (The Knocks)
    sure = len({s for s, k in zip(sources, keep) if k and s in MUSIC_CALENDARS}) >= 2
    if any(k and not silent(t, sure) for k, t in zip(keep, tags)):           # FT6b
        keep = [k and not silent(t, sure) for k, t in zip(keep, tags)]
    return keep, None


def lends_nothing(verdict: dict | None) -> bool:
    """FT12: a listing set aside as not music gives a show no name, act, time or price either. A listing that only says
    nothing about music (FT6b) is still a listing of the same show and keeps lending them."""
    return bool(verdict) and verdict["rule"] != "FT6b"


def untrusted(tags: list[dict]) -> bool:
    """A venue-reader listing whose own text gave no music evidence: VS11's trust in the reader doesn't cover it."""
    return any(t.get("verdict") == "drop" for t in tags)


def category_of(t: dict) -> str:
    if t["tag"] in CATEGORY:
        return CATEGORY[t["tag"]]
    x = (t["tag"] + " " + str(t.get("match") or "")).lower()
    for k, v in (("karaoke", "karaoke"), ("trivia", "trivia"), ("comedy", "comedy"), ("stand", "comedy"), ("theat", "theatre"),
                 ("musical", "musical"), ("workshop", "class/workshop"), ("class", "class/workshop"), ("screening", "talk/screening"),
                 ("film", "talk/screening"), ("talk", "talk/screening"), ("book", "talk/screening"), ("market", "market")):
        if k in x:
            return v
    return "other"


def set_aside_result(t: dict) -> dict:
    why = f"listing set aside: {t['rule']} {t['tag']} in {t.get('where')}" + (f" ({t['match']})" if t.get("match") else "")
    return {"fit_confidence": 0.01, "fit_class": "out", "fit_category": category_of(t), "fit_reasons": f"− {why}"[:200],
            "fit_signals": json.dumps([{"signal": why[:300], "source": "filters", "direction": "-"}]), "method": "filter",
            "features": "{}"}


# -------------------------------------------------------------------- report --
def verdicts(obs: pd.DataFrame, tagl: list) -> list[dict | None]:
    """Per listing, the tag that set it aside in its show (decide), or None."""
    out: list = [None] * len(obs)
    by: dict = {}
    for i, e in enumerate(obs.event_id):
        by.setdefault(e, []).append(i)
    src = list(obs.source)
    for ii in by.values():
        tt = [tagl[i] for i in ii]
        if not any(tt):
            continue
        keep, why = decide(tt, [src[i] for i in ii])
        for i, k, t in zip(ii, keep, tt):
            if not k:
                out[i] = why or listing_verdict(t) or {"rule": "FT6b", "tag": "silent_beside_others"}
    return out


def drop_set_aside(obs: pd.DataFrame, perf: pd.DataFrame, verd: list) -> tuple[pd.DataFrame, pd.DataFrame, dict]:
    """FT12: listings, acts and listings per show without the listings that lend nothing. The groups are made after the
    removal: before 2027-01-01 they were made first, and an online copy still lent its name and start time."""
    left = pd.Series([not lends_nothing(v) for v in verd], index=obs.index, dtype=bool)
    out = ~left & left.groupby(obs["event_id"]).transform("any")            # shows with no other listing keep theirs: they are out anyway
    print(f"filter stage: {int((~left).sum())} listings set aside, {int(out.sum())} of them beside other listings of the show")
    gone = set(obs.loc[out, "obs_id"])
    obs = obs[~out]
    return obs, perf[~perf["obs_id"].isin(gone)], {k: v for k, v in obs.groupby("event_id")}


def log_frame(obs: pd.DataFrame, tags: pd.Series, verdicts: pd.Series) -> pd.DataFrame:
    return pd.DataFrame({"obs_id": obs.obs_id.values, "event_id": obs.event_id.values, "source": obs.source.values,
                         "date": obs.date.values, "title": obs.title.values, "venue": obs.venue_raw.values,
                         "source_url": obs.source_url.values,
                         "tags": [json.dumps(t, ensure_ascii=False) if t else None for t in tags],
                         "set_aside_by": [f"{v['rule']}:{v['tag']}" if v else None for v in verdicts]})


def report() -> pd.DataFrame:
    """One row per rule, tag, place and source: listings tagged, set aside, and what became of their shows."""
    from pathlib import Path
    root = Path(__file__).resolve().parents[2]
    L = pd.read_parquet(root / "data/eventdisplay/filter_log.parquet")
    fit = pd.read_parquet(root / "data/eventdisplay/map_fit.parquet").set_index("event_id").fit_class
    pts = set(pd.read_parquet(root / "data/linking/event_points.parquet", columns=["event_id"]).event_id)
    from musicmap import window
    L = L[L.date.astype(str) >= window.START.isoformat()]
    rows = []
    for r in L.dropna(subset=["tags"]).itertuples():
        tt = json.loads(r.tags)
        old = next((t.get("match") for t in tt if t["rule"] == "old"), None)
        for t in tt:
            if t["rule"] == "old":
                continue
            rows.append((t["rule"], t["tag"].split(":")[0], t.get("where"), r.source, r.obs_id, r.event_id,
                         isinstance(r.set_aside_by, str), old is not None, fit.get(r.event_id) in ("fit", "likely_fit"),
                         r.event_id in pts))
    T = pd.DataFrame(rows, columns=["rule", "tag", "where", "source", "obs", "event", "aside", "old_drop", "music", "on_map"])
    out = T.groupby(["rule", "tag", "where", "source"], dropna=False).agg(
        listings=("obs", "nunique"), set_aside=("aside", "sum"), dropped_before=("old_drop", "sum")).reset_index()
    ev = T.drop_duplicates(["rule", "tag", "where", "source", "event"]).groupby(
        ["rule", "tag", "where", "source"], dropna=False).agg(shows=("event", "size"), judged_music=("music", "sum"),
                                                              on_map=("on_map", "sum")).reset_index()
    out = out.merge(ev, on=["rule", "tag", "where", "source"])
    out.to_csv(root / "data/eventdisplay/filter_report.csv", index=False)
    s = out.groupby(["rule", "tag", "where"], dropna=False)[["listings", "set_aside", "dropped_before", "shows", "judged_music", "on_map"]].sum()
    print(s.sort_values("listings", ascending=False).to_string())
    return out


if __name__ == "__main__":
    report()
