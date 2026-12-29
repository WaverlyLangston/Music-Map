"""B. Open place data and references: Overture, OSM/Overpass, Wikidata, Wikipedia, MusicBrainz, Foursquare OS."""
from __future__ import annotations

import json
import re
import subprocess
import sys
import time
from datetime import datetime, timezone

from . import schema
from .geo import zcta_lookup
from .registry import source
from .util import Ctx, download

NYC_BBOX = (-74.2591, 40.4774, -73.7004, 40.9176)  # w, s, e, n

# ---------------------------------------------------------------- Overture --
OVERTURE_KEEP = re.compile(
    r"(music|jazz|blues|piano|karaoke|comedy|dance|night_?club|club|bar\b|_bar|bar_|pub|brewery|brewpub|beer|wine|"
    r"lounge|hookah|cocktail|speakeasy|tavern|saloon|taproom|distillery|cider|theat|perform|arts|art_space|art_gallery|"
    r"gallery|event|venue|hall|auditorium|amphitheat|stadium|arena|community|cultural|social_club|church|religious|"
    r"temple|synagogue|mosque|cathedral|chapel|record|vinyl|cafe|coffee|tea_room|bookstore|library|bandstand|stage|"
    r"festival|opera|orchestra|choir|cabaret|burlesque|cinema|rooftop|beer_garden|biergarten|bistro|supper_club|"
    r"recreation_center|youth_organization|lgbt|cultural_center|museum|park_stage|banquet|wedding|party|social|"
    r"recording|rehearsal|studio)", re.I)


def _lst(x):
    if x is None or isinstance(x, (str, float, int, dict)):
        return []
    try:
        return [v for v in list(x) if v is not None]
    except TypeError:
        return []


@source("overture", "open_data", url="https://docs.overturemaps.org/guides/places/",
        method="overturemaps CLI download (NYC bbox, type=place), keep music-plausible categories", group="B")
def overture(ctx: Ctx):
    import duckdb
    out = schema.config.DATA / "collect_tmp" / "overture_nyc.parquet"
    out.parent.mkdir(parents=True, exist_ok=True)
    if not out.exists():
        w, s, e, n = NYC_BBOX
        subprocess.run([sys.executable, "-m", "overturemaps", "download", f"--bbox={w},{s},{e},{n}",
                        "-f", "geoparquet", "--type=place", "-o", str(out)], check=True)
    con = duckdb.connect()
    con.execute("INSTALL spatial; LOAD spatial;")
    cols = {r[0] for r in con.execute(f"DESCRIBE SELECT * FROM read_parquet('{out}')").fetchall()}
    ctx.notes.append(f"overture columns: {sorted(cols)[:40]}")
    basic = "basic_category" if "basic_category" in cols else "NULL"
    taxonomy = "taxonomy" if "taxonomy" in cols else "NULL"
    catp = "categories.primary" if "categories" in cols else "NULL"
    cata = "categories.alternate" if "categories" in cols else "NULL"
    df = con.execute(f"""
      SELECT id, names."primary" AS name, names AS names_all, {catp} AS cat_primary,
             {cata} AS cat_alt, {basic} AS basic_category, {taxonomy} AS taxonomy,
             {'operating_status' if 'operating_status' in cols else 'NULL'} AS operating_status,
             confidence, websites, socials, emails, phones, brand, addresses, sources,
             ST_Y(geometry) AS lat, ST_X(geometry) AS lon
      FROM read_parquet('{out}')""").df()
    ctx.stats["records"] = len(df)
    zl = zcta_lookup()
    kept = 0
    for r in df.itertuples(index=False):
        tx = r.taxonomy if isinstance(r.taxonomy, dict) else {}
        cats = [c for c in [r.cat_primary, r.basic_category, tx.get("primary")] if isinstance(c, str)]
        cats = list(dict.fromkeys(cats))
        alt = [str(a) for a in _lst(r.cat_alt)]
        for k in ("alternates", "alternate", "hierarchy"):
            v = tx.get(k)
            alt += [str(x) for x in _lst(v) if str(x) not in cats]
        alt = list(dict.fromkeys(alt))
        txt = " ".join(cats + [str(a) for a in alt])
        if not OVERTURE_KEEP.search(txt):
            continue
        z, boro = zl(r.lat, r.lon)
        if not boro:
            continue  # outside NYC (bbox includes NJ / Nassau)
        ad = (_lst(r.addresses) or [{}])[0] or {}
        socials, webs, phones, emails, srcs = (_lst(r.socials), _lst(r.websites), _lst(r.phones), _lst(r.emails), _lst(r.sources))
        alt_names = []
        na = r.names_all if isinstance(r.names_all, dict) else {}
        for k in ("common", "rules"):
            v = na.get(k)
            if isinstance(v, dict):
                alt_names += [x for x in v.values() if isinstance(x, str)]
            elif isinstance(v, list):
                alt_names += [x.get("value") for x in v if isinstance(x, dict) and x.get("value")]
        ctx.add(source_record_id=r.id, source_url="https://explore.overturemaps.org/#16/%s/%s" % (round(r.lat, 6), round(r.lon, 6)),
                name=r.name, alt_names=sorted({a for a in alt_names if a and a != r.name}) or None,
                category_raw=" | ".join(cats + (["alt:" + ",".join(map(str, alt))] if alt else [])),
                status_raw=r.operating_status, address_raw=ad.get("freeform"), street=ad.get("freeform"),
                city=ad.get("locality"), zip=ad.get("postcode") or z, borough=boro, lat=r.lat, lon=r.lon,
                phone=phones[0] if phones else None, email=emails[0] if emails else None,
                website=webs[0] if webs else None, socials=socials,
                music_evidence=schema.music_evidence(txt.replace("_", " "), None, kind="category"),
                exclusion_signals=schema.exclusion_signals(txt.replace("_", " ")),
                confidence=r.confidence, other_websites=webs[1:] or None, other_phones=phones[1:] or None,
                brand=(r.brand.get("names", {}) or {}).get("primary") if isinstance(r.brand, dict) else None,
                overture_sources=[{"dataset": s_.get("dataset"), "record_id": s_.get("record_id")} for s_ in srcs if isinstance(s_, dict)][:5])
        kept += 1
        if len(ctx.rows) >= 20000:
            ctx.flush()
    ctx.stats["kept"] = kept


