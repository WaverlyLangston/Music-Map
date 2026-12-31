"""Periodic data-quality checks on the published map data (docs/quality-checklist.md).

Reads only files already in the repo (the app data the live site serves, the display / fit / linking outputs and the
latest link-check results), so it runs anywhere in a few seconds:

    python scripts/quality_checks.py                 # report -> docs/quality/<date>.md, history -> data/quality/
    python scripts/quality_checks.py --sample 60     # also write a blind accuracy-review sample (data/quality/)

Checks (numbers are for the map window unless noted):
  Q1 counts        app events / venues, map rows, shown-class events; change since the last run
  Q2 links         shown events whose link failed the last link check or whose page says the event isn't there
  Q3 prices        shown events with no price (free events count as priced), by source and by venue
  Q4 location      music-class events that never reach the map, by reason (no venue match, venue without a pin,
                   no date/start, other)
  Q5 duplicates    same venue + night + near-identical title shown twice; events with no start time
  Q6 coverage      accepted venue collectors whose venue shows nothing in the window
  Q7 filters       comedy-guard and DJ-rule hits (spot-check lists)
  Q9 title as act  shows whose performers were read from the title (rule ES12c): count, venues to re-read, ten at random
  Q10 series       names shown as the performer at two venues on one night, on two nights or more (rule ES21)
  Q8 sample        (with --sample) a blind sample of shown events for the independent accuracy review
"""
from __future__ import annotations

import argparse
import glob
import json
import re
from datetime import date, datetime, timezone
from pathlib import Path

import pandas as pd
import yaml

ROOT = Path(__file__).resolve().parents[1]
APP = ROOT / "app/public/data/app"
OUT_MD = ROOT / "docs/quality"
OUT_DATA = ROOT / "data/quality"
SHOWN = {"fit", "likely_fit"}
GONE_RX = re.compile(r"\b(?:no (?:upcoming )?events?|event (?:not found|has ended|is over|has passed|unavailable)|"
                     r"page not found|not found|404|no longer available|this event has passed|sales? (?:have )?ended|"
                     r"no results|couldn'?t find|does not exist)\b", re.I)


def load_app() -> dict:
    """The events the live site shows (app.json, or the split near/rest files once the app loads in parts)."""
    files = sorted(glob.glob(str(APP / "days/*.json")))
    main = json.load(open(APP / "app.json")) if (APP / "app.json").exists() else {"events": [], "venues": []}
    seen = {e["id"] for e in main.get("events", [])}
    for f in files:
        if f.endswith("app.json") or "manifest" in f:
            continue
        part = json.load(open(f))
        for e in (part if isinstance(part, list) else part.get("events", [])):
            if e["id"] not in seen:
                main.setdefault("events", []).append(e)
                seen.add(e["id"])
    return main


def window(df: pd.DataFrame, lo: str, hi: str, col: str = "date") -> pd.DataFrame:
    d = pd.to_datetime(df[col], errors="coerce")
    return df[(d >= lo) & (d <= hi)]


