import os
import secrets
from fastapi import Header, HTTPException, Request
from slowapi import Limiter

API_SECRET = os.getenv("SHORTCUT_API_KEY")

async def verify_api_key(x_api_key: str = Header(None)):
    # Use secrets.compare_digest to prevent timing attacks
    if not API_SECRET or not x_api_key or not secrets.compare_digest(x_api_key, API_SECRET):
        raise HTTPException(status_code=401, detail="Invalid or missing API Key")

# Make sure limiter limits real IP not just Caddy
def get_real_ip( request: Request) -> str:
    forwarded = request.headers.get("X-Forwarded-For")
    if forwarded:
        return forwarded.split(",")[0].strip()
    return request.client.host if request.client else "127.0.0.1"

# Shared rate limiter instance
limiter = Limiter( key_func=get_real_ip, default_limits=["20/minute"])

