"""Local Windrun snapshot and recognition settings."""
import json
from functools import lru_cache
from pathlib import Path

ROOT = Path(__file__).resolve().parent
PATCH = '7.42'
UPDATED = '2026-11-28'
STATS_PATH = ROOT / 'data' / f'windrun-{PATCH}.json'
PAIRS_PATH = ROOT / 'data' / f'pairs-{PATCH}.json'

MIN_BRIGHTNESS = .07
MIN_MARGIN = .065
HERO_DISTANCE = .22
ABILITY_DISTANCE = .30

CAPTURE_INTERVAL_MS = 3000
SESSION_MS = 435000
SIDE_GRACE_MS = 30000
WORKER_TIMEOUT_MS = 30000


@lru_cache(maxsize=1)
def stats():
    """Read-only index shared by the recognizer, pairs and highlights."""
    data = json.loads(STATS_PATH.read_text())
    return {row['abilityId']: row for row in data['abilityStats']}
