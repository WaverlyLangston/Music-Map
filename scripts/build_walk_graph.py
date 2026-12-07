#!/usr/bin/env python3
"""Build the app's pedestrian routing graph from an OpenStreetMap extract.

    python scripts/build_walk_graph.py nyc-highways.osm.pbf OUT_DIR [--bbox W,S,E,N]

Writes OUT_DIR/walk.bin and OUT_DIR/walk.json (layout below, read by app/src/routing/graph.ts).

Which ways: highway = footway, path, pedestrian, steps, track, residential, living_street, unclassified,
tertiary/secondary/primary (+ _link), service (not driveways / parking aisles), cycleway only with foot=yes|designated;
trunk only with foot=yes|designated; never motorway. Dropped: foot=no|private, access=no|private without a foot
permission, footway=sidewalk|crossing (the street centre line stands in for its sidewalks, so routes carry street
names; this keeps the graph small), area:highway, indoor corridors.

Graph: nodes where ways meet or end; chains of degree-2 nodes are contracted into one edge when the street name is the
same on both sides, keeping the polyline (Douglas–Peucker, 1.5 m). Dangling path ends within 30 m of another
component are joined to it by a short unnamed link (park paths in OSM usually end on the excluded sidewalks).
Components smaller than --min-component nodes are dropped.

Binary layout (little-endian, every block starts on a 4-byte boundary; offsets/counts are in walk.json):
  nodes   uint16[2*N]  x, y in units of `quant` degrees from `origin` (lon, lat)
  u       uint32[E]    edge start node
  v       uint32[E]    edge end node
  len     float32[E]   edge length in metres (measured on the full OSM geometry)
  name    uint16[E]    index into walk.json `names` (0 = unnamed)
  ngeom   uint16[E]    number of intermediate points of the edge
  geom    uint16[2*G]  intermediate points, edge by edge in edge order, from u towards v (same units as nodes)
Edges are undirected (walking ignores oneway).
"""
from __future__ import annotations

import argparse
import json
import math
import struct
import sys
import time
from array import array
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent / "app_assets"))
from nycsign import sign  # noqa: E402

QUANT = 1e-5
DEFAULT_BBOX = (-74.27, 40.48, -73.68, 40.93)

ROADS = {"residential", "living_street", "unclassified", "tertiary", "tertiary_link", "secondary", "secondary_link",
         "primary", "primary_link", "road"}
PATHS = {"footway", "path", "pedestrian", "steps", "track"}
SERVICE_DROP = {"driveway", "parking_aisle", "drive-through", "emergency_access"}
FOOT_OK = {"yes", "designated", "permissive"}


def walkable(t) -> bool:
    hw = t.get("highway")
    if not hw:
        return False
    foot = t.get("foot")
    if foot in ("no", "private"):
        return False
    if t.get("access") in ("no", "private") and foot not in FOOT_OK:
        return False
    if t.get("area:highway") or t.get("indoor") == "yes":
        return False
    if hw in ("footway", "path") and t.get("footway") in ("sidewalk", "crossing"):
        return False
    if hw in ROADS or hw in PATHS:
        return True
    if hw == "service":
        return t.get("service") not in SERVICE_DROP
    if hw in ("cycleway", "trunk", "trunk_link"):
        return foot in FOOT_OK
    return False


