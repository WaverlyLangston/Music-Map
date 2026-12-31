"""Run venue-site collectors from config/venuesites/<venue_id>.yaml (Actions), or reparse cached pages offline.

Config (one file per collector; an umbrella site lists its rooms):
  venue_id: v_...            # collector id = the main venue
  name: Smalls
  config_version: 1
  rooms: {Smalls: v_..., Mezzrow: v_...}      # optional: room label -> venue_id
  sources:                   # one or more pages/feeds, cheapest tier that passes acceptance
    - adapter: jsonld | tribe | squarespace | ical | html | bespoke
      tier: 1..4
      url_role: venue_calendar | third_party_listing
      urls: [...]            # {year} {mm} {start} {end} placeholders expand over the window
      ...adapter options (pagination, detail, html selectors, bespoke module)
  min_interval: 2            # seconds between requests to a host (robots crawl-delay wins if larger)

Outputs: data/venuesites/observations/<venue_id>.parquet (append-only by run_id), runs/<run_id>/<venue_id>.json,
private text and raw pages under $MUSICMAP_PRIVATE/venuesites/.
"""
from __future__ import annotations

import json
import os
import re
from urllib.parse import urlsplit
from collections import Counter
import time
import traceback
from datetime import datetime, timezone

import pandas as pd
import yaml

from . import adapters as AD
from . import platforms as PF
from .extract import OBS_COLS, build
from .settings import CONFIG, DATA, PRIVATE, WINDOW_END, WINDOW_START
from .tagging import is_tagged, obs_tagged, set_aside, untagged

RUN_ID = os.environ.get("COLLECT_RUN_ID") or datetime.now(timezone.utc).strftime("local-%Y%m%dT%H%M%S")
OBS = DATA / "observations"
RUNS = DATA / "runs"
WINDOW = [WINDOW_START.isoformat(), WINDOW_END.isoformat()]


SIDE = False        # side collectors (sidework/*/configs, not vetted): own output folder, never read by emit


def side_configs() -> dict:
    return {p.stem: p for p in sorted((CONFIG.parents[1] / "sidework").glob("*/configs/v_*.yaml"))}


def use_side() -> None:
    global SIDE, OBS, RUNS
    SIDE, OBS, RUNS = True, DATA / "side" / "observations", DATA / "side" / "runs"


def load(vid: str) -> dict:
    return yaml.safe_load((side_configs()[vid] if SIDE else CONFIG / f"{vid}.yaml").read_text())


def _write_obs(vid: str, rows: list[dict], sources: set[str]):
    OBS.mkdir(parents=True, exist_ok=True)
    fn = OBS / f"{vid}.parquet"
    new = pd.DataFrame(rows, columns=OBS_COLS)
    if fn.exists():
        old = pd.read_parquet(fn)
        old = old[~((old.run_id == RUN_ID))]
        new = pd.concat([old, new], ignore_index=True) if len(new) else old
    new.to_parquet(fn, index=False)


def _write_private(vid: str, rows: list[dict]):
    if not rows:
        return
    d = PRIVATE / "text"
    d.mkdir(parents=True, exist_ok=True)
    fn = d / f"{vid}.parquet"
    new = pd.DataFrame(rows)
    if fn.exists():
        new = pd.concat([pd.read_parquet(fn), new]).drop_duplicates("obs_id", keep="last")
    new.to_parquet(fn, index=False)


def health(vid: str, obs: list[dict], stats: dict, fingerprint: list[str]) -> list[str]:
    flags = []
    df = pd.DataFrame(obs)
    inw = df[df.in_window] if len(df) else df
    prev = sorted((RUNS).glob(f"*/{vid}.json"))
    prev = [p for p in prev if p.parent.name != RUN_ID]
    # compare only with runs for the same window (runs before 2026-12-16 carry no window: December 2026)
    prev = [p for p in prev if json.loads(p.read_text()).get("window", ["2026-12-01", "2026-12-31"]) == WINDOW]
    if prev:
        pj = json.loads(prev[-1].read_text())
        if pj.get("in_window", 0) and len(inw) < 0.6 * pj["in_window"]:
            flags.append(f"count_drop {pj['in_window']}->{len(inw)}")
        # alarm flags (2026-12-21, Waverly): shown in the Actions job summary by run(). A collector that reads a
        # vendor's private feed (Inffuse, VenuePilot, DICE, ...) fails silently with zero rows when the feed changes.
        if pj.get("in_window", 0) and not len(inw):
            flags.append(f"alarm_zero {pj['in_window']}->0")
        elif pj.get("in_window", 0) and len(inw) < 0.5 * pj["in_window"]:
            flags.append(f"alarm_half {pj['in_window']}->{len(inw)}")
        if pj.get("fingerprint") and fingerprint and set(pj["fingerprint"]) != set(fingerprint):
            flags.append(f"fingerprint_change {pj['fingerprint']}->{fingerprint}")
    if len(inw):
        for f in ("date", "title"):
            share = inw[f].isna().mean()
            if share > 0.10:
                flags.append(f"empty_{f} {share:.0%}")
    else:
        flags.append("no_in_window_events")
    if stats.get("robots_blocked"):
        flags.append(f"robots_blocked {stats['robots_blocked']}")
    bad = sum(v for k, v in stats.get("statuses", {}).items() if k not in ("200",))
    if bad:
        flags.append(f"http_non200 {bad}")
    return flags


