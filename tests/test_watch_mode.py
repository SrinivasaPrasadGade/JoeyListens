"""Do it while I watch: the offer, the switch to front work, and the user taking over."""
import io
import contextlib
import os
import tempfile
import unittest
from unittest.mock import patch, Mock

import joeylistens


class WatchModeTests(unittest.TestCase):
    def setUp(self):
        self.ask = tempfile.mkdtemp()
        self.env = patch.dict(os.environ, {'JOEYLISTENS_ASK': self.ask, 'JOEYLISTENS_REQUEST': 'help me draw a cube'})
        self.env.start(); os.environ.pop('JOEYLISTENS_AGENT', None)

    def tearDown(self):
        self.env.stop()

    def test_words_ask_to_watch(self):
        for words in ('draw it for me while I watch', 'you do it', 'show me by doing'):
            self.assertTrue(joeylistens.WATCH_ASK.search(words), words)
        for words in ('help me draw a cube', 'teach me step by step', 'watch this video'):
            self.assertFalse(joeylistens.WATCH_ASK.search(words), words)

    def test_picking_the_offer_turns_on_front_work(self):
        self.assertFalse(joeylistens.watching())
        with patch.object(joeylistens, 'ask_user', return_value='0'), contextlib.redirect_stdout(io.StringIO()) as out:
            joeylistens.pick('Want me to do it while you watch?', ['Do it while I watch', 'Teach me step by step'])
        self.assertIn('Act with', out.getvalue())
        self.assertTrue(joeylistens.watching()); self.assertTrue(joeylistens.wants_focus())

    def test_teach_choice_changes_nothing(self):
        with patch.object(joeylistens, 'ask_user', return_value='1'), contextlib.redirect_stdout(io.StringIO()) as out:
            joeylistens.pick('Want me to do it while you watch?', ['Do it while I watch', 'Teach me step by step'])
        self.assertEqual(out.getvalue().strip(), 'Teach me step by step')
        self.assertFalse(joeylistens.watching())

    def test_takeover_stops_every_later_action(self):
        open(os.path.join(self.ask, 'watch-stopped'), 'a').close()
        with patch.object(joeylistens, 'wait_commit', return_value=True), patch.object(joeylistens, 'hands_action') as act:
            text, ok = joeylistens.hands('click', 'Shapes')
        self.assertFalse(ok); self.assertIn(joeylistens.TAKEOVER, text); act.assert_not_called()

    def test_helper_gets_the_watch_flag(self):
        open(os.path.join(self.ask, 'watch-requested'), 'a').close()
        with patch.object(joeylistens, 'hands_pin', return_value=('0', False)):
            env, _ = joeylistens.hands_env(['click', 'Shapes'])
        self.assertEqual((env['JOEYLISTENS_WATCH'], env['JOEYLISTENS_FOCUS_REQUESTED']), ('1', '1'))


if __name__ == '__main__':
    unittest.main()
