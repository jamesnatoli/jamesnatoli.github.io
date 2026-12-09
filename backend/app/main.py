from contextlib import asynccontextmanager
from fastapi import FastAPI, Depends
from fastapi.middleware.cors import CORSMiddleware
from app.dependencies import verify_api_key
from app.controllers import status, bustime, amtrak, jellyfin
from app.services.worker import start_jellyfin_worker

@asynccontextmanager
async def lifespan(app: FastAPI):
    # Runs once when Uvicorn starts
    start_jellyfin_worker()
    yield

app = FastAPI(
    title="Scalable Pi Backend",
    docs_url="/api/docs",
    redoc_url="/api/redoc",
    openapi_url="/api/openapi.json",
    lifespan=lifespan
)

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

# Register APIRouters dynamically under unified namespace
# /api keeps it separate from jellyfin and dependencies locks it down
app.include_router( status.router, prefix="/api", dependencies=[Depends(verify_api_key)])
app.include_router( bustime.router, prefix="/api", dependencies=[Depends(verify_api_key)])
app.include_router( amtrak.router, prefix="/api", dependencies=[Depends(verify_api_key)])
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