SOCIAL_RX = re.compile(r"https?://(?:www\.|open\.|m\.)?(instagram\.com|facebook\.com|spotify\.com|bandcamp\.com|"
                       r"youtube\.com|youtu\.be|soundcloud\.com|tiktok\.com|music\.apple\.com|twitter\.com|x\.com|"
                       r"linktr\.ee)[^\s\"'<>]*", re.I)
IMG_RX = re.compile(r"<img[^>]+(?:src|data-src)=[\"']([^\"']+)", re.I)


HREF_RX = re.compile(r"href=[\"']([^\"']+)", re.I)
KIND = [("instagram.com", "instagram"), ("facebook.com", "facebook"), ("spotify.com", "spotify"),
        ("bandcamp.com", "bandcamp"), ("youtube.com", "youtube"), ("youtu.be", "youtube"), ("soundcloud.com", "soundcloud"),
        ("tiktok.com", "tiktok"), ("music.apple.com", "apple_music"), ("linktr.ee", "linktree")]


SKIP_HOSTS = re.compile(r"ticket|eventbrite|dice\.fm|squadup|ovationtix|resy|opentable|tock|sevenrooms|google\.|apple\.com/maps|"
                        r"mailto:|tel:|wikipedia|twitter\.com/intent|x\.com/intent|bit\.ly|linkedin|paypal|venmo|"
                        r"gofundme|patreon|squarespace|wix|wordpress", re.I)


def _act_urls(h: str, venue_host: str | None) -> list[tuple[str, str]]:
    """(kind, url) social / streaming links, plus 'website' for an external link labelled as a website or whose
    host carries a word of its own label (an artist's site: 'chrisbotti.com' labelled 'Chris Botti')."""
    from bs4 import BeautifulSoup
    out = []
    for a in BeautifulSoup(h or "", "lxml").select("a[href]"):
        u = a["href"].strip()
        if not u.lower().startswith("http") or re.search(r"/(?:share|sharer|intent)[/?]", u):
            continue
        k = next((k for host, k in KIND if host in u.lower()), None)
        if k:
            out.append((k, u.split("?")[0] if "youtube" not in u else u))
            continue
        host = urlsplit(u).netloc.lower().removeprefix("www.")
        if not host or SKIP_HOSTS.search(u) or (venue_host and venue_host in host):
            continue
        lab = a.get_text(" ", strip=True).lower()
        if re.search(r"\b(?:website|official site|web\s?site|homepage)\b", lab):
            out.append(("website", u))
        else:
            out.append(("website?", u))      # kept only if its host carries the target act's name (below)
    return out


def _host_has_name(u: str, name: str | None) -> bool:
    host = urlsplit(u).netloc.lower().removeprefix("www.").replace("-", "")
    toks = [t for t in re.findall(r"[a-z]{4,}", (name or "").lower())]
    return bool(toks) and all(t in host for t in toks[:2])


