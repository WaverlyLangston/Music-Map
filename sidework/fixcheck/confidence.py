"""When can a performer read from an event title be trusted? Signals for each title reading, on two hand-checked sets.

  python -m sidework.fixcheck.confidence --sheet-snap <titlecheck snap> --venue-snap <fixcheck snap> --out <dir>

Set A: the 127 sheet rows (truth.csv). Set B: other Jan-Feb events at the same venues whose acts the map already shows
from listed performers; a title reading that matches them is right, and the ones that do not were judged by hand
(holdout_labels.csv). For every title reading the script records signals that need no judgement, so a rule can be
chosen on one set and checked on the other. Writes readings.csv.
"""
from __future__ import annotations

import argparse
import glob
import json
import re
from pathlib import Path

import pandas as pd

from musicmap.eventdisplay import title_rules as TR
from musicmap.eventdisplay.text import key
from sidework.fixcheck import fixes as F
from sidework.fixcheck.sheet_eval import load_pages, split, verdict

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
OBS = ROOT / "data/events/observations"
SOCIAL_RX = re.compile(r"(bandcamp\.com|instagram\.com|spotify\.com|soundcloud\.com|youtube\.com|facebook\.com|"
                       r"linktr\.ee|music\.apple\.com|tiktok\.com)", re.I)
EVENT_WORDS = re.compile(r"\b(?:jam|session|recital|show|concert|festival|holiday|anniversary|presents?|series|night|party|"
                         r"tour|happy hour|showcase|celebrat\w*|tribute|evening|matinee|brunch|spectacular|edition|"
                         r"experience|weekender|christmas|new year|nyd|nye|class|launch|birthday|vol\.?|volume|"
                         r"listening|meets|playhouse|records|disk|postponed|cancel\w*|sold out|tues|fest)\b|\d", re.I)


def performer_index(L: pd.DataFrame) -> dict[str, set]:
    """Performer name key -> events where some source lists it as a performer (not read from a title)."""
    P = pd.concat([pd.read_parquet(f, columns=["event_obs_id", "name_raw", "name_basis"])
                   for f in glob.glob(str(OBS / "performers/*.parquet")) if "__img" not in f])
    P = P[~P.name_basis.fillna("").str.contains("title")]
    P = P.merge(L[["event_obs_id", "event_id"]], on="event_obs_id")
    idx: dict[str, set] = {}
    for n, e in zip(P.name_raw.astype(str), P.event_id):
        k = key(TR.GROUP_RX.sub("", n))
        if len(k) >= 3:
            idx.setdefault(k, set()).add(e)
    return idx


def venue_rates(ed: pd.DataFrame) -> dict[str, tuple[int, int, set]]:
    """Venue -> (events whose title is one of the listed performers, events with listed performers, ids of the first)."""
    out = {}
    q = ed[ed.performers.notna() & (ed.performers_basis == "listed")]
    for v, g in q.groupby("venue_name"):
        hit = {r.event_id for r in g.itertuples()
               if any(F.same_name(str(r.name), p) for p in str(r.performers).split(" · "))}
        out[v] = (len(hit), len(g), hit)
    return out


