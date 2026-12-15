"""Speed work from the Skydive comparison: look while you talk, the key-down picture, the lazy URL module and --speed."""
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import Mock, patch

import joeylistens

ROOT = Path(__file__).resolve().parents[1]


class EarlyReadTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory(); self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)
        for p in (patch.object(joeylistens, 'DIR', self.tmp.name), patch.object(joeylistens, 'PREFS', str(self.root / 'settings.json')),
                  patch.dict(joeylistens.TURN, {}, clear=True),
                  patch.dict(os.environ, JOEYLISTENS_ASK=self.tmp.name, JOEYLISTENS_AGENT='', JOEYLISTENS_CLIENT='claude')):
            p.start(); self.addCleanup(p.stop)
        self.note = self.root / 'note.txt'; self.note.write_text('hello')

    def verdict(self, event):
        with patch.object(joeylistens, 'wait_commit', return_value=False) as commit:
            return joeylistens.gate_verdict(event), commit

    def test_local_reads_start_before_the_words_are_confirmed(self):
        for event in ({'tool_name': 'Read', 'tool_input': {'file_path': str(self.note)}},
                      {'tool_name': 'Grep', 'tool_input': {'pattern': 'x', 'path': self.tmp.name}},
                      {'tool_name': 'Bash', 'tool_input': {'command': f'{joeylistens.ME} --window'}},
                      {'tool_name': 'Bash', 'tool_input': {'command': f'python3 {joeylistens.ME} --hands see'}}):
            with self.subTest(event=event):
                (ok, reason), commit = self.verdict(event)
                self.assertIsNot(ok, False, reason); commit.assert_not_called()

    def test_actions_pictures_and_the_web_still_wait(self):
        for event in ({'tool_name': 'Bash', 'tool_input': {'command': 'echo hi'}},
                      {'tool_name': 'Bash', 'tool_input': {'command': f'{joeylistens.ME} --look'}},
                      {'tool_name': 'Bash', 'tool_input': {'command': f'{joeylistens.ME} --hands click Export'}},
                      {'tool_name': 'Bash', 'tool_input': {'command': f'{joeylistens.ME} --search weather'}},
                      {'tool_name': 'Bash', 'tool_input': {'command': f'{joeylistens.ME} --window; rm -rf x'}},
                      {'tool_name': 'WebSearch', 'tool_input': {'query': 'x'}},
                      {'tool_name': 'Write', 'tool_input': {'file_path': str(self.note), 'content': 'x'}}):
            with self.subTest(event=event):
                (ok, reason), commit = self.verdict(event)
                self.assertIs(ok, False); self.assertIn('cancelled', reason); commit.assert_called()

    def test_other_clients_keep_waiting(self):
        self.assertFalse(joeylistens.early_read({'tool_name': 'Read', 'tool_input': {'file_path': str(self.note)}}, external=True))

    def test_hands_see_reads_mid_sentence_but_click_waits(self):
        seen = Mock(returncode=0, stdout='Window: Fixture\n', stderr='')
        with patch.object(joeylistens, 'wait_commit', return_value=False), patch.object(joeylistens, 'hands_call', return_value=seen) as call, \
             patch.object(joeylistens, 'with_icons', side_effect=lambda t: t):
            self.assertTrue(joeylistens.hands('see')[1]); call.assert_called_once()
            call.reset_mock()
            self.assertFalse(joeylistens.hands('click', 'Export')[1]); call.assert_not_called()


class ScreenTests(unittest.TestCase):
    def snap(self, alive=False):
        snap = Mock(shots=[('fake.jpg', 'Screen 1')]); snap.started = True
        snap.is_alive.side_effect = [alive, False] if alive else lambda: False
        return snap

    def test_always_ready_sends_the_picture_when_words_point_at_the_screen(self):
        readable = 'Readable document. ' * 20
        with patch.object(joeylistens, 'pref', return_value='see'):
            for task in ('what is this', "what's on my screen", 'fix this error', 'explain this chart', 'what am I looking at'):
                self.assertEqual(joeylistens.screen_for(task, self.snap(), readable), [('fake.jpg', 'Screen 1')], task)
            for task in ('answer this', 'fill this out', 'summarize that', 'open notes'):
                self.assertIsNone(joeylistens.screen_for(task, self.snap(), readable), task)

    def test_automatic_stays_text_first(self):
        with patch.object(joeylistens, 'pref', return_value='auto'):
            self.assertIsNone(joeylistens.screen_for('what is this', self.snap(), 'Readable document. ' * 20))

    def test_a_capture_still_running_is_waited_for_briefly_not_dropped(self):
        snap = self.snap(alive=True)
        with patch.object(joeylistens, 'pref', return_value='auto'):
            self.assertEqual(joeylistens.screen_for('help', snap, ''), [('fake.jpg', 'Screen 1')])
        snap.join.assert_called_once_with(joeylistens.SCREEN_WAIT)
        slow = Mock(shots=[]); slow.started = True; slow.is_alive.return_value = True
        with patch.object(joeylistens, 'pref', return_value='auto'):
            self.assertIsNone(joeylistens.screen_for('help', slow, ''))

    def test_settings_offer_always_ready(self):
        page = (ROOT / 'ui/settings.html').read_text()
        self.assertIn('data-v="see">Always ready</button>', page)


class StartupAndReportTests(unittest.TestCase):
    def test_url_module_loads_on_first_use_only(self):
        code = ('import sys; sys.path.insert(0, sys.argv[1]); import joeylistens; print("http.client" in sys.modules); '
                'joeylistens.urllib.request.Request; print("http.client" in sys.modules)')
        out = subprocess.run([sys.executable, '-c', code, str(ROOT)], capture_output=True, text=True, timeout=60,
                             env={**os.environ, 'JOEYLISTENS_DIR': tempfile.mkdtemp()})
        self.assertEqual(out.stdout.split(), ['False', 'True'], out.stderr)

    def test_speed_report_splits_by_kind_of_ask(self):
        rows = [{'task': 'mute', 'model': 'instant', 'path': 'model', 'secs': 0.1, 'done_secs': 0.09},
                {'task': 'hi', 'model': 'haiku', 'path': 'model', 'steps': 0, 'first_answer_secs': 1.2, 'done_secs': 1.5,
                 'step_times': [{'label': 'Reading front-window summary', 'added_before_model': 0.05}]},
                {'task': 'hi again', 'model': 'haiku', 'path': 'model', 'steps': 1, 'first_answer_secs': 0.8, 'done_secs': 1.0},
                {'task': 'book it', 'model': 'sonnet', 'path': 'model', 'steps': 4, 'first_answer_secs': 3.0, 'done_secs': 9.0},
                {'task': 'study mode', 'path': 'shortcut', 'model': 'haiku', 'done_secs': 0.4}]
        report = joeylistens.speed_report(rows)
        self.assertIn('instant command (1): done 0.09 / 0.09', report)
        self.assertIn('small AI ask (2): first words 1.20 / 1.20', report)
        self.assertIn('AI ask with tools (1): first words 3.00 / 3.00', report)
        self.assertIn('learned shortcut (1)', report)
        self.assertIn('front-window read added before the model: 0.05', report)
        self.assertEqual(joeylistens.speed_report([]), 'no asks logged yet')


if __name__ == '__main__':
    unittest.main()