def act_links(items: list[dict]) -> None:
    """Performer links printed in an event's own text (contract v1.2): social / streaming / website links in the event
    body. Links found on most *different* events are the venue's own and are dropped (counted per distinct event
    title, so a 40-night residency keeps its act's links). One headliner -> its links; otherwise the links stay in
    extras.act_links (never guessed onto a performer)."""
    found, keys = [], []
    for it in items:
        h = it.pop("html_for_links", None)
        vh = urlsplit(it.get("event_url") or it.get("source_url") or "").netloc.lower().removeprefix("www.") or None
        found.append(_act_urls(h, vh) if h else [])
        keys.append(re.sub(r"\W+", " ", (it.get("title") or "").lower()).strip())
    by_url = {}
    for key, urls in zip(keys, found):
        for _, u in set(urls):
            by_url.setdefault(u, set()).add(key)
    n_titles = len(set(keys))
    common = {u for u, ks in by_url.items() if n_titles >= 4 and len(ks) >= 0.5 * n_titles}
    for it, urls in zip(items, found):
        heads = [p for p in it.get("performers") or [] if isinstance(p, dict) and p.get("role") == "headliner"]
        perfs = [p for p in it.get("performers") or [] if isinstance(p, dict)]
        target = heads[0] if len(heads) == 1 else (perfs[0] if len(perfs) == 1 else None)
        urls = [(k.rstrip("?"), u) for k, u in dict.fromkeys(urls) if u not in common and
                (k != "website?" or (target is not None and _host_has_name(u, target.get("name"))))]
        if not urls:
            continue
        by_kind = {}
        for k, u in urls:
            by_kind.setdefault(k, u)
        if target is not None and len(urls) == len(by_kind):     # one link per kind: unambiguous for one act
            target["links"] = {**by_kind, **(target.get("links") or {})}
        else:
            it["extras"] = {**(it.get("extras") or {}), "act_links": [u for _, u in urls][:10]}


def link_census(ctx) -> dict:
    """What the fetched pages publish that a collector might not read: performer/social/streaming links (links that
    appear on most pages are the venue's own footer and are dropped) and images that look like flyers/posters."""
    pages = [ctx.f.cached(u) for u in list(ctx.pages)[:400]]
    pages = [p for p in pages if p is not None and p.body and "<" in p.body[:2000]]
    if not pages:
        return {}
    per_page = [set(m.group(0).split("?")[0].rstrip("/") for m in SOCIAL_RX.finditer(p.body)) for p in pages]
    cnt = Counter(u for s in per_page for u in s)
    common = {u for u, c in cnt.items() if len(pages) >= 3 and c >= 0.5 * len(pages)}
    kinds = Counter(SOCIAL_RX.match(u).group(1).lower() for u in cnt if u not in common)
    imgs = Counter()
    for p in pages:
        for src in IMG_RX.findall(p.body):
            if re.search(r"poster|flyer|schedule|lineup|calendar|price|menu", src, re.I):
                imgs[src.split("?")[0]] += 1
    return {"pages": len(pages), "pages_with_act_links": sum(1 for s in per_page if s - common),
            "act_link_kinds": dict(kinds.most_common(8)), "flyer_like_images": len(imgs),
            "flyer_examples": [u[-80:] for u in list(imgs)[:3]]}


NO_SHOW_RX = re.compile(r"^\s*(?:closed\b.*|.*\bclosed\b.*|.*\bprivate (?:event|party)\b.*|.*\bholiday break\b.*|open for\b.*|(?:loco "
                        r"carnaval:\s*)?tba\b.*|.*\b\d[- ]day (?:ticket|pass)\b.*|\s*livestream\b.*)$", re.I)   # a closed night, a pass or an online copy: no event in a place


def place_and_tag(items: list[dict], s: dict) -> list[dict]:
    """Rows that belong to another room, or are no show, are left out; the source's own music rules become tags."""
    if s.get("include_room"):
        # opt-in (genre round 2026-12-23): a ticketing page shared by several rooms of one owner (KYD for the
        # Brooklyn Monarch, Meadows and Wood Shop) -> keep the rows whose own location names this venue
        items = [it for it in items if re.search(s["include_room"], it.get("room") or "", re.I)]
    if s.get("exclude_title_place"):
        items = [it for it in items if not re.search(s["exclude_title_place"], it.get("title") or "", re.I)]
    out = []
    for it in items:
        title = it.get("title") or ""
        text = title + (" " + (it.get("description") or "") if s.get("include_in_description") else "")
        if s.get("include_title") or s.get("include_category"):
            # a music night: its title matches include_title, or the site's own category matches include_category
            cats = " ; ".join((it.get("extras") or {}).get("categories") or [])
            if not ((s.get("include_title") and re.search(s["include_title"], text, re.I))
                    or (s.get("include_category") and re.search(s["include_category"], cats, re.I))):
                set_aside(it, "include", None)
        m = re.search(s["exclude_title_all"], title, re.I) if s.get("exclude_title_all") else None
        if m:
            if NO_SHOW_RX.match(title):
                continue
            # exclude_keep_text: an excluded title is kept when its own text says music is billed (a drag night with a DJ)
            kt = s.get("exclude_keep_text")
            if not (kt and re.search(kt, title + " " + (it.get("description") or ""), re.I)):
                set_aside(it, "exclude_title_all", m.group(0))
        out.append(it)
    return out