# ---------------------------------------------------------------- OSM (OpenStreetMap's own planet file) --
# Until 2026-12-28 this read Geofabrik's New York extract. Geofabrik's robots.txt keeps crawlers other than pyosmium off
# its *.osm.pbf files (our robots reader only began to understand '*' rules on 2026-12-12), and Overpass refuses
# automated clients. OpenStreetMap itself publishes the weekly planet file in open AWS buckets, no sign-in
# (https://wiki.openstreetmap.org/wiki/Planet). It is ~90 GB, so it is never stored: the download is streamed through
# osmium, which keeps New York City only.
OSM_BUCKET = "osm-planet-us-west-2"
OSM_BUCKET_URL = f"https://{OSM_BUCKET}.s3.dualstack.us-west-2.amazonaws.com"


def latest_planet(listing_xml: str) -> str | None:
    """Newest dated planet file in a bucket listing: planet/pbf/2026/planet-261221.osm.pbf."""
    keys = re.findall(r"<Key>([^<]*/planet-(\d{6})\.osm\.pbf)</Key>", listing_xml)
    return max(keys, key=lambda k: k[1])[0] if keys else None


def stream_planet(ctx, out) -> str:
    year = datetime.now(timezone.utc).year
    for y in (year, year - 1):
        for prefix in (f"planet/pbf/{y}/", f"pbf/{y}/", "planet/pbf/", "pbf/"):
            p = ctx.get(f"{OSM_BUCKET_URL}/?list-type=2&prefix={prefix}", persist=False)
            key = latest_planet(p.body or "") if p.ok else None
            if key:
                w, s_, e, n_ = NYC_BBOX
                a = subprocess.Popen(["aws", "s3", "cp", "--no-sign-request", "--region", "us-west-2", "--only-show-errors",
                                      f"s3://{OSM_BUCKET}/{key}", "-"], stdout=subprocess.PIPE)
                b = subprocess.run(["osmium", "extract", "-s", "simple", "-F", "pbf", "-b", f"{w},{s_},{e},{n_}", "-",
                                    "-o", str(out), "--overwrite"], stdin=a.stdout)
                a.stdout.close()
                if a.wait() or b.returncode:
                    raise RuntimeError(f"planet stream stopped early (download {a.returncode}, osmium {b.returncode})")
                return key
    raise RuntimeError("no planet file found in OpenStreetMap's bucket")


