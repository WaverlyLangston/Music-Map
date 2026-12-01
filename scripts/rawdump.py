"""Dev helper: inspect cached raw pages. usage: rawdump.py <rawdir> <source> [url-substring]"""
import glob, gzip, json, sys
from musicmap.events.parsers import jsonld_events, detect_platforms, next_data
root, src = sys.argv[1], sys.argv[2]
sub = sys.argv[3] if len(sys.argv) > 3 else ""
for f in glob.glob(f"{root}/{src}/*/*.json.gz"):
    d = json.loads(gzip.decompress(open(f, "rb").read()))
    if sub in d["url"]:
        b = d["body"]
        print(f"== {d['status']} {len(b)//1000}kB {d['url']} ld={len(jsonld_events(b, d['url']))} nd={next_data(b) is not None} pl={detect_platforms(b)}")
