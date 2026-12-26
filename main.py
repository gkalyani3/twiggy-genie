from contextlib import asynccontextmanager
from fastapi import FastAPI, HTTPException, Request
from fastapi.responses import FileResponse, JSONResponse
import api
import auth
import genie
from mcp_server import mcp, mcp_app
from seed import seed

seed()  # tables create chesi, data load chestundi


@asynccontextmanager
async def lifespan(app):
    async with mcp.session_manager.run():
        yield


app = FastAPI(lifespan=lifespan)
app.include_router(auth.router)
app.include_router(api.router)
app.include_router(genie.router)
app.router.routes.extend(mcp_app.routes)  # /mcp


@app.middleware("http")
async def mcp_auth(request: Request, call_next):
    if request.url.path.startswith("/mcp"):
        try:
            auth.current_user(request.headers.get("authorization", ""))
        except HTTPException:
            return JSONResponse({"error": "Invalid or missing token"}, 401)
    return await call_next(request)


@app.get("/")
def home():
    return FileResponse("static/index.html")