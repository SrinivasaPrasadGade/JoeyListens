"""The Skydive features built on skydive-speed: Live screen, voice straight to the model, colours, pointer speed,
Esc twice to stop and the always-ask safety tier. Swift parts are checked in the source; CI on macOS compiles them."""
import io
import json
import os
import re
import tempfile
import threading
import time
import unittest
from pathlib import Path
from unittest.mock import patch

import joeylistens

ROOT = Path(__file__).resolve().parents[1]
SWIFT = (ROOT / 'JoeyListens.swift').read_text()
SETTINGS = (ROOT / 'ui' / 'settings.html').read_text()
TOKENS = (ROOT / 'ui' / 'tokens.css').read_text()


class Base(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory(); self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)
        for p in (patch.object(joeylistens, 'DIR', self.tmp.name), patch.object(joeylistens, 'PREFS', str(self.root / 'settings.json')),
                  patch.dict(os.environ, JOEYLISTENS_ASK=self.tmp.name, JOEYLISTENS_AGENT='', GEMINI_API_KEY='', OPENAI_API_KEY='')):
            p.start(); self.addCleanup(p.stop)

    def prefs(self, **values):
        (self.root / 'settings.json').write_text(json.dumps(values))


class SafetyTierTests(Base):
    def test_sends_deletes_payments_and_security_always_ask(self):
        self.prefs(safe=False)
        for q in ('Send this?', 'Delete something?', 'Buy this?', 'Run a downloaded script?', joeylistens.SECURITY_Q):
            self.assertTrue(joeylistens.always_ask(q), q)
        self.assertTrue(joeylistens.always_ask(labels='Send message'))
        self.assertTrue(joeylistens.always_ask(labels='Move to Trash'))
        self.assertFalse(joeylistens.always_ask(labels='Open file'))
        self.assertFalse(joeylistens.always_ask('Run outside the safe folder?'))

    def test_the_user_can_turn_it_off_in_settings(self):
        self.prefs(alwaysAsk=False)
        self.assertFalse(joeylistens.always_ask('Send this?'))

    def test_security_commands_are_caught(self):
        for cmd in ('security find-generic-password -s x -w', 'csrutil disable', 'cat ~/.ssh/id_ed25519', 'tccutil reset All',
                    'spctl --master-disable', 'dscl . -passwd /Users/me'):
            self.assertEqual(joeylistens.security_probe(cmd), joeylistens.SECURITY_Q, cmd)
        for cmd in ('ls ~/Documents', 'echo security is good', 'git status'):
            self.assertEqual(joeylistens.security_probe(cmd), '', cmd)

    def test_a_voice_or_a_page_cannot_switch_it_off_or_turn_on_the_paid_voice(self):
        with patch.object(joeylistens.subprocess, 'run'), patch('sys.stdout', new_callable=io.StringIO) as out:
            joeylistens.set_switch('always ask before sending', 'off')
            joeylistens.set_switch('voice straight to the model', 'gemini')
        self.assertIn('Only you can turn that off', out.getvalue())
        self.assertIn('uses your paid key', out.getvalue())
        self.assertFalse((self.root / 'settings.json').exists())


class PointerSpeedTests(Base):
    def test_the_setting_reaches_the_hands_helper(self):
        for name, factor in (('slow', '1.6'), ('normal', '1'), ('fast', '0.55'), ('instant', '0.15')):
            self.prefs(pointerSpeed=name)
            with patch.object(joeylistens, 'hands_pin', return_value=('', False)), patch.object(joeylistens, 'watching', return_value=True):
                env, _ = joeylistens.hands_env(['click', 'OK'])
            self.assertEqual(env['JOEYLISTENS_POINTER_SPEED'], factor)

    def test_swift_glide_uses_it_within_limits(self):
        self.assertIn('environment["JOEYLISTENS_POINTER_SPEED"]', SWIFT)
        self.assertRegex(SWIFT, r'let seconds = seconds \* min\(3, max\(0\.05,')


class LiveScreenTests(Base):
    def picture(self, name):
        p = self.root / name; p.write_bytes(b'jpg'); return str(p)

    def test_keeps_the_newest_picture_and_removes_old_ones(self):
        made, stop = [], threading.Event()
        def capture():
            made.append(self.picture(f'shot{len(made)}.jpg'))
            if len(made) == 3: stop.set()
            return [(made[-1], 'Display 1')]
        joeylistens.keep_live(stop, capture=capture, every=0.01)
        self.assertEqual(len(made), 3)
        self.assertFalse(any(os.path.exists(p) for p in made), 'pictures outlived the ask')
        self.assertFalse(os.path.exists(joeylistens.live_index()))

    def test_live_shots_are_fresh_copies(self):
        shot = self.picture('live.jpg')
        joeylistens.private_json(joeylistens.live_index(), {'at': time.time(), 'shots': [(shot, 'Display 1')]})
        copies = joeylistens.live_shots()
        self.assertEqual(len(copies), 1)
        self.assertNotEqual(copies[0][0], shot); self.assertEqual(Path(copies[0][0]).read_bytes(), b'jpg')
        joeylistens.private_json(joeylistens.live_index(), {'at': time.time() - 5, 'shots': [(shot, 'Display 1')]})
        self.assertEqual(joeylistens.live_shots(), [], 'a stale picture must not stand in for the screen')

    def test_settings_offer_live(self):
        self.assertIn('<button data-v="live">Live</button>', SETTINGS)