OSM_FILTERS = ["nwr/amenity=music_venue,nightclub,bar,pub,theatre,arts_centre,events_venue,community_centre,biergarten,"
               "social_centre,concert_hall,place_of_worship,library,cafe,stage,stripclub",
               "nwr/live_music", "nwr/leisure=bandstand,dance", "nwr/shop=music,musical_instrument,records",
               "nwr/theatre", "nwr/club", "nwr/music_venue", "nwr/music"]


@source("osm", "open_data", url=OSM_BUCKET_URL,
        method="OpenStreetMap planet file (its open AWS bucket), streamed -> osmium extract (NYC bbox) + tags-filter -> geojsonseq; NYC by ZCTA polygon", group="B")
def osm(ctx: Ctx):
    from shapely.geometry import shape
    tmp = schema.config.DATA / "collect_tmp"
    tmp.mkdir(parents=True, exist_ok=True)
    nyc = tmp / "nyc.osm.pbf"; flt = tmp / "nyc_music.osm.pbf"; gj = tmp / "nyc_music.geojsonseq"
    if not nyc.exists():
        ctx.notes.append(f"planet file {stream_planet(ctx, nyc)}, New York City part {nyc.stat().st_size/1e6:.0f} MB")
    subprocess.run(["osmium", "tags-filter", str(nyc), *OSM_FILTERS, "-o", str(flt), "--overwrite"], check=True)
    subprocess.run(["osmium", "export", str(flt), "-f", "geojsonseq", "-o", str(gj), "--overwrite",
                    "--geometry-types=point,polygon,linestring", "-a", "type,id"], check=True)
    zl = zcta_lookup()
    seen = set()
    for line in open(gj, encoding="utf-8"):
        line = line.strip().lstrip("\x1e")
        if not line:
            continue
        ft = json.loads(line)
        t = ft.get("properties", {})
        typ, oid = t.get("@type"), t.get("@id")
        if (typ, oid) in seen:
            continue
        seen.add((typ, oid))
        try:
            c = shape(ft["geometry"]).representative_point()
            lat, lon = c.y, c.x
        except Exception:
            continue
        z, boro = zl(lat, lon)
        if not boro:
            continue
        if not (t.get("name") or t.get("live_music") or t.get("amenity") in ("music_venue", "nightclub")):
            continue
        ctx.stats["records"] = ctx.stats.get("records", 0) + 1
        hn, st = t.get("addr:housenumber"), t.get("addr:street")
        cat = ";".join(f"{k}={t[k]}" for k in ("amenity", "leisure", "shop", "theatre", "club", "music_venue", "religion", "cuisine") if t.get(k))
        ev_txt = " ".join(f"{k}={v}" for k, v in t.items() if k in ("live_music", "music", "music:genre", "theatre:genre", "amenity", "description"))
        me = []
        if t.get("live_music"):
            me.append({"kind": "osm_tag", "excerpt": f"live_music={t['live_music']}", "url": None})
        if t.get("amenity") in ("music_venue", "nightclub") or t.get("music_venue"):
            me.append({"kind": "osm_tag", "excerpt": cat, "url": None})
        if t.get("music:genre") or t.get("music"):
            me.append({"kind": "osm_tag", "excerpt": schema.clip(f"music={t.get('music')} genre={t.get('music:genre')}"), "url": None})
        osm_type = {"n": "node", "w": "way", "r": "relation"}.get(str(typ)[:1], typ)
        ctx.add(source_record_id=f"{osm_type}/{oid}", source_url=f"https://www.openstreetmap.org/{osm_type}/{oid}",
                name=t.get("name"), alt_names=[t[k] for k in ("alt_name", "old_name", "official_name", "short_name", "name:en") if t.get(k)],
                category_raw=cat, status_raw=t.get("disused") or t.get("disused:amenity"),
                address_raw=", ".join(x for x in (f"{hn} {st}" if hn and st else None, t.get("addr:city"), t.get("addr:postcode")) if x) or None,
                street=f"{hn} {st}" if hn and st else None, city=t.get("addr:city"), zip=t.get("addr:postcode") or z,
                borough=boro, lat=lat, lon=lon, phone=t.get("phone") or t.get("contact:phone"),
                email=t.get("email") or t.get("contact:email"),
                website=t.get("website") or t.get("contact:website") or t.get("url"),
                socials=[t[k] for k in ("contact:instagram", "contact:facebook", "contact:twitter", "instagram", "facebook") if t.get(k) and "/" in t[k]],
                capacity=t.get("capacity"), hours=t.get("opening_hours"), music_evidence=me,
                dj_evidence=schema.dj_evidence(ev_txt), exclusion_signals=schema.exclusion_signals(ev_txt + " " + cat),
                osm_tags={k: v for k, v in t.items() if k.split(":")[0] in ("live_music", "music", "amenity", "wheelchair", "operator", "brand", "wikidata", "wikipedia", "check_date", "start_date", "toilets")})
        if len(ctx.rows) >= 5000:
            ctx.flush()


