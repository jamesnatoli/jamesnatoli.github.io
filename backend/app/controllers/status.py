import os
import httpx
from fastapi import APIRouter, Header, HTTPException

router = APIRouter()

# Set a secret key (or store it in an environment variable later)
API_SECRET = os.getenv("SHORTCUT_API_KEY", "change-this-to-a-strong-password")

@router.get("/status")
async def check_server_status(x_api_key: str = Header(None)):
    # 1. Security Check: Reject requests missing the secret header
    if x_api_key != API_SECRET:
        raise HTTPException(status_code=401, detail="Invalid or missing API Key")

    funnel_url = "https://ubuntu.tailb32b93.ts.net/web/"
    jellyfin_status = "DOWN"
    status_code = 0

    # 2. Check the public Tailscale Funnel URL
    try:
        async with httpx.AsyncClient(timeout=5.0, follow_redirects=True) as client:
            response = await client.get(funnel_url)
            status_code = response.status_code
            if status_code in (200, 302):
                jellyfin_status = "ONLINE"
    except httpx.RequestError:
        jellyfin_status = "DOWN"

    # 3. Return structured JSON for Apple Shortcuts
    return {
        "jellyfin": jellyfin_status,
        "http_code": status_code,
        "fastapi": "ONLINE"
    }
