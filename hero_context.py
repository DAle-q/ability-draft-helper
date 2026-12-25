"""Conservative second pass for visible portraits on the central board."""
from draft_layout import hero_neighbors

# Only a close visual alternative can be promoted by local evidence.
MAX_DISTANCE = .36
MAX_GAP = .04
MIN_VISIBLE = 42


def check_neighbors(results, catalog, portraits, brightness):
    taken = {r['abilityId'] for r in results if r['hero'] and r['accepted']}
    for index, neighbors in hero_neighbors():
        portrait = results[index]
        if portrait['accepted'] or portrait.get('manual') or brightness[index] < MIN_VISIBLE:
            continue
        # Count distinct normal skills, ignoring dimmed and unknown icons.
        strong, near = {}, {}
        for i in neighbors:
            skill = results[i]
            ident = skill['abilityId']
            row = catalog.get(ident, {})
            owner = row.get('ownerHero')
            if not owner or row.get('isUltimate') or brightness[i] < MIN_VISIBLE:
                continue
            if skill['accepted']:
                strong.setdefault(-owner, set()).add(ident)
            elif not skill.get('manual') and skill['score'] < .18 and skill['margin'] >= .05:
                near.setdefault(-owner, set()).add(ident)

        for rank, (hero, distance) in enumerate(portraits[index]):
            if hero in taken or distance > MAX_DISTANCE or distance > portrait['score'] + MAX_GAP:
                continue
            hits = strong.get(hero, set())
            if not hits or len(hits | near.get(hero, set())) < 2:
                continue
            # A foreign pick may be a random substitute. In mixed rows require
            # two confident matches and the portrait's first visual candidate.
            if len(strong) > 1 and (rank or len(hits) < 2):
                continue
            row = catalog[hero]
            portrait.update(accepted=True, abilityId=hero, name=row['name'],
                            winrate=row['winrate'], source='neighbors')
            taken.add(hero)
            break
