"""B. Open place data and references: Overture, OSM/Overpass, Wikidata, Wikipedia, MusicBrainz, Foursquare OS."""
from __future__ import annotations

import json
import re
import subprocess
import sys
import time

from . import schema
from .geo import zcta_lookup
from .registry import source
from .util import Ctx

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
        alt = list(r.cat_alt) if r.cat_alt is not None and not isinstance(r.cat_alt, float) else []
        for k in ("alternates", "alternate", "hierarchy"):
            v = tx.get(k)
            if v is not None and not isinstance(v, (str, float)):
                alt += [str(x) for x in list(v) if x is not None and str(x) not in cats]
        alt = list(dict.fromkeys(alt))
        txt = " ".join(cats + [str(a) for a in alt])
        if not OVERTURE_KEEP.search(txt):
            continue
        z, boro = zl(r.lat, r.lon)
        if not boro:
            continue  # outside NYC (bbox includes NJ / Nassau)
        ad = (list(r.addresses) or [None])[0] if r.addresses is not None and not isinstance(r.addresses, float) else None
        ad = ad or {}
        socials = list(r.socials) if r.socials is not None and not isinstance(r.socials, float) else []
        webs = list(r.websites) if r.websites is not None and not isinstance(r.websites, float) else []
        phones = list(r.phones) if r.phones is not None and not isinstance(r.phones, float) else []
        emails = list(r.emails) if r.emails is not None and not isinstance(r.emails, float) else []
        srcs = list(r.sources) if r.sources is not None and not isinstance(r.sources, float) else []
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


# ---------------------------------------------------------------- OSM / Overpass --
OVERPASS = ["https://overpass-api.de/api/interpreter", "https://overpass.kumi.systems/api/interpreter",
            "https://maps.mail.ru/osm/tools/overpass/api/interpreter"]
OSM_Q = """[out:json][timeout:300];
(
  nwr["amenity"~"^(music_venue|nightclub|bar|pub|theatre|arts_centre|events_venue|community_centre|biergarten|stripclub|social_centre|social_facility|concert_hall|place_of_worship|library|cafe)$"]({b});
  nwr["live_music"]({b});
  nwr["leisure"~"^(bandstand|dance|hackerspace)$"]({b});
  nwr["shop"~"^(music|musical_instrument|records)$"]({b});
  nwr["theatre"]({b});
  nwr["club"]({b});
  nwr["music_venue"]({b});
  nwr["amenity"="stage"]({b});
);
out center tags;"""


