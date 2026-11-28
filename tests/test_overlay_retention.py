"""System Python/PyQt6 checks without opening windows or capturing the game."""
import sys,unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import Mock,patch
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'overlay'))
from viewer import Overlay,Adapter


class RetentionTests(unittest.TestCase):
    def view(self):
        timer=Mock();timer.isActive.return_value=False
        return SimpleNamespace(data={'labels':[{'text':'center','side':False},
                    {'text':'52%','side':True},{'text':'AVG 51%  4/4','side':True}]},
                    grace=timer,update=Mock())

    def test_keeps_only_side_labels_and_sets_thirty_second_deadline(self):
        view=self.view()
        self.assertTrue(Overlay.keep_side_percentages(view))
        self.assertEqual([r['text'] for r in view.data['labels']],['52%','AVG 51%  4/4'])
        view.grace.start.assert_called_once_with(30000)
        view.grace.isActive.return_value=True
        self.assertTrue(Overlay.keep_side_percentages(view))
        view.grace.start.assert_called_once()

    def test_no_grace_without_side_data(self):
        view=self.view();view.data={'labels':[{'text':'center'}]}
        self.assertFalse(Overlay.keep_side_percentages(view))
        view.grace.start.assert_not_called()

    def test_session_exit_and_new_draft(self):
        view=Mock();view.keep_side_percentages.return_value=False
        with patch('viewer.QApplication.quit') as quit_app:
            Overlay.session_expired(view);quit_app.assert_called_once()
        view.keep_side_percentages.return_value=True
        with patch('viewer.QApplication.quit') as quit_app:
            Overlay.session_expired(view);quit_app.assert_not_called()
        adapter=Mock();adapter.parent.return_value=view
        Adapter.beginDraft(adapter)
        view.grace.stop.assert_called_once()
        view.lifetime.start.assert_called_once_with(435000)
        self.assertFalse(view.paused)
