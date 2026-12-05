import os
import httpx
import time
from datetime import datetime
from fastapi import APIRouter, Header, HTTPException

# delete this
import requests

router = APIRouter()

# Set a secret key (or store it in an environment variable later)
API_SECRET = os.getenv("SHORTCUT_API_KEY")

@router.get("/bustime")
async def get_bus_time(x_api_key: str = Header(None)):

    currentTime = time.time()
    endpoint_url = 'https://external.transitapp.com/v4/public/stop_departures'
    options = f'?global_stop_ids=JOCOKS:3063&time={currentTime}&should_update_realtime=true&max_num_departures=3'
    transit_url = endpoint_url + options

    payload = {}
    headers = {
        'Accept-Language': 'en',
        'apiKey': '1b6ec3a6df230cf8f6567dd4e2079997e310594fb7d5e6fe9e8745753c4eacc1'
    }

    # Query the transit API
    try:
        async with httpx.AsyncClient(timeout=5.0, follow_redirects=True) as client:
            response = await client.get(transit_url, headers=headers, data=payload))
            status_code = response.status_code
            if status_code in (200, 302):
                jellyfin_status = "ONLINE"
    except httpx.RequestError:
        jellyfin_status = "DOWN"
    
    #response = requests.request("GET", url, headers=headers, data=payload)
    data = response.json()
    
    route_departures = data['route_departures']
    next_departure_time = ''
    for dep in route_departures:
        if dep['route_short_name'] != '403':
            continue
        next_departure = dep['merged_itineraries'][0]['schedule_items'][0]
        next_departure_time = datetime.fromtimestamp(next_departure['arrival_time'])

    # Return structured JSON for Apple Shortcuts
    return {
        "departure_time": next_departure_time,
        "http_code": status_code,
    }

# OLD STUFF
async def check_server_status(x_api_key: str = Header(None)):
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
