from fastapi import FastAPI

app = FastAPI()

@app.get("/")
def home():
    return {"message": "Twiggy Genie is running"}