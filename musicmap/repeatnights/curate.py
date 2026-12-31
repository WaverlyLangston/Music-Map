"""Turn the 2026-12-31 page scan into data/repeatnights/schedules.csv.

The scan (data/repeatnights/scan/scan_2026-12-31.csv) is what readers copied from venue pages. This file holds the
decisions made on top of it, one line per scan row, so they can be reviewed and changed:
venue id, a plain title, the status (why a row is or isn't published), and fixes found on reading the evidence.

    python -m musicmap.repeatnights.curate
"""
from __future__ import annotations

import csv
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SCAN = ROOT / "data/repeatnights/scan/scan_2026-12-31.csv"
OUT = ROOT / "data/repeatnights/schedules.csv"
SEEN = "2026-12-31"

# venue name in the scan -> our venue id (from data/venuesites/registry.csv by the venue's own domain)
IDS = {
    "Old Stone House": "v_d7f15642ff89", "Winnie's Jazz Club": "v_148843a05ee9", "Carnegie Club": "v_d16766f1ae85",
    "Iona": "v_4e02422f3d52", "Gowanus Dredgers Boathouse": "v_4b7528733e73", "Lucille's": "v_c895a823af45",
    "Prohibition (Upper West Side)": "v_338c65afb522", "Prohibition": "v_338c65afb522",
    "Roxy Bar (Roxy Hotel)": "v_418bed9fb9dd", "Marie's Crisis": "v_f49d4eb00b82",
    "Marie's Crisis Cafe": "v_f49d4eb00b82", "Plowshares": "v_e81004f6f487",
    "Club Room (Soho Grand) - own page": "v_d4178d2d544b", "Club Room (Soho Grand Hotel)": "v_d4178d2d544b",
    "Silvana": "v_56f08ea6aa7d", "The Rum House": "v_394551b49d16", "Tomi Jazz": "v_8f0b1fca2cb2",
    "The Edge Harlem": "v_44b2c9bc443b", "The Canary": "v_302e0b7e0b27", "The Ear Inn": "v_8cf3fb24ed14",
    "The Django": "v_de0cae92a0f8", "Nublu 151 (151 Avenue C)": "v_bc61688e089f", "11th Street Bar": "v_3fc10bae2b34",
    "Don't Tell Mama": "v_64e68720eed5", "Irish Arts Center trad session": "v_99bb73e94cce",
    "Bar Bas": "v_80a818e45272",
    "Five Spot": "v_08435fd0cd15", "Cellar Dog": "v_770d41a132fd", "Bill's Place": "v_d00ec2db55fa",
}

