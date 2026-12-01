-- Music Map pilot schema. DuckDB now; written to port to Postgres/PostGIS unchanged
-- except: add `geom geometry(Point,4326)` columns generated from lat/lon, and
-- swap TEXT[] / JSON as-is (both are native in Postgres).

CREATE TABLE IF NOT EXISTS venues (
  venue_id      TEXT PRIMARY KEY,          -- permanent ID, e.g. 'v_7f3a9c21' (never reused)
  name          TEXT NOT NULL,
  aliases       TEXT[],                    -- DBA / legal / source spellings
  address       TEXT,
  zcta          TEXT,
  bin           TEXT,                      -- NYC Building Identification Number
  bbl           TEXT,                      -- Borough-Block-Lot
  lat           DOUBLE PRECISION,
  lon           DOUBLE PRECISION,
  website       TEXT,
  phone         TEXT,                      -- E.164 (+1XXXXXXXXXX)
  email         TEXT,
  socials       JSON,                      -- {"instagram": "https://...", ...} URLs only
  is_active     BOOLEAN DEFAULT TRUE,
  created_at    TIMESTAMPTZ,
  updated_at    TIMESTAMPTZ
);

CREATE TABLE IF NOT EXISTS rooms (            -- multi-room venues: venue -> rooms
  room_id       TEXT PRIMARY KEY,           -- e.g. 'v_7f3a9c21_r1'
  venue_id      TEXT NOT NULL REFERENCES venues(venue_id),
  name          TEXT NOT NULL,              -- 'Main Stage', 'Room 2', 'Studio'
  is_default    BOOLEAN DEFAULT FALSE,
  source_note   TEXT
);

CREATE TABLE IF NOT EXISTS venue_source_ids (  -- crosswalk: every source record -> venue
  source        TEXT NOT NULL,              -- 'songkick','dice','osm','overture','nysla','dohmh',...
  source_id     TEXT NOT NULL,
  venue_id      TEXT REFERENCES venues(venue_id),
  room_id       TEXT REFERENCES rooms(room_id),
  match_method  TEXT,                       -- 'bin+name','phone','domain','splink','manual','llm'
  confidence    DOUBLE PRECISION,           -- 0..1
  matched_at    TIMESTAMPTZ,
  PRIMARY KEY (source, source_id)
);

CREATE TABLE IF NOT EXISTS artists (
  artist_id     TEXT PRIMARY KEY,           -- 'a_...'
  name          TEXT NOT NULL,
  name_norm     TEXT,
  mbid          TEXT,                       -- MusicBrainz ID
  website       TEXT,
  socials       JSON,
  mb_score      INTEGER
);

CREATE TABLE IF NOT EXISTS events (           -- one row per resolved (deduplicated) show
  event_id      TEXT PRIMARY KEY,
  venue_id      TEXT NOT NULL REFERENCES venues(venue_id),
  room_id       TEXT REFERENCES rooms(room_id),
  event_day     DATE NOT NULL,              -- 06:00-06:00 America/New_York
  title         TEXT,
  doors_at      TIMESTAMPTZ,
  starts_at     TIMESTAMPTZ,
  ends_at       TIMESTAMPTZ,
  status        TEXT,                       -- scheduled|cancelled|postponed|...
  price_min     DOUBLE PRECISION,
  price_max     DOUBLE PRECISION,
  price_advance DOUBLE PRECISION,
  price_door    DOUBLE PRECISION,
  is_free       BOOLEAN,
  ticket_url    TEXT,
  age_restriction TEXT,
  description_excerpt TEXT,                 -- <= 200 chars; we link to source for more
  source_url    TEXT,                       -- winning source for the event
  field_sources JSON,                       -- {"starts_at": "venue_site", "price_min": "dice", ...}
  is_recurring  BOOLEAN DEFAULT FALSE,
  updated_at    TIMESTAMPTZ
);

CREATE TABLE IF NOT EXISTS event_artists (
  event_id      TEXT REFERENCES events(event_id),
  artist_id     TEXT REFERENCES artists(artist_id),
  billing_order INTEGER,
  PRIMARY KEY (event_id, artist_id)
);

CREATE TABLE IF NOT EXISTS event_source_records (  -- every source's raw version, kept
  record_id     TEXT PRIMARY KEY,
  event_id      TEXT REFERENCES events(event_id),
  source        TEXT,                       -- 'venue_site','band_site','dice','songkick',...
  source_tier   INTEGER,                    -- 1 venue site, 2 band site, 3 listing/ticketing
  parser        TEXT,                       -- 'jsonld','nextjs','dice_widget','custom:<venue>'
  source_url    TEXT,
  fetched_at    TIMESTAMPTZ,
  payload       JSON                        -- the parsed record as extracted (facts + short excerpt)
);

CREATE TABLE IF NOT EXISTS venue_health (
  venue_id      TEXT,
  checked_at    TIMESTAMPTZ,
  upcoming_events INTEGER,
  parser_ok     BOOLEAN,
  flag          TEXT,                       -- 'zero_upcoming','parser_failed','dropped_to_zero'
  detail        TEXT
);

CREATE TABLE IF NOT EXISTS walk_times (       -- H3 res-9 cell -> venue, <= 30 min
  h3            TEXT,
  venue_id      TEXT,
  minutes       SMALLINT,
  PRIMARY KEY (h3, venue_id)
);
