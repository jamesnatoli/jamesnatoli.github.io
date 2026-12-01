import os
import secrets
from fastapi import Header, HTTPException

API_SECRET = os.getenv("SHORTCUT_API_KEY")

async def verify_api_key(x_api_key: str = Header(None)):
    # Use secrets.compare_digest to prevent timing attacks
    if not API_SECRET or not x_api_key or not secrets.compare_digest(x_api_key, API_SECRET):
        raise HTTPException(status_code=401, detail="Invalid or missing API Key")
