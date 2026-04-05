from geoalchemy2 import Geography
from sqlalchemy import Column, Integer, String, JSON
from sqlalchemy.orm import mapped_column

from app.db.base import Base


class POI(Base):
    __tablename__ = "pois"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String, nullable=False)
    category = Column(String, nullable=False, index=True)  # airport, hospital, grocery, city, theater
    geog = Column(Geography(geometry_type="POINT", srid=4326), nullable=False)
    metadata_ = Column("metadata", JSON)
    source = Column(String)  # faa, cms, usda, census, osm
