"""2D card sketches: names laid out by the page, the offscreen renderer, the model's look at its own sketch, sketch code
in a sandbox, and reference diagrams. Nothing here is about one subject: every case is a general shape of drawing."""
import json
import os
import subprocess
import sys
import tempfile
import threading
import unittest
from pathlib import Path
from unittest.mock import patch

import joeylistens
from tests import scratch_dir
from tests.test_scene3d import HARNESS, run_page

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


    def test_a_step_that_sends_the_whole_picture_again_draws_only_what_is_new(self):   # Dec 15: "How a blockchain works" three times
        title = '<text x="30" y="50" font-size="34" fill="#f4f4f5">How a blockchain works</text>'
        block = lambda x, fill: f'<rect x="{x}" y="140" width="140" height="100" rx="8" fill="{fill}" stroke="#e5e7eb" stroke-width="2.5"/>'
        one = f'<svg viewBox="0 0 600 380">{title}{block(40, "#bfdbfe")}<text data-at="110,190">Block 1</text></svg>'
        two = f'<svg viewBox="0 0 600 380">{title}{block(40, "#bfdbfe")}{block(230, "#bbf7d0")}<text data-at="110,160">Block 1</text><text data-at="300,160">Block 2</text></svg>'
        added = f'<svg viewBox="0 0 600 380">{block(420, "#fde68a")}<text data-at="490,160">Block 1</text></svg>'   # adds only: its own name stays
        got = run_page(self, sketch_page(), 'sketch', f"""
sketch.show({json.dumps([one, two])}, false);
const again = [...document.querySelectorAll('#out text.part')].map(t => t.dataset.name);
sketch.clear(); sketch.show({json.dumps([one, added])}, false);
return {{again, added: [...document.querySelectorAll('#out text.part')].map(t => t.dataset.name)}};""")
        self.assertEqual(sorted(got['again']), ['block 1', 'block 2', 'how a blockchain works'])
        self.assertEqual(sorted(got['added']), ['block 1', 'block 1', 'how a blockchain works'])

BODY = ('<svg viewBox="0 0 600 380"><text x="30" y="44" font-size="30" fill="#f4f4f5">Inside</text>'
        '<path d="M240,80 L360,80 L380,360 L220,360 Z" fill="#6b7280" stroke="#e5e7eb" stroke-width="3"/></svg>')
ORGANS = ('<svg viewBox="0 0 600 380"><ellipse cx="270" cy="200" rx="30" ry="22" fill="#fecaca" stroke="#e5e7eb"/>'
          '<text data-at="270,200" font-size="18" fill="#f4f4f5">Liver</text>'
          '<circle cx="330" cy="150" r="20" fill="#fecaca" stroke="#e5e7eb"/><text data-at="330,150" font-size="18" fill="#f4f4f5">Heart</text></svg>')
GUT = '<svg viewBox="0 0 600 380"><rect x="260" y="260" width="80" height="60" fill="#fde68a" stroke="#e5e7eb"/><text data-at="300,290" font-size="18" fill="#f4f4f5">Gut</text></svg>'
GUT_FIXED = '<svg viewBox="0 0 600 380"><rect x="250" y="250" width="100" height="80" fill="#fde68a" stroke="#e5e7eb"/><text data-at="300,290" font-size="18" fill="#f4f4f5">Intestines</text></svg>'


@unittest.skipUnless(sys.platform == 'darwin', 'macOS WebKit page check')
class FixAndFocusPageTests(unittest.TestCase):
    def test_a_correction_keeps_what_is_right_redraws_what_is_not_drawn_yet_and_fades_in_the_rest(self):
        got = run_page(self, sketch_page(), 'sketch', f"""
const a = {json.dumps(BODY)}, b = {json.dumps(ORGANS)}, c = {json.dumps(GUT)}, c2 = {json.dumps(GUT_FIXED)};
sketch.show([a], true); sketch.show([a, b], true); sketch.show([a, b, c], true);
const before = sketch.state();
sketch.seek(before.ends * 0.5);   // the pen is partway: the last step is not drawn yet
const firstLayer = document.querySelector('#out > g');
const ends = sketch.show([a, b, c2], false), after = sketch.state();
await new Promise(r => setTimeout(r, 700));
return {{before, after, ends, kept: document.querySelector('#out > g') === firstLayer, names: sketch.named().map(n => n.name), layers: sketch.state().layers}};""")
        self.assertTrue(got['kept'])   # the steps before the correction are the very same drawing
        self.assertIn('Intestines', got['names']); self.assertNotIn('Gut', got['names'])
        self.assertEqual(got['layers'], 3)
        self.assertGreater(got['after']['ends'], got['after']['playhead'])   # the corrected step is still to be drawn by the pen
        self.assertAlmostEqual(got['after']['playhead'], got['before']['ends'] * 0.5, places=3)   # nothing jumped

    def test_a_sentence_lights_the_part_it_names_and_the_next_one_moves_the_light(self):
        got = run_page(self, sketch_page(), 'sketch', f"""
sketch.show({json.dumps([BODY, ORGANS])}, false);
const liver = sketch.focus(['liver']), litLiver = [...document.querySelectorAll('#out text.on')].map(t => t.textContent);
const heart = sketch.focus(['Heart', 'Spleen']), litHeart = [...document.querySelectorAll('#out text.on')].map(t => t.textContent);
const dim = document.getElementById('out').classList.contains('lit');
sketch.focus([]);
return {{liver, litLiver, heart, litHeart, dim, after: document.getElementById('out').classList.contains('lit'), on: document.querySelectorAll('#out .on').length}};""")
        self.assertEqual(got['liver'], ['Liver']); self.assertEqual(got['litLiver'], ['Liver'])
        self.assertEqual(got['heart'], ['Heart']); self.assertEqual(got['litHeart'], ['Heart'])   # a name not on the card lights nothing
        self.assertTrue(got['dim'])
        self.assertFalse(got['after']); self.assertEqual(got['on'], 0)


