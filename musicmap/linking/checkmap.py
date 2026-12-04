"""Plain check map data: mapped points coloured by flag, plus each unmatched event's top candidate.
Writes <out>/data.json and <out>/zcta.json for the Leaflet check page (not the Dusk design)."""
import json, sys
from pathlib import Path
import geopandas as gpd
import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "data/linking"


def build(dest: Path):
    dest.mkdir(parents=True, exist_ok=True)
    G = pd.read_parquet(OUT / "event_points.parquet")
    R = pd.read_parquet(OUT / "review_unmatched.parquet")
    V = pd.read_parquet(OUT / "work/venues.parquet").set_index("venue_id")
    pts = []
    for r in G.itertuples(index=False):
        fl = r.flags or ""
        cls = "distance" if "distance" in fl.split(",") else ("other" if fl else "clean")
        sig = [f"{s['signal']}: {s.get('event_value') or ''} = {s.get('venue_value') or ''} ({s['source']})"
               for s in json.loads(r.signals)]
        pts.append([round(r.lat, 6), round(r.lon, 6), cls, r.event_name, str(r.date), r.venue_name,
                    r.venue_address, sig, None if pd.isna(r.distance_m) else round(r.distance_m),
                    fl, r.event_id, r.venue_id])
    un = []
    for r in R.itertuples(index=False):
        if not r.top_venue_id or r.top_venue_id not in V.index:
            continue
        v = V.loc[r.top_venue_id]
        la = v.d_lat if v.d_lat == v.d_lat else v.v_lat
        lo = v.d_lon if v.d_lon == v.d_lon else v.v_lon
        if la != la or la is None:
            continue
        un.append([round(la, 6), round(lo, 6), r.event_name, str(r.date), r.top_venue_name, r.top_venue_address,
                   r.unmatched_reason, r.detail[:160], json.loads(r.event_venue_names)[:2], r.top_signals,
                   bool(r.top_eligible), r.event_id])
    (dest / "data.json").write_text(json.dumps({"points": pts, "unmatched": un}, ensure_ascii=False))
    g = json.loads((ROOT / "data/collect/ref/modzcta.geojson").read_text())
    z = gpd.GeoDataFrame.from_features(g["features"]).set_crs(4326)
    z["geometry"] = z.geometry.simplify(0.0004)
    (dest / "zcta.json").write_text(z[["modzcta", "geometry"]].to_json())
    print(len(pts), "points", len(un), "unmatched candidates")


if __name__ == "__main__":
    build(Path(sys.argv[1]) if len(sys.argv) > 1 else OUT / "checkmap")