def signals(acts: list[str], title: str, venue: str, eid_self: set, pages: list[dict], pidx, vrate, ev_venue) -> dict:
    t0 = re.sub(r"\s+", " ", TR.strip_venue(TR.NOTE_RX.sub(" ", TR.EMOJI_RX.sub(" ", title)), [venue])).strip(" -–—|:")
    lead = acts[0]
    words = re.findall(r"[^\W\d_][\w.'’\-]*", re.sub(r"[\"“”]", "", lead))
    text = "\n".join(p.get("text", "") for p in pages)
    links = "\n".join(p.get("links", "") for p in pages)
    n_title = len(re.findall(re.escape(title[:40]), text, re.I)) if title else 0
    n_act = sum(len(re.findall(r"(?<!\w)" + re.escape(a) + r"(?!\w)", text, re.I)) for a in acts[:1])
    soc = [ln for ln in links.split("\n") if SOCIAL_RX.search(ln) and len(key(lead)) >= 4
           and key(lead) in key(ln.split("->")[-1]) + key(ln.split("->")[0])]
    hits, n = (0, 0)
    if venue in vrate:
        h, n, ids = vrate[venue]
        hits = h - len(ids & eid_self)
        n = n - len(ev_venue & eid_self)
    return dict(
        n_acts=len(acts),
        whole_title=key(lead) == key(t0),
        known=bool(TR.match_known(lead)),
        billed_elsewhere=all(any(e not in eid_self for e in pidx.get(key(TR.GROUP_RX.sub("", a)), ())) for a in acts),
        venue_rate=round(hits / n, 3) if n >= 10 else None, venue_n=n,
        band_word=bool(TR.ACT_WORD_RX.search(lead)),
        person_shape=2 <= len(words) <= 4 and all(w[0].isupper() for w in words),
        event_words=bool(any(EVENT_WORDS.search(a) for a in acts)),
        colon_or_dash=bool(re.search(r":\s|\s[-–—]\s|\|", title)),
        page_mentions=max(0, n_act - n_title), social_link=bool(soc),
        all_caps=lead.isupper() and len(lead) > 3)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--sheet-snap", required=True)
    ap.add_argument("--venue-snap", required=True)
    ap.add_argument("--out", required=True)
    a = ap.parse_args()
    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    ed = pd.read_parquet(ROOT / "data/eventdisplay/event_display.parquet")
    L = pd.read_parquet(ROOT / "data/eventdedupe/links.parquet")
    pidx = performer_index(L)
    vrate = venue_rates(ed)
    listed = ed[ed.performers.notna() & (ed.performers_basis == "listed")]
    ev_by_venue = listed.groupby("venue_name").event_id.apply(set).to_dict()
    E = ed.set_index("event_id")
    rows = []
    # ---- set A: sheet rows
    T = pd.read_csv(HERE / "truth.csv")
    for r in T.itertuples():
        t2 = F.f2_title(r.title, r.venue)
        acts = F.gate_proposed(t2["fixed"], [], r.title)
        if not acts:
            continue
        pages = load_pages(Path(a.sheet_snap), r.row, json.loads(r.urls), r.title)
        v = verdict(acts, split(r.performers))
        rows.append(dict(set="A sheet", id=r.row, title=r.title, venue=r.venue, acts="; ".join(acts),
                         truth=r.performers if isinstance(r.performers, str) else "",
                         label="right" if v in ("right", "partial") else "wrong", verdict=v,
                         **signals(acts, r.title, r.venue, set(split(r.event_ids)), pages, pidx, vrate,
                                   ev_by_venue.get(r.venue, set()))))
    # ---- set B: other events whose acts the map shows from listed performers
    hand = pd.read_csv(HERE / "holdout_labels.csv").set_index("title").label.to_dict()
    pages_json = json.loads((HERE / "pages.json").read_text())
    seen = set()
    for p in pages_json:
        eid = p["row"]
        if eid not in E.index or not (Path(a.venue_snap) / eid).exists():
            continue
        e = E.loc[eid]
        if not isinstance(e["performers"], str) or e["performers_basis"] != "listed" or not isinstance(e["name"], str):
            continue
        title, venue = e["name"], e["venue_name"]
        if (title, venue) in seen:
            continue
        seen.add((title, venue))
        acts = F.gate_proposed(F.f2_title(title, venue)["fixed"], [], title)
        if not acts:
            continue
        shown = e["performers"].split(" · ")
        agree = all(any(F.same_name(x, s) for s in shown) for x in acts)
        label = "right" if agree else hand.get(title)
        if label is None:
            continue
        pages = load_pages(Path(a.venue_snap), eid, p["urls"], title)
        rows.append(dict(set="B other events", id=eid, title=title, venue=venue, acts="; ".join(acts),
                         truth=e["performers"], label=label, verdict="matches the map" if agree else "judged by hand",
                         **signals(acts, title, venue, {eid}, pages, pidx, vrate, ev_by_venue.get(venue, set()))))
    R = pd.DataFrame(rows)
    R.to_csv(out / "readings.csv", index=False)
    print(R.groupby("set").label.value_counts().to_string())


if __name__ == "__main__":
    main()
