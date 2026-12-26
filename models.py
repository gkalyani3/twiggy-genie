from sqlalchemy import Column, String, Integer, Float, Boolean, JSON, ForeignKey
from database import Base


class Restaurant(Base):
    __tablename__ = "restaurants"
    id = Column(String, primary_key=True)  # R001
    name = Column(String)
    city = Column(String, index=True)
    cuisine = Column(String)
    description = Column(String)  # untrusted text: AI ki pampakudadu
    lat = Column(Float)
    lng = Column(Float)
    rating = Column(Float)
    open_hours = Column(String)
    is_open = Column(Boolean)
    price_band = Column(Integer)


class Dish(Base):
    __tablename__ = "dishes"
    id = Column(String, primary_key=True)  # D0001
    restaurant_id = Column(String, ForeignKey("restaurants.id"), index=True)
    name = Column(String)
    veg_type = Column(String)  # veg, egg, nonveg
    jain_friendly = Column(Boolean)
    spice_level = Column(Integer)
    allergens = Column(JSON)  # list
    price = Column(Integer)
    prep_minutes = Column(Integer)
    rating = Column(Float)
