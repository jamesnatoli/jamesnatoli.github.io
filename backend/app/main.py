# General Imports
from contextlib import asynccontextmanager
from fastapi import FastAPI, Depends, Request
from fastapi.middleware.cors import CORSMiddleware
from slowapi import _rate_limit_exceeded_handler
from slowapi.errors import RateLimitExceeded
from slowapi.middleware import SlowAPIMiddleware

# API Imports
from app.dependencies import verify_api_key, limiter
from app.controllers import status, bustime, amtrak, update_note, jellyfin
from app.services.worker import start_jellyfin_worker
import logging

logging.basicConfig(
    # Change to logging.DEBUG when troubleshooting
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
    force=True
)

@asynccontextmanager
async def lifespan(app: FastAPI):
    # Runs once when Uvicorn starts and keeps the queue alive
    start_jellyfin_worker()
    yield

# Register the api (app)
app = FastAPI(
    title="Scalable Pi Backend",
    docs_url="/api/docs",
    redoc_url="/api/redoc",
    openapi_url="/api/openapi.json",
    lifespan=lifespan
)

# Register slowapi rate limiter state and 429 error handler
app.state.limiter = limiter
app.add_exception_handler(RateLimitExceeded, _rate_limit_exceeded_handler)
# adds default rate limit defined in app.dependencies
app.add_middleware(SlowAPIMiddleware)

# Allowed origins
origins = [
    "http://localhost:5500",        # Local Live Server development
    "http://127.0.0.1:5500",
    "https://jamesnatoli.github.io" # Production frontend GitHub repo site
]

# Apply CORSMiddleware to application instance
app.add_middleware(
    CORSMiddleware,
    allow_origins=origins,
    allow_credentials=True,
    allow_methods=["*"],  # Allows all HTTP methods (GET, POST, etc.)
    allow_headers=["*"],  # Allows all HTTP headers
)

# Public Routes
app.include_router( amtrak.router, prefix="/api")
app.include_router( status.router, prefix="/api")

# Private Routes
app.include_router( bustime.router, prefix="/api", dependencies=[Depends(verify_api_key)])
app.include_router( update_note.router, prefix="/api", dependencies=[Depends(verify_api_key)])
app.include_router( jellyfin.router, prefix="/api", dependencies=[Depends(verify_api_key)])

@app.get("/")
def root():
    return {"status": "healthy"}

@app.get("/api/ping")
def ping():
    return {
        "status": "healthy",
        "message": "Hello, World!"
    }
