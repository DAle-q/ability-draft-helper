import unittest
from unittest.mock import patch
from pair_hints import panel_rows


class PanelTests(unittest.TestCase):
    def test_priority_and_grouping(self):
        options = [('deny', .58, 1, 2), ('deny', .61, 3, 4),
                   ('open', .59, 5, 6), ('open', .65, 4, 6),
                   ('open', .62, 6, 7), ('mine', .57, 8, 4)]
        with patch('pair_hints.pair_options', return_value=({}, options)):
            rows = panel_rows([])
        self.assertEqual([r['kind'] for r in rows], ['mine', 'open', 'deny'])
        self.assertEqual(rows[1]['anchor'], 6)
        self.assertEqual(rows[1]['partners'], [(4,.65), (7,.62), (5,.59)])
        self.assertEqual(rows[2]['partners'], [(4,.61)])
