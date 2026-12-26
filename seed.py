import json
from database import Base, engine, SessionLocal
from models import Restaurant, Dish


def load(path):
    with open(path, encoding="utf-8") as f:
        return json.load(f)


def seed():
    Base.metadata.create_all(engine)  # tables create
    with SessionLocal() as db:
        if db.query(Restaurant).count():
            print("Data already loaded")
            return
        db.add_all(Restaurant(**r) for r in load("data/restaurants.json"))
        db.flush()  # restaurants mundu, tarvata dishes
        db.add_all(Dish(**d) for d in load("data/dishes.json"))
        db.commit()
        print("Restaurants:", db.query(Restaurant).count())
        print("Dishes:", db.query(Dish).count())


if __name__ == "__main__":
    seed()