# ---------------------------------------------------------------- Wikidata --
WD_ROOTS = "wd:Q8719053 wd:Q622425 wd:Q1060829 wd:Q153562 wd:Q187456 wd:Q24354 wd:Q18674739 wd:Q1047437"
# music venue, nightclub, concert hall, opera house, bar, theatre (building), event venue, performing arts center
WD_CLASSES = "SELECT DISTINCT ?c WHERE { VALUES ?root { %s } ?c wdt:P279* ?root . }" % WD_ROOTS
WD_ITEMS = """SELECT ?item ?itemLabel ?type ?typeLabel ?coord ?website ?capacity ?inception ?dissolved ?address ?zip ?osm ?mbid ?phone WHERE {
  SERVICE wikibase:around { ?item wdt:P625 ?coord .
    bd:serviceParam wikibase:center "Point(-73.95 40.70)"^^geo:wktLiteral . bd:serviceParam wikibase:radius "32" . }
  ?item wdt:P31 ?type . VALUES ?type { %s }
  OPTIONAL { ?item wdt:P856 ?website } OPTIONAL { ?item wdt:P1083 ?capacity } OPTIONAL { ?item wdt:P571 ?inception }
  OPTIONAL { ?item wdt:P576 ?dissolved } OPTIONAL { ?item wdt:P6375 ?address } OPTIONAL { ?item wdt:P281 ?zip }
  OPTIONAL { ?item wdt:P402 ?osm } OPTIONAL { ?item wdt:P1004 ?mbid } OPTIONAL { ?item wdt:P1329 ?phone }
  SERVICE wikibase:label { bd:serviceParam wikibase:language "en". }
}"""


def _sparql(ctx, q):
    p = ctx.get("https://query.wikidata.org/sparql", interval=3, persist=False, params={"query": q, "format": "json"},
                headers={"Accept": "application/sparql-results+json"}, timeout=180)
    if not p.ok:
        raise RuntimeError(f"wikidata -> {p.status}: {p.body[:200]}")
    return p.json()["results"]["bindings"]


@source("wikidata", "reference", url="https://query.wikidata.org/sparql",
        method="SPARQL: subclasses of music venue/nightclub/concert hall/opera/bar/theatre/event venue/PAC; items within 32 km of NYC; kept if inside NYC ZCTAs", group="B")
