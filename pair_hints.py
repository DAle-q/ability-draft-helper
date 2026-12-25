"""Windrun pairs, indexed by unordered ability IDs."""
import json
from itertools import combinations
from draft_config import PAIRS_PATH, stats

ROWS = stats()
PAIRS = {tuple(sorted((a, b))): (rate, picks)
         for a, b, rate, picks in json.loads(PAIRS_PATH.read_text())}
NATIVE = {}
for ident, row in ROWS.items():
    if ident > 0 and row.get('ownerHero'):
        NATIVE.setdefault(-row['ownerHero'], []).append(ident)


def possible_third(hero, skill):
    """Two strong links suggest a confounder, not a measured triple."""
    for native in NATIVE.get(hero, ()):
        if native == skill:
            continue
        body_rate, _ = PAIRS.get((hero, native), (0, 0))
        combo_rate, _ = PAIRS.get(tuple(sorted((native, skill))), (0, 0))
        if body_rate >= .55 and combo_rate >= .60:
            return True
    return False


def pair_baseline(a, b):
    return (ROWS[a]['winrate'] + ROWS[b]['winrate']) / 2


def deny_priority(a, b, rate):
    """Qualify high-WR pairs or pairs gaining at least seven percentage points."""
    return rate >= .60 or (rate >= .55 and rate >= pair_baseline(a, b) + .07)


def ranking_score(a, b, rate, picks):
    """Shrink the observed lift toward the mean of the two solo rates.

    Heuristic weights in equivalent games, not estimated win probabilities.
    At 400 games a skill pair retains half its lift. Hero associations get
    less weight, especially when a native skill could explain the result.
    """
    a, b = sorted((a, b))
    baseline = pair_baseline(a, b)
    prior = 400
    if a < 0:
        prior = 1600 if possible_third(a, b) else 800
    return baseline + (rate - baseline) * picks / (picks + prior)


def fits_build(picks, ident):
    if ident < 0:
        return not any(k < 0 for k in picks)
    ult = bool(ROWS[ident].get('isUltimate'))
    count = sum(k > 0 and bool(ROWS[k].get('isUltimate')) == ult for k in picks)
    return count < (1 if ult else 3)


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
        return fits_build([*owned.get(player, []), *extra], ident)

    options = []
    for a,b in combinations(slots,2):
        rate, picks = PAIRS.get(tuple(sorted((a,b))), (0, 0))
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
        options.append((kind,rate,a,b,ranking_score(a, b, rate, picks)))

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
    for kind,rate,a,b,_ in sorted(options,key=lambda o:(list(colors).index(o[0]),-o[4])):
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


def earlier_pick(a, b):
    left, right = (ROWS.get(k, {}).get('avgPickPosition') for k in (a, b))
    if not left or not right or left == right:
        return None
    return a if left < right else b


def fallback_picks(slots, me):
    """Score legal choices against known picks, never invent a pair WR."""
    build = [k for k, r in slots.items() if k in ROWS and me is not None and r.get('player') == me]
    choices = []
    pairs = []
    for b, row in slots.items():
        if b not in ROWS or 'player' in row or not fits_build(build, b):
            continue
        solo = row['winrate']
        lifts = []
        for a in build:
            data = PAIRS.get(tuple(sorted((a, b))))
            if not data:
                continue
            rate, picks = data
            score = ranking_score(a, b, rate, picks)
            lifts.append(score - (ROWS[a]['winrate'] + solo) / 2)
            if rate > max(.50, solo, ROWS[a]['winrate']):
                pairs.append(('mine', rate, a, b, score))
        choices.append((solo + sum(lifts) / max(1, len(lifts)), b, solo))
    choices.sort(reverse=True)
    return pairs, [(b, solo) for _, b, solo in choices[:3]]


def panel_rows(results, me=None):
    """Group alternatives only when they share the same first pick."""
    slots, options = pair_options(results, me)
    rows = []
    singles = []
    if not any(o[0] == 'mine' for o in options):
        extra, singles = fallback_picks(slots, me)
        if any(o[0] == 'open' for o in options):
            singles = []
        else:
            options = options + extra

    for kind in ('mine', 'open', 'deny'):
        if kind == 'deny' and singles and len(rows) < 8:
            rows.append(dict(kind='solo', color='#e2edf4', partners=singles))
        links = {}
        for category, rate, a, b, score in options:
            if category != kind or (kind == 'deny' and not deny_priority(a, b, rate)):
                continue
            if kind == 'open' and earlier_pick(a, b) == b:
                a, b = b, a
            links.setdefault(a, []).append((b, rate, score))

        def priority(anchor):
            return max(score for _, _, score in links[anchor]), len(links[anchor])

        limit = min(8 - len(rows), 2 if kind == 'deny' else 8)
        for anchor in sorted(links, key=priority, reverse=True)[:limit]:
            best = sorted(links[anchor], key=lambda item: -item[2])[:3]
            rows.append(dict(kind=kind, color=COLORS[kind], anchor=anchor,
                             solo=ROWS.get(anchor, {}).get('winrate'),
                             partners=[(b, rate) for b, rate, _ in best]))
    return rows


def pair_hints(results, scale, me=None):
    for letter,kind,color,a,partners,slots in pair_groups(results,me):
        for ident,text in [(a,letter)]+[(b,f'{letter} {rate*100:.1f}%') for b,rate in partners]:
            r = slots[ident]
            yield dict(x=r['x'],y=r['y']-21*scale,text=text,color=color,side=kind=='built')