def hav(lon1, lat1, lon2, lat2) -> float:
    r = 6371008.8
    p1, p2 = math.radians(lat1), math.radians(lat2)
    a = math.sin((p2 - p1) / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(math.radians(lon2 - lon1) / 2) ** 2
    return 2 * r * math.asin(min(1.0, math.sqrt(a)))


def simplify(pts: list[tuple[float, float]], tol_m: float = 1.5) -> list[tuple[float, float]]:
    """Douglas–Peucker on lon/lat with a local equirectangular projection."""
    if len(pts) <= 2:
        return pts
    k = math.cos(math.radians(pts[0][1]))
    m_per_deg = 111320.0
    xy = [(p[0] * k * m_per_deg, p[1] * m_per_deg) for p in pts]
    keep = [False] * len(pts)
    keep[0] = keep[-1] = True
    stack = [(0, len(pts) - 1)]
    while stack:
        a, b = stack.pop()
        ax, ay = xy[a]
        bx, by = xy[b]
        dx, dy = bx - ax, by - ay
        L2 = dx * dx + dy * dy
        best, bi = -1.0, -1
        for i in range(a + 1, b):
            px, py = xy[i]
            if L2 == 0:
                d = math.hypot(px - ax, py - ay)
            else:
                t = max(0.0, min(1.0, ((px - ax) * dx + (py - ay) * dy) / L2))
                d = math.hypot(px - ax - t * dx, py - ay - t * dy)
            if d > best:
                best, bi = d, i
        if best > tol_m:
            keep[bi] = True
            stack.append((a, bi))
            stack.append((bi, b))
    return [p for p, k_ in zip(pts, keep) if k_]


def read_ways(pbf: str, bbox):
    import osmium

    ways = []  # (node ids, coords, name)

    class H(osmium.SimpleHandler):
        def way(self, w):
            t = w.tags
            if not walkable(t):
                return
            ids, pts = [], []
            for n in w.nodes:
                if not n.location.valid():
                    continue
                ids.append(n.ref)
                pts.append((n.location.lon, n.location.lat))
            if len(ids) < 2:
                return
            ways.append((ids, pts, t.get("name")))

    H().apply_file(pbf, locations=True, idx="flex_mem")
    W, S, E, N = bbox
    # keep ways that touch the bbox
    ways = [w for w in ways if any(W <= x <= E and S <= y <= N for x, y in w[1])]
    return ways


def build(ways, min_component: int = 300, link_m: float = 30.0):
    t0 = time.time()
    use = {}
    for ids, _, _ in ways:
        for i, nid in enumerate(ids):
            c = use.get(nid, 0)
            use[nid] = c + (2 if i == 0 or i == len(ids) - 1 else 1)
    names = [None]
    name_idx = {None: 0}
    # split ways into segments between graph nodes (used twice or more, or way ends)
    segs = []  # [a_osm, b_osm, pts, name_i]
    for ids, pts, nm in ways:
        ni = name_idx.get(nm)
        if ni is None:
            ni = name_idx[nm] = len(names)
            names.append(nm)
        start = 0
        for i in range(1, len(ids)):
            if use[ids[i]] >= 2 or i == len(ids) - 1:
                if ids[start] != ids[i] or i - start > 1:
                    segs.append([ids[start], ids[i], pts[start:i + 1], ni])
                start = i
    print(f"  {len(ways)} ways -> {len(segs)} segments ({time.time() - t0:.0f}s)", flush=True)

    # contract degree-2 nodes with the same name on both sides
    adj = {}
    for si, s in enumerate(segs):
        adj.setdefault(s[0], []).append(si)
        adj.setdefault(s[1], []).append(si)
    dead = [False] * len(segs)
    changed = True
    for nid in list(adj.keys()):
        lst = adj[nid]
        lst = [s for s in lst if not dead[s]]
        adj[nid] = lst
        if len(lst) != 2 or lst[0] == lst[1]:
            continue
        a, b = segs[lst[0]], segs[lst[1]]
        if a[3] != b[3]:
            continue
        # orient a to end at nid and b to start at nid
        if a[1] != nid:
            a[0], a[1], a[2] = a[1], a[0], a[2][::-1]
        if b[0] != nid:
            b[0], b[1], b[2] = b[1], b[0], b[2][::-1]
        if a[0] == nid or b[1] == nid:
            continue  # loop
        a[1] = b[1]
        a[2] = a[2] + b[2][1:]
        dead[lst[1]] = True
        far = adj[b[1]]
        adj[b[1]] = [lst[0] if s == lst[1] else s for s in far]
        adj[nid] = []
    segs = [s for s, d in zip(segs, dead) if not d and s[0] != s[1]]
    del adj
    print(f"  contracted -> {len(segs)} edges ({time.time() - t0:.0f}s)", flush=True)

    # node table
    node_id = {}
    node_xy = []
    for s in segs:
        for k, p in ((s[0], s[2][0]), (s[1], s[2][-1])):
            if k not in node_id:
                node_id[k] = len(node_xy)
                node_xy.append(p)
    edges = [[node_id[s[0]], node_id[s[1]], s[2], s[3]] for s in segs]
    del segs, node_id

    def components(n, es):
        parent = list(range(n))

        def find(x):
            while parent[x] != x:
                parent[x] = parent[parent[x]]
                x = parent[x]
            return x

        for e in es:
            ra, rb = find(e[0]), find(e[1])
            if ra != rb:
                parent[ra] = rb
        return [find(i) for i in range(n)]

    # join dangling ends of small components to a different component nearby
    n = len(node_xy)
    deg = [0] * n
    for e in edges:
        deg[e[0]] += 1
        deg[e[1]] += 1
    comp = components(n, edges)
    size = {}
    for c in comp:
        size[c] = size.get(c, 0) + 1
    cell = 0.0005  # ~50 m
    grid = {}
    for i, (x, y) in enumerate(node_xy):
        grid.setdefault((int(x / cell), int(y / cell)), []).append(i)
    links = 0
    for i, (x, y) in enumerate(node_xy):
        if deg[i] != 1:
            continue
        cx, cy = int(x / cell), int(y / cell)
        best, bj = link_m, -1
        for gx in (cx - 1, cx, cx + 1):
            for gy in (cy - 1, cy, cy + 1):
                for j in grid.get((gx, gy), ()):
                    if comp[j] == comp[i]:
                        continue
                    d = hav(x, y, node_xy[j][0], node_xy[j][1])
                    if d < best:
                        best, bj = d, j
        if bj >= 0 and size[comp[bj]] >= size[comp[i]]:
            edges.append([i, bj, [node_xy[i], node_xy[bj]], 0])
            links += 1
    comp = components(n, edges)
    size = {}
    for c in comp:
        size[c] = size.get(c, 0) + 1
    keep_node = [size[comp[i]] >= min_component for i in range(n)]
    remap = [-1] * n
    nodes = []
    for i in range(n):
        if keep_node[i]:
            remap[i] = len(nodes)
            nodes.append(node_xy[i])
    edges = [[remap[e[0]], remap[e[1]], e[2], e[3]] for e in edges if keep_node[e[0]]]
    big = sorted(size.values(), reverse=True)
    print(f"  {links} dangling links; components kept: {sum(1 for v in big if v >= min_component)} "
          f"(largest {big[:5]}); {len(nodes)} nodes, {len(edges)} edges ({time.time() - t0:.0f}s)", flush=True)
    return nodes, edges, names


def write(nodes, edges, names, out: Path, bbox, meta: dict | None = None):
    W, S, E, N = bbox
    ox, oy = W, S

    def q(p):
        x = round((p[0] - ox) / QUANT)
        y = round((p[1] - oy) / QUANT)
        return min(max(x, 0), 65535), min(max(y, 0), 65535)

    # drop names no edge uses, keep index 0 = unnamed
    used = sorted({e[3] for e in edges} - {0})
    nmap = {0: 0}
    name_tab = [None]
    for i in used:
        nmap[i] = len(name_tab)
        name_tab.append(names[i])
    if len(name_tab) > 65535:
        raise SystemExit("too many street names for uint16")

    nd = array("H")
    for p in nodes:
        nd.extend(q(p))
    U, V, L, NM, NG = array("I"), array("I"), array("f"), array("H"), array("H")
    G = array("H")
    for a, b, pts, ni in edges:
        length = sum(hav(pts[i][0], pts[i][1], pts[i + 1][0], pts[i + 1][1]) for i in range(len(pts) - 1))
        mid = simplify(pts)[1:-1]
        if len(mid) > 65535:
            mid = mid[:: math.ceil(len(mid) / 65535)]
        U.append(a)
        V.append(b)
        L.append(length)
        NM.append(nmap[ni])
        NG.append(len(mid))
        for p in mid:
            G.extend(q(p))
    blocks = [("nodes", nd), ("u", U), ("v", V), ("len", L), ("name", NM), ("ngeom", NG), ("geom", G)]
    if sys.byteorder != "little":
        for _, arr in blocks:
            arr.byteswap()
    out.mkdir(parents=True, exist_ok=True)
    layout = {}
    off = 0
    with open(out / "walk.bin", "wb") as f:
        for key, arr in blocks:
            b = arr.tobytes()
            layout[key] = {"offset": off, "bytes": len(b), "type": {"H": "uint16", "I": "uint32", "f": "float32"}[arr.typecode]}
            f.write(b)
            off += len(b)
            pad = (-off) % 4
            if pad:
                f.write(b"\0" * pad)
                off += pad
    info = {
        "version": 1,
        "nodes": len(nodes), "edges": len(edges), "geomPoints": len(G) // 2,
        "quant": QUANT, "origin": [ox, oy], "bbox": [W, S, E, N],
        "littleEndian": True, "bytes": off, "layout": layout,
        "names": [[nm, sign(nm)] if nm else None for nm in name_tab],
        "speed_m_per_min": 80,
        **(meta or {}),
    }
    (out / "walk.json").write_text(json.dumps(info, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    return info


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("pbf")
    ap.add_argument("out")
    ap.add_argument("--bbox", default=",".join(map(str, DEFAULT_BBOX)))
    ap.add_argument("--min-component", type=int, default=300)
    a = ap.parse_args(argv)
    bbox = tuple(float(x) for x in a.bbox.split(","))
    t0 = time.time()
    ways = read_ways(a.pbf, bbox)
    print(f"read {len(ways)} walkable ways ({time.time() - t0:.0f}s)", flush=True)
    nodes, edges, names = build(ways, a.min_component)
    info = write(nodes, edges, names, Path(a.out), bbox)
    print(f"walk graph: {info['nodes']} nodes, {info['edges']} edges, {info['geomPoints']} shape points, "
          f"{len(info['names']) - 1} street names, {info['bytes'] / 1e6:.1f} MB ({time.time() - t0:.0f}s)")


if __name__ == "__main__":
    main()