def sketch(body):
    return '[DRAW:sketch <svg viewBox="0 0 600 380">' + body + '</svg>]'


OUTLINE = sketch('<text x="30" y="44" font-size="30" fill="#f4f4f5">Inside you</text><path d="M240,80 L360,80 L380,360 L220,360 Z" fill="#6b7280"/>')
LIVER = sketch('<ellipse cx="270" cy="200" rx="30" ry="22" fill="#fecaca"/><text data-at="270,200" font-size="18">Liver</text>')
LIVER_FIXED = '<svg viewBox="0 0 600 380"><ellipse cx="270" cy="200" rx="48" ry="30" fill="#fecaca"/><text data-at="270,200" font-size="18">Liver</text></svg>'
ANSWER = (OUTLINE + ' First the outline of the body. ' + LIVER + ' Now the liver, under the ribs. '
          '[DRAW:part Liver] The liver is the biggest organ inside you. It cleans the blood. Want to see the stomach next?')


class ReviewTagTests(unittest.TestCase):
    def test_a_part_tag_names_what_its_sentence_lights(self):
        got = joeylistens.parse_draw('[DRAW:part Liver, Bile duct ; "Gall bladder"]')
        self.assertEqual(got['screen'], 'card')
        self.assertEqual(got['shapes'], [{'kind': 'svgfocus', 'text': json.dumps(['Liver', 'Bile duct', 'Gall bladder'])}])
        self.assertIsNone(joeylistens.parse_draw('[DRAW:part ]'))

    def test_fixes_are_whole_steps_by_number_and_anything_else_is_left_out(self):
        code = json.dumps({'code': "name('Liver', [270, 200]); svg('<g>]</g>');"})
        reply = (f'[DRAW:fix 2 {LIVER_FIXED}]\n[DRAW:fix 9 {LIVER_FIXED}]\n[DRAW:fix 1 nothing here]\n[DRAW:fix 3 {code}]')
        got = joeylistens.parse_fixes(reply, 3)
        self.assertEqual(sorted(got), [2, 3])   # step 9 is past the sketch; step 1 had no picture
        self.assertIn('rx="48"', got[2])
        self.assertEqual(got[3], {'code': "name('Liver', [270, 200]); svg('<g>]</g>');"})   # a "]" inside the code's strings is no end
        self.assertEqual(joeylistens.parse_fixes('[DONE]', 3), {})

    def test_only_claude_on_the_app_checks_sketches_and_never_in_a_walkthrough(self):
        with patch.dict(os.environ, {'JOEYLISTENS_UI': '1'}), patch.object(joeylistens, 'client', return_value='claude'), patch.object(joeylistens, 'pref', side_effect=lambda k, d=None: d):
            self.assertTrue(joeylistens.sketch_review_on())
            self.assertFalse(joeylistens.sketch_review_on(walkthrough=True))
        with patch.dict(os.environ, {'JOEYLISTENS_UI': '1'}), patch.object(joeylistens, 'client', return_value='codex'):
            self.assertFalse(joeylistens.sketch_review_on())
        with patch.dict(os.environ, {'JOEYLISTENS_UI': '1'}), patch.object(joeylistens, 'client', return_value='claude'), patch.object(joeylistens, 'pref', side_effect=lambda k, d=None: False if k == 'sketchReview' else d):
            self.assertFalse(joeylistens.sketch_review_on())