# status: active (published if the rules pass) | paused | stale | conflict | excluded | needs_time | needs_days | dated
# Rows not named here get a status from the scan: none/unreachable rows are skipped; rows missing days or a
# start time become needs_days/needs_time; page_current=no becomes stale.
STATUS = {
    0: ("excluded", "mixed-media open mic, not music only"),
    1: ("needs_time", "7 nights a week, no times on page"),
    12: ("needs_days", "hours give both Mon-Sun and Mon-Sat; named acts are dated on its calendar, read that instead"),
    15: ("conflict", "home page and the club's other page give different nights"),
    16: ("conflict", "home page and the club's other page give different nights"),
    17: ("conflict", "home page and the club's other page give different nights"),
    18: ("conflict", "home page and the club's other page give different nights"),
    19: ("conflict", "home page and the club's other page give different nights"),
    28: ("stale", "newest dated page 2022; talent contest with non-music acts"),
    32: ("excluded", "select months only, multi-arts; no 2027 dates"),
    40: ("dated", "page lists each jam as a dated event (Jan 13, Feb 10); weekday inferred from dates"),
    41: ("dated", "ticketed residencies on a calendar; read as dated shows"),
    42: ("needs_days", "resident artists named, no nights or times"),
    46: ("dated", "page lists each date (Jan 6 - Mar 17); fortnightly"),
    62: ("active", ""), 63: ("active", ""), 64: ("active", ""), 65: ("active", ""), 66: ("active", ""),
    91: ("excluded", "no venue id (venue not in our data)"),
    94: ("needs_days", "'every weekends', no days or times"),
    106: ("active", ""), 107: ("active", ""), 108: ("active", ""),
    113: ("duplicate", "same as row 103"),
    114: ("needs_time", "'any given night', no start time; acts are dated on its calendar"),
    115: ("needs_days", "no days or times"),
    131: ("excluded", "drag-hosted dance party; DJ rule decides"),
    132: ("conflict", "home page names a weekend DJ; contact page says no live DJ in 8 years"),
    133: ("needs_days", "open mic; only one dated instance"),
    134: ("needs_days", "only one dated instance; prefer the dated calendar"),
    151: ("needs_time", "'nightly live piano and jazz', no times"),
    173: ("excluded", "worship service (Evensong)"),
    174: ("dated", "page lists exact recital dates; load as dated events"),
    176: ("inferred", "weekly inferred from consecutive December listings; page never says every Friday"),
    177: ("inferred", "weekly inferred from consecutive December listings; page never says every Saturday"),
    195: ("dated", "page lists every Saturday Jan 2 - Feb 27 with the act's name"),
    196: ("excluded", "summer only"),
    206: ("needs_time", "no times"),
    211: ("needs_days", "frequency not stated"),
    218: ("excluded", "page never says DJ or live; may be a playlist"),
    223: ("active", ""),
    224: ("needs_days", "page doesn't say every Wednesday; dated on its program"),
    228: ("dated", "not every Saturday; each date names its act"),
    230: ("excluded", "organizer site, not the venue's page; no Tuesday time"),
    231: ("excluded", "organizer site, not the venue's page; also says first Thursday only"),
    232: ("excluded", "organizer site, not the venue's page"),
    264: ("duplicate", "same as row 223"),
    265: ("duplicate", "same as row 224"),
    269: ("needs_days", "monthly, week not stated"),
    274: ("excluded", "Westport, Connecticut, not NYC"),
    282: ("needs_time", "every other month; no start time"),
    309: ("excluded", "DJ open decks (sign-up)"),
    313: ("needs_days", "kind not stated (band or DJ)"), 314: ("needs_days", "kind not stated (band or DJ)"),
    315: ("needs_days", "kind not stated"), 316: ("needs_days", "kind not stated"),
    317: ("needs_days", "kind not stated"), 318: ("needs_days", "kind not stated"),
    325: ("duplicate", "same as row 106"), 326: ("duplicate", "same as row 107"), 327: ("duplicate", "same as row 108"),
    329: ("paused", "music paused through December; no restart date"),
    330: ("paused", "music paused through December; no restart date"),
    331: ("paused", "music paused through December; no restart date"),
    350: ("excluded", "worship service (Compline)"),
    353: ("needs_time", "weekly grid, no times, no verbatim quote"),
    354: ("needs_time", "weekly grid, no times, no verbatim quote"),
    355: ("needs_time", "weekly grid, no times, no verbatim quote"),
    356: ("needs_time", "weekly grid, no times, no verbatim quote"),
    # 2026-12-31 14:20: jazz.report residency rows (coverage-collectors) checked on the venues' own pages
    409: ("excluded", "saved site monasbar.com is a Fort Lauderdale bar; no page of its own found"),
    407: ("excluded", "no venue record (Bravo Pizza & Sports Bar, Staten Island)"),
    408: ("excluded", "no venue record (Bravo Pizza & Sports Bar, Staten Island)"),
    376: ("duplicate", "same as row 62"), 377: ("duplicate", "same as row 63"), 378: ("duplicate", "same as row 64"),
    379: ("duplicate", "same as row 65"), 380: ("duplicate", "same as row 66"),
    262: ("excluded", "nightclub bottle-service party; no DJ start time"),
}

# Fixes on reading the evidence: scan row -> field values
FIX = {
    89: {"off": "2026-12-19..2027-02-03"},              # Culture Lab closed until Feb 4
    104: {"off": "2026-12-17..2027-01-31"},             # Plowshares: 'back sometime later in January'
    106: {"off": "2027-01-01"}, 107: {"off": "2027-01-01"}, 108: {"off": "2027-01-01"},
    55: {"off": "2026-12-21..2026-12-30"},              # Lucille's: no live jazz Christmas week
    151: {"off": "2026-12-31"},
    223: {"venue_id": "v_bc61688e089f"},
    222: {"source_url": "https://thecanarybk.com/"},       # checker: canonical domain; pages.dev is a copy
    308: {"notes": "venue moved to 143 Troutman St, Bushwick (checker 2026-12-31); our venue record still says East Village"},
}

# venues whose slot jazz.report also lists (coverage-collectors, jr_kind residency_pattern)
JR = {"v_8a8c87acd89e", "v_8f0b1fca2cb2", "v_08435fd0cd15", "v_770d41a132fd", "v_d00ec2db55fa"}

TITLE = {
    "session": "Traditional session", "jam": "Jam session", "dj": "DJ night",
}

