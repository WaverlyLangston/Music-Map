"""Phase 2 (round 2) ordering of venue-site candidates: small, hip, DIY rooms first.

  python -m musicmap.venuesite.diy      -> data/venuesites/phase2_rank.csv, prints the calibration venues' ranks

phase2 = diy_factor x volume2 x sqrt(gap)      (pool: venues past the stage-2 top 40 with no collector config yet)
  volume2 = max(stage-2 volume, own x music share)  — own = December events the venue's own site shows at discovery
            (aggregators under-list small rooms, so the venue's own count wins wherever it is larger); music share
            = the venue's in-scope share of its aggregator events (stage-2 volume / all events; 0.5 when unknown), so
            a church or comedy club's own calendar doesn't count as music; used only for venues with >= 2 DIY points
  gap     = stage-2 gap (share of missing shown fields), square-rooted so DIY rooms with decent listings still rank
  diy_factor = 2 ** (diy points / 2); points from signals only (no hand boosts):
    + venue type: bar / club / nightclub / lounge / cafe / gallery / DIY or arts space / small music venue  (+1)
    - venue type: arena / stadium / concert hall / theater-institution / campus / museum / church        (-2)
    + listed by Oh My Rockness (+2), Dice venue (+1), DoNYC (+0.5); NYC Noise / Club Free Time listings (+0.5)
    + small: capacity <= 400 (+1); - 400-1000 (-0.5); - over 1000 (-2)
    + ticketing seen at discovery: Dice, VenuePilot, Viewcy, Eventbrite, Squarespace, Partiful, or none (+1)
    - major ticketing parent: Ticketmaster, Live Nation, AXS, SeeTickets, Etix, Eventim (-1.5)
The calibration list (Waverly's examples) is checked, never boosted: CALIBRATION below.
MANUAL_TOP (Waverly, 2026-12-12): venues moved to the top by hand because no signal sees their December volume
(Dice widget / no calendar page); they keep their scores, the 'why' says so.
"""
from __future__ import annotations

import json
import re

import pandas as pd

from .settings import DATA, ROOT

MANUAL_TOP = {"v_164b03eb6189": "Basement", "v_56fb5ac2ecf6": "Rubulad"}
CALIBRATION = {"v_ec7b560dec02": "Baby's All Right", "v_00327e4c21c6": "Gold Sounds", "v_56fb5ac2ecf6": "Rubulad",
               "v_9ae2056a7143": "Littlefield", "v_b878cae5a990": "Nublu Classic", "v_fe70cabdecdf": "The Stone",
               "v_b2857b248dec": "Public Records", "v_164b03eb6189": "Basement", "v_37476141178c": "TV Eye",
               "v_eb5504575e94": "Trans-Pecos", "v_f4c45726e245": "Wonderville", "v_363d6773faec": "IBEAM"}
SMALL_TYPE = re.compile(r"amenity=(bar|nightclub|pub|cafe|music_venue|events_venue|arts_centre)|\bbar\b|nightclub|"
                        r"dance_club|lounge|\bclub\b|cafe|art_gallery|gallery|arcade|diy|loft|warehouse|"
                        r"music venue \(oh my rockness|jazz club|club=music")
BIG_TYPE = re.compile(r"arena|stadium|concert_hall|concert hall|performing arts cent|college|university|campus|"
                      r"museum|library|place_of_worship|church|cathedral|amphithe|ballroom")
GOOD_TIX = {"dice", "dice_widget", "venuepilot", "viewcy", "eventbrite", "eventbrite_widget", "squarespace",
            "squarespace_events", "partiful", "posh", "shotgun"}
BIG_TIX = {"ticketmaster", "livenation", "axs", "seetickets", "etix", "eventim"}


def _probe_platforms() -> dict:
    out = {}
    for f in (DATA / "probes").glob("v_*.json"):
        try:
            j = json.loads(f.read_text())
        except ValueError:
            # truncated file: the summary keys come first since discover v2.1; read what we can
            t = f.read_text()
            m = re.search(r'"platforms": \[(.*?)\]', t, re.S)
            j = {"platforms": re.findall(r'"([\w-]+)"', m.group(1)) if m else []}
            for k in ("group", "collector", "own_dec_events", "blocked"):
                mm = re.search(rf'"{k}": ("?)([^",\n]*)\1', t)
                if mm:
                    j[k] = mm.group(2)
        out[f.stem] = j
    return out


