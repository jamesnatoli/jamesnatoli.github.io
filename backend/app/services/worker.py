import queue
import threading
from app.services.jellyfin_db import init_db, get_interrupted_jobs
import logging

logger = logging.getLogger(__name__)

job_queue = queue.Queue()

def run_handbrake_job( job_id):
    logger.info("Running Handbrake job")
    return

def worker_loop():
    while True:
        job = job_queue.get()
        if job is None:
            break
        
        run_handbrake_job( job)
        job_queue.task_done()

def start_jellyfin_worker():
    init_db()
    for job in get_interrupted_jobs():
        job_queue.put( job)
    thread = threading.Thread( target=worker_loop, daemon=True)
    thread.start()
