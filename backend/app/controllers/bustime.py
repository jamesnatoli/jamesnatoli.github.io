import os
import httpx
import time
from datetime import datetime
from fastapi import APIRouter, HTTPException, Request
from app.dependencies import limiter

router = APIRouter()

@router.get("/bustime", summary="Get the next bus arrival")
@limiter.limit("5/minute") # enforce the Transit API limit
async def get_bus_time( request: Request):
    """
    Queries the transit API for the next RideKC 403 bus
    arrival at the "On Antioch at Santa Fe Southbound" stop
    """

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
            response = await client.request("GET", transit_url, headers=headers, data=payload)
            status_code = response.status_code
            if status_code in (200, 302):
                jellyfin_status = "ONLINE"
    except httpx.RequestError:
        jellyfin_status = "DOWN"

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