@source("osm", "open_data", url="https://overpass-api.de/", method="Overpass QL, NYC bbox split in 6 tiles", group="B")
def osm(ctx: Ctx):
    w, s, e, n = NYC_BBOX
    xs = [w, (w + e) / 2, e]
    ys = [s, s + (n - s) / 3, s + 2 * (n - s) / 3, n]
    zl = zcta_lookup()
    for i in range(2):
        for j in range(3):
            tile = f"{i}{j}"
            if ctx.ckpt.done(tile):
                continue
            b = f"{ys[j]},{xs[i]},{ys[j + 1]},{xs[i + 1]}"
            q = OSM_Q.format(b=b)
            els = None
            for ep in OVERPASS:
                p = ctx.get(ep, interval=5, persist=False, params={"data": q}, check_robots=False, raise_blocked=False)
                if p.ok:
                    try:
                        els = p.json()["elements"]; break
                    except (ValueError, KeyError):
                        pass
                ctx.notes.append(f"overpass {ep.split('/')[2]} tile {tile} -> {p.status}")
                time.sleep(20)
            if els is None:
                ctx.status = "partial"; continue
            for el in els:
                t = el.get("tags", {})
                lat = el.get("lat") or el.get("center", {}).get("lat")
                lon = el.get("lon") or el.get("center", {}).get("lon")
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
                ctx.add(source_record_id=f"{el['type']}/{el['id']}", source_url=f"https://www.openstreetmap.org/{el['type']}/{el['id']}",
                        name=t.get("name"), alt_names=[t[k] for k in ("alt_name", "old_name", "official_name", "short_name", "name:en") if t.get(k)],
                        category_raw=cat, status_raw=t.get("disused") or t.get("opening_hours:covid19"),
                        address_raw=", ".join(x for x in (f"{hn} {st}" if hn and st else None, t.get("addr:city"), t.get("addr:postcode")) if x) or None,
                        street=f"{hn} {st}" if hn and st else None, city=t.get("addr:city"), zip=t.get("addr:postcode") or z,
                        borough=boro, lat=lat, lon=lon, phone=t.get("phone") or t.get("contact:phone"),
                        email=t.get("email") or t.get("contact:email"),
                        website=t.get("website") or t.get("contact:website") or t.get("url"),
                        socials=[t[k] for k in ("contact:instagram", "contact:facebook", "contact:twitter", "instagram", "facebook") if t.get(k) and "/" in t[k]],
                        capacity=t.get("capacity"), hours=t.get("opening_hours"), music_evidence=me,
                        dj_evidence=schema.dj_evidence(ev_txt), exclusion_signals=schema.exclusion_signals(ev_txt + " " + cat),
                        osm_tags={k: v for k, v in t.items() if k.split(":")[0] in ("live_music", "music", "amenity", "wheelchair", "operator", "brand", "wikidata", "wikipedia", "check_date", "start_date", "toilets")})
            ctx.ckpt.mark(tile)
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
                headers={"Accept": "application/sparql-results+json"}, check_robots=False)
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
WP_API = "https://en.wikipedia.org/w/api.php"
WP_CATS = ["Category:Music venues in New York City", "Category:Music venues in Manhattan", "Category:Music venues in Brooklyn",
           "Category:Music venues in Queens, New York", "Category:Music venues in the Bronx", "Category:Music venues in Staten Island",
           "Category:Nightclubs in New York City", "Category:Jazz clubs in New York City", "Category:Concert halls in New York City",
           "Category:Nightclubs in Manhattan", "Category:Punk rock venues", "Category:Former music venues in New York City",
           "Category:Theatres in New York City", "Category:Performing arts centers in New York City",
           "Category:Defunct jazz clubs in New York City", "Category:Defunct nightclubs in New York City",
           "Category:Bars in New York City", "Category:Drinking establishments in Manhattan", "Category:Cabarets in New York City"]


@source("wikipedia", "reference", url="https://en.wikipedia.org/wiki/List_of_music_venues_in_New_York_City",
        method="MediaWiki API: list page links + venue categories (+coords, wikidata ids, external links)", group="B")
