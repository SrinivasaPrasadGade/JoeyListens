"""The screen map: what is where on screen, so drawings keep off what matters."""
import json
import subprocess
import unittest
from pathlib import Path
from unittest.mock import patch

import atticus

ROOT = Path(__file__).resolve().parents[1]
DISPLAY = [0, 0, 1728, 1117]
# Recorded from `Atticus --map` over Google Images "muscle anatomy" (Dec 12): the browser in front, a chat app beside it.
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
            self.assertEqual(len(atticus.screen_map()), len(FIXTURE['regions']))
        with patch.object(subprocess, 'run', side_effect=subprocess.TimeoutExpired('x', 1)): self.assertEqual(atticus.screen_map(), [])
        with patch.object(subprocess, 'run', return_value=subprocess.CompletedProcess([], 0, stdout='not json')): self.assertEqual(atticus.screen_map(), [])

    def test_regions_rank_clip_and_drop_the_front_window(self):
        regions = atticus.screen_regions(FIXTURE['regions'], DISPLAY, near=(240, 170))
        kinds = [g['kind'] for g in regions]
        self.assertEqual(kinds, ['image', 'text', 'window'])   # the nested copy, the off-screen picture and the front window are gone
        self.assertEqual(regions[0]['text'], 'Muscular system | Visible Body')
        pointed = atticus.screen_regions([{'kind': 'pointed', 'rect': [500, 500, 100, 100]}] + FIXTURE['regions'], DISPLAY)
        self.assertEqual(pointed[0]['kind'], 'pointed')
        self.assertLessEqual(len(atticus.screen_regions([{'kind': 'text', 'rect': [i * 50, 0, 40, 40]} for i in range(30)], DISPLAY)), 8)

    def test_label_is_in_picture_pixels_numbered_and_short(self):
        regions = atticus.screen_regions(FIXTURE['regions'], DISPLAY, near=(240, 170))
        label = atticus.regions_label(regions, DISPLAY, (1280, 827))
        self.assertIn('image 1 132,64-227,197 "Muscular system | Visible Body"', label)
        self.assertIn('window 1', label)
        many = [{'kind': 'text', 'rect': [i, i, 300, 300], 'text': 'x' * 80} for i in range(20)]
        self.assertLessEqual(len(atticus.regions_label(many, DISPLAY, (1280, 827))), 460)
        self.assertEqual(atticus.regions_label([], DISPLAY, (1280, 827)), '')

    def test_swift_has_a_bounded_map_helper(self):
        swift = (ROOT / 'Atticus.swift').read_text()
        self.assertIn('CommandLine.arguments.dropFirst() == ["--map"]', swift)
        self.assertIn('static func regions(budget: TimeInterval = 0.15, nodes: Int = 300)', swift)


if __name__ == '__main__': unittest.main()
