import unittest
from unittest.mock import patch
from highlights import select_highlights


def choice(ident, rate, **extra):
    return dict(abilityId=ident, winrate=rate, accepted=True, hero=ident < 0, **extra)


class HighlightTests(unittest.TestCase):
    def test_top_choices_exclude_owned_unknown_and_duplicate_icons(self):
        rows=[choice(1,.51), choice(-2,.59), choice(3,.54), choice(4,.55),
              choice(-2,.59), choice(5,.99,player=0)]
        rows.append(dict(choice(6,.98),accepted=False))
        with patch('highlights.stats', return_value={}):
            self.assertEqual(select_highlights(rows),{1:'top',3:'top',2:'top'})

    def test_late_hints_require_good_rate_late_position_and_skill(self):
        rows=[choice(i,rate) for i,rate in enumerate([.60,.59,.58,.56,.55,.54,.53,.52,.50],1)]
        rows.append(choice(-10,.57))
        stats={r['abilityId']:{'avgPickPosition':20} for r in rows}
        stats[5]['avgPickPosition']=4
        with patch('highlights.stats',return_value=stats):
            marks=select_highlights(rows)
        self.assertEqual({i for i,m in marks.items() if m=='late'},{3,5,6})
        self.assertEqual(sum(m=='top' for m in marks.values()),3)
        self.assertNotIn(9,marks)

    def test_no_guesses_or_missing_statistics(self):
        with patch('highlights.stats',return_value={}):
            self.assertEqual(select_highlights([]),{})
            self.assertEqual(select_highlights([choice(i,.55) for i in range(5)]),
                             {0:'top',1:'top',2:'top'})
