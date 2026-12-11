import os
import json
from fastapi import APIRouter, HTTPException, Request
from app.dependencies import limiter
from pydantic import BaseModel
from pathlib import Path

router = APIRouter()
note_file = Path("/home/jamesnatoli/Documents/Data/shared_note.json")

class NotePayload( BaseModel):
    title: str | None = None
    contents: str
    lastModified: str | None = None
    contributers: str | None = None

@router.post("/update-note", summary="Update local copy of shared note")
async def update_note( payload: NotePayload):
    """
    Updates the local copy of a shared iCloud note
    """

    # Writing to a temp file ensures the GET never returns half-written file
    temp_file = note_file.with_suffix("temp")
    temp_file.write_text( payload.model_dump_json( indent=2), encoding="utf-8")
    os.replace( temp_file, note_file)

    # Return structured JSON for Apple Shortcuts
    return {
        "message": "Note updated",
    }

@router.get("/note", response_model=NotePayload, summary="Get the contents of the note")
async def get_note():
    """
    Fetches the contents of the local note
    """

    if not note_file.exists():
        raise HTTPException( status_code=404, detail="Note not synced yet")

    return json.loads( note_file.read_text( encoding="utf-8"))
