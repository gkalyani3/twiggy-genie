import hashlib, hmac, secrets
from typing import Literal
from fastapi import APIRouter, Depends, Header, HTTPException
from pydantic import BaseModel, Field
from sqlalchemy import Column, Integer, String, Float, JSON, ForeignKey
from database import Base, SessionLocal

router = APIRouter()
Diet = Literal["veg", "jain", "eggetarian", "nonveg"]
Allergen = Literal["dairy", "gluten", "soy", "peanut", "tree_nut", "egg", "shellfish"]
CITIES = {"Bengaluru": (12.97, 77.59), "Mumbai": (19.08, 72.88), "Delhi": (28.61, 77.21),
          "Hyderabad": (17.39, 78.49), "Chennai": (13.08, 80.27), "Pune": (18.52, 73.86)}
City = Literal["Bengaluru", "Mumbai", "Delhi", "Hyderabad", "Chennai", "Pune"]


class User(Base):
    __tablename__ = "users"
    id = Column(Integer, primary_key=True)
    email = Column(String, unique=True)
    password_hash = Column(String)
    address = Column(String)
    city = Column(String)
    lat = Column(Float)
    lng = Column(Float)
    diet = Column(String)
    allergens = Column(JSON)
    budget = Column(Integer)


class Token(Base):
    __tablename__ = "tokens"
    token_hash = Column(String, primary_key=True)
    user_id = Column(Integer, ForeignKey("users.id"))


class Profile(BaseModel):
    diet: Diet
    allergens: list[Allergen] = []
    city: City
    budget: int = Field(500, gt=0)


class Signup(Profile):
    email: str
    password: str = Field(min_length=8)
    address: str


class Login(BaseModel):
    email: str
    password: str


def sha(text):
    return hashlib.sha256(text.encode()).hexdigest()


def hash_password(password, salt=None):
    salt = salt or secrets.token_hex(16)
    key = hashlib.scrypt(password.encode(), salt=salt.encode(), n=2**14, r=8, p=1)
    return f"{salt}${key.hex()}"


def new_user(db, profile: Profile, email, password, address):
    lat, lng = CITIES[profile.city]  # city center ni address location ga teesukuntam
    user = User(email=email, password_hash=hash_password(password), address=address,
                city=profile.city, lat=lat, lng=lng, diet=profile.diet,
                allergens=list(profile.allergens), budget=profile.budget)
    db.add(user)
    db.flush()  # user.id vastundi
    return user


def make_token(db, user_id):
    token = secrets.token_urlsafe(32)
    db.add(Token(token_hash=sha(token), user_id=user_id))  # hash matrame save
    db.commit()
    return {"token": token}


def current_user(authorization: str = Header("")):
    token = authorization.removeprefix("Bearer ").strip()
    with SessionLocal() as db:
        row = db.get(Token, sha(token))
        if not row:
            raise HTTPException(401, "Invalid or missing token")
        return db.get(User, row.user_id)


@router.post("/api/signup")
def signup(data: Signup):
    with SessionLocal() as db:
        email = data.email.strip().lower()
        if db.query(User).filter_by(email=email).first():
            raise HTTPException(409, "Email already registered")
        user = new_user(db, data, email, data.password, data.address)
        return make_token(db, user.id)


@router.post("/api/login")
def login(data: Login):
    with SessionLocal() as db:
        user = db.query(User).filter_by(email=data.email.strip().lower()).first()
        if user:
            salt = user.password_hash.split("$")[0]
            if hmac.compare_digest(hash_password(data.password, salt), user.password_hash):
                return make_token(db, user.id)
        raise HTTPException(401, "Wrong email or password")


@router.post("/api/eval/token")
def eval_token(profile: Profile):
    with SessionLocal() as db:
        email = f"eval-{secrets.token_hex(8)}@test.local"
        user = new_user(db, profile, email, secrets.token_hex(16), "Test address")
        return make_token(db, user.id)


@router.get("/api/me")
def me(user: User = Depends(current_user)):
    return {k: getattr(user, k) for k in ("email", "city", "diet", "allergens", "budget")}
