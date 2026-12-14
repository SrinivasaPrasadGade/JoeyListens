"""The screen map: what is where on screen, so drawings keep off what matters."""
import json
import subprocess
import unittest
from pathlib import Path
from unittest.mock import patch

import joeylistens

ROOT = Path(__file__).resolve().parents[1]
DISPLAY = [0, 0, 1728, 1117]
# Recorded from `JoeyListens --map` over Google Images "muscle anatomy" (Dec 12): the browser in front, a chat app beside it.
FIXTURE = {'regions': [
    {'kind': 'window', 'rect': [0, 38, 1728, 1079], 'text': 'Safari', 'front': True},
    {'kind': 'window', 'rect': [1300, 100, 420, 700], 'text': 'Messages', 'front': False},
    {'kind': 'image', 'rect': [178.5, 86, 128.5, 180], 'text': 'Muscular system | Visible Body'},
    {'kind': 'image', 'rect': [180, 90, 120, 170], 'text': 'Muscular system'},   # the same picture, nested
    {'kind': 'text', 'rect': [20, 400, 300, 200]},
    {'kind': 'image', 'rect': [-400, 50, 200, 200], 'text': 'off screen'},
]}


class ScreenMapTests(unittest.TestCase):
    def test_helper_output_is_read_and_checked(self):
        bad = {'regions': FIXTURE['regions'] + [{'kind': 'nonsense', 'rect': [0, 0, 9, 9]}, {'kind': 'image', 'rect': [1, 2]}]}
        with patch.object(subprocess, 'run', return_value=subprocess.CompletedProcess([], 0, stdout=json.dumps(bad))):
            self.assertEqual(len(joeylistens.screen_map()), len(FIXTURE['regions']))
        with patch.object(subprocess, 'run', side_effect=subprocess.TimeoutExpired('x', 1)): self.assertEqual(joeylistens.screen_map(), [])
        with patch.object(subprocess, 'run', return_value=subprocess.CompletedProcess([], 0, stdout='not json')): self.assertEqual(joeylistens.screen_map(), [])

    def test_regions_rank_clip_and_drop_the_front_window(self):
        regions = joeylistens.screen_regions(FIXTURE['regions'], DISPLAY, near=(240, 170))
        kinds = [g['kind'] for g in regions]
        self.assertEqual(kinds, ['image', 'text', 'window'])   # the nested copy, the off-screen picture and the front window are gone
        self.assertEqual(regions[0]['text'], 'Muscular system | Visible Body')
        pointed = joeylistens.screen_regions([{'kind': 'pointed', 'rect': [500, 500, 100, 100]}] + FIXTURE['regions'], DISPLAY)
        self.assertEqual(pointed[0]['kind'], 'pointed')
        self.assertLessEqual(len(joeylistens.screen_regions([{'kind': 'text', 'rect': [i * 50, 0, 40, 40]} for i in range(30)], DISPLAY)), 8)

    def test_label_is_in_picture_pixels_numbered_and_short(self):
        regions = joeylistens.screen_regions(FIXTURE['regions'], DISPLAY, near=(240, 170))
        label = joeylistens.regions_label(regions, DISPLAY, (1280, 827))
        self.assertIn('image 1 132,64-227,197 "Muscular system | Visible Body"', label)
        self.assertIn('window 1', label)
        many = [{'kind': 'text', 'rect': [i, i, 300, 300], 'text': 'x' * 80} for i in range(20)]
        self.assertLessEqual(len(joeylistens.regions_label(many, DISPLAY, (1280, 827))), 460)
        self.assertEqual(joeylistens.regions_label([], DISPLAY, (1280, 827)), '')

    def test_vision_fills_in_when_accessibility_sees_no_picture(self):
        spots = joeylistens.salient_regions('window\nsalient 128 80 256 160\npointed\n', DISPLAY, (1280, 827))
        self.assertEqual(len(spots), 1)
        self.assertAlmostEqual(spots[0]['rect'][0], 172.8); self.assertAlmostEqual(spots[0]['rect'][2], 345.6)
        text_only = [{'kind': 'text', 'rect': [0, 0, 300, 300]}]
        self.assertEqual(joeylistens.regions_with_fallback(text_only, spots, DISPLAY), text_only + spots)
        self.assertEqual(joeylistens.regions_with_fallback(FIXTURE['regions'], spots, DISPLAY), FIXTURE['regions'])   # AX found the photo
        self.assertEqual(joeylistens.salient_regions('', DISPLAY, (1280, 827)), [])

    def test_swift_has_a_bounded_map_helper(self):
        swift = (ROOT / 'JoeyListens.swift').read_text()
        self.assertIn('CommandLine.arguments.dropFirst() == ["--map"]', swift)
        self.assertIn('static func regions(budget: TimeInterval = 0.15, nodes: Int = 300)', swift)
        self.assertIn('+ (r.keepOut ?? []).filter { $0.count == 4 }.map(Self.rect)   // labels keep off', swift)
        self.assertIn('backdrop:card.map { c in kept.contains { $0.intersects(c) } } ?? false', swift)   # a 3D card over a photo gets a faint sheet
        self.assertIn('web.run("scene3d.setKeepOut(', swift)
        self.assertIn('VNGenerateAttentionBasedSaliencyImageRequest()', swift)
        self.assertIn('setKeepOut(rects)', (ROOT / 'ui' / 'scene3d.html').read_text())


