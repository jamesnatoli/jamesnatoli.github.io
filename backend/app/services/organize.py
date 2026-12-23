# Worker functions for the /jellyfin endpoints
# James Natoli, 2026

# This incredible api
import tmdbsimple as tmdb
tmdb.API_KEY = '5587ae2ba7f97445ae7853fc879bc044'

from pathlib import Path
import subprocess
import shlex
import re
import os
from tqdm import tqdm
import logging

logger = logging.getLogger(__name__)

sourceDirectory = Path('/media/Seagate/temp/')
targetDirectory = Path('/media/Seagate/Movies/')

def runCommand( cmd):
    if isinstance(cmd, str):
        args = shlex.split(cmd)
        display_cmd = cmd
    else:
        args = cmd
        display_cmd = shlex.join(str(arg) for arg in cmd) 

    logger.info(f'>> {display_cmd}')
    return subprocess.run( args, capture_output=True, text=True, encoding='utf-8', errors='replace')

def checkMountPoint():
    check_results = runCommand( 'findmnt -n -o TARGET /dev/sr0')
    return check_results.stdout.strip()

def get_starring( movie):
    """Return cast of a movie"""
    actorlist = movie.credits()['cast']

    return [
        {
            "actor": actor["name"],
            "character": actor["character"]
        } for actor in actorlist[:3]
    ]
        
def get_movie_candidates( mount_path) -> list:
    """
    Query the TMDB API to get potential movie candidates
    """
    movie_to_query = mount_path.name.replace( '_', ' ')
    search = tmdb.Search()
    search.movie( query=movie_to_query)

    candidates = []
    for mv in search.results[:3]:
        movie = tmdb.Movies( mv['id'])
        release_year = mv.get("release_date", "")[:4]
        
        candidates.append(
            {
                "tmdb_id": mv["id"],
                "title": mv["title"],
                "release_year": release_year,
                "label": f"{mv['title']} ({release_year})" if release_year else mv["title"],
                "overview": mv["overview"],
                "starring": get_starring( movie)
            }
        )
    
    return candidates

