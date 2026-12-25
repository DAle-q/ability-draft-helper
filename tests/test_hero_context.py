import unittest
from hero_context import check_neighbors
from draft_layout import hero_neighbors


class NeighborTests(unittest.TestCase):
    def setUp(self):
        self.rows = [dict(hero=False, accepted=False, abilityId=0) for _ in range(100)]
        for i, _ in hero_neighbors():
            self.rows[i].update(hero=True, accepted=True, abilityId=-99)
        self.rows[19].update(accepted=False, abilityId=-2, score=.31)
        self.catalog = {-1: dict(name='A', winrate=.51),
                        1: dict(ownerHero=1), 2: dict(ownerHero=1), 3: dict(ownerHero=3)}
        for i in (16, 17, 18):
            self.rows[i].update(abilityId=i-15, accepted=True)
        self.levels = [90]*100

    def run_check(self, candidates=((-1, .31),)):
        check_neighbors(self.rows, self.catalog, {19:candidates}, self.levels)
        return self.rows[19]['accepted']

    def test_one_substitute_stays_unchanged(self):
        self.assertTrue(self.run_check())
        self.assertEqual(self.rows[19]['abilityId'], -1)
        self.assertEqual(self.rows[18]['abilityId'], 3)

    def test_mixed_skills_cannot_override_visual_leader(self):
        self.assertFalse(self.run_check(((-2,.31), (-1,.32))))

    def test_close_alternative_and_borderline_skill(self):
        self.levels[18] = 10
        self.rows[17].update(accepted=False, score=.15, margin=.055)
        self.assertTrue(self.run_check(((-2,.31), (-1,.33))))
        self.assertFalse(self.rows[17]['accepted'])

    def test_duplicate_skill_is_one_vote(self):
        self.rows[17]['abilityId'] = 1
        self.assertFalse(self.run_check())

    def test_dark_or_conflicting_portrait(self):
        self.assertFalse(self.run_check(((-2,.31), (-1,.48))))
        self.levels[19] = 15
        self.assertFalse(self.run_check())

    def test_existing_and_manual_decisions_win(self):
        self.rows[19].update(accepted=True)
        self.run_check()
        self.assertEqual(self.rows[19]['abilityId'], -2)
        self.rows[19].update(accepted=False, manual=True)
        self.assertFalse(self.run_check())