class FakeResponse(io.BytesIO):
    def __enter__(self): return self
    def __exit__(self, *a): return False


class DirectVoiceTests(Base):
    def setUp(self):
        super().setUp()
        self.clip = self.root / 'joeylistens-voice-test.wav'; self.clip.write_bytes(b'RIFF....WAVE')
        self.sent = []

    def post(self, reply):
        def send(req, timeout):
            self.sent.append(req); return FakeResponse(json.dumps(reply).encode())
        return send

    def test_off_by_default_and_without_a_key(self):
        self.assertIsNone(joeylistens.direct_ask(str(self.clip), post=self.post({})))
        self.prefs(directVoice='gemini')
        with patch.object(joeylistens.subprocess, 'run', side_effect=OSError):
            self.assertIsNone(joeylistens.direct_ask(str(self.clip), post=self.post({})))
        self.assertEqual(self.sent, [])

    def test_gemini_answers_a_question(self):
        self.prefs(directVoice='gemini')
        with patch.dict(os.environ, GEMINI_API_KEY='test-key'):
            out = joeylistens.direct_ask(str(self.clip), context='Front app: Safari', post=self.post(
                {'candidates': [{'content': {'parts': [{'text': 'It is 4 PM in Tokyo.'}]}}]}))
        self.assertEqual(out, ('answer', 'It is 4 PM in Tokyo.', 'gemini-2.5-flash'))
        req = self.sent[0]
        self.assertEqual(req.get_header('X-goog-api-key'), 'test-key')
        body = json.loads(req.data)
        self.assertEqual(body['contents'][0]['parts'][1]['inline_data']['mime_type'], 'audio/wav')

    def test_openai_hands_actions_back(self):
        self.prefs(directVoice='openai')
        with patch.dict(os.environ, OPENAI_API_KEY='test-key'):
            out = joeylistens.direct_ask(str(self.clip), post=self.post({'choices': [{'message': {'content': '[ACT]'}}]}))
        self.assertEqual(out[0], 'act')
        body = json.loads(self.sent[0].data)
        self.assertEqual(body['messages'][1]['content'][1]['type'], 'input_audio')
        self.assertEqual(self.sent[0].get_header('Authorization'), 'Bearer test-key')

    def test_a_failure_falls_back_to_the_usual_path(self):
        self.prefs(directVoice='gemini')
        def broken(req, timeout): raise OSError('offline')
        with patch.dict(os.environ, GEMINI_API_KEY='test-key'):
            self.assertIsNone(joeylistens.direct_ask(str(self.clip), post=broken))

    def test_only_a_clip_joeylistens_named_is_read(self):
        tmp = tempfile.gettempdir()
        self.assertTrue(joeylistens.voice_clip_path(os.path.join(tmp, 'joeylistens-voice-1A2B.wav')))
        for bad in ('/etc/joeylistens-voice-1.wav', os.path.join(tmp, 'notes.wav'), os.path.join(tmp, '../etc/joeylistens-voice-1.wav'), 42):
            self.assertIsNone(joeylistens.voice_clip_path(bad), bad)

    def test_no_key_is_kept_in_the_code(self):
        source = (ROOT / 'joeylistens.py').read_text() + SWIFT
        self.assertIsNone(re.search(r'AIza[\w-]{20,}|sk-[A-Za-z0-9]{20,}', source))

    def test_swift_records_the_clip_only_when_on(self):
        self.assertIn('final class DirectClip', SWIFT)
        self.assertIn('["gemini", "openai"].contains(Prefs.str("directVoice")) ? DirectClip() : nil', SWIFT)
        self.assertIn('request["audio"] = clip.path', SWIFT)
        self.assertIn('[.posixPermissions: 0o600]', SWIFT)
        self.assertIn('"directVoice": "off"', SWIFT)


class ColourAndStopTests(unittest.TestCase):
    def test_each_colour_choice_has_its_tokens(self):
        rows = joeylistens.picks()
        self.assertIn('overlayColors', rows)
        for value in rows['overlayColors'][1].values():
            if value != 'onebit': self.assertIn(f':root[data-colors="{value}"]', TOKENS)
        self.assertIn('"overlayColors": "onebit"', SWIFT)
        self.assertIn('data-colors=', SWIFT)
        self.assertIn('if k == "overlayColors" { recolour(', SWIFT)

    def test_new_settings_are_readable_by_voice(self):
        self.assertIn('pointerSpeed', joeylistens.picks())
        self.assertIn('directVoice', joeylistens.picks())
        self.assertIn('alwaysAsk', joeylistens.switches())

    def test_esc_twice_in_any_app_stops(self):
        self.assertIn('guard e.keyCode == 53, let self, self.busy', SWIFT)
        self.assertIn('if now.timeIntervalSince(escAt) < 0.6 { escAt = .distantPast; self.cancel() }', SWIFT)


if __name__ == '__main__':
    unittest.main()
