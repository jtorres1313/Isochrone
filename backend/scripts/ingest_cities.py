"""Ingest US city/town population data from Census Bureau.

Downloads the Census Gazetteer places file (all incorporated places + CDPs)
with population from the 2020 decennial census. Loads all places with
population > 0 as category='city', with numeric_value = population.

Usage:
    python scripts/ingest_cities.py [--force]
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

# GeoNames cities1000 — all world cities with population >= 1000, free/CC
# We filter to US (country_code == 'US')
GEONAMES_URL = "https://download.geonames.org/export/dump/cities1000.zip"

# GeoNames tab-delimited columns (index):
# 0=geonameid, 1=name, 4=lat, 5=lng, 8=country_code, 10=admin1_code (state), 14=population


def main():
    Base.metadata.create_all(bind=engine)

    with SessionLocal() as db:
        count = db.execute(text("SELECT COUNT(*) FROM pois WHERE category = 'city'")).scalar()
        if count > 0:
            print(f"Cities already loaded ({count} records). Use --force to reload.")
            if "--force" not in sys.argv:
                return
            db.execute(text("DELETE FROM pois WHERE category = 'city'"))
            db.commit()

        print(f"Downloading GeoNames cities from {GEONAMES_URL}...")
        try:
            response = httpx.get(GEONAMES_URL, timeout=60, follow_redirects=True)
            response.raise_for_status()
        except Exception as e:
            print(f"Download failed: {e}")
            sys.exit(1)

        with zipfile.ZipFile(io.BytesIO(response.content)) as zf:
            with zf.open("cities1000.txt") as f:
                content = f.read().decode("utf-8", errors="replace")

        loaded = 0
        skipped = 0
        for line in content.splitlines():
            cols = line.split("\t")
            if len(cols) < 15:
                skipped += 1
                continue
            try:
                country = cols[8]
                if country != "US":
                    skipped += 1
                    continue
                name = cols[1].strip()
                lat = float(cols[4])
                lng = float(cols[5])
                state = cols[10].strip()  # US state code e.g. "CO"
                pop = int(cols[14] or 0)
            except (ValueError, IndexError):
                skipped += 1
                continue

            if pop <= 0 or not name:
                skipped += 1
                continue

            db.execute(
                text("""
                    INSERT INTO pois (name, category, geog, numeric_value, metadata, source)
                    VALUES (
                        :name, 'city',
                        ST_SetSRID(ST_MakePoint(:lng, :lat), 4326)::geography,
                        :pop,
                        :meta,
                        'geonames'
                    )
                    ON CONFLICT DO NOTHING
                """),
                {
                    "name": f"{name}, {state}" if state else name,
                    "lat": lat,
                    "lng": lng,
                    "pop": float(pop),
                    "meta": f'{{"population": {pop}, "state": "{state}"}}',
                },
            )
            loaded += 1

        db.commit()
        print(f"Loaded {loaded} US cities/towns (skipped {skipped}).")


if __name__ == "__main__":
    main()
