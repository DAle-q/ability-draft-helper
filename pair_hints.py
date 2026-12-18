"""Windrun 7.42 pairs, indexed by unordered ability IDs."""
import json
from itertools import combinations
from pathlib import Path

DATA = Path(__file__).parent/'data'
PAIRS = {tuple(sorted((a,b))):rate for a,b,rate,_ in
         json.loads((DATA/'pairs-7.42.json').read_text())}
ROWS = {r['abilityId']:r for r in json.loads((DATA/'windrun-7.42.json').read_text())['abilityStats']}


def pair_groups(results, me=None):
    slots = {}
    owned = {}
    for r in results:
        if not r['accepted']:
            continue
        ident = r['abilityId']
        if 'player' in r:
            owned.setdefault(r['player'], []).append(ident)
            slots[ident] = r
        else:
            slots.setdefault(ident,r)

    def fits(player, ident):
        picks = owned.get(player,[])
        if ident < 0:
            return not any(k<0 for k in picks)
        ult = ROWS[ident].get('isUltimate')
        return sum(k>0 and ROWS[k].get('isUltimate')==ult for k in picks) < (1 if ult else 3)

    options = []
    for a,b in combinations(slots,2):
        rate = PAIRS.get(tuple(sorted((a,b))))
        if not rate or rate < .55 or rate <= max(slots[a]['winrate'],slots[b]['winrate']):
            continue
        if 'player' in slots[b]:
            a,b = b,a
        owner = slots[a].get('player')
        if 'player' in slots[b]:
            if slots[b]['player'] != owner:
                continue
            kind = 'built'
        elif owner is None:
            if not fits(me,a) or not fits(me,b):
                continue
            kind = 'open'
        elif not fits(owner,b):
            continue
        elif owner == me:
            kind = 'mine'
        elif me is not None and owner//5 != me//5:
            kind = 'deny'
        else:
            kind = 'other'
        options.append((kind,rate,a,b))

    # Reserve the most useful links first. One badge per icon, shared letters for stars.
    colors = {'mine':'#76ffac','deny':'#ff963e','built':'#ff759a',
              'open':'#86edff','other':'#c5baff'}
    used = set()
    groups = {}
    links = 0
    for kind,rate,a,b in sorted(options,key=lambda o:(list(colors).index(o[0]),-o[1])):
        if kind=='open' and (kind,b) in groups:
            a,b = b,a
        key = kind,a
        if b in used or (a in used and key not in groups):
            continue
        if key not in groups and len(groups)>=4:
            continue
        if len(groups.get(key,[]))>=3:
            continue
        groups.setdefault(key,[]).append((b,rate))
        used.update((a,b))
        links += 1
        if links>=7:
            break
    for n,((kind,a),partners) in enumerate(groups.items()):
        letter = chr(65+n)
        yield letter,kind,colors[kind],a,partners,slots


def panel_rows(results, me=None):
    return [dict(letter=letter,kind=kind,color=color,rate=rate,ids=[a,b])
            for letter,kind,color,a,partners,_ in pair_groups(results,me)
            for b,rate in partners]


def pair_hints(results, scale, me=None):
    for letter,kind,color,a,partners,slots in pair_groups(results,me):
        for ident,text in [(a,letter)]+[(b,f'{letter} {rate*100:.1f}%') for b,rate in partners]:
            r = slots[ident]
            yield dict(x=r['x'],y=r['y']-21*scale,text=text,color=color,side=kind=='built')