class KeepOutTests(unittest.TestCase):
    FAN = '[DRAW:3d {"title":"Fan","parts":[{"name":"hub","shape":"cylinder","size":[1,1,1]}]}]'

    def inline(self, root, snapshot):
        (root / 'draw-screens.json').write_text(json.dumps(snapshot))
        return joeylistens.InlineDrawing()

    def run_with(self, snapshot, tag='[DRAW:sketch <svg viewBox="0 0 600 380"><circle cx="9" cy="9" r="5"/></svg>]'):
        from tests import scratch_dir
        root = scratch_dir(self)
        with patch.dict('os.environ', {'JOEYLISTENS_ASK': str(root), 'JOEYLISTENS_SCREEN': 'Main'}), patch.object(joeylistens, 'DIR', str(root)):
            inline = self.inline(root, snapshot); inline.shapes(tag)
            return inline, inline.payload([{'say': 'x', 'shapes': []}])

    def test_no_subject_named_the_card_goes_beside_the_main_picture(self):
        photo = [500, 60, 400, 400]   # right where the usual spot would be
        inline, payload = self.run_with({'screens': {'1': {'frame': DISPLAY, 'pixels': [3456, 2234], 'name': 'Main', 'regions': [{'kind': 'image', 'rect': photo}]}}})
        self.assertEqual(joeylistens._overlap(inline.card, photo), 0)
        self.assertEqual(payload['keepOut'][0], photo)

    def test_the_usual_spot_moves_off_other_kept_areas(self):
        video, other = [400, 40, 900, 500], [0, 600, 500, 500]
        regions = [{'kind': 'video', 'rect': video}, {'kind': 'window', 'rect': other}]
        inline, payload = self.run_with({'screens': {'1': {'frame': DISPLAY, 'pixels': [3456, 2234], 'name': 'Main', 'regions': regions}}, 'pointed': [1400, 900, 100, 100]})
        for r in (video, other): self.assertEqual(joeylistens._overlap(inline.card, r), 0, inline.card)
        self.assertIn(video, payload['keepOut']); self.assertIn(other, payload['keepOut'])

    def test_nothing_on_screen_still_keeps_the_card_clear_of_the_notch(self):
        inline, payload = self.run_with({'screens': {'1': {'frame': DISPLAY, 'pixels': [3456, 2234], 'name': 'Main'}}})
        self.assertEqual(joeylistens._overlap(inline.card, joeylistens.notch_zone(DISPLAY)), 0)   # the old centred spot sat under the notch's words
        self.assertAlmostEqual(inline.card[0] + inline.card[2] / 2, DISPLAY[0] + DISPLAY[2] / 2, delta=DISPLAY[2] / 4)   # still near the middle
        self.assertNotIn('keepOut', payload)   # the notch is placement's business, not something the card explains


    def test_about_names_a_listed_region(self):
        self.assertEqual(joeylistens.parse_draw('[DRAW:about image 2]'), {'screen': None, 'about': ['image', 2], 'shapes': []})
        self.assertEqual(joeylistens.parse_draw('[DRAW:about video 1:screen 2]')['screen'], 2)
        self.assertEqual(joeylistens.parse_draw('[DRAW:beside code 1]')['about'], ['code', 1])
        self.assertIsNone(joeylistens.parse_draw('[DRAW:about nothing]'))
        self.assertEqual(joeylistens.parse_draw('[DRAW:beside 10,10 50,60]')['beside'], [10, 10, 40, 50])   # corners still work
        photo, chart = [100, 100, 300, 300], [500, 500, 200, 200]
        regions = [{'kind': 'image', 'rect': photo}, {'kind': 'text', 'rect': [0, 0, 50, 50]}, {'kind': 'image', 'rect': chart}]
        inline, payload = self.run_with({'screens': {'1': {'frame': DISPLAY, 'pixels': [3456, 2234], 'name': 'Main', 'regions': regions}}}, tag='[DRAW:about image 2]')
        self.assertEqual(inline.subject[0], chart)
        inline.shapes('[DRAW:sketch <svg viewBox="0 0 600 380"><circle cx="9" cy="9" r="5"/></svg>]')
        self.assertEqual(joeylistens._overlap(inline.card, chart), 0)
        self.assertEqual(joeylistens._overlap(inline.card, photo), 0)

    def test_prompt_teaches_about(self):
        drawing = joeylistens.system_prompt(joeylistens.ASK_FIRST, 'sonnet')
        self.assertIn('[DRAW:about image 1] from the screen\'s Regions list', drawing)


if __name__ == '__main__': unittest.main()