def wikidata(ctx: Ctx):
    classes = [b["c"]["value"].rsplit("/", 1)[-1] for b in _sparql(ctx, WD_CLASSES)]
    ctx.stats["classes"] = len(classes)
    rows = []
    for i in range(0, len(classes), 250):
        vals = " ".join(f"wd:{c}" for c in classes[i:i + 250])
        rows += _sparql(ctx, WD_ITEMS % vals)
    ctx.stats["records"] = len(rows)
    zl = zcta_lookup()
    seen = {}
    for b in rows:
        v = lambda k: b.get(k, {}).get("value")
        q = v("item").rsplit("/", 1)[-1]
        lat = lon = None
        m = re.match(r"Point\(([-\d.]+) ([-\d.]+)\)", v("coord") or "")
        if m:
            lon, lat = float(m.group(1)), float(m.group(2))
        d = seen.setdefault(q, {"types": set(), "websites": set()})
        d["types"].add(v("typeLabel"))
        if v("website"):
            d["websites"].add(v("website"))
        for k in ("itemLabel", "capacity", "inception", "dissolved", "address", "zip", "osm", "mbid", "phone"):
            if v(k) and not d.get(k):
                d[k] = v(k)
        if lat and not d.get("lat"):
            d["lat"], d["lon"] = lat, lon
    for q, d in seen.items():
        z, boro = zl(d.get("lat"), d.get("lon"))
        if not boro:
            continue
        webs = sorted(d["websites"])
        types = "; ".join(sorted(t for t in d["types"] if t))
        ctx.add(source_record_id=q, source_url=f"https://www.wikidata.org/wiki/{q}", name=d.get("itemLabel"),
                category_raw=types, status_raw=f"dissolved {d['dissolved'][:10]}" if d.get("dissolved") else None,
                address_raw=d.get("address"), street=d.get("address"), zip=d.get("zip") or z, borough=boro,
                lat=d.get("lat"), lon=d.get("lon"), phone=d.get("phone"), website=webs[0] if webs else None,
                capacity=d.get("capacity"),
                music_evidence=schema.music_evidence(types, f"https://www.wikidata.org/wiki/{q}", kind="wikidata_type"),
                exclusion_signals=schema.exclusion_signals(types),
                inception=(d.get("inception") or "")[:10] or None, dissolved=(d.get("dissolved") or "")[:10] or None,
                osm_id=d.get("osm"), musicbrainz_place=d.get("mbid"), other_websites=webs[1:] or None)


# ---------------------------------------------------------------- Wikipedia --
# en.wikipedia.org robots.txt disallows /w/api.php, so this reads /wiki/ category and article pages (allowed).
WP = "https://en.wikipedia.org/wiki/"
WP_CATS = ["Music_venues_in_New_York_City", "Music_venues_in_Manhattan", "Music_venues_in_Brooklyn",
           "Music_venues_in_Queens,_New_York", "Music_venues_in_the_Bronx", "Music_venues_in_Staten_Island",
           "Nightclubs_in_New_York_City", "Nightclubs_in_Manhattan", "Jazz_clubs_in_New_York_City", "Concert_halls_in_New_York_City",
           "Former_music_venues_in_New_York_City", "Defunct_jazz_clubs_in_New_York_City", "Defunct_nightclubs_in_New_York_City",
           "Performing_arts_centers_in_New_York_City", "Bars_in_New_York_City", "Drinking_establishments_in_Manhattan",
           "Drinking_establishments_in_Brooklyn", "Punk_rock_venues", "Cabarets_in_New_York_City", "Music_of_New_York_City"]
WP_LISTS = ["List_of_jazz_clubs", "List_of_nightclubs", "List_of_concert_halls"]


def _wp_members(ctx, cat):
    from bs4 import BeautifulSoup
    out, subs = [], []
    url = WP + "Category:" + cat
    while url:
        p = ctx.get(url, interval=2, persist=False, raise_blocked=False)
        if not p.ok:
            ctx.notes.append(f"{cat} -> {p.status}"); break
        soup = BeautifulSoup(p.body, "lxml")
        for a in soup.select("#mw-pages li a[href^='/wiki/']"):
            out.append(a["href"].split("/wiki/", 1)[1])
        for a in soup.select("#mw-subcategories a[href^='/wiki/Category:']"):
            subs.append(a["href"].split("/wiki/Category:", 1)[1])
        nxt = soup.find("a", string=re.compile(r"next page"))
        url = ("https://en.wikipedia.org" + nxt["href"]) if nxt and nxt.get("href", "").startswith("/w") and ctx.fetcher(interval=2, persist=False).allowed("https://en.wikipedia.org" + nxt["href"]) else None
    return out, subs


