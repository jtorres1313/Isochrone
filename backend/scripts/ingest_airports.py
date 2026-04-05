"""Ingest FAA commercial airport data into the pois table.

Downloads the FAA airport CSV directly and loads commercial service airports
(airport_use = 'PU' and type = 'AIRPORT' with scheduled service).

Usage:
    python scripts/ingest_airports.py

Requires DATABASE_URL env var or a .env file in the backend directory.
"""

import csv
import io
import sys
from pathlib import Path

import httpx
from sqlalchemy import text

# Allow running from project root
sys.path.insert(0, str(Path(__file__).parent.parent))

from app.db.session import SessionLocal, engine
from app.db.base import Base
import app.models.poi  # noqa: F401 — registers POI model with Base metadata

# OurAirports data — public domain, includes 'type' field (large_airport / medium_airport)
FAA_CSV_URL = "https://davidmegginson.github.io/ourairports-data/airports.csv"

# Fallback: a curated list of major US commercial airports if the download fails
FALLBACK_AIRPORTS = [
    ("Hartsfield-Jackson Atlanta International", 33.6407, -84.4277),
    ("O'Hare International", 41.9742, -87.9073),
    ("Dallas/Fort Worth International", 32.8998, -97.0403),
    ("Denver International", 39.8561, -104.6737),
    ("Los Angeles International", 33.9425, -118.4081),
    ("John F. Kennedy International", 40.6413, -73.7781),
    ("San Francisco International", 37.6213, -122.379),
    ("Seattle-Tacoma International", 47.4502, -122.3088),
    ("Miami International", 25.7959, -80.287),
    ("Phoenix Sky Harbor International", 33.4373, -112.0078),
    ("George Bush Intercontinental", 29.9902, -95.3368),
    ("Minneapolis-Saint Paul International", 44.8848, -93.2223),
    ("Detroit Metropolitan Wayne County", 42.2162, -83.3554),
    ("Boston Logan International", 42.3656, -71.0096),
    ("Orlando International", 28.4294, -81.309),
    ("Las Vegas Harry Reid International", 36.084, -115.1537),
    ("Charlotte Douglas International", 35.2144, -80.9473),
    ("Newark Liberty International", 40.6895, -74.1745),
    ("Philadelphia International", 39.8721, -75.2407),
    ("Salt Lake City International", 40.7884, -111.9778),
    ("Washington Dulles International", 38.9531, -77.4565),
    ("Ronald Reagan Washington National", 38.852, -77.0377),
    ("Portland International", 45.5887, -122.5975),
    ("Nashville International", 36.1263, -86.6774),
    ("Austin-Bergstrom International", 30.1975, -97.6664),
    ("San Diego International", 32.7338, -117.1933),
    ("Tampa International", 27.9755, -82.5332),
    ("Kansas City International", 39.2976, -94.7139),
    ("Cleveland Hopkins International", 41.4117, -81.8498),
    ("Raleigh-Durham International", 35.8777, -78.7875),
    ("Indianapolis International", 39.7173, -86.2944),
    ("Pittsburgh International", 40.4915, -80.2329),
    ("San Antonio International", 29.5337, -98.4698),
    ("St. Louis Lambert International", 38.7487, -90.37),
    ("Sacramento International", 38.6954, -121.5908),
    ("Cincinnati/Northern Kentucky International", 39.0488, -84.6678),
    ("Fort Lauderdale-Hollywood International", 26.0726, -80.1527),
    ("San Jose International", 37.3626, -121.9290),
    ("Milwaukee Mitchell International", 42.9472, -87.8966),
    ("Albuquerque International Sunport", 35.0402, -106.6090),
    ("Tucson International", 32.1161, -110.9410),
    ("El Paso International", 31.8072, -106.3779),
    ("Omaha Eppley Airfield", 41.3032, -95.8941),
    ("Richmond International", 37.5052, -77.3197),
    ("Jacksonville International", 30.4941, -81.6879),
    ("Memphis International", 35.0424, -89.9767),
    ("Boise Airport", 43.5644, -116.2228),
    ("Spokane International", 47.6199, -117.5338),
    ("Colorado Springs Airport", 38.8059, -104.7008),
    ("Des Moines International", 41.534, -93.663),
    ("Anchorage Ted Stevens International", 61.1744, -149.9961),
    ("Honolulu Daniel K. Inouye International", 21.3245, -157.9251),
]


def ingest_from_fallback(db):
    """Insert hardcoded major US airports."""
    print(f"Loading {len(FALLBACK_AIRPORTS)} major US airports from fallback list...")
    for name, lat, lng in FALLBACK_AIRPORTS:
        db.execute(
            text("""
                INSERT INTO pois (name, category, geog, source)
                VALUES (:name, 'airport', ST_SetSRID(ST_MakePoint(:lng, :lat), 4326)::geography, 'faa_fallback')
                ON CONFLICT DO NOTHING
            """),
            {"name": name, "lat": lat, "lng": lng},
        )
    db.commit()
    print("Done.")


def ingest_from_csv(db):
    """Download and parse the airports CSV, load US commercial airports."""
    print(f"Downloading airport data from {FAA_CSV_URL}...")
    try:
        response = httpx.get(FAA_CSV_URL, timeout=30)
        response.raise_for_status()
    except Exception as e:
        print(f"Download failed: {e}. Falling back to hardcoded list.")
        ingest_from_fallback(db)
        return

    reader = csv.DictReader(io.StringIO(response.text))
    count = 0
    for row in reader:
        # OurAirports columns: iso_country, iata_code, type, latitude_deg, longitude_deg
        if row.get("iso_country") != "US":
            continue
        if not row.get("iata_code", "").strip():
            continue
        if row.get("type") not in ("large_airport", "medium_airport"):
            continue

        lat = float(row["latitude_deg"])
        lng = float(row["longitude_deg"])
        name = row["name"]

        db.execute(
            text("""
                INSERT INTO pois (name, category, geog, metadata, source)
                VALUES (
                    :name, 'airport',
                    ST_SetSRID(ST_MakePoint(:lng, :lat), 4326)::geography,
                    :meta,
                    'airportsdata'
                )
                ON CONFLICT DO NOTHING
            """),
            {
                "name": name,
                "lat": lat,
                "lng": lng,
                "meta": f'{{"iata": "{row.get("iata_code", "")}", "type": "{row.get("type", "")}"}}'
            },
        )
        count += 1

    db.commit()
    print(f"Loaded {count} US commercial airports.")


def main():
    Base.metadata.create_all(bind=engine)

    # Create spatial index if it doesn't exist
    with engine.connect() as conn:
        conn.execute(text("""
            CREATE INDEX IF NOT EXISTS idx_pois_geog ON pois USING GIST(geog)
        """))
        conn.execute(text("""
            CREATE INDEX IF NOT EXISTS idx_pois_category ON pois(category)
        """))
        conn.commit()

    with SessionLocal() as db:
        # Check if already loaded
        count = db.execute(
            text("SELECT COUNT(*) FROM pois WHERE category = 'airport'")
        ).scalar()
        if count > 0:
            print(f"Airports already loaded ({count} records). Use --force to reload.")
            if "--force" not in sys.argv:
                return
            db.execute(text("DELETE FROM pois WHERE category = 'airport'"))
            db.commit()

        ingest_from_csv(db)


if __name__ == "__main__":
    main()
