import logging
import os
import time
import uuid
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from app.core.config import get_settings
from app.core.database import Base, check_db_health, engine
from app.api import auth, business, transactions, voice, documents, evidence, agents, schemes, dossier, admin, demo

settings = get_settings()

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s %(levelname)s [%(name)s] %(message)s",
)
logger = logging.getLogger("nidhara")


@asynccontextmanager
async def lifespan(app: FastAPI):
    os.makedirs(settings.upload_dir, exist_ok=True)
    # Ensure tables exist on startup
    Base.metadata.create_all(bind=engine)
    logger.info("NIDHARA backend started (env=%s, version=%s)", settings.app_env, settings.app_version)
    yield
    logger.info("NIDHARA backend shutting down")


app = FastAPI(
    title="NIDHARA API",
    description="Agentic AI-powered MSME Financial Evidence, Credit Readiness and Government Scheme Enablement Platform",
    version=settings.app_version,
    lifespan=lifespan,
)

origins = [o.strip() for o in settings.cors_origins.split(",") if o.strip()]
app.add_middleware(
    CORSMiddleware,
    allow_origins=origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.middleware("http")
async def request_id_and_logging_middleware(request: Request, call_next):
    request_id = request.headers.get("X-Request-ID", str(uuid.uuid4())[:8])
    start = time.perf_counter()
    response = await call_next(request)
    duration_ms = round((time.perf_counter() - start) * 1000, 2)
    response.headers["X-Request-ID"] = request_id
    response.headers["X-Content-Type-Options"] = "nosniff"
    response.headers["X-Frame-Options"] = "DENY"
    logger.info("%s %s -> %s (%sms) [%s]", request.method, request.url.path, response.status_code, duration_ms, request_id)
    return response


@app.exception_handler(Exception)
async def global_exception_handler(request: Request, exc: Exception):
    logger.exception("Unhandled exception on %s %s", request.method, request.url.path)
    return JSONResponse(
        status_code=500,
        content={"detail": "Internal server error"},
    )


@app.get("/api/health")
def health():
    return {"status": "ok", "service": "nidhara-backend"}


@app.get("/api/ready")
def ready():
    db_ok = check_db_health()
    if not db_ok:
        return JSONResponse(status_code=503, content={"status": "unavailable", "database": "down"})
    return {"status": "ready", "database": "up"}


@app.get("/api/version")
def version():
    return {
        "name": settings.app_name,
        "version": settings.app_version,
        "env": settings.app_env,
        "ai_configured": bool(settings.gemini_api_key),
    }


app.include_router(auth.router)
app.include_router(business.router)
app.include_router(transactions.router)
app.include_router(voice.router)
app.include_router(documents.router)
app.include_router(evidence.router)
app.include_router(agents.router)
app.include_router(schemes.router)
app.include_router(dossier.router)
app.include_router(admin.router)
app.include_router(demo.router)