@source("wikipedia", "reference", url="https://en.wikipedia.org/wiki/Category:Music_venues_in_New_York_City",
        method="/wiki/ category pages (+1 level of NYC subcategories) and each article (coords, infobox website/address/capacity, Wikidata id)", group="B")
def wikipedia(ctx: Ctx):
    from bs4 import BeautifulSoup
    titles = ctx.ckpt.get("titles") or {}
    if not ctx.ckpt.get("cats_done"):
        todo = list(WP_CATS)
        done = set()
        while todo:
            c = todo.pop(0)
            if c in done:
                continue
            done.add(c)
            mem, subs = _wp_members(ctx, c)
            for t in mem:
                titles.setdefault(t, []).append(c)
            if c in WP_CATS:
                todo += [s for s in subs if re.search(r"(New_York|Manhattan|Brooklyn|Queens|Bronx|Staten|Harlem)", s)]
        ctx.ckpt.set("titles", titles); ctx.ckpt.set("cats_done", True); ctx.ckpt.save()
    ctx.stats["records"] = len(titles)
    zl = zcta_lookup()
    for t, cats in sorted(titles.items()):
        if ctx.ckpt.done(t) or t.startswith(("List_of", "Category:", "Template:")):
            continue
        if ctx.out_of_time():
            return
        p = ctx.get(WP + t, interval=2, persist=False, raise_blocked=False)
        if not p.ok:
            ctx.ckpt.mark(t); continue
        soup = BeautifulSoup(p.body, "lxml")
        lat = lon = None
        g = soup.select_one("span.geo")
        if g:
            m = re.match(r"\s*([-\d.]+)\s*;\s*([-\d.]+)", g.get_text())
            if m:
                lat, lon = float(m.group(1)), float(m.group(2))
        info = {}
        for tr in soup.select("table.infobox tr"):
            th, td = tr.find("th"), tr.find("td")
            if th and td:
                info[th.get_text(" ", strip=True).lower()] = td
        web = None
        for k in ("website", "web site", "url"):
            if k in info:
                a = info[k].find("a", href=True)
                web = a["href"] if a else None
                break
        addr = next((info[k].get_text(" ", strip=True) for k in ("address", "location") if k in info), None)
        cap = next((info[k].get_text(" ", strip=True) for k in info if k.startswith("capacity")), None)
        capn = re.search(r"([\d,]{2,7})", cap or "")
        qid = None
        wd = soup.select_one("#t-wikibase a[href]")
        if wd:
            qid = wd["href"].rsplit("/", 1)[-1]
        closed = next((info[k].get_text(" ", strip=True) for k in info if k in ("closed", "demolished", "years active")), None)
        opened = next((info[k].get_text(" ", strip=True) for k in info if k in ("opened", "built", "years active")), None)
        typ = next((info[k].get_text(" ", strip=True) for k in info if k in ("type", "genre(s)", "genre")), None)
        z, boro = zl(lat, lon)
        title = soup.select_one("h1").get_text(" ", strip=True) if soup.select_one("h1") else t.replace("_", " ")
        defunct = any(re.search(r"former|defunct", c, re.I) for c in cats) or bool(closed and re.search(r"\d{4}", closed or ""))
        ctx.add(source_record_id=qid or t, source_url=WP + t, name=title,
                category_raw="; ".join(c.replace("_", " ") for c in cats) + (f" | type: {typ}" if typ else ""),
                status_raw=("former/defunct" + (f" (closed {closed})" if closed else "")) if defunct else None,
                address_raw=schema.clip(addr, 200), street=schema.clip(addr, 120), zip=schema.zip5(addr) or z, borough=boro,
                lat=lat, lon=lon, website=web, capacity=capn.group(1).replace(",", "") if capn else None,
                music_evidence=[{"kind": "wikipedia_category", "excerpt": schema.clip("; ".join(c.replace("_", " ") for c in cats)), "url": WP + t}],
                exclusion_signals=schema.exclusion_signals(" ".join(cats) + " " + (typ or "")),
                wikidata=qid, opened=schema.clip(opened, 60), closed=schema.clip(closed, 60))
        ctx.ckpt.mark(t)
        if len(ctx.rows) >= 50:
            ctx.flush()