# borough of each published venue (input lists, app.json, or the page's address)
BOROUGH = {
    "v_74adaeec53f1": "Queens", "v_ff01d680153c": "Manhattan", "v_4e02422f3d52": "Brooklyn", "v_4b7528733e73": "Brooklyn",
    "v_f758650a7c7b": "Manhattan", "v_c895a823af45": "Manhattan", "v_338c65afb522": "Manhattan", "v_418bed9fb9dd": "Manhattan",
    "v_8342f0a9ce05": "Queens", "v_e81004f6f487": "Manhattan", "v_d4178d2d544b": "Manhattan", "v_f92cd60afaf5": "Manhattan",
    "v_dcf6e40d595d": "Brooklyn", "v_921f1d0bc5a2": "Manhattan", "v_e3b52953994e": "Manhattan", "v_dcd11b235837": "Manhattan",
    "v_5e0859824b69": "Brooklyn", "v_370ce52f583b": "Manhattan", "v_8f0b1fca2cb2": "Manhattan", "v_44b2c9bc443b": "Manhattan",
    "v_990cf62c62b7": "Queens", "v_8a8c87acd89e": "Manhattan", "v_3bc681f2aff4": "Staten Island", "v_302e0b7e0b27": "Brooklyn",
    "v_bc61688e089f": "Manhattan", "v_8c2901098c53": "Manhattan", "v_b84bd1809381": "Manhattan", "v_8cf3fb24ed14": "Manhattan",
    "v_de0cae92a0f8": "Manhattan", "v_c276c9df62ef": "Brooklyn", "v_3fc10bae2b34": "Manhattan", "v_ff747c7f6e35": "Brooklyn",
    "v_62e8fbf61858": "Staten Island", "v_5819492eb672": "Queens", "v_66ba4f622707": "Staten Island", "v_5b17d686ddd2": "Manhattan",
    "v_80a818e45272": "Manhattan",
    "v_08435fd0cd15": "Manhattan", "v_770d41a132fd": "Manhattan", "v_d00ec2db55fa": "Manhattan",
    "v_82f7455b9b8e": "Manhattan", "v_f49d4eb00b82": "Manhattan", "v_d2ecd9e6a7d9": "Brooklyn", "v_6df91fe3fbfb": "Manhattan",
}

FIELDS = ["venue_id", "venue_name", "borough", "days", "weeks", "start", "end", "title", "act", "genre", "kind", "price",
          "source_url", "source_kind", "page_is_venue", "page_check", "quote", "page_current", "current_check",
          "basis", "second_source", "last_confirmed", "starts_on", "ends_on", "off", "status", "status_note", "scan_row"]


def title(r: dict) -> str:
    g = {"irish-trad": "Irish", "bluegrass-oldtime": "Old-time", "jazz": "jazz", "piano": "piano", "latin": "Latin",
         "brazilian": "Brazilian jazz", "blues": "blues", "folk": "folk", "world": "world music"}.get(r["genre"], "")
    if r["kind"] == "session":
        return f"{g} traditional session".strip().capitalize() if g else "Traditional session"
    if r["kind"] == "jam":
        return f"{g} jam session".strip().capitalize() if g else "Jam session"
    if r["kind"] == "dj":
        return "DJ night"
    if r["act"]:
        return r["act"]
    return f"Live {g}".strip() if g else "Live music"


def main() -> None:
    rows = list(csv.DictReader(open(SCAN, newline="")))
    out = []
    for i, r in enumerate(rows):
        if r["kind"] in ("none", "unreachable"):
            continue
        r = {k: (v or "").strip() for k, v in r.items()}
        r.update(FIX.get(i, {}))
        if not r.get("venue_id"):
            r["venue_id"] = IDS.get(r["venue_name"], "")
        st, note = STATUS.get(i, ("", ""))
        if not st:
            if r["page_current"] == "no":
                st, note = "stale", "page shows no current dates"
            elif not r["days"] or r["weeks"] in ("", "unclear"):
                st, note = "needs_days", "days or weeks not stated"
            elif not r["start"]:
                st, note = "needs_time", "no start time on page"
            elif not r["kind"]:
                st, note = "excluded", "kind not stated"
            else:
                st = "active"
        out.append({
            **{k: r.get(k, "") for k in FIELDS},
            "title": title(r), "source_kind": "venue_site", "borough": BOROUGH.get(r["venue_id"], ""),
            "basis": "inferred" if st == "inferred" else ("dated" if st == "dated" else "stated"),
            "last_confirmed": SEEN, "status": "active" if st == "inferred" else st, "status_note": note,
            "scan_row": str(i),
            "second_source": "jazz.report" if r["venue_id"] in JR else "",
        })
        if st == "inferred":
            out[-1]["status"] = "inferred"
    with open(OUT, "w", newline="") as f:
        w = csv.DictWriter(f, FIELDS)
        w.writeheader()
        w.writerows(out)
    from collections import Counter
    print(Counter(o["status"] for o in out))


if __name__ == "__main__":
    main()
