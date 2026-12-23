# API Headers
import httpx
from fastapi import APIRouter, HTTPException

# Program headers
from app.services import organize, jellyfin_db
from pydantic import BaseModel
import uuid
from app.services.worker import job_queue

router = APIRouter( prefix="/jellyfin", tags=["Jellyfin"])

class MovieSelection(BaseModel):
    tmdb_id: int
    title: str
    release_year: str
    disc_number: int = 1
    total_discs: int = 1

@router.post("/scan", summary="Scan DVD and fetch TMDB matches")
def scan_disc():
    """
    Mounts /dev/sr0 if needed, scans for the main movie title via HandBrakeCLI,
    and returns matching candidates from TMDB.
    """

    try:
        scan_data = organize.scan_disc_and_tmdb()
    except ValueError as e:
        raise HTTPException( status_code=400, detail=str(e))
    except FileNotFoundError as e:
        raise HTTPException( status_code=404, detail=str(e))
    except (PermissionError, RuntimeError) as e:
        raise HTTPException( status_code=500, detail=str(e))

    job_id = str(uuid.uuid4())[:8]
    jellyfin_db.create_scanned_job( job_id, scan_data)
    
    return {
        "job_id": job_id,
        "candidates": scan_data["candidates"]
    }


@router.post("/jobs/{job_id}/select", status_code=202, summary="Select a movie from TMDB and queue the job")
def select_movie( job_id: str, selection: MovieSelection):
    """
    Verifies the job exists and is in 'awaiting_selection' and saves the confirmed movie details to the DB
    Then, updates status = 'queued' and pushes job_id onto job_queue
    """
    job = jellyfin_db.get_job( job_id)
    if job is None:
        raise HTTPException(status_code=404, detail=f"Job '{job_id}' not found")

    if job["status"] != "awaiting_selection":
        raise HTTPException(
            status_code=400,
            detail=f"Job is currently '{job['status']}', expected 'awaiting_selection'"
        )

    jellyfin_db.queue_job_selection(job_id, selection)
    job_queue.put( job_id)
    
    return {
        "text": "Under Development",
        "job_id": job_id,
        "status": "queued",
        "selected_movie": f"{selection.title} ({selection.release_year})"
    }

@router.get("/jobs/{job_id}")
def run_scan():

    return {
        "text": "Under Development"
    }

@router.get("/jobs")
async def search_jobs():
    status_code = 200

    # Return structured JSON for Apple Shortcuts
    return {
        "text": "Hello, World!",
    }