class ReviewFlowTests(unittest.TestCase):
    """The drawing steps go out with their short lines; the explanation waits for the look at the finished sketch."""
    def setUp(self):
        self.dir = scratch_dir(self)
        for p in (patch.object(joeylistens, 'draw_target', return_value={'pid': 1, 'windowID': '1', 'windowFrame': [0, 0, 800, 600]}),
                  patch.object(joeylistens, 'screens', return_value=[['Main', 0, 0, 1728, 1117]]), patch.dict(os.environ, {'JOEYLISTENS_SCREEN': 'Main'}),
                  patch.object(joeylistens, 'sketch_review_on', return_value=True)):
            p.start(); self.addCleanup(p.stop)

    def test_the_explanation_waits_for_the_look_and_the_card_ends_on_the_corrected_sketch(self):
        go, said, asked = threading.Event(), [], []
        def review(question, steps, captions):
            asked.append((question, steps, captions)); go.wait(5)
            return [steps[0], LIVER_FIXED]
        with patch.object(joeylistens, 'sketch_review', side_effect=review), patch.object(joeylistens, 'say', side_effect=lambda k, v: said.append(json.loads(v))):
            inline = joeylistens.InlineDrawing('What is inside me?')
            text, events = inline.feed(ANSWER)
            self.assertIn('Now the liver, under the ribs.', text)   # the drawing's own lines are spoken as it draws
            self.assertNotIn('biggest organ', text)   # the explanation waits
            self.assertEqual(len(events[-1][1]['steps']), 2)
            question, steps, captions = asked[0]
            self.assertEqual(question, 'What is inside me?')
            self.assertEqual(len(steps), 2); self.assertIn('Liver', steps[1]); self.assertIn('the liver', captions[1])
            self.assertNotIn('biggest organ', inline.feed(ANSWER)[0])   # still waiting while more of the answer streams in
            go.set(); inline.review['thread'].join(5)
            self.assertEqual(len(said), 1)   # the corrected steps go up by themselves, the same guide
            fixed = [s['text'] for st in said[0]['steps'] for s in st['shapes'] if s['kind'] == 'svg']
            self.assertIn('rx="48"', fixed[1])
            self.assertEqual(said[0]['guide'], events[-1][1]['guide'])
            text, events = inline.feed(ANSWER, final=True)
            self.assertIn('biggest organ', text)   # now the explanation goes on
            last = events[-1][1]['steps']
            self.assertEqual(len(last), 3)
            self.assertEqual([s['kind'] for s in last[2]['shapes']], ['svgfocus'])
            self.assertIn('rx="48"', [s['text'] for s in last[1]['shapes']][0])   # every later payload carries the corrected sketch
        stored = json.loads((self.dir / 'scene3d-last.json').read_text())
        self.assertTrue(any('rx="48"' in t for t in stored['tags']))   # a follow-up builds on what the card shows
        self.assertFalse(any('DRAW:part' in t for t in stored['tags']))

    def test_a_sketch_without_part_tags_is_still_checked_as_the_answer_ends(self):
        with patch.object(joeylistens, 'sketch_review', return_value=None) as review, patch.object(joeylistens, 'say'):
            inline = joeylistens.InlineDrawing('q')
            inline.feed(OUTLINE + ' The outline. ' + LIVER + ' The liver cleans blood.')
            review.assert_not_called()
            inline.wait_build(5)
            review.assert_called_once()

    def test_without_the_check_the_explanation_never_waits(self):
        with patch.object(joeylistens, 'sketch_review_on', return_value=False), patch.object(joeylistens, 'sketch_review') as review:
            text, events = joeylistens.InlineDrawing('q').feed(ANSWER)
            self.assertIn('biggest organ', text)
            review.assert_not_called()

    def test_a_sketch_answer_may_take_24_steps(self):
        body = ''.join(sketch(f'<circle cx="{40 + i * 20}" cy="200" r="8"/>') + f' Step {i}.' for i in range(20)) + ' Done.'
        with patch.object(joeylistens, 'sketch_review_on', return_value=False):
            steps = joeylistens.InlineDrawing().feed(body, final=True)[1][-1][1]['steps']
        self.assertEqual(len(steps), 20)


class SwiftCardKindTests(unittest.TestCase):
    def test_the_app_takes_sketch_code_and_lit_parts_and_long_sketch_answers(self):
        src = (ROOT / 'JoeyListens.swift').read_text()
        for kind in ('case "svgcode":', 'case "svgfocus":', 'static let cardKinds'):
            self.assertIn(kind, src)
        self.assertIn('(1...(r.card == nil ? 12 : 24))', src)
        self.assertIn('view.focusSketch(', src)


