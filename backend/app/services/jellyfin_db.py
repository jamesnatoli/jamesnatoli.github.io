import sqlite3
import json
import logging

logger = logging.getLogger(__name__)

# 'awaiting_selection', 'queued', 'encoding', 'organizing', 'completed', 'failed'
DB_PATH = "/home/jamesnatoli/Documents/Programs/jamesnatoli.github.io/backend/data/handbrake_jobs.db"
 
def get_db():
    conn = sqlite3.connect(DB_PATH, timeout=10.0)
    conn.row_factory = sqlite3.Row
    return conn

def init_db():
    with get_db() as conn:
        conn.execute("PRAGMA journal_mode=WAL;")
        conn.execute("""
            CREATE TABLE IF NOT EXISTS jobs (
                job_id TEXT PRIMARY KEY,
                input_path TEXT NOT NULL,
                title_index INTEGER NOT NULL,
                disc_number INTEGER DEFAULT 1,
                total_discs INTEGER DEFAULT 1,
                output_path TEXT,
                temp_file_path TEXT,
                status TEXT NOT NULL,
                progress REAL DEFAULT 0.0,
                eta TEXT,
                tmdb_candidates TEXT,
                selected_tmdb_id INTEGER,
                selected_title TEXT,
                selected_year TEXT,
                error_message TEXT,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        """)
        conn.execute("CREATE INDEX IF NOT EXISTS idx_status ON jobs(status);")

def get_interrupted_jobs():
    with get_db() as conn:
        rows = conn.execute(
            """
            SELECT * FROM jobs
            WHERE status IN (?, ?, ?)
            ORDER BY created_at ASC
            """,
            ( "queued", "encoding", "organizing") 
        ).fetchall()
    
    return [dict(row) for row in rows]

def create_scanned_job(job_id: str, scan_data: dict):
    with get_db() as conn:
        conn.execute(
            """
            INSERT INTO jobs (
                job_id,
                input_path,
                title_index,
                output_path,
                status,
                progress,
                tmdb_candidates
            )
            VALUES (?, ?, ?, '', 'awaiting_selection', 0.0, ?)
            """,
            (
                job_id,
                str(scan_data["mount_path"]),
                scan_data["title_index"],
                json.dumps(scan_data["candidates"]),
            ),
        )

def get_job( job_id) -> str | None:
    with get_db() as conn:
        row = conn.execute(
            "SELECT * FROM jobs WHERE job_id = ?",
            ( job_id,) # 1-item tuple
        ).fetchone()
    
    return dict(row) if row else None
        
def queue_job_selection( job_id, selection):
    logger.info("Here we are!")
    return
