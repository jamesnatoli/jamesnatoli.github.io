import sqlite3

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
                output_path TEXT NOT NULL,
                temp_file_path TEXT,
                status TEXT NOT NULL,
                progress REAL DEFAULT 0.0,
                eta TEXT,
                tmdb_candidates TEXT,
                selected_tmdb_id INTEGER,
                error_message TEXT,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        """)
        conn.execute("CREATE INDEX IF NOT EXISTS idx_status ON jobs(status);")
 
