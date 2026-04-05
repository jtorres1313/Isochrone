"""Ingest US National Park Service park locations.

Uses the NPS Data API (free, requires API key) to fetch all parks.
Falls back to a hardcoded list of major national parks if no key is set.

Usage:
    NPS_API_KEY=your_key python scripts/ingest_parks.py [--force]
    python scripts/ingest_parks.py  # uses fallback list
"""

import json
import os
import sys
from pathlib import Path

import httpx
from sqlalchemy import text

sys.path.insert(0, str(Path(__file__).parent.parent))

from app.db.session import SessionLocal, engine
from app.db.base import Base
import app.models.poi  # noqa: F401

NPS_API_URL = "https://developer.nps.gov/api/v1/parks"

# Fallback: ~60 major national parks with coordinates
FALLBACK_PARKS = [
    ("Yellowstone National Park", 44.4280, -110.5885),
    ("Yosemite National Park", 37.8651, -119.5383),
    ("Grand Canyon National Park", 36.1070, -112.1130),
    ("Zion National Park", 37.2982, -113.0263),
    ("Rocky Mountain National Park", 40.3428, -105.6836),
    ("Great Smoky Mountains National Park", 35.6118, -83.4895),
    ("Glacier National Park", 48.7596, -113.7870),
    ("Olympic National Park", 47.8021, -123.6044),
    ("Acadia National Park", 44.3386, -68.2733),
    ("Arches National Park", 38.7331, -109.5925),
    ("Bryce Canyon National Park", 37.5930, -112.1871),
    ("Canyonlands National Park", 38.2000, -109.9300),
    ("Capitol Reef National Park", 38.0877, -111.1791),
    ("Death Valley National Park", 36.5054, -117.0794),
    ("Denali National Park", 63.3333, -150.5000),
    ("Everglades National Park", 25.2866, -80.8987),
    ("Grand Teton National Park", 43.7904, -110.6818),
    ("Great Basin National Park", 38.9200, -114.2140),
    ("Guadalupe Mountains National Park", 31.9231, -104.8714),
    ("Haleakala National Park", 20.7204, -156.1552),
    ("Hawaii Volcanoes National Park", 19.4194, -155.2885),
    ("Hot Springs National Park", 34.5217, -93.0424),
    ("Isle Royale National Park", 48.0000, -88.5500),
    ("Joshua Tree National Park", 33.8734, -115.9010),
    ("Kenai Fjords National Park", 59.9200, -150.1800),
    ("Kings Canyon National Park", 36.8879, -118.5551),
    ("Kobuk Valley National Park", 67.3500, -159.1200),
    ("Lake Clark National Park", 60.4000, -153.4200),
    ("Lassen Volcanic National Park", 40.4977, -121.4208),
    ("Mammoth Cave National Park", 37.1862, -86.1000),
    ("Mesa Verde National Park", 37.2309, -108.4618),
    ("Mount Rainier National Park", 46.8800, -121.7269),
    ("North Cascades National Park", 48.7718, -121.2985),
    ("Petrified Forest National Park", 35.0657, -109.7800),
    ("Pinnacles National Park", 36.4906, -121.1825),
    ("Redwood National Park", 41.2132, -124.0046),
    ("Saguaro National Park", 32.2967, -111.1666),
    ("Sequoia National Park", 36.4864, -118.5658),
    ("Shenandoah National Park", 38.4755, -78.4535),
    ("Theodore Roosevelt National Park", 46.9790, -103.5387),
    ("Virgin Islands National Park", 18.3438, -64.7906),
    ("Voyageurs National Park", 48.4839, -92.8384),
    ("White Sands National Park", 32.7872, -106.3250),
    ("Wind Cave National Park", 43.5729, -103.4782),
    ("Wrangell-St. Elias National Park", 61.7000, -142.9857),
    ("Badlands National Park", 43.8554, -102.3397),
    ("Big Bend National Park", 29.1275, -103.2425),
    ("Biscayne National Park", 25.4824, -80.4300),
    ("Black Canyon of the Gunnison NP", 38.5754, -107.7416),
    ("Carlsbad Caverns National Park", 32.1479, -104.5567),
    ("Channel Islands National Park", 34.0069, -119.7785),
    ("Congaree National Park", 33.7948, -80.7820),
    ("Crater Lake National Park", 42.9446, -122.1090),
    ("Cuyahoga Valley National Park", 41.2808, -81.5678),
    ("Dry Tortugas National Park", 24.6285, -82.8732),
    ("Gates of the Arctic National Park", 67.7821, -153.3000),
    ("Gateway Arch National Park", 38.6247, -90.1848),
    ("Glacier Bay National Park", 58.6658, -136.9000),
    ("Indiana Dunes National Park", 41.6530, -87.0530),
    ("New River Gorge National Park", 37.9687, -80.9991),
]


def ingest_from_api(db, api_key: str):
    """Fetch all NPS parks via the API."""
    print("Fetching parks from NPS API...")
    all_parks = []
    start = 0
    limit = 50

    while True:
        response = httpx.get(
            NPS_API_URL,
            params={"api_key": api_key, "limit": limit, "start": start},
            timeout=30,
        )
        response.raise_for_status()
        data = response.json()
        parks = data.get("data", [])
        all_parks.extend(parks)
        if len(all_parks) >= int(data.get("total", 0)):
            break
        start += limit

    count = 0
    for park in all_parks:
        try:
            lat = float(park.get("latitude") or 0)
            lng = float(park.get("longitude") or 0)
        except ValueError:
            continue
        if lat == 0 or lng == 0:
            continue

        db.execute(
            text("""
                INSERT INTO pois (name, category, geog, metadata, source)
                VALUES (
                    :name, 'park',
                    ST_SetSRID(ST_MakePoint(:lng, :lat), 4326)::geography,
                    :meta,
                    'nps_api'
                )
                ON CONFLICT DO NOTHING
            """),
            {
                "name": park.get("fullName", park.get("name", "Unknown Park")),
                "lat": lat,
                "lng": lng,
                "meta": json.dumps({"designation": park.get("designation", ""), "states": park.get("states", "")}),
            },
        )
        count += 1

    db.commit()
    print(f"Loaded {count} parks from NPS API.")


def ingest_from_fallback(db):
    print(f"Using fallback list of {len(FALLBACK_PARKS)} major national parks...")
    for name, lat, lng in FALLBACK_PARKS:
        db.execute(
            text("""
                INSERT INTO pois (name, category, geog, source)
                VALUES (:name, 'park', ST_SetSRID(ST_MakePoint(:lng, :lat), 4326)::geography, 'fallback')
                ON CONFLICT DO NOTHING
            """),
            {"name": name, "lat": lat, "lng": lng},
        )
    db.commit()
    print("Done.")


def main():
    Base.metadata.create_all(bind=engine)

    with SessionLocal() as db:
        count = db.execute(text("SELECT COUNT(*) FROM pois WHERE category = 'park'")).scalar()
        if count > 0:
            print(f"Parks already loaded ({count} records). Use --force to reload.")
            if "--force" not in sys.argv:
                return
            db.execute(text("DELETE FROM pois WHERE category = 'park'"))
            db.commit()

        api_key = os.environ.get("NPS_API_KEY", "")
        if api_key:
            ingest_from_api(db, api_key)
        else:
            print("No NPS_API_KEY set — using fallback list.")
            print("Get a free key at: https://www.nps.gov/subjects/developer/get-started.htm")
            ingest_from_fallback(db)


if __name__ == "__main__":
    main()
