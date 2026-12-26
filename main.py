from fastapi import FastAPI
import auth
from seed import seed

seed()  # tables create chesi, data load chestundi

app = FastAPI()
app.include_router(auth.router)


@app.get("/")
def home():
    return {"message": "Twiggy Genie is running"}
