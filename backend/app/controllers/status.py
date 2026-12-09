import os
import httpx
from fastapi import APIRouter, HTTPException, Request
from app.dependencies import limiter

router = APIRouter()

@router.get("/status", summary="Check server status")
async def check_server_status():
    """
    Checks the up or down status of the jellyfin url
    """
    
    funnel_url = "https://ubuntu.tailb32b93.ts.net/web/"
    jellyfin_status = "DOWN"
    status_code = 0

    # Check the public Tailscale Funnel URL
    try:
        async with httpx.AsyncClient(timeout=5.0, follow_redirects=True) as client:
            response = await client.get(funnel_url)
            status_code = response.status_code
            if status_code in (200, 302):
                jellyfin_status = "ONLINE"
    except httpx.RequestError:
        jellyfin_status = "DOWN"

    # Return structured JSON for Apple Shortcuts
    return {
        "jellyfin": jellyfin_status,
        "http_code": status_code,
        "fastapi": "ONLINE"
    }
