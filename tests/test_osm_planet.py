from musicmap.collect.opendata import latest_planet


def test_newest_planet_file():
    x = "".join(f"<Key>{k}</Key>" for k in ("planet/pbf/2026/planet-261214.osm.pbf", "planet/pbf/2026/planet-261221.osm.pbf",
                                            "planet/pbf/2026/planet-261221.osm.pbf.md5", "planet/pbf/2026/history-261221.osm.pbf"))
    assert latest_planet(x) == "planet/pbf/2026/planet-261221.osm.pbf" and latest_planet("<ListBucketResult/>") is None
