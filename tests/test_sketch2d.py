"""2D card sketches: names laid out by the page, the offscreen renderer, the model's look at its own sketch, sketch code
in a sandbox, and reference diagrams. Nothing here is about one subject: every case is a general shape of drawing."""
import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

import atticus
from tests.test_scene3d import run_page

ROOT = Path(__file__).resolve().parents[1]


def sketch_page():
    return (ROOT / 'ui/sketch.html').read_text().replace('/*ROUGH*/', (ROOT / 'ui/vendor/rough.js').read_text()).replace('/*FREEHAND*/', (ROOT / 'ui/vendor/perfect-freehand.js').read_text())


def overlap(p, q):
    return p[0] < q[0] + q[2] and q[0] < p[0] + p[2] and p[1] < q[1] + q[3] and q[1] < p[1] + p[3]


# A figure in the middle and a dozen names whose spots crowd one region: the case that piled names up (Dec 12 demo).
FIGURE = '<svg viewBox="0 0 600 380"><text x="30" y="44" font-size="30" fill="#f4f4f5">Parts</text><ellipse cx="300" cy="215" rx="95" ry="140" fill="#6b7280" stroke="#e5e7eb" stroke-width="3"/></svg>'
CROWD = ('<svg viewBox="0 0 600 380">' + ''.join(
    f'<ellipse cx="{x}" cy="{y}" rx="9" ry="7" fill="#fde68a" stroke="#e5e7eb"/><text data-at="{x},{y}" font-size="18" fill="#f4f4f5">Part {i}</text>'
    for i, (x, y) in enumerate([(270, 250), (280, 255), (290, 258), (300, 262), (310, 258), (320, 255), (330, 250), (285, 270), (300, 275), (315, 270), (275, 285), (325, 285)], 1))
    + '</svg>')


@unittest.skipUnless(sys.platform == 'darwin', 'macOS WebKit page check')
class NamePlacementTests(unittest.TestCase):
    def test_names_with_a_spot_go_beside_the_figure_apart_with_lines_to_their_spots(self):
        got = run_page(self, sketch_page(), 'sketch', f"""
sketch.show({json.dumps([FIGURE])}, false); sketch.show({json.dumps([FIGURE, CROWD])}, true);
const leads = [...document.querySelectorAll('#out [data-to]')].map(g => g.dataset.to.split(',').map(Number));
return {{named: sketch.named(), leads}};""")
        names = [n for n in got['named'] if 'at' in n]
        self.assertEqual(len(names), 12)
        boxes = [n['box'] for n in got['named']]
        for i, p in enumerate(boxes):
            for q in boxes[i + 1:]: self.assertFalse(overlap(p, q), (p, q))
        for n in names:
            x, y, w, h = n['box']
            self.assertTrue(0 <= x and x + w <= 600 and 0 <= y and y + h <= 380, n)   # on the card
            self.assertTrue(x + w <= 205 + 2 or x >= 395 - 2, n)   # beside the figure, not on it
        self.assertEqual(len(got['leads']), 12)   # every name has its line, drawn by the page
        spots = [tuple(n['at']) for n in names]
        for to in got['leads']: self.assertTrue(any(abs(to[0] - s[0]) < 4 and abs(to[1] - s[1]) < 4 for s in spots), to)
        lefts = [n for n in names if n['box'][0] < 300]
        self.assertEqual([n['name'] for n in lefts], [n['name'] for n in sorted(lefts, key=lambda n: n['box'][1])])
        self.assertEqual(sorted(n['at'][1] for n in lefts), [n['at'][1] for n in sorted(lefts, key=lambda n: n['box'][1])])   # top to bottom: lines never cross

    def test_a_name_moved_off_another_takes_the_end_of_its_own_line_with_it(self):   # Dec 12: "Kidney" moved, its line pointed at "Bladder"
        first = '<svg viewBox="0 0 600 380"><path d="M400,250 L330,250" fill="none" stroke="#e5e7eb" stroke-width="2.5"/><text x="410" y="256" font-size="18" fill="#f4f4f5">Stomach</text></svg>'
        second = '<svg viewBox="0 0 600 380"><path d="M400,252 L320,280" fill="none" stroke="#e5e7eb" stroke-width="2.5"/><text x="410" y="258" font-size="18" fill="#f4f4f5">Pancreas</text></svg>'
        got = run_page(self, sketch_page(), 'sketch', f"""
sketch.show({json.dumps([first, second])}, false);
return {{named: sketch.named(), ends: [...document.querySelectorAll('#out [data-from]')].map(g => [g.dataset.from, g.dataset.to].map(v => v.split(',').map(Number)))}};""")
        stomach, pancreas = got['named']
        self.assertFalse(overlap(stomach['box'], pancreas['box']))
        moved = pancreas['box'][1] - 242   # where its box was
        self.assertNotEqual(moved, 0)
        (line,) = [e for e in got['ends'] if any(abs(p[0] - 320) < 3 for p in e)]   # the pancreas line: its part's end stays put…
        far, near = sorted(line, key=lambda p: p[0])
        self.assertAlmostEqual(far[1], 280, delta=2)
        self.assertAlmostEqual(near[1], pancreas['box'][1] + pancreas['box'][3] / 2, delta=12)   # …its name's end is at the name


class SketchTagTests(unittest.TestCase):
    def test_a_names_spot_survives_the_tag(self):
        svg = atticus.parse_draw('[DRAW:sketch <svg viewBox="0 0 600 380"><text data-at="300,200" font-size="18">Liver</text></svg>]')['shapes'][0]['text']
        self.assertIn('data-at="300,200"', svg)


class RendererTests(unittest.TestCase):
    def test_the_app_renders_a_sketch_offscreen(self):
        src = (ROOT / 'Atticus.swift').read_text()
        self.assertIn('"--render-sketch"', src)
        self.assertIn('sketch.paper(grid)', src)   # the card and, for a review, its grid

    @unittest.skipUnless(os.environ.get('ATTICUS_BIN'), 'set ATTICUS_BIN to a built Atticus to render for real')
    def test_render_writes_a_picture_and_the_names(self):
        with tempfile.TemporaryDirectory() as tmp:
            spec, png = Path(tmp, 's.json'), Path(tmp, 'c.png')
            spec.write_text(json.dumps({'steps': [FIGURE, CROWD]}))
            r = subprocess.run([os.environ['ATTICUS_BIN'], '--render-sketch', str(png), str(spec), '--grid'], capture_output=True, text=True,
                               timeout=60, env={**os.environ, 'ATTICUS_RESOURCES_DIR': str(ROOT)})
            self.assertEqual(r.returncode, 0, r.stderr)
            report = json.loads(r.stdout.strip().splitlines()[-1])
            self.assertEqual(len([n for n in report['names'] if 'at' in n]), 12)
            self.assertTrue(png.read_bytes().startswith(b'\x89PNG'))


if __name__ == '__main__':
    unittest.main()
