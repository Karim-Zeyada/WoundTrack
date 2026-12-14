"""WoundTrack API entry point.  Run:  uv run uvicorn app.main:app --reload"""

from __future__ import annotations

from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles

from app import config
from app.db import init_db
from app.routers import patients, system, wounds


@asynccontextmanager
async def lifespan(_: FastAPI):
    config.ensure_dirs()
    init_db()
    yield


app = FastAPI(title="WoundTrack API", version="0.1.0", lifespan=lifespan)

app.add_middleware(
    CORSMiddleware,
    allow_origins=config.CORS_ORIGINS,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(system.router)
app.include_router(patients.router)
app.include_router(wounds.router)

config.ensure_dirs()
app.mount("/files", StaticFiles(directory=config.UPLOAD_DIR), name="files")
