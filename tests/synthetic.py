"""Synthetic fixture that mimics the real file shapes, for offline tests of matching -> export."""
from __future__ import annotations

import json

import pandas as pd

G = lambda label, hn, st, z, b, lat, lon: dict(g_label=label, g_housenumber=hn, g_street=st, g_zip=z, bin=b,
                                              bbl="10041" + b[-5:], g_lat=lat, g_lon=lon, zcta=z,
                                              g_confidence=1, g_match_type="exact", g_layer="address")
MERC = G("217 East Houston Street, Manhattan, New York, NY, USA", "217", "EAST HOUSTON STREET", "10002", "1005521", 40.7222, -73.9867)
BOWB = G("6 Delancey Street, Manhattan, NY", "6", "DELANCEY STREET", "10002", "1005999", 40.7206, -73.9934)
ROCK = G("196 Allen Street, Manhattan, NY", "196", "ALLEN STREET", "10002", "1005700", 40.7224, -73.9894)
PIAN = G("158 Ludlow Street, Manhattan, NY", "158", "LUDLOW STREET", "10002", "1005601", 40.7211, -73.9877)


def write(data_dir):
    from musicmap import config
    leads = [
        dict(source="songkick", source_venue_id="https://sk/venues/1-mercury-lounge", name="Mercury Lounge",
             address="217 E Houston St, New York, NY 10002", **MERC),
        dict(source="dice", source_venue_id="https://dice.fm/venue/mercury-lounge-x", name="Mercury Lounge",
             address="217 East Houston Street, New York", **MERC),
        dict(source="eventbrite", source_venue_id="eb:mercury", name="The Mercury Lounge NYC",
             address="217 E. Houston", **MERC),
        dict(source="songkick", source_venue_id="https://sk/venues/2-bowery-ballroom", name="Bowery Ballroom",
             address="6 Delancey St", **BOWB),
        dict(source="donyc", source_venue_id="https://donyc.com/venues/rockwood-stage-2", name="Rockwood Music Hall Stage 2",
             address="196 Allen St", **ROCK),
        dict(source="donyc", source_venue_id="https://donyc.com/venues/rockwood-stage-3", name="Rockwood Music Hall Stage 3",
             address="196 Allen St", **ROCK),
        dict(source="songkick", source_venue_id="https://sk/venues/3-pianos", name="Pianos", address="158 Ludlow St", **PIAN),
    ]
    L = pd.DataFrame(leads)
    for c in ["street", "postal_code", "lat", "lon", "source_venue_url", "website", "phone", "event_url"]:
        L[c] = None
    L["source_venue_url"] = L["source_venue_id"]
    (config.LEADS).mkdir(parents=True, exist_ok=True)
    L.to_parquet(config.LEADS / "leads_geocoded.parquet", index=False)
    O = pd.DataFrame([dict(osm_id="node/1", name="Mercury Lounge", alt_name=None, amenity="bar", leisure=None, tourism=None,
                           housenumber="217", street="East Houston Street", postcode="10002", phone="+1 212-260-4700",
                           website="https://www.mercuryloungenyc.com", live_music="yes", lat=40.7222, lon=-73.9867,
                           address="217 East Houston Street", **MERC),
                      dict(osm_id="node/2", name="Pianos", alt_name=None, amenity="bar", leisure=None, tourism=None,
                           housenumber="158", street="Ludlow Street", postcode="10002", phone="(212) 505-3733",
                           website="pianosnyc.com", live_music="yes", lat=40.7211, lon=-73.9877, address="158 Ludlow Street", **PIAN)])
    O.to_parquet(config.REF / "osm_geocoded.parquet", index=False)
    V = pd.DataFrame([dict(overture_id="ov1", name="Bowery Ballroom", category="music_venue", street="6 Delancey St",
                           postcode="10002", website="http://boweryballroom.com/", phone="+12122607500",
                           socials=["https://www.instagram.com/boweryballroom"], confidence=0.9,
                           lat=40.7206, lon=-73.9934, **BOWB)])
    V.to_parquet(config.REF / "overture_geocoded.parquet", index=False)
    S = pd.DataFrame([dict(serial_number="123", premise_name="MERCURY EAST INC", dba="MERCURY LOUNGE", zip5="10002",
                           address="217 E HOUSTON ST", license_class_description="ON PREMISES LIQUOR", **MERC),
                      dict(serial_number="999", premise_name="RANDOM CORP", dba="JOES PIZZA", zip5="10002",
                           address="217 E HOUSTON ST", license_class_description="RESTAURANT WINE", **MERC)])
    S.to_parquet(config.REF / "sla_geocoded.parquet", index=False)
    D = pd.DataFrame([dict(camis="555", dba="PIANOS", building="158", street="LUDLOW STREET", zipcode="10002",
                           phone="2125053733", cuisine_description="American", latitude="40.7211", longitude="-73.9877",
                           bin="1005601", bbl="1004100001", lat=40.7211, lon=-73.9877, zcta="10002")])
    D.to_parquet(config.REF / "dohmh_geocoded.parquet", index=False)
