from pathlib import Path

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from . import embeddings
from .api import public, staff
from .config import Settings
from .deps import RateLimiter
from .ingest import index_missing, seed_samples
from .models import Base


def create_app(settings: Settings | None = None) -> FastAPI:
    settings = settings or Settings()
    sqlite = settings.database_url.startswith("sqlite")
    engine = create_engine(settings.database_url, pool_pre_ping=True,
                           connect_args={"check_same_thread": False} if sqlite else {})
    Base.metadata.create_all(engine)

    app = FastAPI(title="MPOnline FAQ Chatbot")
    app.state.settings = settings
    app.state.sessions = sessionmaker(engine)
    app.state.limiter = RateLimiter()
    if settings.seed_samples:
        with app.state.sessions() as db:
            seed_samples(db)
    if not embeddings.uses_api(settings):  # a paid API is never called just because the server started
        with app.state.sessions() as db:
            index_missing(db, settings)
    app.add_middleware(CORSMiddleware, allow_origins=settings.cors_origins,
                       allow_methods=["*"], allow_headers=["*"])

    @app.get("/health")
    def health():
        return {"status": "ok"}

    app.include_router(public.router)
    app.include_router(staff.router)

    # Serve the built chat page, if present. Mounted last so the API routes win.
    web = Path(__file__).resolve().parents[2] / "frontend" / "dist"
    if web.is_dir():
        app.mount("/", StaticFiles(directory=web, html=True), name="web")
    return app
