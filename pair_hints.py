"""Windrun pairs, indexed by unordered ability IDs."""
import json
from itertools import combinations
from draft_config import PAIRS_PATH, stats

PAIRS = {tuple(sorted((a,b))):rate for a,b,rate,_ in
         json.loads(PAIRS_PATH.read_text())}
ROWS = stats()


def pair_options(results, me=None):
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

    def fits(player, ident, extra=()):
        picks = [*owned.get(player,[]), *extra]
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
            if not fits(me,a) or not fits(me,b,(a,)):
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

    return slots, options


COLORS = {'mine':'#76ffac', 'open':'#86edff', 'deny':'#ff963e',
          'built':'#ff759a', 'other':'#c5baff'}


def pair_groups(results, me=None):
    # The standalone screenshot annotator can place only one badge per icon.
    slots, options = pair_options(results, me)
    colors = COLORS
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
    """One anchor per row. Each partner has its own pair win rate."""
    _, options = pair_options(results, me)
    rows = []
    for kind in ('mine', 'open', 'deny'):
        links = {}
        for category, rate, a, b in options:
            if category != kind or (kind == 'deny' and rate < .60):
                continue
            links.setdefault(a, []).append((b, rate))
            if kind == 'open':
                links.setdefault(b, []).append((a, rate))

        # For a free pair, prefer the endpoint with more alternatives on ties.
        limit = 2 if kind == 'deny' else 8
        for _ in range(limit):
            if len(rows) == 8:
                return rows
            def priority(a):
                return (max(rate for _, rate in links[a]), len(links[a]))

            if not links:
                break
            anchor = max(links, key=priority)
            partners = sorted(links.pop(anchor), key=lambda item: -item[1])[:3]
            rows.append(dict(kind=kind, color=COLORS[kind], anchor=anchor,
                             partners=partners))
            if kind == 'open':
                # Remove the reverse direction, including overflow alternatives.
                for key in list(links):
                    links[key] = [item for item in links[key] if item[0] != anchor]
                    if not links[key]:
                        del links[key]
    return rows


def pair_hints(results, scale, me=None):
    for letter,kind,color,a,partners,slots in pair_groups(results,me):
        for ident,text in [(a,letter)]+[(b,f'{letter} {rate*100:.1f}%') for b,rate in partners]:
            r = slots[ident]
            yield dict(x=r['x'],y=r['y']-21*scale,text=text,color=color,side=kind=='built')