def run_sketch_posts(test, script):
    """The sketch page in a hidden WebKit view: the script's result and what the page posted to the app."""
    with tempfile.TemporaryDirectory() as tmp:
        src, binary, html = Path(tmp, 'h.swift'), Path(tmp, 'h'), Path(tmp, 'page.html')
        src.write_text(HARNESS.replace('name: "scene3d"', 'name: "sketch"')); html.write_text(sketch_page())
        built = subprocess.run(['swiftc', str(src), '-o', str(binary)], capture_output=True, text=True)
        test.assertEqual(built.returncode, 0, built.stderr)
        run = subprocess.run([str(binary), str(html), script, str(Path(tmp, 'shot.png'))], capture_output=True, text=True, timeout=90)
    test.assertEqual(run.returncode, 0, run.stdout + run.stderr)
    got = json.loads(run.stdout.strip().splitlines()[-1])
    return got['result'], got['posts']


@unittest.skipUnless(sys.platform == 'darwin', 'macOS WebKit page check')
class SketchCodePageTests(unittest.TestCase):
    def test_sketch_code_runs_walled_off_keeps_its_state_and_a_runaway_step_is_stopped(self):
        probe = ("S.k = 7; text(30, 40, [typeof window, typeof document, typeof webkit, typeof fetch, typeof importScripts === 'function' ? 'x' : 'y'].join('/'));"
                 "path(ellipse(300, 200, 80, 60), {closed: true, fill: '#bfdbfe'});")
        steps = [{'code': probe}, {'code': 'while (true) {}'}, {'code': "name('After', [300, 200]); path([[300 - S.k, 200], [300 + S.k, 200]]);"},
                 {'code': 'this is not javascript'}, {'code': 'for (let i = 0; i < 700; i++) path([[i % 600, 10], [i % 600, 20]]);'}]
        got, posts = run_sketch_posts(self, f"""
const L = {json.dumps(steps)}, t0 = performance.now();
for (let i = 1; i <= L.length; i++) sketch.show(L.slice(0, i), false);
await sketch.settled();
let net = 'blocked'; try {{ await fetch('https://example.com/'); net = 'open'; }} catch (e) {{}}
return {{words: [...document.querySelectorAll('#out text')].map(t => t.textContent), named: sketch.named().map(n => n.name), layers: sketch.state().layers,
         secs: (performance.now() - t0) / 1000, net}};""")
        self.assertIn('undefined/undefined/undefined/function/x', got['words'])   # no page, no app bridge in the sandbox (fetch exists, but the CSP blocks it)
        self.assertEqual(got['net'], 'blocked')
        self.assertIn('After', got['named'])   # the step after the runaway one still ran, with S from the first
        self.assertEqual(got['layers'], 5)   # every step keeps its place, failed ones draw nothing
        self.assertLess(got['secs'], 30)
        failures = [p for p in posts if isinstance(p, dict) and p.get('kind') == 'error']
        self.assertEqual(sorted(p['step'] for p in failures), [2, 4, 5])   # the loop, the bad code and the 700 shapes each said why, once
        self.assertTrue(any('ran over' in p['error'] for p in failures))
        self.assertTrue(any('600 shapes' in p['error'] for p in failures))

    def test_a_code_step_draws_on_by_hand_after_the_last_one(self):
        a = {'code': "path(ellipse(200, 200, 60, 60), {closed: true});"}
        b = {'code': "path(ellipse(400, 200, 60, 60), {closed: true});"}
        got, _ = run_sketch_posts(self, f"""
sketch.show([{json.dumps(a)}], true); await sketch.settled(); const one = sketch.state();
sketch.show([{json.dumps(a)}, {json.dumps(b)}], true); await sketch.settled(); const two = sketch.state();
sketch.show([{json.dumps(a)}, {json.dumps(b)}], true); await sketch.settled(); const again = sketch.state();
return {{one, two, again}};""")
        self.assertEqual(got['two']['layers'], 2)
        self.assertGreater(got['two']['ends'], got['one']['ends'] + 0.3)   # drawn on after the first, not snapped
        self.assertEqual(got['again'], got['two'])   # the same steps again change nothing