def run(sample: int = 0) -> str:
    today = date.today().isoformat()
    app = load_app()
    ev = pd.DataFrame(app["events"])
    ven = pd.DataFrame(app["venues"])
    lo, hi = app.get("range", ["2027-01-01", "2027-02-28"]) if isinstance(app.get("range"), list) else ("2027-01-01", "2027-02-28")
    disp = pd.read_parquet(ROOT / "data/eventdisplay/event_display.parquet")
    fit = pd.read_parquet(ROOT / "data/eventdisplay/map_fit.parquet")[["event_id", "features"]]
    pts = pd.read_parquet(ROOT / "data/linking/event_points.parquet")[["event_id", "venue_id"]]
    perf = disp[disp.event_kind.eq("performance")]
    wdisp = window(perf, lo, hi)
    shown = wdisp[wdisp.fit_class.isin(SHOWN)]
    app_ids = set(ev.id)
    wev = window(ev, lo, hi)
    out = [f"# Data quality checks — {today}", "",
           f"Window {lo} … {hi}. App data generated {app.get('generated_at', '?')}. Script: `scripts/quality_checks.py`.", ""]
    hist_row = {"run": today}

    # Q1 counts
    hist_row.update(app_events=len(ev), app_events_window=len(wev), app_venues_with_events=ev.v.nunique(),
                    shown_class_window=len(shown), pool_window=len(wdisp))
    prev = None
    hp = OUT_DATA / "history.csv"
    if hp.exists():
        h = pd.read_csv(hp)
        prev = h.iloc[-1].to_dict() if len(h) else None
    out += ["## Q1 Counts", "", "| measure | now | last run |", "|---|---|---|"]
    for k in ["app_events", "app_events_window", "app_venues_with_events", "shown_class_window", "pool_window"]:
        out.append(f"| {k} | {hist_row[k]:,} | {int(prev[k]) if prev and k in prev and pd.notna(prev[k]) else '—'} |")
    out.append("")

    # Q2 links
    lc = pd.read_parquet(ROOT / "data/eventdisplay/link_checks.parquet")
    lc = lc.sort_values("fetched_at").drop_duplicates("url", keep="last")
    links = pd.DataFrame([{"id": e["id"], "v": e["v"], "href": (e.get("show") or {}).get("link", {}).get("href") if isinstance((e.get("show") or {}).get("link"), dict) else None}
                          for e in app["events"]])
    links = links[links.id.isin(wev.id)]
    norm = lambda u: re.sub(r"^https?://(?:www\.)?", "", str(u)).split("#")[0].rstrip("/").lower()
    lc = lc.assign(nk=lc.url.map(norm))
    links = links.assign(nk=links.href.map(lambda u: norm(u) if isinstance(u, str) else None))
    j = links.merge(lc[["nk", "outcome", "status", "page_title", "og_title", "text_status", "final_url"]], on="nk", how="left")
    text = (j.page_title.fillna("") + " " + j.og_title.fillna("") + " " + j.text_status.fillna(""))
    j["problem"] = None
    j.loc[j.href.isna(), "problem"] = "no link"
    j.loc[j.href.notna() & j.outcome.isna(), "problem"] = "not checked yet"
    j.loc[j.outcome.isin(["dead", "error"]), "problem"] = "link dead: " + j.outcome.astype(str)
    j.loc[j.outcome.isin(["blocked", "skipped_host_blocked"]), "problem"] = "site blocks the checker (not judged)"
    j.loc[j.problem.isna() & text.str.contains(GONE_RX), "problem"] = "page says the event isn't there"
    path = j.final_url.fillna("").str.replace(r"^https?://[^/]+", "", regex=True).str.split("?").str[0].str.rstrip("/")
    generic = path.eq("") | path.str.fullmatch(r"/(?:events?|calendar|shows?|tickets?|whats-on|schedule|upcoming|music|home|[a-z]{2}(?:-[a-z]{2})?)", case=False)
    j.loc[j.problem.isna() & j.outcome.eq("redirected") & generic, "problem"] = "redirects to a general page (event likely gone)"
    bad = j[j.problem.notna()]
    hist_row.update(links_bad=int((bad.problem.str.startswith("link dead") | bad.problem.isin(["page says the event isn't there", "redirects to a general page (event likely gone)"])).sum()),
                    links_missing=int(bad.problem.eq("no link").sum()))
    out += ["## Q2 Links", "", f"{len(j):,} shown events in the window. Link check results: latest per URL in "
            "`data/eventdisplay/link_checks.parquet` (refreshed by the eventdisplay workflow).", "",
            "| problem | events |", "|---|---|"]
    for k, n in bad.problem.value_counts().items():
        out.append(f"| {k} | {n} |")
    if len(bad):
        bad = bad.assign(host=bad.href.fillna("").str.extract(r"https?://([^/]+)")[0])
        out += ["", "By host (dead or 'not there' only):", ""]
        b2 = bad[bad.problem.str.startswith("link dead") | bad.problem.isin(["page says the event isn't there", "redirects to a general page (event likely gone)"])]
        for k, n in b2.host.value_counts().head(12).items():
            out.append(f"- {k}: {n}")
        b2[["id", "href", "problem", "page_title"]].to_csv(OUT_DATA / f"links_{today}.csv", index=False)
        out += ["", f"List: `data/quality/links_{today}.csv`"]
    out.append("")

    # Q3 prices
    wshow = pd.DataFrame([{"id": e["id"], "v": e["v"], "price": (e.get("show") or {}).get("price")} for e in app["events"]])
    wshow = wshow[wshow.id.isin(wev.id)]
    vname = dict(zip(ven.id, ven.name))
    nop = wshow[wshow.price.isna() | wshow.price.fillna("").str.strip().isin(["", "price not listed"])]
    hist_row.update(price_missing=len(nop), price_missing_share=round(len(nop) / max(1, len(wshow)), 3))
    out += ["## Q3 Prices", "", f"{len(nop):,} of {len(wshow):,} shown events ({len(nop) / max(1, len(wshow)):.0%}) show no price.", "",
            "Venues with the most events missing a price:", ""]
    for v, n in nop.v.value_counts().head(15).items():
        tot = (wshow.v == v).sum()
        out.append(f"- {vname.get(v, v)}: {n} of {tot}")
    out.append("")

    # Q4 location / venue match
    music = wdisp[wdisp.fit_class.isin(SHOWN)]
    miss = music[~music.event_id.isin(app_ids)].copy()
    unmatched = set(pd.read_parquet(ROOT / "data/linking/review_unmatched.parquet").event_id)
    matched = dict(zip(pts.event_id, pts.venue_id))
    app_venues = set(ven.id)
    nd = disp.set_index("event_id")[["displayable", "not_displayable_reasons"]]
    def reason(r):
        if r.event_id in nd.index and not nd.at[r.event_id, "displayable"]:
            rs = json.loads(nd.at[r.event_id, "not_displayable_reasons"] or "[]")
            rs = [x.replace("missing:", "missing ") for x in rs if not x.startswith("duplicate_of")] or ["duplicate of another listing"]
            return "not displayable: " + " + ".join(sorted(rs))
        if r.event_id in unmatched or r.event_id not in matched:
            return "no venue match"
        if matched[r.event_id] not in app_venues:
            return "venue has no map pin / not shown"
        if pd.isna(r.date):
            return "no date"
        return "other (child listing, merged, or past)"
    miss["reason"] = miss.apply(reason, axis=1)
    hist_row.update(music_not_on_map=len(miss), music_no_venue_match=int((miss.reason == "no venue match").sum()),
                    music_not_displayable=int(miss.reason.str.startswith("not displayable").sum()))
    out += ["## Q4 Music events that never reach the map", "", f"{len(miss):,} of {len(music):,} shown-class events in the window "
            "are not in the app data.", "", "| reason | events |", "|---|---|"]
    for k, n in miss.reason.value_counts().items():
        out.append(f"| {k} | {n} |")
    out += ["", "Most common venue names among them:", ""]
    for k, n in miss.venue_name.fillna("(none)").value_counts().head(15).items():
        out.append(f"- {k}: {n}")
    miss[["event_id", "name", "date", "venue_name", "reason"]].to_csv(OUT_DATA / f"not_on_map_{today}.csv", index=False)
    out += ["", f"List: `data/quality/not_on_map_{today}.csv`", ""]

    # Q5 duplicates and untimed
    t = wev.assign(key=wev.show.map(lambda s: re.sub(r"[^a-z0-9]", "", str((s or {}).get("name", "")).lower())[:24]))
    dup = t[t.duplicated(["v", "date", "startAt", "key"], keep=False) & t.key.ne("")]
    untimed = wev[wev.startAt.isna()]
    hist_row.update(dup_pairs=len(dup) // 2, untimed=len(untimed))
    out += ["## Q5 Duplicates and missing times", "", f"- same venue, night and title shown more than once: {len(dup)} rows",
            f"- shown with no start time: {len(untimed)}", ""]
    if len(dup):
        dup[["id", "v", "date", "key"]].to_csv(OUT_DATA / f"duplicates_{today}.csv", index=False)

    # Q6 coverage of accepted collectors
    acc = []
    for f in glob.glob(str(ROOT / "config/venuesites/*.yaml")):
        try:
            y = yaml.safe_load(open(f))
        except Exception:
            continue
        if isinstance(y, dict) and y.get("status") == "accepted":
            acc.append((y.get("venue_id"), y.get("name")))
    counts = wev.v.value_counts()
    empty = [(v, n) for v, n in acc if counts.get(v, 0) == 0]
    hist_row.update(accepted=len(acc), accepted_empty=len(empty))
    out += ["## Q6 Accepted collectors with nothing on the map", "", f"{len(empty)} of {len(acc)} accepted venues show no event in the window:", ""]
    out += [f"- {n} (`{v}`)" for v, n in sorted(empty, key=lambda x: str(x[1]))] + [""]

    # Q7 filter spot checks
    fe = fit[fit.event_id.isin(shown.event_id) | fit.event_id.isin(wdisp.event_id)]
    F = fe.features.map(json.loads)
    g = fe[F.map(lambda f: bool(f.get("comedy_guard")))]
    dj = fe[F.map(lambda f: bool(f.get("dj_artistic")))]
    nm = dict(zip(wdisp.event_id, wdisp.name))
    out += ["## Q7 Filter spot checks", "", f"- comedy guard held back {len(g)} events; DJ rule passed {len(dj)}.",
            "- Ten of each, at random (scan for mistakes):", "", "Comedy guard:", ""]
    out += [f"  - {nm.get(e, e)}" for e in g.event_id.sample(min(10, len(g)), random_state=1)] + ["", "DJ rule:", ""]
    out += [f"  - {nm.get(e, e)}" for e in dj.event_id.sample(min(10, len(dj)), random_state=1)] + [""]

    # Q9 performers read from the event name (ES12c)
    tf, ta = ROOT / "data/eventdisplay/review/title_formats_watch.csv", ROOT / "data/eventdisplay/review/title_is_act.csv"
    if tf.exists() and ta.exists():
        W, A = pd.read_csv(tf), pd.read_csv(ta)
        look = W[W.look.eq("check")]
        out += ["## Q9 Performers read from the event name (rule ES12c)", "",
                f"- {len(A)} shows at {A.venue_name.nunique()} venues; {len(look)} venues to re-read (their titles now disagree with listed lineups).", ""]
        out += [f"  - {r.venue}: {r.right} of {r.tested} match. Differ: {r.titles_that_differ}" for r in look.itertuples()]
        out += ["- Ten at random (is each one the act?):", ""]
        out += [f"  - {r.venue_name}: {r.title} → {r.performers}" for r in A.rename(columns={"name": "title"}).sample(min(10, len(A)), random_state=int(datetime.now().strftime("%j"))).itertuples()] + [""]

    # Q10 names that may be a series or presenter, not an act (ES21): nobody plays two rooms night after night
    s1 = wdisp[wdisp.displayable & wdisp.performers.notna()]
    s1 = s1.assign(act=s1.performers.str.split(" · ")).explode("act")
    two = s1.groupby(["act", "date"]).venue_name.nunique()
    n2 = two[two >= 2].groupby("act").size()
    rooms = s1.groupby("act").venue_name.nunique()
    cand = [(a, n, rooms[a]) for a, n in n2.items() if n >= 2 and rooms[a] >= 3]
    out += ["## Q10 Possible series shown as a performer (rule ES21)", "", f"{len(cand)} names billed at two venues on the same night, twice or more:", ""]
    out += [f"  - {a}: {n} nights, {v} venues" for a, n, v in sorted(cand, key=lambda x: -x[1])[:20]] + [""]

    # Q8 sample
    if sample:
        rows = []
        pick = wev.sample(min(sample, len(wev)), random_state=int(datetime.now().strftime("%j")))
        for e in pick.itertuples():
            s = e.show or {}
            vv = ven[ven.id == e.v].iloc[0] if (ven.id == e.v).any() else None
            rows.append({"id": e.id, "venue": vname.get(e.v), "address": None if vv is None else vv.address,
                         "date": e.date, "shown_as": s.get("when"), "start": e.startAt, "title": s.get("name"), "performers": s.get("performers"),
                         "price": s.get("price"), "sold_out": e.soldOut,
                         "link": (s.get("link") or {}).get("href") if isinstance(s.get("link"), dict) else None})
        sp = OUT_DATA / f"accuracy_sample_{today}.csv"
        pd.DataFrame(rows).to_csv(sp, index=False)
        out += ["## Q8 Accuracy review sample", "", f"{len(rows)} shown events: `{sp.relative_to(ROOT)}` "
                "(hand to independent reviewers per docs/quality-checklist.md)", ""]

    OUT_DATA.mkdir(parents=True, exist_ok=True)
    OUT_MD.mkdir(parents=True, exist_ok=True)
    h = pd.concat([pd.read_csv(hp), pd.DataFrame([hist_row])]) if hp.exists() else pd.DataFrame([hist_row])
    h.to_csv(hp, index=False)
    md = "\n".join(out)
    (OUT_MD / f"{today}.md").write_text(md)
    return md


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--sample", type=int, default=0)
    a = ap.parse_args()
    OUT_DATA.mkdir(parents=True, exist_ok=True)
    print(run(a.sample))