# ---------------------------------------------------------------- MusicBrainz --
# musicbrainz.org robots.txt disallows /ws/ for crawlers, so places come from the public JSON data dump
# (data.metabrainz.org, robots-allowed): place.tar.xz, filtered to NYC by coordinates / area / address.
MB_DUMPS = "https://data.metabrainz.org/pub/musicbrainz/data/json-dumps/"
NYC_AREA_RX = re.compile(r"\b(new york|manhattan|brooklyn|queens|bronx|staten island|harlem|williamsburg|bushwick|astoria|"
                         r"greenwich village|east village|lower east side|long island city|greenpoint|ridgewood|flushing)\b", re.I)


@source("musicbrainz", "reference", url=MB_DUMPS, method="JSON dump place.tar.xz (latest), NYC by coords/area/address", group="B")
def musicbrainz(ctx: Ctx):
    import tarfile
    p = ctx.get(MB_DUMPS + "LATEST", interval=2, persist=False)
    latest = (p.body or "").strip() if p.ok else None
    if not latest:
        idx = ctx.get(MB_DUMPS, interval=2, persist=False)
        ds = sorted(re.findall(r'href="(\d{8}-\d{6})/"', idx.body)) if idx.ok else []
        latest = ds[-1] if ds else None
    if not latest:
        raise RuntimeError("no MusicBrainz dump found")
    tmp = schema.config.DATA / "collect_tmp"
    fn = tmp / f"mb_place_{latest}.tar.xz"
    if not fn.exists():
        n = download(ctx, f"{MB_DUMPS}{latest}/place.tar.xz", fn, timeout=1800)
        ctx.notes.append(f"dump {latest} place.tar.xz {n/1e6:.1f} MB")
    zl = zcta_lookup()
    with tarfile.open(fn, "r:xz") as tf:
        for m in tf:
            if not m.isfile() or not m.name.endswith("place"):
                continue
            for line in tf.extractfile(m):
                pl = json.loads(line)
                ctx.stats["records"] = ctx.stats.get("records", 0) + 1
                co = pl.get("coordinates") or {}
                lat, lon = co.get("latitude"), co.get("longitude")
                z, boro = zl(lat, lon)
                addr = pl.get("address") or ""
                area = (pl.get("area") or {}).get("name") or ""
                if not boro:
                    if lat is not None:
                        continue  # has coordinates outside NYC
                    if not (NYC_AREA_RX.search(area) or schema.borough_from_zip(schema.zip5(addr)) or
                            re.search(r"(brooklyn|queens|bronx|staten island|new york),?\s*(ny|new york)", addr, re.I)):
                        continue
                rels = [(r.get("type"), (r.get("url") or {}).get("resource")) for r in pl.get("relations", []) if r.get("url")]
                web = next((u for t, u in rels if t == "official homepage"), None)
                socials = [u for t, u in rels if t in ("social network", "video channel", "bandcamp", "soundcloud") and u]
                life = pl.get("life-span") or {}
                mbid = pl.get("id")
                ctx.add(source_record_id=mbid, source_url=f"https://musicbrainz.org/place/{mbid}", name=pl.get("name"),
                        alt_names=[a.get("name") for a in pl.get("aliases", []) if a.get("name")] or None, category_raw=pl.get("type"),
                        status_raw=("ended " + str(life.get("end") or "")) if life.get("ended") else None,
                        address_raw=addr or None, street=addr.split(",")[0] if addr else None, zip=schema.zip5(addr) or z,
                        borough=boro, city=area or None, lat=lat, lon=lon, website=web, socials=socials,
                        music_evidence=[{"kind": "musicbrainz_place", "excerpt": f"MusicBrainz place type: {pl.get('type')}", "url": f"https://musicbrainz.org/place/{mbid}"}],
                        begin=life.get("begin"), end=life.get("end"), disambiguation=pl.get("disambiguation") or None,
                        other_links=[{"type": t, "url": u} for t, u in rels if u and u != web and u not in socials][:8] or None)
    ctx.notes.append(f"dump {latest}")


# ---------------------------------------------------------------- Foursquare OS Places --
FSQ_S3 = "https://fsq-os-places-us-east-1.s3.amazonaws.com"