def wikipedia(ctx: Ctx):
    titles = {}
    p = ctx.get(WP_API, interval=1, persist=False, check_robots=False,
                params={"action": "parse", "page": "List of music venues in New York City", "prop": "text|links", "format": "json", "formatversion": 2})
    if p.ok:
        from bs4 import BeautifulSoup
        html = p.json().get("parse", {}).get("text", "")
        soup = BeautifulSoup(html, "lxml")
        section = None
        for el in soup.find_all(["h2", "h3", "h4", "li", "tr"]):
            if el.name in ("h2", "h3", "h4"):
                section = el.get_text(" ", strip=True).replace("[edit]", "")
                continue
            a = el.find("a", href=re.compile(r"^/wiki/[^:]+$"))
            label = el.get_text(" ", strip=True)
            if a:
                t = a.get("title")
                titles.setdefault(t, {"from": "list", "section": section, "label": schema.clip(label, 160)})
            elif label and el.name == "li" and len(label) < 120:
                titles.setdefault(f"__nolink__{label}", {"from": "list", "section": section, "label": label})
    for cat in WP_CATS:
        cont = None
        while True:
            params = {"action": "query", "list": "categorymembers", "cmtitle": cat, "cmlimit": 500, "format": "json", "cmtype": "page"}
            if cont:
                params["cmcontinue"] = cont
            p = ctx.get(WP_API, interval=1, persist=False, check_robots=False, params=params)
            if not p.ok:
                break
            j = p.json()
            for m in j.get("query", {}).get("categorymembers", []):
                titles.setdefault(m["title"], {"from": cat, "section": None, "label": None})
                titles[m["title"]].setdefault("cats", []).append(cat.replace("Category:", ""))
            cont = j.get("continue", {}).get("cmcontinue")
            if not cont:
                break
    ctx.stats["records"] = len(titles)
    real = [t for t in titles if not t.startswith("__nolink__") and not t.startswith("List of")]
    zl = zcta_lookup()
    for i in range(0, len(real), 40):
        chunk = real[i:i + 40]
        p = ctx.get(WP_API, interval=1, persist=False, check_robots=False,
                    params={"action": "query", "titles": "|".join(chunk), "prop": "coordinates|pageprops|extlinks|info",
                            "inprop": "url", "ellimit": 500, "format": "json", "formatversion": 2, "redirects": 1})
        pages = p.json().get("query", {}).get("pages", []) if p.ok else []
        redirects = {r["to"]: r["from"] for r in (p.json().get("query", {}).get("redirects", []) if p.ok else [])}
        for pg in pages:
            t = pg.get("title")
            meta = titles.get(t) or titles.get(redirects.get(t, ""), {}) or {}
            co = (pg.get("coordinates") or [{}])[0]
            z, boro = zl(co.get("lat"), co.get("lon"))
            links = [l.get("url") for l in pg.get("extlinks", []) if l.get("url")]
            official = [l for l in links if not re.search(r"(wikipedia|wikimedia|archive\.org|nytimes|google|doi\.org|jstor|newspapers|villagevoice|timeout|bbc|billboard|rollingstone|pitchfork|loc\.gov|nyc\.gov/html/lpc)", l)]
            cats = meta.get("cats") or []
            ctx.add(source_record_id=pg.get("pageprops", {}).get("wikibase_item") or t, source_url=pg.get("fullurl"),
                    name=t, category_raw="; ".join(cats) or f"list section: {meta.get('section')}",
                    status_raw="former/defunct" if any(re.search(r"former|defunct", c, re.I) for c in cats) else None,
                    lat=co.get("lat"), lon=co.get("lon"), zip=z, borough=boro,
                    socials=[l for l in links if schema.SOCIAL_RX.search(l)][:5],
                    music_evidence=[{"kind": "wikipedia", "excerpt": schema.clip(meta.get("label") or "; ".join(cats)), "url": pg.get("fullurl")}],
                    exclusion_signals=schema.exclusion_signals("; ".join(cats)),
                    wikidata=pg.get("pageprops", {}).get("wikibase_item"), list_section=meta.get("section"),
                    candidate_websites=official[:5] or None)
    for t, meta in titles.items():
        if t.startswith("__nolink__"):
            ctx.add(source_record_id=t, source_url="https://en.wikipedia.org/wiki/List_of_music_venues_in_New_York_City",
                    name=t.replace("__nolink__", ""), category_raw=f"list section: {meta.get('section')}",
                    music_evidence=[{"kind": "wikipedia", "excerpt": meta.get("label"), "url": None}])


# ---------------------------------------------------------------- MusicBrainz --
MB = "https://musicbrainz.org/ws/2"
MB_AREAS = ["New York", "Manhattan", "Brooklyn", "Queens", "The Bronx", "Bronx", "Staten Island", "Harlem",
            "Williamsburg", "Greenwich Village", "Long Island City", "Astoria", "Bushwick", "East Village", "Lower East Side"]


@source("musicbrainz", "reference", url="https://musicbrainz.org/doc/MusicBrainz_API",
        method="place search by NYC areas (1 req/s), then lookup with url-rels", group="B")