class SketchCodeTagTests(unittest.TestCase):
    def test_a_code_step_is_checked_json_with_its_newlines_and_brackets(self):
        code = 'for (let i = 0; i < 3; i++) {\n  path([[i, 0], [i, 9]]);\n}\nname("Rib [1]", [1, 2]);'
        tag = '[DRAW:sketch ' + json.dumps({'code': code}) + ']'
        got = joeylistens.parse_draw(tag)
        self.assertEqual(got['shapes'][0]['kind'], 'svgcode')
        self.assertEqual(json.loads(got['shapes'][0]['text']), {'code': code})
        self.assertEqual(joeylistens._draw_end(tag + ' After.'), len(tag))   # a "]" inside the code's strings is no end
        self.assertIsNone(joeylistens._draw_end(tag[:40]))   # still arriving
        self.assertIsNone(joeylistens.parse_draw('[DRAW:sketch {"code": ""}]'))
        self.assertIsNone(joeylistens.parse_draw('[DRAW:sketch {"code": "' + 'x' * (joeylistens.SKETCH_CODE_MAX + 1) + '"}]'))
        self.assertIsNone(joeylistens.parse_draw('[DRAW:sketch {"nocode": 1}]'))

    def test_literal_newlines_in_the_code_are_fine(self):   # models often write the code across lines inside its JSON string
        got = joeylistens.parse_draw('[DRAW:sketch {"code":"path([[1,1],[2,2]]);\nname(\'A\', [1,1]);"}]')
        self.assertEqual(json.loads(got['shapes'][0]['text'])['code'], "path([[1,1],[2,2]]);\nname('A', [1,1]);")

    def test_a_failed_code_step_is_told_to_the_next_prompt(self):
        scratch = scratch_dir(self)
        (scratch / 'sketch-errors.json').write_text(json.dumps([{'time': __import__('time').time(), 'step': 2, 'error': 'ReferenceError: foo is not defined', 'code': 'foo()'}]))
        self.assertTrue(any('sketch step' in e and 'foo is not defined' in e for e in joeylistens.card_errors({'errors': []})))


class SketchTagTests(unittest.TestCase):
    def test_a_names_spot_survives_the_tag(self):
        svg = joeylistens.parse_draw('[DRAW:sketch <svg viewBox="0 0 600 380"><text data-at="300,200" font-size="18">Liver</text></svg>]')['shapes'][0]['text']
        self.assertIn('data-at="300,200"', svg)


class RendererTests(unittest.TestCase):
    def test_the_app_renders_a_sketch_offscreen(self):
        src = (ROOT / 'JoeyListens.swift').read_text()
        self.assertIn('"--render-sketch"', src)
        self.assertIn('sketch.paper(grid)', src)   # the card and, for a review, its grid

    @unittest.skipUnless(os.environ.get('JOEYLISTENS_BIN'), 'set JOEYLISTENS_BIN to a built JoeyListens to render for real')
    def test_render_writes_a_picture_and_the_names(self):
        with tempfile.TemporaryDirectory() as tmp:
            spec, png = Path(tmp, 's.json'), Path(tmp, 'c.png')
            spec.write_text(json.dumps({'steps': [FIGURE, CROWD]}))
            r = subprocess.run([os.environ['JOEYLISTENS_BIN'], '--render-sketch', str(png), str(spec), '--grid'], capture_output=True, text=True,
                               timeout=60, env={**os.environ, 'JOEYLISTENS_RESOURCES_DIR': str(ROOT)})
            self.assertEqual(r.returncode, 0, r.stderr)
            report = json.loads(r.stdout.strip().splitlines()[-1])
            self.assertEqual(len([n for n in report['names'] if 'at' in n]), 12)
            self.assertTrue(png.read_bytes().startswith(b'\x89PNG'))


# A reference with three named groups and a script that would add a fourth shape if it ran.
REF_SVG = ('<?xml version="1.0"?><svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 400 300" width="400" height="300">'
           '<script>document.documentElement.appendChild(document.createElementNS("http://www.w3.org/2000/svg","rect")).setAttribute("width","400")</script>'
           '<g id="g12"><g id="left_lobe"><ellipse cx="100" cy="150" rx="70" ry="110" fill="#c0504d"/></g>'
           '<g><title>Right lobe</title><ellipse cx="300" cy="150" rx="70" ry="110" fill="#4f81bd"/></g>'
           '<g inkscape:label="Bridge" xmlns:inkscape="http://www.inkscape.org/namespaces/inkscape"><rect x="160" y="130" width="80" height="40" fill="#9bbb59"/></g></g>'
           '<text x="10" y="20">Label</text></svg>')
PACK = {'id': 'r2', 'size': [400, 300], 'source': {'title': 'Lobes.svg', 'artist': 'A. Person', 'license': 'CC BY-SA 4.0', 'page': 'https://commons.wikimedia.org/wiki/File:Lobes.svg'},
        'parts': [{'n': n, 'hint': h, 'color': '#888888', 'area': 0.1, 'bbox': [0.1, 0.1, 0.4, 0.9], 'outline': [[0.1, 0.1], [0.4, 0.1], [0.4, 0.9], [0.1, 0.9]]}
                  for n, h in ((1, 'whole figure'), (2, 'left lobe'), (3, 'Right lobe'), (4, 'Bridge'))]}


