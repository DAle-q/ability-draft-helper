"""Small visual hints; late picks are a heuristic, not Windrun model Value."""
from functools import lru_cache
from pathlib import Path
import json

@lru_cache(maxsize=1)
def stats():
    data=json.loads((Path(__file__).parent/'data/windrun-7.42.json').read_text())
    return {r['abilityId']:r for r in data['abilityStats']}

def select_highlights(results):
    # Only choices still recognized on the central board, never owned side skills.
    choices={}
    for i,r in enumerate(results):
        if r['accepted'] and 'player' not in r:
            choices.setdefault(r['abilityId'],(i,r))
    ranked=sorted(choices.values(),key=lambda item:(-item[1]['winrate'],item[0]))
    marks={i:'top' for i,r in ranked[:3]}
    late=[(i,r) for i,r in ranked[3:] if not r['hero'] and r['winrate']>.50
          and stats().get(r['abilityId'],{}).get('avgPickPosition',0)>=15]
    marks.update({i:'late' for i,r in late[:3]})
    return marks