def musicbrainz(ctx: Ctx):
    found = ctx.ckpt.get("found") or {}
    if not ctx.ckpt.get("search_done"):
        for area in MB_AREAS:
            off = 0
            while True:
                p = ctx.get(f"{MB}/place", interval=1.1, persist=False, check_robots=False,
                            params={"query": f'area:"{area}"', "limit": 100, "offset": off, "fmt": "json"})
                if not p.ok:
                    ctx.notes.append(f"search {area} -> {p.status}"); break
                j = p.json()
                for pl in j.get("places", []):
                    found.setdefault(pl["id"], pl)
                off += 100
                if off >= j.get("count", 0) or off > 5000:
                    break
        ctx.ckpt.set("found", found); ctx.ckpt.set("search_done", True); ctx.ckpt.save()
    zl = zcta_lookup()
    ctx.stats["records"] = len(found)
    for mbid, pl in found.items():
        if ctx.ckpt.done(mbid):
            continue
        if ctx.out_of_time():
            return
        co = pl.get("coordinates") or {}
        lat, lon = co.get("latitude"), co.get("longitude")
        z, boro = zl(lat, lon)
        addr = pl.get("address")
        if not boro and not (addr and schema.is_nyc(None, schema.zip5(addr))):
            if not re.search(r"new york|brooklyn|queens|bronx|staten island|manhattan", (addr or "") + " " + str((pl.get("area") or {}).get("name")), re.I):
                ctx.ckpt.mark(mbid); continue
        rels = []
        p = ctx.get(f"{MB}/place/{mbid}", interval=1.1, persist=False, check_robots=False, params={"inc": "url-rels+aliases", "fmt": "json"})
        if p.ok:
            d = p.json()
            rels = [(r.get("type"), (r.get("url") or {}).get("resource")) for r in d.get("relations", [])]
            pl["aliases"] = [a.get("name") for a in d.get("aliases", [])]
        web = next((u for t, u in rels if t in ("official homepage",)), None)
        socials = [u for t, u in rels if t in ("social network", "video channel", "bandcamp", "soundcloud") and u]
        life = pl.get("life-span") or {}
        ctx.add(source_record_id=mbid, source_url=f"https://musicbrainz.org/place/{mbid}", name=pl.get("name"),
                alt_names=pl.get("aliases") or None, category_raw=pl.get("type"),
                status_raw=("ended " + str(life.get("end") or "")) if life.get("ended") else None,
                address_raw=addr, street=(addr or "").split(",")[0] or None, zip=schema.zip5(addr) or z, borough=boro,
                city=(pl.get("area") or {}).get("name"), lat=lat, lon=lon, website=web, socials=socials,
                music_evidence=[{"kind": "musicbrainz_place", "excerpt": f"MusicBrainz place type: {pl.get('type')}", "url": f"https://musicbrainz.org/place/{mbid}"}],
                begin=life.get("begin"), end=life.get("end"),
                other_links=[{"type": t, "url": u} for t, u in rels if u and u != web and u not in socials][:8] or None)
        ctx.ckpt.mark(mbid)
        if len(ctx.rows) >= 100:
            ctx.flush()


# ---------------------------------------------------------------- Foursquare OS Places --
FSQ_S3 = "https://fsq-os-places-us-east-1.s3.amazonaws.com"


@source("foursquare_os", "open_data", url="https://opensource.foursquare.com/os-places/",
        method="anonymous S3 (public bucket) parquet via DuckDB httpfs; NYC bbox + NYC ZCTAs; music-plausible categories", group="B")
def foursquare_os(ctx: Ctx):
    import duckdb
    p = ctx.get(f"{FSQ_S3}/?list-type=2&prefix=release/&delimiter=/", persist=False, check_robots=False, raise_blocked=False)
    if not p.ok:
        ctx.status = "skipped"; ctx.notes.append(f"anonymous S3 listing -> {p.status}; skipped (no account rule)"); return
    rels = sorted(re.findall(r"<Prefix>(release/dt=[^<]+/)</Prefix>", p.body))
    if not rels:
        ctx.status = "skipped"; ctx.notes.append("no releases listed"); return
    rel = rels[-1]
    files, token = [], None
    while True:
        q = f"{FSQ_S3}/?list-type=2&prefix={rel}places/parquet/" + (f"&continuation-token={token}" if token else "")
        lp = ctx.get(q, persist=False, check_robots=False, raise_blocked=False)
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