class RefTests(unittest.TestCase):
    def test_only_free_licenses_are_kept(self):
        for name in ('Public domain', 'PD-user', 'CC0', 'CC BY 2.5', 'CC BY-SA 4.0', 'CC BY-SA 3.0 de', 'cc-by-sa-2.0'):
            self.assertTrue(joeylistens.ref_license_ok(name), name)
        for name in ('', 'CC BY-NC 3.0', 'CC BY-NC-SA 4.0', 'CC BY-ND 4.0', 'GFDL', 'Attribution', 'All rights reserved', 'Fair use'):
            self.assertFalse(joeylistens.ref_license_ok(name), name)

    def test_downloads_come_only_from_wikimedia(self):
        for url in ('http://upload.wikimedia.org/x.svg', 'https://example.com/x.svg', 'https://upload.wikimedia.org.evil.com/x.svg', 'file:///etc/passwd'):
            with self.assertRaises(ValueError): joeylistens._ref_get(url, 10, 1)
        self.assertNotRegex(joeylistens.REF_AGENT, r'@|/Users/')   # nothing about the user

    def test_ranking_prefers_svg_matching_plain_english(self):
        c = lambda title, mime='image/svg+xml', size=1000: {'title': title, 'mime': mime, 'size': size}
        cands = [c('Heart diagram.png', 'image/png'), c('Heart diagram-de.svg'), c('Heart labelled.svg'), c('Heart diagram blank.svg', size=5000), c('Lung.svg')]
        got = [x['title'] for x in sorted(cands, key=lambda x: joeylistens.ref_rank('heart diagram', x))]
        self.assertEqual(got, ['Heart diagram blank.svg', 'Heart diagram-de.svg', 'Heart labelled.svg', 'Lung.svg', 'Heart diagram.png'])

    def test_a_code_step_gets_only_the_parts_it_uses(self):
        with tempfile.TemporaryDirectory() as ask, tempfile.TemporaryDirectory() as home, patch.object(joeylistens, 'DIR', home), patch.dict(os.environ, {'JOEYLISTENS_ASK': ask}):
            Path(ask, 'ref-2.json').write_text(json.dumps(PACK))
            got = joeylistens.sketch_code(json.dumps({'code': "path(ref('r2', 3)); path(ref(\"r2\",4), {closed:true}); ref('r9', 1)", 'refs': ['r2', 'r9', 'bad', 7]}))
            self.assertEqual(list(got['refs']), ['r2'])   # r9 was never traced, bad and 7 are not references
            self.assertEqual([p['n'] for p in got['refs']['r2']['parts']], [3, 4])
            self.assertEqual(got['refs']['r2']['source']['license'], 'CC BY-SA 4.0')
            every = joeylistens.sketch_code(json.dumps({'code': "for (const p of parts('r2')) path(ref('r2', p.n));", 'refs': ['r2']}))
            self.assertEqual(len(every['refs']['r2']['parts']), 4)
            self.assertIsNone(joeylistens.sketch_code(json.dumps({'code': 'path([[1,1]]);'})).get('refs'))
        # a follow-up ([DRAW:add]) in a new ask still finds the last card's reference, whole
        with tempfile.TemporaryDirectory() as ask, tempfile.TemporaryDirectory() as home, patch.object(joeylistens, 'DIR', home):
            Path(ask, 'ref-2.json').write_text(json.dumps(PACK))
            with patch.dict(os.environ, {'JOEYLISTENS_ASK': ask}): joeylistens.ref_pack_for('r2', "ref('r2', 2)")
            with tempfile.TemporaryDirectory() as later, patch.dict(os.environ, {'JOEYLISTENS_ASK': later}):
                self.assertEqual([p['n'] for p in joeylistens.ref_pack_for('r2', "ref('r2', 4)")['parts']], [4])

    def test_ref_lists_candidates_and_writes_them_for_the_pack(self):
        found = [{'title': f'Thing {i}.svg', 'page': '', 'url': f'https://upload.wikimedia.org/t{i}.svg', 'thumb': f'https://upload.wikimedia.org/t{i}.png',
                  'mime': 'image/svg+xml', 'size': 12000, 'license': 'CC0', 'artist': 'Someone'} for i in (1, 2)]
        with tempfile.TemporaryDirectory() as ask, patch.dict(os.environ, {'JOEYLISTENS_ASK': ask}), patch.object(joeylistens, 'ref_search', return_value=found), \
                patch.object(joeylistens, '_ref_get', return_value=b'\x89PNG'), patch.object(joeylistens.subprocess, 'run', return_value=subprocess.CompletedProcess([], 0)) as run, \
                patch.object(joeylistens, 'log_draw_source'):
            out = joeylistens.ref_cli('a  thing ')
            self.assertIn('1. Thing 1.svg (CC0, Someone; SVG, 12 KB)', out)
            self.assertIn('ref-sheet.png', out)
            self.assertEqual(run.call_args[0][0][1], '--ref-sheet')
            self.assertEqual(json.loads(Path(ask, 'refs.json').read_text())[1]['title'], 'Thing 2.svg')
        with tempfile.TemporaryDirectory() as ask, patch.dict(os.environ, {'JOEYLISTENS_ASK': ask}), patch.object(joeylistens, 'ref_search', return_value=[]), patch.object(joeylistens, 'log_draw_source'):
            self.assertIn('draw it from what you know', joeylistens.ref_cli('nothing'))
            self.assertIn('first', joeylistens.ref_pack_cli('1'))
            self.assertIn('usage', joeylistens.ref_pack_cli('9'))

    def test_the_commands_are_wired(self):
        self.assertIn('--ref', joeylistens.DO_FLAGS)
        self.assertIn('--ref', joeylistens.AGENT_READS)
        self.assertIn(joeylistens.REF, joeylistens.QUIET)
        self.assertEqual(joeylistens.label('Bash', {'command': joeylistens.REF + ' "heart"'}), 'Finding a reference diagram')
        self.assertEqual(joeylistens.label('Bash', {'command': joeylistens.REF + '-pack 2'}), 'Tracing a reference diagram')
        src = (ROOT / 'JoeyListens.swift').read_text()
        self.assertIn('allowsContentJavaScript = false', src)   # a reference's own scripts never run
        self.assertIn("default-src 'none'", src[src.index('enum RefTrace'):])   # and it loads nothing

    @unittest.skipUnless(os.environ.get('JOEYLISTENS_BIN'), 'set JOEYLISTENS_BIN to a built JoeyListens to trace for real')
    def test_trace_splits_a_reference_into_named_parts_with_its_script_off(self):
        with tempfile.TemporaryDirectory() as tmp:
            src, out, preview = Path(tmp, 'r.svg'), Path(tmp, 'r.json'), Path(tmp, 'r.png')
            src.write_text(REF_SVG)
            r = subprocess.run([os.environ['JOEYLISTENS_BIN'], '--trace', str(src), str(out), str(preview)], capture_output=True, text=True, timeout=60)
            self.assertEqual(r.returncode, 0, r.stderr)
            pack = json.loads(out.read_text())
            self.assertEqual(pack['size'], [400, 300])
            hints = [p['hint'] for p in pack['parts']]
            self.assertEqual(hints[0], 'whole figure')
            self.assertEqual(sorted(hints[1:]), ['Bridge', 'Right lobe', 'left lobe'])   # its title, its Inkscape label, its id; g12 is no name
            whole = pack['parts'][0]['bbox']
            self.assertLess(whole[2] - whole[0], 0.95)   # the script's full-width rect never ran
            left = next(p for p in pack['parts'] if p['hint'] == 'left lobe')
            self.assertAlmostEqual((left['bbox'][0] + left['bbox'][2]) / 2, 0.25, delta=0.03)   # 0-1 of the source's own box
            self.assertAlmostEqual((left['bbox'][1] + left['bbox'][3]) / 2, 0.5, delta=0.03)
            self.assertEqual(left['color'][:3], '#c0')
            self.assertTrue(all(len(p['outline']) <= 200 for p in pack['parts']))
            self.assertTrue(preview.read_bytes().startswith(b'\x89PNG'))


