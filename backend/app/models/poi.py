from geoalchemy2 import Geography
from sqlalchemy import Column, Float, Integer, String, JSON

from app.db.base import Base


class POI(Base):
    __tablename__ = "pois"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String, nullable=False)
    category = Column(String, nullable=False, index=True)
    geog = Column(Geography(geometry_type="POINT", srid=4326), nullable=False)
    # numeric_value holds category-specific filterable quantities:
    # airports → annual passengers, cities → population, peaks → elevation (ft)
    numeric_value = Column(Float, nullable=True, index=True)
    metadata_ = Column("metadata", JSON)
    source = Column(String)
