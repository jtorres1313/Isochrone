"""Ingest US mountain peaks from USGS Geographic Names Information System (GNIS).

Downloads the GNIS national file and filters for Summit features in the US.
Stores elevation (feet) as numeric_value.

Usage:
    python scripts/ingest_peaks.py [--force] [--min-elev FEET]

Default: loads peaks >= 3000 ft elevation (~30K summits).
Use --min-elev 0 to load all ~100K summits.
"""

import csv
import io
import sys
import zipfile
from pathlib import Path

import httpx
from sqlalchemy import text

sys.path.insert(0, str(Path(__file__).parent.parent))

from app.db.session import SessionLocal, engine
from app.db.base import Base
import app.models.poi  # noqa: F401

# GNIS national file — tab-delimited, public domain
# Note: USGS GNIS URLs change frequently. If this 404s, visit:
# https://www.usgs.gov/tools/geographic-names-information-system-gnis
# and look for "Download Domestic Names" to get the current URL.
GNIS_URL = "https://prd-tnm.s3.amazonaws.com/StagedProducts/GeographicNames/DomesticNames/DomesticNames_National.zip"


def main():
    min_elev = 3000
    for i, arg in enumerate(sys.argv):
        if arg == "--min-elev" and i + 1 < len(sys.argv):
            min_elev = int(sys.argv[i + 1])

    Base.metadata.create_all(bind=engine)

    with SessionLocal() as db:
        count = db.execute(text("SELECT COUNT(*) FROM pois WHERE category = 'peak'")).scalar()
        if count > 0:
            print(f"Peaks already loaded ({count} records). Use --force to reload.")
            if "--force" not in sys.argv:
                return
            db.execute(text("DELETE FROM pois WHERE category = 'peak'"))
            db.commit()

        print(f"Downloading GNIS national file from {GNIS_URL}...")
        print("(This is a large file ~150MB, please wait...)")
        try:
            response = httpx.get(GNIS_URL, timeout=300, follow_redirects=True)
            response.raise_for_status()
        except Exception as e:
            print(f"Download failed: {e}")
            print("Loading hardcoded fallback peaks instead...")
            _load_fallback(db)
            return

        print("Parsing GNIS data...")
        loaded = 0
        skipped = 0

        with zipfile.ZipFile(io.BytesIO(response.content)) as zf:
            txt_files = [f for f in zf.namelist() if f.endswith(".txt")]
            if not txt_files:
                print("No .txt file found in ZIP")
                return

            with zf.open(txt_files[0]) as f:
                content = f.read().decode("utf-8", errors="replace")

            reader = csv.DictReader(io.StringIO(content), delimiter="|")

            for row in reader:
                if row.get("feature_class", "").strip() != "Summit":
                    continue

                try:
                    lat = float(row.get("prim_lat_dec", 0) or 0)
                    lng = float(row.get("prim_long_dec", 0) or 0)
                    elev_m = row.get("elev_in_m", "") or ""
                    elev_ft = round(float(elev_m) * 3.28084) if elev_m.strip() else None
                except (ValueError, KeyError):
                    skipped += 1
                    continue

                if lat == 0 or lng == 0:
                    skipped += 1
                    continue

                if elev_ft is not None and elev_ft < min_elev:
                    skipped += 1
                    continue

                name = row.get("feature_name", "").strip() or "Unnamed Summit"
                state = row.get("state_alpha", "").strip()

                db.execute(
                    text("""
                        INSERT INTO pois (name, category, geog, numeric_value, metadata, source)
                        VALUES (
                            :name, 'peak',
                            ST_SetSRID(ST_MakePoint(:lng, :lat), 4326)::geography,
                            :elev_ft,
                            :meta,
                            'usgs_gnis'
                        )
                        ON CONFLICT DO NOTHING
                    """),
                    {
                        "name": f"{name}, {state}" if state else name,
                        "lat": lat,
                        "lng": lng,
                        "elev_ft": float(elev_ft) if elev_ft is not None else None,
                        "meta": f'{{"elevation_ft": {elev_ft}, "state": "{state}"}}',
                    },
                )
                loaded += 1

                if loaded % 5000 == 0:
                    db.commit()
                    print(f"  {loaded} peaks loaded so far...")

        db.commit()
        print(f"Loaded {loaded} peaks >= {min_elev} ft (skipped {skipped}).")


def _load_fallback(db):
    """Hardcoded list of major US peaks as fallback."""
    peaks = [
        ("Denali (Mount McKinley)", 63.0692, -151.0070, 20310),
        ("Mount Saint Elias", 60.2931, -140.9264, 18008),
        ("Mount Foraker", 62.9603, -151.3983, 17400),
        ("Mount Bona", 61.3856, -141.7497, 16421),
        ("Mount Blackburn", 61.7306, -143.4031, 16390),
        ("Mount Sanford", 62.2131, -144.1278, 16237),
        ("Mount Whitney", 36.5786, -118.2920, 14505),
        ("Mount Elbert", 39.1178, -106.4454, 14440),
        ("Mount Massive", 39.1875, -106.4756, 14428),
        ("Mount Harvard", 38.9244, -106.3208, 14421),
        ("Mount Rainier", 46.8523, -121.7603, 14411),
        ("Mount Lincoln", 39.3514, -106.1114, 14286),
        ("Grays Peak", 39.6339, -105.8175, 14270),
        ("Mount Antero", 38.6744, -106.2461, 14269),
        ("Torreys Peak", 39.6428, -105.8211, 14267),
        ("Quandary Peak", 39.3972, -106.1061, 14265),
        ("Mount Evans", 39.5883, -105.6438, 14264),
        ("Longs Peak", 40.2550, -105.6151, 14255),
        ("Mount Wilson", 37.8391, -107.9914, 14246),
        ("White Mountain Peak", 37.6341, -118.2557, 14246),
        ("North Palisade", 37.0942, -118.5131, 14242),
        ("Mount Cameron", 39.3467, -106.1192, 14238),
        ("Mount Shasta", 41.4092, -122.1948, 14179),
        ("Mount Sill", 37.1022, -118.5144, 14153),
        ("Mount Russell", 36.5869, -118.2928, 14086),
        ("Split Mountain", 37.1628, -118.4156, 14058),
        ("Mount Langley", 36.5253, -118.2356, 14026),
        ("Mount Tyndall", 36.6561, -118.3286, 14018),
        ("Pikes Peak", 38.8405, -105.0442, 14110),
        ("Mauna Kea", 19.8207, -155.4680, 13796),
    ]
    for name, lat, lng, elev_ft in peaks:
        db.execute(
            text("""
                INSERT INTO pois (name, category, geog, numeric_value, source)
                VALUES (:name, 'peak', ST_SetSRID(ST_MakePoint(:lng, :lat), 4326)::geography, :elev, 'fallback')
                ON CONFLICT DO NOTHING
            """),
            {"name": name, "lat": lat, "lng": lng, "elev": float(elev_ft)},
        )
    db.commit()
    print(f"Loaded {len(peaks)} major peaks from fallback list.")


if __name__ == "__main__":
    main()