class SketchPromptTests(unittest.TestCase):
    def line(self):
        return next(l for l in joeylistens.DRAWING.splitlines() if '[DRAW:sketch' in l)

    def test_the_prompt_draws_first_and_explains_after(self):
        line = self.line()
        self.assertIn('drawn first, explained after', line)
        self.assertIn('one short line saying what is being drawn', line)   # the voice while the pen works
        self.assertIn('[DRAW:part Name]', line)   # each explaining sentence lights its part
        self.assertLess(line.index('[DRAW:sketch <svg'), line.index('[DRAW:part'))

    def test_the_prompt_lets_the_card_place_names_and_points_to_code_and_references(self):
        line = self.line()
        self.assertIn('<text data-at="x,y">Name</text>', line)
        self.assertIn('so draw none', line)   # no leader lines of its own
        self.assertIn('[DRAW:sketch {"code":"…"}]', line)
        self.assertIn('--ref "<what>"', line)
        self.assertIn('--sketch-help', line)
        self.assertNotRegex(line, r'(?i)liver|heart|bicycle wheel')   # no subject in the rules beyond the title example

    def test_sketch_help_matches_the_page_helpers(self):
        page = (ROOT / 'ui/sketch.html').read_text()
        api = page[page.index('const api = {'):page.index('};', page.index('const api = {'))]
        for helper in ('path', 'shape', 'circle', 'text', 'svg', 'name', 'ellipse', 'blob', 'arc', 'polar', 'mirror', 'lerp', 'bounds', 'center', 'around', 'row', 'ref', 'place', 'parts', 'S'):
            self.assertRegex(api, r'\b' + helper + r'\b', helper)
            self.assertRegex(joeylistens.SKETCH_HELP, r'\b' + helper + r'\(|\bS\b', helper)
        self.assertIn('--ref-pack <n>', joeylistens.SKETCH_HELP)
        self.assertIn('--sketch-help', joeylistens.DO_FLAGS)
        self.assertEqual(joeylistens.label('Bash', {'command': joeylistens.shlex.quote(joeylistens.ME) + ' --sketch-help'}), 'Getting ready to draw')


