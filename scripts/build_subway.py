#!/usr/bin/env python3
"""NYC subway lines, stations, entrances and route shapes for the app, from OpenStreetMap.

    python scripts/build_subway.py subway.osm.pbf OUT_DIR [--layers LAYER_DIR]

Input: an extract holding the route=subway relations with their members, railway=station /
public_transport=station nodes and railway=subway_entrance nodes (scripts/build_basemap.sh makes it with
`osmium tags-filter`). Output (docs/app/data-contract.md):
  OUT_DIR/subway.json            lines (official + muted colour), stations (+ entrances), routes (stops in order,
                                 polyline, stop vertex indexes)
  LAYER_DIR/subway.geojsonl      one line per route for the vector tiles (ref, colour from OSM `colour`, else MTA)
  LAYER_DIR/station.geojsonl     station points for the tiles (name, lines = comma-separated refs)

Choices: only NYC Subway relations (PATH and the Staten Island Railway are not route=subway NYC Subway). Part-time
variants ('(late nights)', '(rush hours)', '(weekends)' …) are dropped when the line has a full-time relation; of the
remaining relations of a line, the two directions of one branch (station sets ≥ 85 % alike) are merged by keeping the
one with more stops, so a line has one route per branch/pattern (express and local patterns both stay). Stations are
the stop names merged by name + proximity (≤ 400 m); entrances join the nearest station within 250 m.
Muted colours: the official MTA colour mixed 50 % toward the warm grey #BEB9B8 — that gives the design's 6-train sage
#5FA67A exactly from #00933C, and the same rule is used for every line.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import math
import re
import sys
import unicodedata
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent / "app_assets"))
from nycsign import sign  # noqa: E402

MTA = {  # official MTA trunk-line colours
    "1": "#EE352E", "2": "#EE352E", "3": "#EE352E", "4": "#00933C", "5": "#00933C", "6": "#00933C",
    "7": "#B933AD", "A": "#0039A6", "C": "#0039A6", "E": "#0039A6", "B": "#FF6319", "D": "#FF6319",
    "F": "#FF6319", "M": "#FF6319", "G": "#6CBE45", "J": "#996633", "Z": "#996633", "L": "#A7A9AC",
    "N": "#FCCC0A", "Q": "#FCCC0A", "R": "#FCCC0A", "W": "#FCCC0A", "S": "#808183", "GS": "#808183",
    "FS": "#808183", "H": "#808183", "SIR": "#0039A6", "6X": "#00933C", "7X": "#B933AD", "FX": "#FF6319",
}
MUTE_TOWARD = (0xBE, 0xB9, 0xB8)
MUTE_SHARE = 0.5


def hexrgb(h: str):
    h = h.strip().lstrip("#")
    if len(h) == 3:
        h = "".join(c * 2 for c in h)
    return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))


def muted(h: str) -> str:
    r = [int(c * (1 - MUTE_SHARE) + t * MUTE_SHARE + 0.5) for c, t in zip(hexrgb(h), MUTE_TOWARD)]
    return "#%02X%02X%02X" % tuple(r)


def norm_ref(ref: str) -> str:
    """'<6>' (diamond express, part-time) counts as the 6."""
    return (ref or "").strip().upper().strip("<>")


def official(ref: str) -> str:
    r = norm_ref(ref)
    if r in MTA:
        return MTA[r]
    if r.endswith("X") and r[:-1] in MTA:
        return MTA[r[:-1]]
    return "#808183"


def hav(lon1, lat1, lon2, lat2) -> float:
    r = 6371008.8
    p1, p2 = math.radians(lat1), math.radians(lat2)
    a = math.sin((p2 - p1) / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(math.radians(lon2 - lon1) / 2) ** 2
    return 2 * r * math.asin(min(1.0, math.sqrt(a)))


def fold_name(s: str) -> str:
    s = unicodedata.normalize("NFKD", s or "")
    s = "".join(c for c in s if not unicodedata.combining(c)).lower()
    s = re.sub(r"\b(\d+)(st|nd|rd|th)\b", r"\1", s)
    for a, b in (("street", "st"), ("avenue", "av"), ("ave", "av"), ("place", "pl"), ("square", "sq"),
                 ("boulevard", "blvd"), ("road", "rd"), ("parkway", "pkwy"), ("station", ""), ("center", "ctr")):
        s = re.sub(rf"\b{a}\b", b, s)
    s = re.sub(r"[^a-z0-9]+", " ", s)
    return " ".join(s.split())


GENERIC = {"st", "av", "pl", "sq", "blvd", "rd", "pkwy", "the", "and", "of", "ctr", "e", "w", "n", "s", "east", "west",
           "north", "south"}


def name_like(a: str, b: str) -> bool:
    """Same station name? Street numbers must agree; generic words ('St', 'Av', …) do not count."""
    ta, tb = fold_name(a).split(), fold_name(b).split()
    na, nb = {t for t in ta if t.isdigit()}, {t for t in tb if t.isdigit()}
    if na and nb and not (na & nb):
        return False
    wa = {t for t in ta if not t.isdigit() and t not in GENERIC}
    wb = {t for t in tb if not t.isdigit() and t not in GENERIC}
    if not wa or not wb:
        return bool(na & nb)
    return len(wa & wb) / min(len(wa), len(wb)) >= 0.5


def display_name(n: str) -> str:
    """'14th Street–Union Square' -> '14 St–Union Sq' (MTA style)."""
    def one(p: str) -> str:
        s = sign(p) or p
        toks, orig = s.split(), p.split()
        # keep a leading direction word unless a street number follows ('South Ferry', but 'E 149 St')
        if len(toks) >= 2 and toks[0] in ("E", "W", "N", "S") and orig and orig[0].lower() in (
                "east", "west", "north", "south") and not toks[1][:1].isdigit():
            toks[0] = orig[0]
        return " ".join(toks)

    parts = re.split(r"(\s*[–—/-]\s*)", n)
    return "".join(p if re.fullmatch(r"\s*[–—/-]\s*", p) else one(p) for p in parts)


def simplify(pts, keep, tol_m=3.0):
    """Douglas–Peucker keeping the indexes in `keep`; returns kept indexes."""
    n = len(pts)
    if n <= 2:
        return list(range(n))
    k = math.cos(math.radians(pts[0][1]))
    xy = [(p[0] * k * 111320.0, p[1] * 111320.0) for p in pts]
    mask = [False] * n
    mask[0] = mask[-1] = True
    for i in keep:
        mask[i] = True
    anchors = [i for i in range(n) if mask[i]]
    for a, b in zip(anchors, anchors[1:]):
        stack = [(a, b)]
        while stack:
            s, e = stack.pop()
            ax, ay = xy[s]
            bx, by = xy[e]
            dx, dy = bx - ax, by - ay
            L2 = dx * dx + dy * dy
            best, bi = -1.0, -1
            for i in range(s + 1, e):
                px, py = xy[i]
                t = 0.0 if L2 == 0 else max(0.0, min(1.0, ((px - ax) * dx + (py - ay) * dy) / L2))
                d = math.hypot(px - ax - t * dx, py - ay - t * dy)
                if d > best:
                    best, bi = d, i
            if best > tol_m:
                mask[bi] = True
                stack += [(s, bi), (bi, e)]
    return [i for i in range(n) if mask[i]]


def join_ways(seqs):
    """Join way coordinate lists (relation order) into one polyline, flipping ways as needed."""
    out = []
    for i, w in enumerate(seqs):
        if not w:
            continue
        if not out:
            # orient the first way towards the second
            nxt = next((s for s in seqs[i + 1:] if s), None)
            if nxt and (w[0] in (nxt[0], nxt[-1])) and w[-1] not in (nxt[0], nxt[-1]):
                w = w[::-1]
            out = list(w)
            continue
        end = out[-1]
        if w[0] == end:
            out += w[1:]
        elif w[-1] == end:
            out += w[::-1][1:]
        elif len(out) >= 2 and out[0] in (w[0], w[-1]) and len(out) == len(seqs[0]):
            out = out[::-1]
            out += (w[1:] if w[0] == out[-1] else w[::-1][1:])
        else:
            # gap: continue from the nearer end
            d0 = hav(*end, *w[0])
            d1 = hav(*end, *w[-1])
            out += w if d0 <= d1 else w[::-1]
    return out


def project(pts, p, start):
    """Nearest point on the polyline to p, searching segments from `start`; returns (seg index, point, dist)."""
    best = (None, None, float("inf"))
    k = math.cos(math.radians(p[1]))
    for i in range(start, len(pts) - 1):
        a, b = pts[i], pts[i + 1]
        ax, ay, bx, by = a[0] * k, a[1], b[0] * k, b[1]
        px, py = p[0] * k, p[1]
        dx, dy = bx - ax, by - ay
        L2 = dx * dx + dy * dy
        t = 0.0 if L2 == 0 else max(0.0, min(1.0, ((px - ax) * dx + (py - ay) * dy) / L2))
        q = (a[0] + t * (b[0] - a[0]), a[1] + t * (b[1] - a[1]))
        d = hav(*q, *p)
        if d < best[2]:
            best = (i, q, d)
    return best


def read(pbf):
    import osmium

    nodes, ways, rels = {}, {}, []

    class H(osmium.SimpleHandler):
        def node(self, n):
            if len(n.tags):
                nodes[n.id] = ((n.location.lon, n.location.lat), dict(n.tags))

        def way(self, w):
            ways[w.id] = [(n.location.lon, n.location.lat) for n in w.nodes if n.location.valid()]

        def relation(self, r):
            t = dict(r.tags)
            if t.get("route") != "subway":
                return
            rels.append((r.id, t, [(m.type, m.ref, m.role) for m in r.members]))

    H().apply_file(pbf, locations=True)
    return nodes, ways, rels


def is_nyc(t) -> bool:
    net = (t.get("network") or "") + " " + (t.get("operator") or "") + " " + (t.get("name") or "")
    return bool(re.search(r"NYC Subway|NYCS|New York City Transit|MTA New York City", net, re.I))


def build(nodes, ways, rels):
    nyc = [r for r in rels if is_nyc(r[1]) and r[1].get("ref")]
    # --- stations: named station nodes, merged by name + proximity
    st_nodes = [(nid, xy, t) for nid, (xy, t) in nodes.items()
                if t.get("name") and ((t.get("railway") == "station" and t.get("station") == "subway")
                                      or (t.get("public_transport") == "station" and t.get("subway") == "yes")
                                      or (t.get("railway") == "station" and "subway" in (t.get("network") or "").lower()))]
    stations = []  # dict(name, xy list, members)

    def find_station(name, xy, radius, need_name=True):
        best, bd = None, radius
        for s in stations:
            d = hav(*xy, *s["xy"])
            if d < bd and (not need_name or name_like(name, s["name"])):
                best, bd = s, d
        return best

    for nid, xy, t in st_nodes:
        s = find_station(t["name"], xy, 400)
        if s:
            s["pts"].append(xy)
        else:
            stations.append({"name": t["name"], "xy": xy, "pts": [xy], "lines": set(), "osm": True})

    routes = []
    for rid, t, members in nyc:
        stops = []
        for typ, ref, role in members:
            if typ == "n" and role.startswith("stop") and ref in nodes:
                xy, nt = nodes[ref]
                stops.append((xy, nt.get("name") or ""))
        wl = [ways.get(ref) for typ, ref, role in members if typ == "w" and role in ("", "forward", "backward")
              and ref in ways]
        if len(stops) < 2 or not wl:
            continue
        line = join_ways(wl)
        if hav(*line[0], *stops[0][0]) > hav(*line[-1], *stops[0][0]):
            line = line[::-1]
        sids = []
        for xy, nm in stops:
            s = find_station(nm, xy, 400) if nm else None
            if s is None:
                s = find_station(nm, xy, 200, need_name=False)
            if s is None:
                s = {"name": nm or "Station", "xy": xy, "pts": [xy], "lines": set(), "osm": False}
                stations.append(s)
            if not sids or sids[-1][0] is not s:
                sids.append((s, xy))
        routes.append({"rid": rid, "ref": norm_ref(t["ref"]), "name": t.get("name") or "", "colour": t.get("colour"),
                       "stops": sids, "line": line})

    # --- representative routes per line
    def part_time(name):
        return bool(re.search(r"\((?:[^)]*)(late night|rush|weekend|nights|evening|midday|peak|am|pm)[^)]*\)", name,
                              re.I))

    by_ref = {}
    for r in routes:
        by_ref.setdefault(r["ref"], []).append(r)
    chosen = []
    for ref, rs in sorted(by_ref.items()):
        full = [r for r in rs if not part_time(r["name"])] or rs
        full.sort(key=lambda r: -len(r["stops"]))
        kept = []
        for r in full:
            ids = {id(s) for s, _ in r["stops"]}
            dup = False
            for k in kept:
                kid = {id(s) for s, _ in k["stops"]}
                if len(ids & kid) / max(1, len(ids | kid)) >= 0.85:
                    dup = True
                    break
            if not dup:
                kept.append(r)
        chosen += kept

    # station ids, lines
    used = []
    for r in chosen:
        for s, _ in r["stops"]:
            s["lines"].add(r["ref"])
            if not s.get("used"):
                s["used"] = True
                used.append(s)
    for s in used:
        lon = sum(p[0] for p in s["pts"]) / len(s["pts"])
        lat = sum(p[1] for p in s["pts"]) / len(s["pts"])
        s["xy"] = (lon, lat)
        s["id"] = "s_" + hashlib.sha1(f"{fold_name(s['name'])}|{lat:.3f}|{lon:.3f}".encode()).hexdigest()[:10]
        s["entrances"] = []
    seen = {}
    for s in used:  # make ids unique
        if s["id"] in seen:
            s["id"] += "_" + str(seen[s["id"]])
        seen[s["id"]] = seen.get(s["id"], 0) + 1

    # entrances
    n_ent = 0
    for nid, (xy, t) in nodes.items():
        if t.get("railway") != "subway_entrance":
            continue
        best, bd = None, 250.0
        for s in used:
            d = hav(*xy, *s["xy"])
            if d < bd:
                best, bd = s, d
        if best:
            best["entrances"].append([round(xy[0], 6), round(xy[1], 6)])
            n_ent += 1

    def line_key(ref):
        return (0, int(ref), "") if ref.isdigit() else (1, 0, ref)

    out_routes = []
    for r in chosen:
        pts = list(r["line"])
        idx, sids = [], []
        start = 0
        for s, xy in r["stops"]:
            seg, q, d = project(pts, xy, start)
            if seg is None or d > 600:
                continue  # stop not on this shape (bad relation geometry)
            pts.insert(seg + 1, q)
            idx.append(seg + 1)
            sids.append(s["id"])
            start = seg + 1
        keep = simplify(pts, idx)
        pos = {old: new for new, old in enumerate(keep)}
        coords = [[round(pts[i][0], 5), round(pts[i][1], 5)] for i in keep]
        out_routes.append({"ref": r["ref"], "name": r["name"], "stops": sids,
                           "coords": coords, "stopIdx": [pos[i] for i in idx],
                           "osmColour": r["colour"]})

    lines = {}
    for ref in sorted({r["ref"] for r in chosen}, key=line_key):
        c = official(ref)
        lines[ref] = {"colour": c, "muted": muted(c)}
    st_out = [{"id": s["id"], "name": display_name(s["name"]), "lat": round(s["xy"][1], 6),
               "lon": round(s["xy"][0], 6), "lines": sorted(s["lines"], key=line_key),
               "entrances": s["entrances"]} for s in sorted(used, key=lambda s: s["id"])]
    return {"lines": lines, "stations": st_out, "routes": out_routes}, n_ent


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("pbf")
    ap.add_argument("out")
    ap.add_argument("--layers", help="also write subway.geojsonl + station.geojsonl for the tiles here")
    a = ap.parse_args(argv)
    nodes, ways, rels = read(a.pbf)
    data, n_ent = build(nodes, ways, rels)
    od = Path(a.out)
    od.mkdir(parents=True, exist_ok=True)
    tile_routes = data["routes"]
    routes = [{k: r[k] for k in ("ref", "stops", "coords", "stopIdx")} for r in tile_routes]
    (od / "subway.json").write_text(json.dumps({**data, "routes": routes}, separators=(",", ":"),
                                               ensure_ascii=False), encoding="utf-8")
    if a.layers:
        ld = Path(a.layers)
        ld.mkdir(parents=True, exist_ok=True)
        with open(ld / "subway.geojsonl", "w", encoding="utf-8") as f:
            for r in tile_routes:
                col = r["osmColour"] or official(r["ref"])
                if not col.startswith("#"):
                    col = "#" + col
                f.write(json.dumps({"type": "Feature", "properties": {"ref": r["ref"], "colour": col.upper()},
                                    "geometry": {"type": "LineString", "coordinates": r["coords"]}},
                                   separators=(",", ":")) + "\n")
        with open(ld / "station.geojsonl", "w", encoding="utf-8") as f:
            for s in data["stations"]:
                f.write(json.dumps({"type": "Feature", "properties": {"name": s["name"], "lines": ",".join(s["lines"])},
                                    "geometry": {"type": "Point", "coordinates": [s["lon"], s["lat"]]}},
                                   separators=(",", ":"), ensure_ascii=False) + "\n")
    print(f"subway: {len(rels)} route=subway relations, {len(data['routes'])} routes kept for "
          f"{len(data['lines'])} lines ({' '.join(data['lines'])}), {len(data['stations'])} stations, "
          f"{n_ent} entrances")
    for r in tile_routes:
        print(f"  {r['ref']:>3}  {len(r['stops']):3d} stops  {len(r['coords']):5d} pts  {r['name']}")


if __name__ == "__main__":
    main()