def score() -> pd.DataFrame:
    P = pd.read_parquet(DATA / "priority.parquet")
    P = P[P.venue_key.str.startswith("v_") & ~P.outside_nyc.fillna(False)].copy()
    VV = pd.read_parquet(ROOT / "data/dedupe/venue_values.parquet", columns=["venue_id", "field", "value_norm"])
    VV = VV[VV.venue_id.isin(P.venue_key) & VV.field.isin(["category", "capacity"])]
    cats = VV[VV.field == "category"].groupby("venue_id").value_norm.apply(lambda s: " ; ".join(s.dropna()))
    cap = pd.to_numeric(VV[VV.field == "capacity"].value_norm, errors="coerce").groupby(VV.venue_id).median()
    # event-source mix: DIY-leaning listings
    A = pd.read_parquet(DATA / "attribution.parquet", columns=["event_id", "venue_key"])
    E = pd.read_parquet(ROOT / "data/eventdedupe/events.parquet", columns=["event_id", "sources"])
    AE = A.merge(E, on="event_id")
    AE["diy_src"] = AE.sources.astype(str).str.contains("nycnoise|clubfreetime|ohmyrockness")
    diy_src = AE.groupby("venue_key").diy_src.mean()
    probes = _probe_platforms()
    rows = []
    for _, r in P.iterrows():
        k = r.venue_key
        c = cats.get(k, "")
        pts, why = 0.0, []
        if SMALL_TYPE.search(c):
            pts += 1; why.append("bar/club/small room")                         # noqa: E702
        if BIG_TYPE.search(c):
            pts -= 2; why.append("large/institutional type")                    # noqa: E702
        if "oh my rockness" in c:
            pts += 2; why.append("Oh My Rockness venue")                        # noqa: E702
        if "dice venue" in c:
            pts += 1; why.append("Dice venue")                                  # noqa: E702
        if "donyc venue" in c:
            pts += 0.5
        if diy_src.get(k, 0) >= 0.2:
            pts += 0.5; why.append("NYC Noise/Club Free Time listings")         # noqa: E702
        cp = cap.get(k)
        if pd.notna(cp):
            if cp <= 400:
                pts += 1; why.append(f"cap ~{int(cp)}")                         # noqa: E702
            elif cp <= 1000:
                pts -= 0.5
            else:
                pts -= 2; why.append(f"cap ~{int(cp)}")                         # noqa: E702
        pr = probes.get(k, {})
        plats = set(pr.get("platforms") or [])
        if plats & BIG_TIX:
            pts -= 1.5; why.append("major ticketing")                           # noqa: E702
        elif plats & GOOD_TIX or (pr and not plats & BIG_TIX and pr.get("group") in ("C", None)):
            pts += 1; why.append("indie ticketing" if plats & GOOD_TIX else "own site, no seller")  # noqa: E702
        own = pd.to_numeric(pr.get("own_dec_events"), errors="coerce")
        own = 0 if pd.isna(own) else float(own)
        share = min(1.0, float(r.events) / r.events_all) if r.events_all else 0.5
        vol2 = max(float(r.volume), own * share) if pts >= 2 else float(r.volume)   # own count: DIY-profile rooms only
        f = 2 ** (pts / 2)
        rows.append({"venue_key": k, "venue_name": r.venue_name, "stage2_rank": int(r["rank"]),
                     "volume": r.volume, "own_dec_events": own, "volume2": vol2, "gap": round(r.gap, 3),
                     "diy_points": pts, "diy_factor": f, "phase2": round(f * vol2 * r.gap ** 0.5, 2), "music_share": round(share, 2),
                     "group": pr.get("group"), "collector": pr.get("collector"),
                     "blocked": str(pr.get("blocked")).lower() == "true", "probed": bool(pr),
                     "why": "; ".join(why)})
    S = pd.DataFrame(rows)
    done = {p.stem for p in (ROOT / "config/venuesites").glob("v_*.yaml")}
    S = S[((S.stage2_rank > 40) | S.venue_key.isin(CALIBRATION)) & ~S.venue_key.isin(done)]
    S["manual_top"] = S.venue_key.isin(MANUAL_TOP)
    S.loc[S.manual_top, "why"] = "moved up by hand (Waverly 2026-12-12); " + S.loc[S.manual_top, "why"]
    S = S.sort_values(["manual_top", "phase2"], ascending=[False, False]).reset_index(drop=True)
    S["phase2_rank"] = S.index + 1
    S.to_csv(DATA / "phase2_rank.csv", index=False)
    return S


if __name__ == "__main__":
    S = score()
    pd.set_option("display.width", 220)
    print(S[S.venue_key.isin(CALIBRATION)][["phase2_rank", "stage2_rank", "venue_name", "volume", "own_dec_events",
                                            "diy_points", "phase2", "group", "collector", "blocked"]].to_string())