class SettingsTests(unittest.TestCase):
    def test_both_switches_exist_and_default_on(self):
        src, page = (ROOT / 'JoeyListens.swift').read_text(), (ROOT / 'ui/settings.html').read_text()
        self.assertIn('"sketchReview": true, "sketchRefs": true', src)
        self.assertIn('data-k="sketchReview"', page)
        self.assertIn('data-k="sketchRefs"', page)

    def test_references_off_never_searches(self):
        with patch.object(joeylistens, 'pref', side_effect=lambda k, d=None: False if k == 'sketchRefs' else d), patch.object(joeylistens, 'ref_search') as search:
            self.assertIn('off in Settings', joeylistens.ref_cli('heart'))
            search.assert_not_called()

    def test_review_off_never_checks(self):
        with patch.dict(os.environ, {'JOEYLISTENS_UI': '1'}), patch.object(joeylistens, 'client', return_value='claude'), \
                patch.object(joeylistens, 'pref', side_effect=lambda k, d=None: False if k == 'sketchReview' else d):
            self.assertFalse(joeylistens.sketch_review_on())

    def test_a_follow_up_knows_the_sketch_names_and_references(self):
        tags = ['[DRAW:sketch <svg viewBox="0 0 600 380"><text x="30" y="50">Title</text><text data-at="1,2">Left part</text></svg>]',
                '[DRAW:sketch {"code":"name(\'Middle\', [1,2]); name(\\"Right\\", [3,4]);","refs":["r2"]}]']
        with patch.object(joeylistens, 'last_card', return_value={'layers': [], 'tags': tags}):
            note = joeylistens.card_note()
        self.assertIn('names: Left part, Middle, Right', note)
        self.assertIn('drawn on r2', note)


class InkTests(unittest.TestCase):
    def test_words_without_a_colour_get_the_light_ink(self):   # live eval Dec 13: names with no fill came out black on the dark card
        page = (ROOT / 'ui/sketch.html').read_text()
        self.assertIn("t.setAttribute('fill', '#f4f4f5')", page)
        self.assertIn("!t.closest('[fill]')", page)   # a colour the model gave, on the word or its group, is kept

    def test_the_prompt_leaves_room_for_names(self):
        self.assertIn('the figure within x 150-450 so names fit beside it', joeylistens.DRAWING)


class QuickDrawTests(unittest.TestCase):
    def quick(self, on):
        return patch.object(joeylistens, 'pref', side_effect=lambda k, d=None: on if k == 'quickDraw' else d)

    def test_quick_skips_the_check_the_references_and_the_3d_second_look(self):
        with patch.dict(os.environ, {'JOEYLISTENS_UI': '1'}), patch.object(joeylistens, 'client', return_value='claude'):
            with self.quick(False):
                self.assertTrue(joeylistens.sketch_review_on()); self.assertTrue(joeylistens.scene_fix_on())
            with self.quick(True), patch.object(joeylistens, 'ref_search') as search:
                self.assertFalse(joeylistens.sketch_review_on()); self.assertFalse(joeylistens.scene_fix_on())
                self.assertIn('draw it from what you know', joeylistens.ref_cli('heart')); search.assert_not_called()

    def test_quick_writes_3d_with_sonnet(self):
        for on, model in ((False, 'opus'), (True, 'sonnet')):
            with self.quick(on), patch.object(joeylistens, 'client', return_value='claude'), patch.object(joeylistens, '_scene_call', return_value='') as call:
                joeylistens.scene_build('A thing', 'a brief')
                self.assertEqual(call.call_args[0][2], model)

    def test_the_switch_is_in_settings_and_greys_the_two_it_overrides(self):
        src, page = (ROOT / 'JoeyListens.swift').read_text(), (ROOT / 'ui/settings.html').read_text()
        self.assertIn('"quickDraw": false', src)
        self.assertIn('data-k="quickDraw"', page)
        self.assertIn("dim('sketchReview', !!P.quickDraw); dim('sketchRefs', !!P.quickDraw);", page)


if __name__ == '__main__':
    unittest.main()