def find_handbrake_title( mount_path):
    """
    Runs HandBrake scan and parses text to find the best title index for the main feature.
    
    Returns:
        int: The optimal title index number (e.g., 11) if a valid feature is found.
        None: If no valid title meets the criteria (> 1 hour, valid chapters).
    """
    # check for VIDEO_TS
    video_dir = mount_path / 'VIDEO_TS'
    if not video_dir.is_dir():
        raise FileNotFoundError(f'No valid VIDEO_TS directory in {mount_path}, exiting')
    
    logger.info(f'Processing: {mount_path}\n')
    
    # Handbrake Scan
    handbrakeScan_result = runCommand([
        'HandBrakeCLI',
        '-i',
        video_dir,
        '-t',
        '0'
    ])

    log_output = handbrakeScan_result.stderr
    
    # 1. Verify that HandBrake reported finding valid titles
    title_count_match = re.search(r"libhb:\s+scan\s+thread\s+found\s+(\d+)\s+valid\s+title", log_output)
    if not title_count_match or int(title_count_match.group(1)) == 0:
        raise ValueError('Scan Failed: unable to find titles')

    # 2. Isolate the final summary block at the bottom of the log
    summary_block_match = re.search(r"libhb: scan thread found \d+ valid title\(s\)(.*)", log_output, re.DOTALL)
    if not summary_block_match:
        raise ValueError('Scan Failed: unable to locate final summary block')
    summary_text = summary_block_match.group(1)

    # 3. Find and extract ALL individual title blocks and track the best candidate
    title_blocks = re.findall(r"(\+\s+title\s+\d+:.*?)(?=\+\s+title\s+\d+:|\Z)", summary_text, re.DOTALL)
    if not title_blocks:
        raise ValueError('Scan Failed: unable to extract individual title structures')

    best_title_index = None
    longest_duration = 0
    valid_chapters = 0

    # 4. Iterate through every title block to find the longest valid candidate
    for block in title_blocks:
        # Extract the title index number from the header line (e.g., "+ title 11:")
        index_match = re.search(r"\+\s+title\s+(\d+):", block)
        if not index_match:
            logger.info('Couldn\'t find index... skipping this block')
            continue
        current_index = int(index_match.group(1))

        # Check if this specific title block has a chapters subsection
        if "+ chapters:" not in block:
            continue

        # Extract all chapter durations inside this block
        chapter_pattern = r"\+\s+(\d+):\s+duration\s+(\d{2}:\d{2}:\d{2})"
        chapters = re.findall(chapter_pattern, block)
        if not chapters:
            logger.info('Couldn\'t find chapters... skipping this block')
            continue

        # Validate chapter durations and accumulate total time
        has_invalid_chapter = False
        current_title_duration = 0
        valid_chapters = 0
        
        for i, (chap_num, duration) in enumerate(chapters):
            if duration == "00:00:00":
                if i == len(chapters) -1:
                    continue
                has_invalid_chapter = True
                break

            valid_chapters += 1
            h, m, s = map(int, duration.split(':'))
            current_title_duration += (h * 3600) + (m * 60) + s

        # Skip this title if it contains corrupt/zero-length chapters
        if has_invalid_chapter:
            logger.info('Found invalid (00:00:00) chapter... skipping this block')
            continue

        # 5. Track the absolute longest valid title that clears the 1-hour marker
        if current_title_duration >= 3600 and current_title_duration > longest_duration:
            longest_duration = current_title_duration
            best_title_index = current_index
            best_title_valid_chapters = valid_chapters
            chapter_range = f'1-{valid_chapters}'

    # Final Evaluation
    if best_title_index is None:
        raise ValueError('Scan Failed: no individual title met the main feature requirements (>1hr, valid chapters)')
    else:
        logger.info(f"Optimal title found: Index {best_title_index} ({longest_duration} seconds)")
        logger.info(f"Valid Chapters: {best_title_valid_chapters}")
        
        return {
            "title_index": best_title_index,
            "chapter_range": chapter_range
        }
        
def ensure_disc_mounted() -> Path:

    sourceDirectory.mkdir(parents=True, exist_ok=True)
    if not os.access(sourceDirectory, os.W_OK):
        raise PermissionError(f"Destination {sourceDirectory} is not writable (check if drive mounted read-only).")

    # Check what's there
    matched = checkMountPoint()
    if len(matched) == 0:
        logger.info('No media mounted at /dev/sr0... attempting to mount')
        # Mount the drive
        runCommand( ['udisksctl', 'mount', '-b', '/dev/sr0'])
        matched = checkMountPoint()
        
        # Check if mount successfull
        if len(matched) == 0:
            raise FileNotFoundError('No media able to be mounted at /dev/sr0... exiting')
        
    mount_path = Path(matched)

    return mount_path
        
def scan_disc_and_tmdb() -> dict:
    
    mount_path = ensure_disc_mounted()
    title_info = find_handbrake_title( mount_path)
    candidates = get_movie_candidates( mount_path)
    
    return {
        "mount_path": str( mount_path),
        "title_index": title_info["title_index"],
        "chapter_range": title_info["chapter_range"],
        "candidates": candidates
    }

# NEED THESE LATER
# movieFile = sourceDirectory / Path(moviePath.name).with_suffix('.mkv')

# Interactive CLI workflow (for debugging)
def main():
    logging.basicConfig(
        level=logging.INFO,  # Change to logging.DEBUG to see shlex.join() commands
        format="%(asctime)s [%(levelname)s] %(message)s"
    )
    
    mount_path = ensure_disc_mounted()
    title_info = find_handbrake_title( mount_path)
    candidates = get_movie_candidates( mount_path)
    print( candidates)

if __name__ == "__main__":
    main()
