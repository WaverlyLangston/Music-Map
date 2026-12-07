"""Walking graph builder: way filter, degree-2 contraction, dead-end links, binary layout."""
import json
import struct
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))
import build_walk_graph as wg  # noqa: E402


def test_walkable_filter():
    assert wg.walkable({"highway": "residential"})
    assert wg.walkable({"highway": "footway"})
    assert not wg.walkable({"highway": "footway", "footway": "sidewalk"})
    assert not wg.walkable({"highway": "motorway"})
    assert not wg.walkable({"highway": "trunk"})
    assert wg.walkable({"highway": "trunk", "foot": "yes"})
    assert not wg.walkable({"highway": "residential", "foot": "no"})
    assert not wg.walkable({"highway": "service", "service": "parking_aisle"})
    assert not wg.walkable({"highway": "cycleway"})
    assert wg.walkable({"highway": "cycleway", "foot": "designated"})


def _ways():
    # Main St: 3 ways in a row (two degree-2 joints, same name) from x=0 to x=0.003; a side street at x=0.001;
    # a footway that dead-ends 10 m north of Main St's middle
    y = 40.73
    main = [
        ([1, 2], [(-73.990, y), (-73.989, y)], "Main Street", False),
        ([2, 3, 4], [(-73.989, y), (-73.9885, y), (-73.988, y)], "Main Street", False),
        ([4, 5], [(-73.988, y), (-73.987, y)], "Main Street", False),
    ]
    side = [([2, 6], [(-73.989, y), (-73.989, y - 0.002)], "Side Street", False)]
    foot = [([7, 8], [(-73.9875, y + 0.003), (-73.9875, y + 0.00009)], None, True)]
    return main + side + foot


def test_build_contracts_and_links():
    nodes, edges, names = wg.build(_ways(), min_component=1)
    named = {names[e[3]] for e in edges}
    assert {"Main Street", "Side Street"} <= named
    # Main Street: split at node 2 (junction) and at the foot link point; the joint at node 4 is contracted
    main = [e for e in edges if names[e[3]] == "Main Street"]
    assert len(main) == 3
    # one unnamed link from the footway's dead end to Main Street
    links = [e for e in edges if e[3] == 0 and len(e[2]) == 2 and wg.hav(*e[2][0], *e[2][1]) < 15]
    assert len(links) == 1
    # everything is one component now
    assert len(nodes) == len({e[0] for e in edges} | {e[1] for e in edges})


def test_write_layout(tmp_path):
    nodes, edges, names = wg.build(_ways(), min_component=1)
    info = wg.write(nodes, edges, names, tmp_path, (-74.27, 40.48, -73.68, 40.93))
    meta = json.loads((tmp_path / "walk.json").read_text())
    buf = (tmp_path / "walk.bin").read_bytes()
    assert len(buf) == meta["bytes"] == info["bytes"]
    for k, blk in meta["layout"].items():
        assert blk["offset"] % 4 == 0, k
    n = meta["nodes"]
    lay = meta["layout"]
    xy = struct.unpack_from(f"<{2 * n}H", buf, lay["nodes"]["offset"])
    lon = meta["origin"][0] + xy[0] * meta["quant"]
    assert -73.991 < lon < -73.986
    lens = struct.unpack_from(f"<{meta['edges']}f", buf, lay["len"]["offset"])
    assert all(x > 0 for x in lens)
    assert meta["names"][0] is None
    assert ["Main Street", "Main St"] in meta["names"]
