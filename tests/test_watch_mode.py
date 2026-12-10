"""Do it while I watch: the offer, the switch to front work, and the user taking over."""
import io
import contextlib
import os
import tempfile
import unittest
from unittest.mock import patch, Mock

import atticus


class WatchModeTests(unittest.TestCase):
    def setUp(self):
        self.ask = tempfile.mkdtemp()
        self.env = patch.dict(os.environ, {'ATTICUS_ASK': self.ask, 'ATTICUS_REQUEST': 'help me draw a cube'})
        self.env.start(); os.environ.pop('ATTICUS_AGENT', None)

    def tearDown(self):
        self.env.stop()

    def test_words_ask_to_watch(self):
        for words in ('draw it for me while I watch', 'you do it', 'show me by doing'):
            self.assertTrue(atticus.WATCH_ASK.search(words), words)
        for words in ('help me draw a cube', 'teach me step by step', 'watch this video'):
            self.assertFalse(atticus.WATCH_ASK.search(words), words)

    def test_picking_the_offer_turns_on_front_work(self):
        self.assertFalse(atticus.watching())
        with patch.object(atticus, 'ask_user', return_value='0'), contextlib.redirect_stdout(io.StringIO()) as out:
            atticus.pick('Want me to do it while you watch?', ['Do it while I watch', 'Teach me step by step'])
        self.assertIn('Act with', out.getvalue())
        self.assertTrue(atticus.watching()); self.assertTrue(atticus.wants_focus())

    def test_teach_choice_changes_nothing(self):
        with patch.object(atticus, 'ask_user', return_value='1'), contextlib.redirect_stdout(io.StringIO()) as out:
            atticus.pick('Want me to do it while you watch?', ['Do it while I watch', 'Teach me step by step'])
        self.assertEqual(out.getvalue().strip(), 'Teach me step by step')
        self.assertFalse(atticus.watching())

    def test_takeover_stops_every_later_action(self):
        open(os.path.join(self.ask, 'watch-stopped'), 'a').close()
        with patch.object(atticus, 'wait_commit', return_value=True), patch.object(atticus, 'hands_action') as act:
            text, ok = atticus.hands('click', 'Shapes')
        self.assertFalse(ok); self.assertIn(atticus.TAKEOVER, text); act.assert_not_called()

    def test_helper_gets_the_watch_flag(self):
        open(os.path.join(self.ask, 'watch-requested'), 'a').close()
        with patch.object(atticus, 'hands_pin', return_value=('0', False)):
            env, _ = atticus.hands_env(['click', 'Shapes'])
        self.assertEqual((env['ATTICUS_WATCH'], env['ATTICUS_FOCUS_REQUESTED']), ('1', '1'))


if __name__ == '__main__':
    unittest.main()
