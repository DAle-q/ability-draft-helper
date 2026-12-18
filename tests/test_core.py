"""Regression checks for the calibrated board and private manual corrections."""
import hashlib
import json
import tempfile
import unittest
from unittest.mock import patch

import numpy as np
from PIL import Image

from draft_layout import board_box, prepare_image, slots, side_slots
from recognizer import Recognizer, annotate


class CoreTests(unittest.TestCase):
    def test_reference_grid(self):
        image = prepare_image(Image.new('RGB', (5120, 1440)))
        self.assertEqual(board_box(5120, 1440), (1160, 36, 3912, 1404))
        self.assertEqual(image.size, (2752, 1368))
        board = slots(*image.size)
        players = side_slots(*image.size)
        self.assertEqual((len(board), sum(s[2] for s in board), len(players)), (60, 12, 40))
        # All 100 positions and player indices from the pre-refactor release.
        digest = hashlib.sha256(json.dumps(board + players).encode()).hexdigest()
        self.assertEqual(digest, '96e251fa486f025d49f3a7c6eb501fda82367c60079869ba8f2ed7e2e8a22d5c')

    def test_learning_survives_restart_and_moves_with_icon(self):
        with tempfile.TemporaryDirectory() as directory:
            engine = Recognizer(directory)
            board = Image.new('RGB', (2048, 1018))
            icon = Image.fromarray(np.random.default_rng(17).integers(
                40, 230, (12, 12, 3), dtype=np.uint8)).resize((48, 48))
            positions = slots(*board.size)
            for i in (0, 7):
                x, y, _ = positions[i]
                board.paste(icon, (int(x)-24, int(y)-24))
            first, second = [k for k, v in engine.rows.items() if k > 0 and v.get('isUltimate')][:2]
            slot = dict(x=positions[0][0], y=positions[0][1], hero=False)
            engine.learn(board, slot, first)
            engine = Recognizer(directory)
            with patch.object(engine.learning, 'read', wraps=engine.learning.read) as read:
                rows = engine.recognize(board)
                read.assert_called_once_with()
            for i in (0, 7):
                self.assertTrue(rows[i]['accepted'])
                self.assertEqual(rows[i]['abilityId'], first)
            self.assertEqual(annotate(board, rows, {}).size, board.size)
            engine.learn(board, slot, second)
            self.assertEqual(len(engine.learning.read()), 1)
            self.assertEqual(engine.recognize(board)[7]['abilityId'], second)
            with self.assertRaises(ValueError):
                engine.learn(Image.new('RGB', board.size), slot, first)
