import os
import httpx
from fastapi import APIRouter, Header, HTTPException

router = APIRouter( prefix="/jellyfin", tags=["Jellyfin"])

@router.post("/jobs", status_code=202)
def create_jobs():
    status_code = 200
    
    return {
        "text": "Under Development",
        "http_code": status_code
    }

@router.get("/jobs")
async def search_jobs():
    status_code = 200

    # Return structured JSON for Apple Shortcuts
    return {
        "text": "Hello, World!",
        "http_code": status_code,
    }
