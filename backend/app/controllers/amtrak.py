# API headers
import httpx
from fastapi import APIRouter, HTTPException, Request
from app.dependencies import limiter

# Program headers
import time
import asyncio
import re
import geopy.distance
import sys

router = APIRouter( prefix="/amtrak", tags=["Amtrak"])

# Module-level cache shared across all incoming requests
_trains_cache: list | None = None
_cache_timestamp: float = 0.0
_cache_lock = asyncio.Lock()
CACHE_TTL_SECONDS = 30.0

# Object wrapper for dictionary
class Struct:
    def __init__(self, **entries):
        self.__dict__.update(entries)

    def __repr__(self):
        return '<%s>' % str('\n '.join('%s : %s' % (k, repr(v)) for (k, v) in self.__dict__.items()))

    def __getattr__( self, attr):
        value = self.__dict__.get(attr)
        if not value:
            print(f'Warning: \'Struct\' object has no attribute \'{attr}\', returning -1')
            return -1
        else:
            return value

class Amtrak:
    def __init__( self):
        self.api = 'https://api-v3.amtraker.com/v3/'
        self.http_code = -1

    async def makeRequest( self, url):
        try:
            async with httpx.AsyncClient(timeout=5.0, follow_redirects=True) as client:
                response = await client.get( url)
                self.http_code = response.status_code
        except httpx.RequestError:
            print('ERROR')

        return response.json()

    async def fetchAllTrains( self):
        global _trains_cache, _cache_timestamp

        # Fast path, return cached trains if less than 30 seconds old
        now = time.monotonic()
        if _trains_cache is not None and (now - _cache_timestamp) < CACHE_TTL_SECONDS:
            self.http_code = 200  # Indicate valid cached data
            return _trains_cache

        # Lock ensures only one request hits Amtraker if multiple users load at once
        async with _cache_lock:
            now = time.monotonic()
            if _trains_cache is not None and (now - _cache_timestamp) < CACHE_TTL_SECONDS:
                self.http_code = 200
                return _trains_cache

            data = await self.makeRequest(self.api + 'trains')
            if data:
                _trains_cache = [Struct(**v[0]) for k, v in data.items()]
                _cache_timestamp = time.monotonic()
            elif _trains_cache is not None:
                # Fallback to stale cache if Amtraker temporarily fails
                return _trains_cache

            return _trains_cache or []
        
    def fetchTrain( self, trainID):
        data = self.makeRequest( self.api + 'trains/' + str(trainID))
        return Struct(**data[str(trainID)][0])

    def fetchAllStations( self):
        data = self.makeRequest( self.api + 'stations')
        return [ Struct(**v) for k, v in data.items()]

    def fetchStation( self, stationID):
        data = self.makeRequest( self.api + 'stations/' + stationID)
        return Struct(**data[stationID])

    async def fetch_fastest_train( self, plot=False):
        fastestTrain = Struct()
        fastestVelocity = -1
        allVelocities = []

        for train in await self.fetchAllTrains():
            if train.trainState != 'Active': continue
            howFast = train.velocity
            allVelocities.append( howFast)
            if howFast > fastestVelocity:
                fastestVelocity = howFast
                fastestTrain = train

        provider = ''
        if fastestTrain.provider == 'Amtrak':
            provider = fastestTrain.provider + ' '

        return f'{provider}{fastestTrain.routeName} {fastestTrain.trainNum} from {fastestTrain.origName} to {fastestTrain.destName} is travelling {fastestTrain.heading} at {round(fastestVelocity, 2)} mph'
        # print(f'{fastestTrain.routeName} from {fastestTrain.origName} towards {fastestTrain.destName} is travelling {round(fastestVelocity, 2)} mph')

    async def fetch_closest_train( self, userLat, userLon):
        closestTrain = Struct()
        closestDistance = geopy.distance.Distance(kilometers=999999)
        allDistances = []

        for train in await self.fetchAllTrains():
            if train.trainState != 'Active': continue
            howClose = geopy.distance.geodesic( (train.lat, train.lon), (userLat, userLon))
            if howClose < closestDistance:
                closestDistance = howClose
                closestTrain = train

        provider = ''
        if closestTrain.provider == 'Amtrak':
            provider = closestTrain.provider + ' '

        return f'{provider}{closestTrain.routeName} {closestTrain.trainNum} from {closestTrain.origName} to {closestTrain.destName} is {round(closestDistance.miles, 2)} miles away travelling {closestTrain.heading} towards {closestTrain.eventName} at {round(closestTrain.velocity, 2)} mph'

@router.get("/closest", summary="Find closest Amtrak train")
async def get_closest_amtrak( lat: str, lon: str):
    """
    Fetches all active Amtrak trains from the Amtraker v3 API and calculates
    the closest train to the provided GPS coordinates.

    - **lat**: Current latitude (e.g., `38.9822`)
    - **lon**: Current longitude (e.g., `-94.6708`)
    """
    
    amtrak = Amtrak()

    closest_train = await amtrak.fetch_closest_train( lat, lon)

    # Return structured JSON for Apple Shortcuts
    return {
        "closest_train": closest_train,
        "http_code": amtrak.http_code,
    }

@router.get("/fastest", summary="Fetches the fastest Amtrak train")
async def get_fastest_amtrak():
    """
    Fetches all active Amtrak trains from the Amtraker v3 API and calculates
    the fastest train.
    """
    
    amtrak = Amtrak()

    fastest_train = await amtrak.fetch_fastest_train()

    # Return structured JSON for Apple Shortcuts
    return {
        "fastest_train": fastest_train,
        "http_code": amtrak.http_code,
    }