def run_one(vid: str, offline: bool = False) -> dict:
    cfg = load(vid)
    ctx = AD.Ctx(vid, offline=offline, min_interval=float(cfg.get("min_interval", 2.0)))
    t0 = time.time()
    all_obs, all_priv, fp, per_source = [], [], [], []
    now = datetime.now(timezone.utc).isoformat(timespec="seconds")
    for s in cfg.get("sources") or []:
        name = s["adapter"]
        ver = 1
        try:
            fn, ver = AD.resolve(name)
            items = fn(ctx, s)
            err = None
        except Exception as e:  # noqa: BLE001
            items, err = [], f"{type(e).__name__}: {e}"
            traceback.print_exc()
        # per-source title and category rules (venues whose calendar also lists non-music nights): since 2026-12-30 they
        # only tag a listing (rule FT3); the filter stage, eventdisplay/filters.py, sets it aside. Rules about where a
        # show is (include_room, exclude_title_place) or about rows that are no show at all still leave the row out.
        items = place_and_tag(items, s)
        if s.get("drop_performers"):
            # opt-in (2026-12-28): lineup entries that are not acts ("Skate Session", "Swing DJ") on a ticketing page
            for it in items:
                if it.get("performers"):
                    it["performers"] = [p for p in it["performers"] if not re.search(
                        s["drop_performers"], (p.get("name") if isinstance(p, dict) else str(p)) or "", re.I)] or None
        act_links([it for it in items if not is_tagged(it)])
        dis = set(ctx.disallowed)
        for it in items:
            it.setdefault("url_role", s.get("url_role", "venue_calendar"))
            # provenance: an observation fed by a robots-disallowed request is flagged (adapters may set it directly)
            if it.get("robots_disallowed") or (dis and ({it.get("source_url"), it.get("event_url")} & dis)):
                it["extras"] = {**(it.get("extras") or {}), "robots_disallowed": True}
        if name == "bespoke":
            ver = s.get("adapter_version", 1)
        obs, priv = build(items, venue_id=vid, run_id=RUN_ID, fetched_at=now, tier=int(s.get("tier", 1)),
                          adapter=name if name != "bespoke" else f"bespoke:{s['bespoke']}",
                          adapter_version=ver,
                          config_version=int(cfg.get("config_version", 1)),
                          url_role=s.get("url_role", "venue_calendar"), rooms=cfg.get("rooms"),
                          time_rule=s.get("time_rule", "first"),
                          title_performers=s.get("title_performers") or cfg.get("title_performers"))
        all_obs += obs
        all_priv += priv
        per_source.append({"adapter": name, "items": len(items), "obs": len(obs),
                           "in_window": sum(o["in_window"] and not obs_tagged(o) for o in obs),
                           "tagged": sum(o["in_window"] and obs_tagged(o) for o in obs), "error": err})
    for u in list(ctx.pages)[:3]:
        c = ctx.f.cached(u)
        if c and c.body:
            fp += PF.platforms_in_html(c.body)
    fp = sorted(set(fp))
    census = link_census(ctx)
    _write_obs(vid, all_obs, set())
    _write_private(vid, all_priv)
    st = {**ctx.stats, "seconds": round(time.time() - t0, 1)}
    df = untagged(pd.DataFrame(all_obs, columns=OBS_COLS))     # counts and alarms are about the shows, as before
    inw = df[df.in_window == True]  # noqa: E712
    fill = {c: round(float(inw[c].notna().mean()), 3) for c in
            ("start_local", "doors_local", "price_min", "performers", "ticket_url", "event_url", "title",
             "description_len", "age_restriction")} if len(inw) else {}
    n_dis = sum(1 for o in all_obs if o["in_window"] and o.get("extras") and '"robots_disallowed": true' in o["extras"])
    rec = {"run_id": RUN_ID, "venue_id": vid, "name": cfg.get("name"), "window": WINDOW, "last_date": str(inw.date.max()) if len(inw) else None,
           "offline": offline, "finished_at": datetime.now(timezone.utc).isoformat(),
           "robots_disallowed_requests": ctx.stats.get("robots_disallowed", 0), "link_census": census,
           "notes": ctx.stats.get("notes"),
           "robots_disallowed_obs_in_window": n_dis, "robots_disallowed_urls": ctx.disallowed[:50],
           "observations": len(df), "in_window": int(len(inw)), "per_source": per_source, "fill": fill,
           "fingerprint": fp, **{k: st[k] for k in ("requests", "bytes", "seconds", "cache_hits", "robots_blocked",
                                                   "statuses", "errors")}}
    rec["health_flags"] = health(vid, all_obs, st, fp)
    (RUNS / RUN_ID).mkdir(parents=True, exist_ok=True)
    (RUNS / RUN_ID / f"{vid}.json").write_text(json.dumps(rec, indent=1, default=str))
    if not offline and ctx.log:     # requests log (public: urls and statuses only)
        (RUNS / RUN_ID / f"{vid}.requests.jsonl").write_text("".join(json.dumps(r) + "\n" for r in ctx.log))
    print(vid, cfg.get("name"), {k: rec[k] for k in ("observations", "in_window", "requests", "bytes", "seconds",
                                                      "health_flags")}, flush=True)
    return rec


