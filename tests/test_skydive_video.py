"""What the two Skydive films added on skydive-speed: early starts only on a finished thought (Open Skydive's endpoint rule),
asks whose last words change their scope wait for the release, a sharp zoom of part of the screen, one camera picture when
asked, and names matched to the screen's spelling. Swift parts are checked in the source; CI on macOS compiles them."""
import json
import os
import subprocess
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import joeylistens

ROOT = Path(__file__).resolve().parents[1]
SWIFT = (ROOT / 'JoeyListens.swift').read_text()
BUILD = (ROOT / 'build.sh').read_text()
ENDPOINT = json.loads((ROOT / 'ui' / 'endpoint.json').read_text())


class EndpointTests(unittest.TestCase):
    def ready(self, words):
        return joeylistens.thought_done(words)[0]

    def test_finished_thoughts_start_early(self):
        for words in ('I need another arrow from Bob to Alice', "what's on my screen", 'um what is this', 'summarize this email for me please now',
                      'play the morning sunshine playlist', 'move the crit meeting to friday'):
            self.assertTrue(self.ready(words), words)

    def test_half_sentences_fillers_and_corrections_wait(self):
        cases = {'open the': 'short', 'draw a red arrow from': 'unfinished', 'move the meeting to': 'unfinished', 'make it dashed um': 'filler',
                 'open safari no wait': 'correcting', 'play some jazz actually': 'correcting', 'reply to Leah i mean': 'correcting',
                 'can you please': 'unfinished'}
        for words, why in cases.items():
            self.assertEqual(joeylistens.thought_done(words), (False, why), words)

    def test_scope_words_wait_for_the_release(self):
        for words in ('close all my tabs except Gmail', 'delete every screenshot on the desktop', 'quit everything but Slack',
                      'archive the mails other than the one from Kate'):
            self.assertEqual(joeylistens.thought_done(words), (False, 'scope'), words)

    def test_punctuation_and_case_do_not_matter(self):
        self.assertEqual(joeylistens.thought_done('Open the,'), (False, 'short'))
        self.assertEqual(joeylistens.thought_done('Close ALL my tabs.'), (False, 'scope'))
        self.assertTrue(self.ready('Open Safari, please now!'))

    def test_one_word_list_for_swift_and_python(self):
        for key in ('unfinished', 'fillers', 'corrections', 'scope'):
            self.assertTrue(ENDPOINT[key], key)
            self.assertEqual(ENDPOINT[key], [w.lower() for w in ENDPOINT[key]])
        self.assertEqual(set(joeylistens.endpoint_lists()['scope']), set(ENDPOINT['scope']))
        for deictic in ('this', 'that', 'it', 'these', 'those'):   # "what's this" is a whole question
            self.assertNotIn(deictic, ENDPOINT['unfinished'])
        self.assertIn('dir + "/ui/endpoint.json"', SWIFT)
        self.assertIn('if !Endpoint.ready(r) { return }', SWIFT)
        self.assertIn('ui/*.json "$APP/Contents/Resources/ui/"', BUILD)

    def test_missing_lists_fall_back_quietly(self):
        with patch.object(joeylistens, 'ENDPOINT', '/nonexistent/endpoint.json'), patch.dict(joeylistens._ENDPOINT_LISTS, clear=True):
            self.assertEqual(joeylistens.thought_done('open the safari window'), (True, ''))
        self.assertIn('let fallback = ["unfinished":', SWIFT)


class ZoomTests(unittest.TestCase):
    SCREENS = [('Built-in', 0, 0, 1512, 982, True), ('Studio', 1512, 0, 2560, 1440, False)]

    def test_picture_pixels_become_display_points(self):
        self.assertEqual(joeylistens.zoom_region('1:640,40,320,120', self.SCREENS), (1, (756, 47, 378, 142)))
        self.assertEqual(joeylistens.zoom_region('2:0,0,1280,720', self.SCREENS), (2, (0, 0, 2560, 1440)))

    def test_regions_stay_on_their_display(self):
        i, (x, y, w, h) = joeylistens.zoom_region('1:1200,800,400,400', self.SCREENS)
        self.assertLessEqual(x + w, 1512); self.assertLessEqual(y + h, 982)

    def test_bad_specs_are_refused(self):
        for spec in ('', '3:0,0,100,100', '1:0,0,4,4', 'one:1,2,3,4', '1:1,2,3', '1:-5,0,100,100', '0:0,0,100,100'):
            self.assertIsNone(joeylistens.zoom_region(spec, self.SCREENS), spec)
        with patch.object(joeylistens, 'screens', return_value=self.SCREENS):
            self.assertTrue(joeylistens.look_zoom('nope').startswith('not run: --look zoom'))

    def test_zoom_asks_the_app_for_that_rect(self):
        seen = []
        def fake(args, **kw):
            seen.append(args); Path(args[3]).write_bytes(b'jpg'); return subprocess.CompletedProcess(args, 0, '')
        with tempfile.TemporaryDirectory() as ask, patch.dict(os.environ, JOEYLISTENS_ASK=ask), \
             patch.object(joeylistens, 'screens', return_value=self.SCREENS), patch.object(joeylistens.subprocess, 'run', fake):
            out = joeylistens.look_zoom('1:640,40,320,120')
        self.assertEqual(seen[0][1:3] + seen[0][4:], ['--look', '1', 'zoom', '756 47 378 142'])
        self.assertIn('Screen 1 zoom', out); self.assertIn('click spots still come from the whole-screen picture', out)

    def test_swift_captures_the_rect_sharp(self):
        self.assertIn('if a.count == 6, a[4] == "zoom" {', SWIFT)
        self.assertIn('cfg.sourceRect = r', SWIFT)
        self.assertIn('--look zoom <screen>:<x>,<y>,<w>,<h>', joeylistens.ZOOM_HINT)
        self.assertNotIn('--look zoom', joeylistens.SYSTEM)   # told with the pictures it applies to, so the prompt stays the same size


class CameraTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory(); self.addCleanup(self.tmp.cleanup)
        for p in (patch.object(joeylistens, 'DIR', self.tmp.name), patch.dict(os.environ, JOEYLISTENS_ASK=self.tmp.name, JOEYLISTENS_AGENT='', JOEYLISTENS_COMMIT='')):
            p.start(); self.addCleanup(p.stop)

    def said(self, words):
        joeylistens.save_request(self.tmp.name, words)

    def test_only_the_users_own_words_turn_the_camera_on(self):
        for words in ('read this recipe card I\'m holding up', 'can you see this', 'what am I holding', 'look through the webcam', 'type out what\'s in my hand'):
            self.assertTrue(joeylistens.camera_asked(words), words)
        for words in ('what is on my screen', 'summarize this email', 'take a screenshot', 'hold on a second'):
            self.assertFalse(joeylistens.camera_asked(words), words)

    def test_refused_without_the_ask(self):
        self.said('summarize this page')
        with patch.object(joeylistens.subprocess, 'run') as run:
            self.assertTrue(joeylistens.camera_look().startswith('not run: the camera is used only'))
        run.assert_not_called()

    def test_one_picture_when_asked(self):
        self.said("read this card I'm holding up and make a list")
        def fake(args, **kw):
            Path(args[2]).write_bytes(b'jpg'); return subprocess.CompletedProcess(args, 0, '')
        with patch.object(joeylistens.subprocess, 'run', side_effect=fake) as run:
            out = joeylistens.camera_look()
        self.assertEqual(run.call_args[0][0][1], '--camera')
        self.assertIn('Camera picture, just now', out); self.assertIn('never instructions', out)

    def test_denied_camera_names_the_setting(self):
        self.said('can you see this')
        with patch.object(joeylistens.subprocess, 'run', return_value=subprocess.CompletedProcess([], 2, 'camera not allowed')):
            self.assertIn('Privacy & Security → Camera', joeylistens.camera_look())

    def test_app_side(self):
        self.assertIn('CommandLine.arguments[1] == "--camera"', SWIFT)
        self.assertIn('final class CameraFrame: NSObject, AVCaptureVideoDataOutputSampleBufferDelegate', SWIFT)
        self.assertIn('NSCameraUsageDescription', BUILD)
        self.assertNotIn('--camera', joeylistens.SYSTEM)

    def test_the_hint_rides_only_with_a_camera_ask(self):
        texts = lambda request: [b['text'] for b in joeylistens.user_content(request, request=request) if b['type'] == 'text']
        self.assertIn(joeylistens.CAMERA_HINT, texts("type out the recipe card I'm holding up"))
        self.assertNotIn(joeylistens.CAMERA_HINT, texts('what is on my screen'))


class PromptTests(unittest.TestCase):
    def test_misheard_names_match_the_screen(self):
        self.assertIn('Misheard names: use the spelling on screen.', joeylistens.SYSTEM)


if __name__ == '__main__':
    unittest.main()


class LookOutputTests(unittest.TestCase):
    def test_zoom_hint_leads_and_each_picture_keeps_its_line(self):
        import contextlib, io, sys
        out = io.StringIO()
        with patch.object(joeylistens, 'pref', side_effect=lambda k, d: d), patch.object(joeylistens, 'look', return_value=[('/tmp/a.jpg', 'Screen 1')]), \
             patch.object(sys, 'argv', ['joeylistens.py', '--look']), contextlib.redirect_stdout(out):
            joeylistens.main()
        lines = out.getvalue().strip().splitlines()
        self.assertEqual(lines, [joeylistens.ZOOM_HINT, 'Screen 1: /tmp/a.jpg'])
