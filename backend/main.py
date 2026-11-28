"""FastAPI entry point for Belo Pulso + Mesa (Plata sin Fronteras OS)."""
from __future__ import annotations

import os
from pathlib import Path
from dotenv import load_dotenv
from fastapi import FastAPI, HTTPException, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse

from backend.agents.llm_clients import active_llm_status
from backend.api.routes_audit import router as audit_router
from backend.api.routes_mesa import router as mesa_router
from backend.api.routes_pulso import router as pulso_router

ROOT_DIR = Path(__file__).resolve().parent.parent
load_dotenv(ROOT_DIR / ".env")

app = FastAPI(
    title="Belo Pulso + Mesa — Plata sin Fronteras OS",
    version="1.0.0",
    description="Escudo pre-firma Pix/QR en 2 velocidades + Split LATAM 0% con bolsillos USDT 10% APY.",
)

origins = [
    o.strip()
    for o in os.getenv(
        "ALLOWED_ORIGINS",
        "http://localhost:5173,http://127.0.0.1:5173,http://localhost:8000,http://127.0.0.1:8000",
    ).split(",")
    if o.strip()
]
render_external_url = os.getenv("RENDER_EXTERNAL_URL", "").strip().rstrip("/")
if render_external_url and render_external_url not in origins:
    origins.append(render_external_url)

app.add_middleware(
    CORSMiddleware,
    allow_origins=origins,
    allow_origin_regex=os.getenv(
        "ALLOWED_ORIGIN_REGEX",
        r"^https://[a-z0-9-]+(\.[a-z0-9-]+)*\.(onrender\.com|run\.app)$",
    ),
    allow_credentials=False,
    allow_methods=["GET", "POST", "OPTIONS"],
    allow_headers=["Content-Type", "X-Belo-Session-Tag"],
)


@app.middleware("http")
async def security_headers(request: Request, call_next):
    response = await call_next(request)
    response.headers.setdefault("X-Content-Type-Options", "nosniff")
    response.headers.setdefault("X-Frame-Options", "DENY")
    return response


app.include_router(pulso_router)
app.include_router(mesa_router)
app.include_router(audit_router)


@app.get("/api/health")
def health() -> dict:
    return {
        "status": "ok",
        "service": "belo-pulso-mesa",
        "mode": os.getenv("BELO_MODE", "synthetic"),
        **active_llm_status(),
    }


FRONTEND_DIST = ROOT_DIR / "frontend" / "dist"


@app.get("/{full_path:path}")
def serve_spa(full_path: str):
    if full_path.startswith("api/") or full_path == "api":
        raise HTTPException(status_code=404, detail="Endpoint no encontrado.")
    if not FRONTEND_DIST.exists():
        raise HTTPException(status_code=404, detail="Frontend no compilado.")
    dist_root = FRONTEND_DIST.resolve()
    candidate = (dist_root / full_path).resolve()
    if full_path and candidate.is_relative_to(dist_root) and candidate.is_file():
        return FileResponse(candidate)
    return FileResponse(dist_root / "index.html")