def run(vids: list[str], offline: bool = False):
    recs = []
    for v in vids:
        try:
            recs.append(run_one(v, offline))
        except Exception:  # noqa: BLE001
            traceback.print_exc()
    alarm_summary([r for r in recs if r])
    if not SIDE:
        status_table()


def alarm_summary(recs: list[dict]) -> list[dict]:
    """Venues that dropped to zero in-window shows, or below half of their previous run (same window): printed, shown
    as Actions warnings, and written to the job summary (GITHUB_STEP_SUMMARY) when Actions provides one. Nothing else
    changes: the rows are kept and emit / the map are untouched."""
    import os
    hits = []
    for r in recs:
        for f in r.get("health_flags") or []:
            if f.startswith(("alarm_zero", "alarm_half")):
                kind, change = f.split(" ", 1)
                hits.append({"venue_id": r["venue_id"], "name": r.get("name") or "", "change": change,
                             "kind": "dropped to zero" if kind == "alarm_zero" else "fell below half"})
    label = "side (draft) collectors" if SIDE else "collectors"
    for h in hits:
        print(f"::warning title=Venue collector alarm::{h['venue_id']} {h['name']} {h['kind']} ({h['change']} "
              f"in-window shows vs its previous run)", flush=True)
    fn = os.environ.get("GITHUB_STEP_SUMMARY")
    if fn and recs:
        lines = [f"### Venue {label}: show-count alarms", ""]
        if hits:
            lines += ["Check these venues' pages: a collector that suddenly returns far fewer shows usually means the "
                      "site or its calendar vendor changed something.", "",
                      "| venue | name | alarm | in-window shows (previous -> this run) |", "|---|---|---|---|"]
            lines += [f"| {h['venue_id']} | {h['name']} | {h['kind']} | {h['change']} |" for h in hits]
        else:
            lines += [f"No alarms: none of the {len(recs)} {label} dropped to zero or below half of its previous run."]
        with open(fn, "a") as fh:
            fh.write("\n".join(lines) + "\n\n")
    return hits


def status_table() -> pd.DataFrame:
    rows = []
    acc = {}
    ap = DATA / "acceptance.csv"
    if ap.exists():
        A = pd.read_csv(ap, dtype=str).fillna("")
        acc = {r.venue_id: r._asdict() for r in A.itertuples(index=False)}
    for f in sorted(CONFIG.glob("v_*.yaml")):
        cfg = yaml.safe_load(f.read_text())
        vid = cfg["venue_id"]
        runs = sorted(RUNS.glob(f"*/{vid}.json"), key=lambda p: p.stat().st_mtime)
        last = json.loads(runs[-1].read_text()) if runs else {}
        a = acc.get(vid, {})
        rows.append({"venue_id": vid, "name": cfg.get("name"), "rooms": json.dumps(cfg.get("rooms")) if cfg.get("rooms") else None,
                     "tiers": ",".join(str(s.get("tier")) for s in cfg.get("sources") or []),
                     "adapters": ",".join(s["adapter"] + (f":{s['bespoke']}" if s.get("bespoke") else "") for s in cfg.get("sources") or []),
                     "config_version": cfg.get("config_version"), "status": cfg.get("status", "building"),
                     "n_runs": len(runs), "last_run": last.get("run_id"), "last_in_window": last.get("in_window"),
                     "last_requests": last.get("requests"), "last_bytes": last.get("bytes"),
                     "last_seconds": last.get("seconds"), "health_flags": "; ".join(last.get("health_flags") or []),
                     "acceptance": a.get("verdict"), "recall_est": a.get("recall"), "precision_est": a.get("precision"),
                     "stable": a.get("stable"), "checked_by": a.get("checked_by"), "note": cfg.get("note")})
    T = pd.DataFrame(rows)
    T.to_parquet(DATA / "venue_status.parquet", index=False)
    T.to_csv(DATA / "venue_status.csv", index=False)
    return T
