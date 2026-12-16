"""Same-origin FastAPI API and vanilla-JS single-page frontend."""
from contextlib import asynccontextmanager
from pathlib import Path
from fastapi import FastAPI
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from app.config import ensure_configured
from app.routers import auth, projects, applications, community

BASE_DIR = Path(__file__).resolve().parent.parent


@asynccontextmanager
async def lifespan(app: FastAPI):
    ensure_configured()
    yield


app = FastAPI(title="Team Project Finder API", version="1.0.0", lifespan=lifespan)
app.include_router(auth.router)
app.include_router(projects.router)
app.include_router(applications.router)
app.include_router(community.router)
app.mount("/static", StaticFiles(directory=BASE_DIR / "frontend"), name="static")


@app.get("/api/health", tags=["Health"])
def health():
    return {"status": "ok", "application": "Team Project Finder"}


@app.get("/", include_in_schema=False)
def home():
    return FileResponse(BASE_DIR / "frontend" / "index.html")
