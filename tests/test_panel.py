import unittest
from unittest.mock import patch
from pair_hints import panel_rows, ranking_score, possible_third, ROWS


class PanelTests(unittest.TestCase):
    def test_priority_and_grouping(self):
        options = [('deny', .58, 1, 2), ('deny', .61, 3, 4),
                   ('open', .59, 6, 5), ('open', .65, 6, 4),
                   ('open', .62, 6, 7), ('mine', .57, 8, 4)]
        options = [(*option, option[1]) for option in options]
        with patch('pair_hints.pair_options', return_value=({}, options)), patch('pair_hints.earlier_pick', return_value=None):
            rows = panel_rows([])
        self.assertEqual([r['kind'] for r in rows], ['mine', 'open', 'deny'])
        self.assertEqual(rows[1]['anchor'], 6)
        self.assertEqual(rows[1]['partners'], [(4,.65), (7,.62), (5,.59)])
        self.assertEqual(rows[2]['partners'], [(4,.61)])

    def test_sample_size_and_hero_penalty(self):
        with patch('pair_hints.ROWS', {i: {'winrate': .5} for i in [-1, 1, 2]}):
            reliable = ranking_score(1, 2, .60, 1800)
            self.assertGreater(reliable, ranking_score(1, 2, .65, 300))
            self.assertGreater(reliable, ranking_score(-1, 2, .60, 1800))

    def test_counterspell_keeps_raw_rates(self):
        self.assertTrue(possible_third(-7, 7314))
        picks = [dict(ROWS[k], accepted=True) for k in (7314, -7, 5025)]
        picks[0]['player'] = 0
        partners = panel_rows(picks, 0)[0]['partners']
        self.assertEqual([(k, round(w*100, 1)) for k, w in partners],
                         [(5025, 65.1), (-7, 63.0)])

    def test_sort_both_rows_and_partners_by_score(self):
        options = [('open', .69, 1, 2, .53), ('open', .60, 1, 3, .56),
                   ('open', .64, 4, 5, .57)]
        with patch('pair_hints.pair_options', return_value=({}, options)), patch('pair_hints.earlier_pick', return_value=None):
            rows = panel_rows([])
        self.assertEqual(rows[0]['anchor'], 4)
        self.assertEqual(rows[1]['partners'], [(3, .60), (2, .69)])

    def test_first_pick_is_specific_to_each_open_pair(self):
        picks = [dict(ROWS[k], accepted=True) for k in (-15, 5116, 5114)]
        rows = panel_rows(picks)
        self.assertEqual([r['anchor'] for r in rows], [5116, -15])
        self.assertEqual(rows[0]['partners'][0][0], -15)
        self.assertEqual(rows[0]['solo'], ROWS[5116]['winrate'])
        picks[0]['player'] = 0
        self.assertEqual(panel_rows(picks, 0)[0]['anchor'], -15)

    def test_late_draft(self):
        picks = [dict(ROWS[k], accepted=True, player=3) for k in (-87, 343, 5073)]
        picks += [dict(ROWS[k], accepted=True) for k in (5116, -15, 5085, 5082)]
        rows = panel_rows(picks, 3)
        self.assertEqual(rows[0]['anchor'], 5073)
        self.assertEqual(rows[0]['partners'][0][0], 5116)
        self.assertEqual(rows[-1]['kind'], 'solo')
        self.assertEqual({k for k, _ in rows[-1]['partners']}, {5116, 5082})
        with patch('pair_hints.PAIRS', {}):
            self.assertEqual(panel_rows(picks, 3)[0]['kind'], 'solo')
        picks.extend(dict(ROWS[k], accepted=True, player=3) for k in (1224, 5114))
        self.assertEqual(panel_rows(picks, 3), [])