@source("foursquare_os", "open_data", url="https://opensource.foursquare.com/os-places/",
        method="anonymous S3 (public bucket) parquet via DuckDB httpfs; NYC bbox + NYC ZCTAs; music-plausible categories", group="B")
def foursquare_os(ctx: Ctx):
    import duckdb
    p = ctx.get(f"{FSQ_S3}/?list-type=2&prefix=release/&delimiter=/", persist=False, raise_blocked=False)
    if not p.ok:
        ctx.status = "skipped"; ctx.notes.append(f"anonymous S3 listing -> {p.status}; skipped (no account rule)"); return
    rels = sorted(set(re.findall(r"(release/dt=[^</]+/)", p.body)))
    if not rels:
        ctx.status = "skipped"; ctx.notes.append("anonymous S3 bucket lists no releases (KeyCount 0); FSQ OS Places now needs a Hugging Face account (gated) -> skipped per no-account rule"); return
    rel = rels[-1]
    files, token = [], None
    while True:
        q = f"{FSQ_S3}/?list-type=2&prefix={rel}places/parquet/" + (f"&continuation-token={token}" if token else "")
        lp = ctx.get(q, persist=False, raise_blocked=False)
        files += re.findall(r"<Key>([^<]+\.parquet)</Key>", lp.body if lp.ok else "")
        m = re.search(r"<NextContinuationToken>([^<]+)</NextContinuationToken>", lp.body if lp.ok else "")
        if not m:
            break
        token = m.group(1)
    ctx.notes.append(f"release {rel}: {len(files)} parquet files")
    if not files:
        ctx.status = "skipped"; return
    w, s_, e, n = NYC_BBOX
    con = duckdb.connect()
    con.execute("INSTALL httpfs; LOAD httpfs;")
    urls = [f"{FSQ_S3}/{k}" for k in files]
    zl = zcta_lookup()
    kept = 0
    for i, u in enumerate(urls):
        if ctx.ckpt.done(u):
            continue
        if ctx.out_of_time():
            return
        df = con.execute(f"""SELECT * FROM read_parquet('{u}')
                             WHERE latitude BETWEEN {s_} AND {n} AND longitude BETWEEN {w} AND {e}""").df()
        ctx.stats["records"] = ctx.stats.get("records", 0) + len(df)
        for r in df.to_dict("records"):
            labels = r.get("fsq_category_labels")
            labels = [str(x) for x in list(labels)] if labels is not None and not isinstance(labels, (str, float)) else []
            txt = " | ".join(labels)
            if not OVERTURE_KEEP.search(txt.replace(" ", "_").lower()):
                continue
            z, boro = zl(r.get("latitude"), r.get("longitude"))
            if not boro:
                continue
            soc = []
            if r.get("instagram"):
                soc.append(f"https://instagram.com/{r['instagram']}")
            if r.get("twitter"):
                soc.append(f"https://x.com/{r['twitter']}")
            if r.get("facebook_id"):
                soc.append(f"https://facebook.com/{r['facebook_id']}")
            dc = r.get("date_closed")
            ctx.add(source_record_id=r.get("fsq_place_id"), source_url=r.get("placemaker_url") or f"https://foursquare.com/v/{r.get('fsq_place_id')}",
                    name=r.get("name"), category_raw=txt, status_raw=f"closed {dc}" if isinstance(dc, str) and dc else None,
                    address_raw=", ".join(str(x) for x in (r.get("address"), r.get("locality"), r.get("region"), r.get("postcode")) if isinstance(x, str) and x),
                    street=r.get("address"), city=r.get("locality"), zip=r.get("postcode") or z, borough=boro,
                    lat=r.get("latitude"), lon=r.get("longitude"), phone=r.get("tel"), email=r.get("email"),
                    website=r.get("website"), socials=soc,
                    music_evidence=schema.music_evidence(txt, None, kind="category"),
                    exclusion_signals=schema.exclusion_signals(txt),
                    date_created=str(r.get("date_created") or "") or None, date_refreshed=str(r.get("date_refreshed") or "") or None)
            kept += 1
        ctx.ckpt.mark(u)
        ctx.flush()
    ctx.stats["kept"] = kept
