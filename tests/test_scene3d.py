"""[DRAW:3d {json}]: the 3D scene tag is checked JSON, never code, and ui/scene3d.html draws it."""
import base64
import email.message
import io
import json
import os
import subprocess
import sys
import tempfile
import time
import unittest
from pathlib import Path
from unittest.mock import patch

import atticus
from tests import scratch_dir

ROOT = Path(__file__).resolve().parents[1]

FAN = ('[DRAW:3d {"title":"Lift fan","parts":['
       '{"id":"body","shape":"box","at":[0,0,0],"size":[6,1,2],"color":"gray","label":"Fuselage"},'
       '{"id":"fan","shape":"cylinder","at":[0,0.6,0],"size":[0.8,0.3],"color":"blue","label":"Lift fan"},'
       '{"id":"door","shape":"box","at":[0,1,0],"size":[1.8,0.1,1.8],"color":"yellow"},'
       '{"id":"pipe","shape":"tube","size":[0.12],"path":[[-3,0,0],[-1,0.4,0],[0,0.6,0]]},'
       '{"id":"wing","shape":"extrude","size":[0.15],"outline":[[0,0],[2,-2.5],[3,-2.5],[2,0]],"turn":[90,0,0]}],'
       '"arrows":[{"from":[0,-0.6,0],"to":[0,-3,0],"kind":"thrust","label":"Thrust"}]}]')
OPEN = '[DRAW:3d {"move":[{"id":"door","to":[0,1.6,-0.6],"turn":[-60,0,0]}],"focus":"fan"}]'


def layer(tag):
    return json.loads(atticus.parse_draw(tag)['shapes'][0]['text'])


class SceneTagTests(unittest.TestCase):
    def test_scene_tag_becomes_one_card_shape(self):
        out = atticus.parse_draw(FAN)
        self.assertEqual(out['screen'], 'card')
        self.assertEqual([s['kind'] for s in out['shapes']], ['scene3d'])
        scene = layer(FAN)
        self.assertEqual([p['id'] for p in scene['parts']], ['body', 'fan', 'door', 'pipe', 'wing'])
        self.assertEqual(scene['parts'][1]['color'], '#4f7fc9')   # names become solid illustration colours
        self.assertEqual(scene['arrows'][0]['kind'], 'thrust')

    def test_bad_parts_are_dropped_and_the_rest_kept(self):
        scene = atticus.scene3d('3d {"parts":[{"shape":"teapot","size":[1]},{"shape":"box","size":[1,1]},'
                                '{"shape":"box","size":[1,1,-1]},{"shape":"box","size":[1,1,1],"at":[1e9,0,0]},'
                                '{"shape":"tube","size":[0.1],"path":[[0,0,0]]},{"shape":"sphere","size":[1],"color":"url(x)"},'
                                '{"id":"x y","shape":"cone","size":[1,2],"label":"' + 'a' * 200 + '"}]}')
        self.assertEqual([p['shape'] for p in scene['parts']], ['sphere', 'cone'])
        self.assertEqual(scene['parts'][0]['color'], '#b8bec7')   # anything but a name or #rrggbb falls back
        self.assertEqual(scene['parts'][1]['id'], 'p7')           # a bad id gets a fresh one
        self.assertEqual(len(scene['parts'][1]['label']), 60)

    def test_nothing_drawable_or_not_json_is_no_tag(self):
        for body in ('3d {}', '3d {"parts":[{"shape":"teapot"}]}', '3d {not json}', '3d [1,2]', '3d {"x":' + '1' * 31000 + '}'):
            self.assertIsNone(atticus.scene3d(body), body)
        self.assertIsNone(atticus.parse_draw('[DRAW:3d {"parts":[]}]'))

    def test_true_silhouettes_lathe_tapered_tube_and_groups(self):
        scene = atticus.scene3d('3d {"parts":[{"id":"lv","shape":"lathe","size":[1],"profile":[[0,0],[1,1],[0.6,2]],"group":"heart"},'
                                '{"shape":"lathe","size":[1],"profile":[[0,0],[1,1]]},{"shape":"lathe","size":[1],"profile":[[-1,0],[1,1],[1,2]]},'
                                '{"id":"aorta","shape":"tube","size":[0.4],"radii":[0.5,0.3,0.2],"path":[[0,0,0],[1,2,0],[2,1,0]]},'
                                '{"shape":"ellipsoid","size":[1,1.4,0.8]},{"shape":"capsule","size":[0.2,2]},{"shape":"torus","size":[1,0.1]}]}')
        self.assertEqual([p['shape'] for p in scene['parts']], ['lathe', 'tube', 'ellipsoid', 'capsule', 'torus'])   # a profile needs 3 points, radii >= 0
        self.assertEqual(scene['parts'][0]['group'], 'heart')
        self.assertEqual(scene['parts'][1]['radii'], [0.5, 0.3, 0.2])

    def test_a_whole_skeleton_is_not_too_long(self):   # 22:10 Dec 11: a 50-part skeleton was dropped and the jet stayed
        bones = [{'id': f'b{i}', 'shape': 'capsule', 'size': [0.06, 0.5], 'at': [0.3 * (i % 5), 0.25 * i - 6, 0.1], 'turn': [0, 0, 10],
                  'color': 'gray', 'group': 'sk', 'label': f'Bone number {i}'} for i in range(50)]
        tag = '[DRAW:3d ' + json.dumps({'title': 'Human skeleton', 'parts': bones}) + ']'
        self.assertGreater(len(tag), 8000)
        self.assertEqual(len(layer(tag)['parts']), 50)

    def test_blob_xray_paths_and_closing_steps(self):
        scene = atticus.scene3d('3d {"parts":[{"id":"body","shape":"blob","size":[0.5],"balls":[[0,0,0,1,1.4,1],[1,0,0,0.8],[0,0,0,1],[1,2,3,0,1,1],"x"],"xray":true},'
                                '{"shape":"blob","size":[0.5],"balls":[]},{"shape":"blob","size":[9],"balls":[[0,0,0,1]]}],'
                                '"arrows":[{"path":[[0,1,0],[0.5,0,0.3],[0,-1,0]],"color":"navy","label":"Flow"},{"path":[[0,0,0],[1,1,1]]}]}')
        body, big = scene['parts']
        self.assertEqual(body['balls'], [[0, 0, 0, 1, 1.4, 1], [1, 0, 0, 0.8], [0, 0, 0, 1]])   # a flat ellipsoid or junk is dropped
        self.assertTrue(body['xray'])
        self.assertEqual(big['size'], [3.0])   # smoothness is capped: a blob, not a puddle
        self.assertEqual(scene['arrows'][0]['path'][1], [0.5, 0, 0.3])
        self.assertEqual((scene['arrows'][0]['from'], scene['arrows'][0]['to'], scene['arrows'][0]['color']), ([0, 1, 0], [0, -1, 0], '#3c5a7d'))
        self.assertNotIn('path', scene['arrows'][1])   # two points: from and to, as before
        closing = atticus.scene3d('3d {"solid":["body","bad id"],"view":"Front","photo":"Heart","xray":["vc"]}')
        self.assertEqual(closing, {'xray': ['vc'], 'solid': ['body'], 'view': 'front', 'photo': 'Heart'})
        self.assertEqual(atticus.scene3d('3d {"solid":true}'), {'solid': True})
        self.assertIsNone(atticus.scene3d('3d {"view":"sideways"}'))

    def test_a_circle_on_the_model_names_the_parts_inside_it(self):   # 23:40 Dec 11: it described the wallpaper instead
        scene = {'title': 'Heart', 'parts': [{'label': 'Aorta', 'rect': [500, 100, 120, 200]}, {'label': 'Left ventricle', 'rect': [450, 300, 200, 200]},
                                             {'label': 'Vena cava', 'rect': [380, 80, 40, 220]}, {'label': 5, 'rect': [0, 0, 1, 1]}]}
        circle = atticus.Gesture('circle', box=atticus.Rect(490, 120, 140, 150))
        note = atticus.scene_note(scene, circle)
        self.assertIn('"Heart"', note)
        self.assertIn('not in the picture', note)
        self.assertIn('over: Aorta', note)
        self.assertNotIn('Vena cava', note)
        point = atticus.Gesture('point', spots=((550, 400),))
        self.assertIn('over: Left ventricle', atticus.scene_note(scene, point))
        away = atticus.scene_note(scene, atticus.Gesture('circle', box=atticus.Rect(1200, 700, 50, 50)))
        self.assertIn('not on any of its named parts', away)
        self.assertIn('Its named parts: Aorta, Left ventricle, Vena cava', atticus.scene_note(scene))   # asked without a gesture
        self.assertEqual(atticus.scene_note(None, circle), '')
        self.assertEqual(atticus.scene_note({'parts': 'x'}), '')

    def test_later_steps_move_and_hide_by_id(self):
        self.assertEqual(layer(OPEN), {'move': [{'id': 'door', 'to': [0, 1.6, -0.6], 'turn': [-60, 0, 0]}], 'focus': 'fan'})
        self.assertEqual(layer('[DRAW:3d {"hide":["door","bad id"]}]'), {'hide': ['door']})

    def test_streamed_answer_splits_scene_tags_with_their_sentences(self):
        chunks, tags, arriving = atticus._drawing_parts(FAN + ' Air goes down. ' + OPEN + ' The door opens.', final=True)
        self.assertEqual((tags, arriving), ([FAN, OPEN], False))
        self.assertEqual(chunks, ['', ' Air goes down. ', ' The door opens.'])
        _, tags, arriving = atticus._drawing_parts(FAN[:200], final=False)   # half a scene is never drawn or spoken
        self.assertEqual((tags, arriving), ([], True))

    def test_prompt_teaches_the_format_briefly(self):
        line = next(l for l in atticus.DRAWING.splitlines() if '[DRAW:3d' in l)
        self.assertLess(len(line), 2400)   # sent with every ask: the heart example teaches the flow in one line
        self.assertIn('never a plain ball', line)
        self.assertIn('"thrust"', line)

    def test_app_takes_the_shape_and_its_page(self):
        swift = (ROOT / 'Atticus.swift').read_text()
        self.assertIn('case "scene3d": return r.card != nil', swift)
        self.assertIn('file("scene3d.html")', swift)
        show = swift[swift.index('func showScene('):swift.index('func hideScene(')]
        self.assertIn('layer?.addSublayer(l)', show)   # every redraw repaints the card; the scene must come back over it
        self.assertTrue((ROOT / 'ui/vendor/three.min.js').exists())
        self.assertTrue((ROOT / 'licenses/three.js.txt').exists())


class SceneAnswerTests(unittest.TestCase):
    """One answer's tags through InlineDrawing: the card size and a follow-up keeping the last scene."""
    def setUp(self):
        self.dir = scratch_dir(self)
        p = patch.object(atticus, 'screens', return_value=[['Main', 0, 0, 1728, 1117]]); p.start(); self.addCleanup(p.stop)

    def shapes(self, inline, tag):
        with patch.dict(os.environ, {'ATTICUS_SCREEN': 'Main'}):
            return inline.shapes(tag)

    def test_a_3d_answer_gets_a_bigger_card_that_fits_the_screen(self):
        inline = atticus.InlineDrawing(); self.shapes(inline, FAN)
        self.assertEqual(inline.card[2:], [960, 608])
        sketch = atticus.InlineDrawing(); self.shapes(sketch, '[DRAW:sketch <svg viewBox="0 0 600 380"><circle cx="9" cy="9" r="5"/></svg>]')
        self.assertEqual(sketch.card[2:], [600, 380])
        with patch.object(atticus, 'screens', return_value=[['Main', 0, 0, 800, 600]]):
            small = atticus.InlineDrawing(); self.shapes(small, FAN)
        self.assertLessEqual(small.card[2], 800 - 64)   # never past the screen

    def test_follow_up_keeps_the_last_scene_and_a_titled_one_starts_over(self):
        first = atticus.InlineDrawing()
        for tag in (FAN, OPEN): self.shapes(first, tag)
        follow = atticus.InlineDrawing()
        nozzle = '[DRAW:3d {"parts":[{"id":"nozzle","shape":"cylinder","at":[-3,0,0],"size":[0.4,0.6]}]}]'
        got = json.loads(self.shapes(follow, nozzle)[0]['text'])
        self.assertEqual([l.get('title') for l in got['base']], ['Lift fan', None])   # the jet and its open door stay
        self.assertEqual(got['parts'][0]['id'], 'nozzle')
        later = json.loads(self.shapes(follow, '[DRAW:3d {"focus":"nozzle"}]')[0]['text'])
        self.assertNotIn('base', later)   # only an answer's first layer carries the earlier scene
        fresh = atticus.InlineDrawing()
        heart = '[DRAW:3d {"title":"Heart","parts":[{"shape":"sphere","size":[2]}]}]'
        self.assertNotIn('base', json.loads(self.shapes(fresh, heart)[0]['text']))
        stored = json.loads((self.dir / 'scene3d-last.json').read_text())
        self.assertEqual([l.get('title') for l in stored['layers']], ['Heart'])

    def test_a_photo_is_fetched_once_shown_as_data_and_stored_as_its_title(self):
        class Reply(io.BytesIO):
            def __init__(self, body, kind='application/json'): super().__init__(body); self.headers = email.message.Message(); self.headers['Content-Type'] = kind
            def __enter__(self): return self
            def __exit__(self, *a): pass
        asked = []
        def urlopen(req, timeout):
            asked.append(req.full_url)
            if 'rest_v1' in req.full_url: return Reply(json.dumps({'title': 'Mikoyan MiG-29', 'thumbnail': {'source': 'https://thumb.wikimedia.org/x/330px-mig.jpg?utm_source=en.wikipedia.org'}}).encode())
            return Reply(b'JPEGDATA', 'image/jpeg')
        tag = '[DRAW:3d {"title":"Jet","parts":[{"id":"f","shape":"sphere","size":[1]}],"photo":"MiG-29"}]'
        with patch.object(atticus.urllib.request, 'urlopen', side_effect=urlopen):
            got = json.loads(self.shapes(atticus.InlineDrawing(), tag)[0]['text'])
            again = json.loads(self.shapes(atticus.InlineDrawing(), tag)[0]['text'])
        self.assertEqual(got['photo'], {'src': 'data:image/jpeg;base64,' + base64.b64encode(b'JPEGDATA').decode(), 'caption': 'Mikoyan MiG-29'})
        self.assertEqual(again['photo'], got['photo'])
        self.assertEqual(len(asked), 2)   # the second answer reads it from disk
        self.assertEqual(json.loads((self.dir / 'scene3d-last.json').read_text())['layers'][0]['photo'], 'MiG-29')
        with patch.object(atticus.urllib.request, 'urlopen', side_effect=OSError('offline')):
            offline = json.loads(self.shapes(atticus.InlineDrawing(), tag.replace('MiG-29', 'Heart'))[0]['text'])
        self.assertNotIn('photo', offline)   # no picture: the scene still draws

    def test_an_old_scene_is_not_continued(self):
        self.shapes(atticus.InlineDrawing(), FAN)
        with patch.object(atticus.time, 'time', return_value=time.time() + 601):
            got = json.loads(self.shapes(atticus.InlineDrawing(), OPEN)[0]['text'])
        self.assertNotIn('base', got)


SKETCH = '[DRAW:sketch <svg viewBox="0 0 600 380"><text x="30" y="50" font-size="34" fill="#f4f4f5">Bicycle</text><circle cx="150" cy="250" r="60"/></svg>]'
PEDAL = '[DRAW:sketch <svg viewBox="0 0 600 380"><circle cx="300" cy="260" r="20"/></svg>]'


class FollowUpCardTests(unittest.TestCase):
    """Phase 3: a follow-up builds on the last answer's card with [DRAW:add]; [DRAW:clear] or a new subject starts over."""
    def setUp(self):
        self.dir = scratch_dir(self)
        p = patch.object(atticus, 'screens', return_value=[['Main', 0, 0, 1728, 1117]]); p.start(); self.addCleanup(p.stop)
        e = patch.dict(os.environ, {'ATTICUS_SCREEN': 'Main'}); e.start(); self.addCleanup(e.stop)

    def answer(self, text):
        """The last payload's steps for one whole streamed answer."""
        events = atticus.InlineDrawing().feed(text, final=True)[1]
        return events[-1][1]['steps'] if events else []

    def sketches(self, step):
        return [s['text'] for s in step['shapes'] if s['kind'] == 'svg']

    def test_add_and_clear_are_their_own_tags(self):
        self.assertEqual(atticus.parse_draw('[DRAW:add]'), 'add')
        self.assertEqual(atticus.parse_draw('[DRAW: add ]'), 'add')
        self.assertIsNone(atticus.parse_draw('[DRAW:add 10,10]'))
        self.assertEqual(atticus.parse_draw('[DRAW:clear]'), 'clear')

    def test_a_sketch_follow_up_with_add_draws_on_the_last_card(self):
        self.answer(SKETCH + ' A bicycle has two wheels.')
        steps = self.answer('[DRAW:add] ' + PEDAL + ' The pedal turns the chain. ' + '[DRAW:sketch <svg viewBox="0 0 600 380"><line x1="1" y1="1" x2="9" y2="9"/></svg>] The chain turns the wheel.')
        first = self.sketches(steps[0])
        self.assertEqual(len(first), 2); self.assertIn('Bicycle', first[0]); self.assertIn('r="20"', first[1])   # the old layer under, the new one last (it draws on)
        self.assertEqual(len(self.sketches(steps[1])), 1)   # only the first step carries the old card
        stored = json.loads((self.dir / 'scene3d-last.json').read_text())
        self.assertEqual(len(stored['tags']), 3)   # a further follow-up keeps all three layers

    def test_without_add_a_sketch_starts_over(self):
        self.answer(SKETCH + ' A bicycle has two wheels.')
        steps = self.answer(PEDAL + ' A pedal.')
        self.assertEqual(len(self.sketches(steps[0])), 1)
        self.assertEqual(json.loads((self.dir / 'scene3d-last.json').read_text())['tags'], [PEDAL])

    def test_card_marks_are_redrawn_on_the_new_card(self):
        self.answer('[DRAW:circle 300,190 90 blue fill:Gear:card] A gear.')
        steps = self.answer('[DRAW:add] [DRAW:arrow 100,100 200,150 yellow:Turn:card] It turns.')
        kinds = [s['kind'] for s in steps[0]['shapes']]
        self.assertIn('arrow', kinds); self.assertLess(kinds.index('circle'), kinds.index('arrow'))   # the gear is back, under the arrow

    def test_clear_first_keeps_an_untitled_3d_layer_from_continuing(self):
        self.answer(FAN + ' A lift fan.')
        steps = self.answer('[DRAW:clear] ' + OPEN + ' The door opens.')
        self.assertNotIn('base', json.loads(steps[0]['shapes'][0]['text']))
        steps = self.answer(OPEN + ' The door opens.')   # the default for an untitled layer: it builds on the model
        self.assertEqual(json.loads(steps[0]['shapes'][0]['text'])['base'], [layer(OPEN)])   # the cleared answer's layer is the whole model now
        self.answer(FAN + ' A lift fan.')
        titled = FAN.replace('"title":"Lift fan"', '"title":"Nozzle"')
        steps = self.answer('[DRAW:add] ' + titled + ' And its nozzle.')
        self.assertEqual([l.get('title') for l in json.loads(steps[0]['shapes'][0]['text'])['base']], ['Lift fan'])   # add wins over a title

    def test_a_clear_with_nothing_after_it_takes_the_card_down(self):
        """20:40 Dec 12: "[DRAW:clear] I cleared it" sent the app nothing, five times; the piston engine stayed and was still saved."""
        self.answer(FAN + ' A lift fan.')
        events = atticus.InlineDrawing().feed('[DRAW:clear] Okay, the board is clear.', final=True)[1]
        self.assertEqual(events, [(None, {'clear': True})])
        self.assertEqual(json.loads((self.dir / 'scene3d-last.json').read_text())['layers'], [])
        self.assertEqual(atticus.card_note(), '')
        inline, sent = atticus.InlineDrawing(), []
        text = '[DRAW:clear] Okay, the board is clear. Is it gone?'
        for k in range(14, len(text) + 1, 5): sent += inline.feed(text[:k])[1]
        sent += inline.feed(text, final=True)[1]
        self.assertEqual(sent, [(None, {'clear': True})])   # once, as soon as it streams in
        events = atticus.InlineDrawing().feed('[DRAW:clear] ' + FAN + ' A lift fan.', final=True)[1]
        self.assertEqual(events[0][1], {'clear': True}); self.assertIn('steps', events[-1][1])   # the old card goes, then the new one draws
        self.assertEqual(len(json.loads((self.dir / 'scene3d-last.json').read_text())['layers']), 1)   # the new card is kept
        events = atticus.InlineDrawing().feed(SKETCH + ' A bicycle. [DRAW:clear] Never mind.', final=True)[1]
        self.assertEqual(events[0][1], {'clear': True})   # cleared at the end with nothing after: the sketch goes too
        self.assertIn('[DRAW:clear]', (ROOT / 'atticus.py').read_text())
        self.assertIn('j["clear"] as? Bool == true', (ROOT / 'Atticus.swift').read_text())   # the app takes it down

    def test_a_new_kind_of_card_forgets_the_other(self):
        self.answer(FAN + ' A lift fan.')
        self.answer(SKETCH + ' A bicycle.')
        self.assertEqual(json.loads((self.dir / 'scene3d-last.json').read_text())['layers'], [])
        self.answer(FAN + ' A lift fan.')
        self.assertEqual(json.loads((self.dir / 'scene3d-last.json').read_text())['tags'], [])

    def test_the_next_prompt_says_what_the_card_holds(self):
        self.assertEqual(atticus.card_note(), '')
        self.answer(FAN + ' A lift fan. ' + '[DRAW:3d {"hide":["wing"]}] No wing.')
        note = atticus.card_note()
        self.assertIn('3D "Lift fan"', note); self.assertIn('fan (Lift fan)', note); self.assertIn('door', note)
        self.assertNotIn('wing', note.partition('part ids:')[2].partition('.')[0])   # hidden parts aren't offered
        self.assertIn('[DRAW:add]', note); self.assertIn('[DRAW:clear]', note)
        self.answer(SKETCH + ' A bicycle.')
        self.assertIn('a sketch "Bicycle" in 1 layer', atticus.card_note())
        with patch.object(atticus.time, 'time', return_value=time.time() + 601):
            self.assertEqual(atticus.card_note(), '')   # past 10 minutes the card is not offered

    def test_the_app_forgets_the_card_with_the_chat(self):
        swift = (ROOT / 'Atticus.swift').read_text()
        self.assertIn('"/scene3d-last.json"', swift)
        self.assertNotIn('removeItem(atPath: app.recent)', swift)
        self.assertEqual(swift.count('forgetChat()'), 5)   # the definition and the four ways a conversation ends


def angle(a, b):
    import math
    return math.degrees(math.acos(sum(x * y for x, y in zip(a, b)) / (math.dist(a, [0, 0, 0]) * math.dist(b, [0, 0, 0]))))


class BuiltinFigureTests(unittest.TestCase):
    """Built-in 3D figures (12:20 Dec 12: a hand-built heart was "a red bag", an sp3 carbon a flat star): exact parts
    by name, still drawn sentence by sentence through "show"."""
    def figure(self, data, active=None):
        return atticus.scene3d('3d ' + json.dumps(data), active)

    def atoms(self, scene):
        return {p['id']: p['at'] for p in scene['parts'] if p['id'] == 'center' or p['id'].startswith('atom')}

    def test_heart_builds_by_sets_and_a_later_step_needs_only_show(self):
        first = self.figure({'title': 'Heart', 'model': 'heart', 'show': ['chambers']})
        self.assertEqual([p['id'] for p in first['parts']], ['rv', 'lv', 'ra', 'la'])
        self.assertEqual(first['builtin'], {'model': 'heart'})
        vessels = self.figure({'show': ['aorta', 'pulmonary']}, first['builtin'])   # no "model": the card's figure
        self.assertEqual({p['id'] for p in vessels['parts']}, {'aorta', 'brach', 'carotid', 'subclav', 'pa', 'lpa', 'rpa'})
        flow = self.figure({'show': ['flow'], 'xray': ['outside']}, first['builtin'])
        self.assertEqual([a['label'] for a in flow['arrows']], ['From the body', 'To the lungs', 'From the lungs', 'To the body'])
        self.assertIn('rv', flow['xray']); self.assertIn('aorta', flow['xray'])   # set names become ids
        whole = self.figure({'model': 'heart'})
        self.assertEqual(whole['title'], 'Heart')   # a new figure names its own card
        self.assertEqual(len([p for p in whole['parts'] if p.get('label')]), 9)   # chambers and vessels, not valves
        self.assertIsNone(self.figure({'show': ['flow']}))   # nothing on the card to show from

    def test_molecules_sit_at_their_real_angles(self):
        ch4 = self.atoms(self.figure({'molecule': 'CH4'}))
        bonds = [ch4[f'atom{i}'] for i in range(1, 5)]
        for i in range(4):
            for j in range(i + 1, 4): self.assertAlmostEqual(angle(bonds[i], bonds[j]), 109.47, delta=0.2)
        nh3 = self.atoms(self.figure({'molecule': 'NH3'}))
        self.assertAlmostEqual(angle(nh3['atom1'], nh3['atom2']), 107, delta=0.3)
        h2o = self.figure({'molecule': 'H₂O'})
        w = self.atoms(h2o)
        self.assertAlmostEqual(angle(w['atom1'], w['atom2']), 104.5, delta=0.3)
        self.assertEqual(len([p for p in h2o['parts'] if p['id'] in ('lp1', 'lp2')]), 2)   # both lone pairs, by default
        self.assertEqual(next(p for p in h2o['parts'] if p['id'] == 'angle')['label'], '104.5°')
        bf3 = self.atoms(self.figure({'molecule': 'BF3'}))
        self.assertTrue(all(abs(v[2]) < 1e-6 for v in bf3.values()))   # flat
        self.assertAlmostEqual(angle(bf3['atom1'], bf3['atom2']), 120, delta=0.2)
        sf6 = self.atoms(self.figure({'molecule': 'SF6'}))
        self.assertAlmostEqual(angle(sf6['atom1'], sf6['atom2']), 90, delta=0.2)
        xef4 = self.figure({'molecule': 'XeF4'})
        ring = self.atoms(xef4)
        self.assertTrue(all(abs(ring[f'atom{i}'][1]) < 1e-6 for i in range(1, 5)))   # square planar, the pairs above and below
        self.assertEqual(len([p for p in xef4['parts'] if p['id'].startswith('lp') and len(p['id']) == 3]), 2)
        custom = self.figure({'molecule': {'center': 'S', 'bonds': ['=O', '=O'], 'lone': 1}})
        self.assertIn('bond1b', [p['id'] for p in custom['parts']])   # a double bond: two sticks
        self.assertIsNone(self.figure({'molecule': 'Unobtainium'}))

    def test_sp3_steps_orbitals_first_then_hydrogens(self):
        first = self.figure({'title': 'sp³', 'molecule': 'CH4', 'show': ['center', 'orbitals']})
        self.assertEqual({p['id'] for p in first['parts']}, {'center'} | {f'orb{i}{b}' for i in range(1, 5) for b in ('', 'b')})
        self.assertTrue(all(p.get('xray') for p in first['parts'] if p['id'].startswith('orb')))
        self.assertEqual(next(p for p in first['parts'] if p['id'] == 'orb1')['label'], 'sp³ orbital')
        then = self.figure({'show': ['atoms', 'bonds', 's']}, first['builtin'])
        self.assertEqual(len([p for p in then['parts'] if p['id'].startswith('s') and p['id'][1:].isdigit()]), 4)   # each H's 1s orbital

    def test_ethene_pi_bond_is_above_and_below_its_flat_plane(self):
        e = self.figure({'molecule': 'C2H4', 'show': 'all'})
        hydrogens = [p['at'] for p in e['parts'] if p['id'].startswith('atom')]
        self.assertTrue(all(abs(h[1]) < 1e-6 for h in hydrogens))   # the molecule lies flat (y = 0)
        lobes = [p for p in e['parts'] if p['id'].startswith('p1') or p['id'].startswith('p2')]
        self.assertTrue(lobes and all(abs(p['path'][-1][1]) > 1 and abs(p['path'][-1][2]) < 1e-6 for p in lobes))   # p orbitals straight up and down
        self.assertIn('π bond', [p.get('label') for p in e['parts']])
        self.assertEqual(len([p for p in self.figure({'molecule': 'C2H2', 'show': ['pi']})['parts'] if p['id'].startswith('pi')]), 4)   # two π bonds

    def test_atom_and_dna(self):
        self.assertEqual(atticus._shells(11), [2, 8, 1])
        self.assertEqual(atticus._shells(26), [2, 8, 14, 2])
        na = self.figure({'atom': 'sodium'})
        self.assertEqual(na['title'], 'Sodium atom')
        self.assertEqual(len([p for p in na['parts'] if p['id'].startswith('e')]), 11)
        dna = self.figure({'dna': 8})
        self.assertEqual(len([p for p in dna['parts'] if p['id'].startswith('b')]), 16)

    def test_the_prompt_offers_the_built_ins(self):
        line = next(l for l in atticus.DRAWING.splitlines() if '[DRAW:3d' in l)
        for word in ('"model":"heart"', '"molecule":"CH4"', '"atom":"Na"', '"dna":10', '"show"'): self.assertIn(word, line)
        sketch = next(l for l in atticus.DRAWING.splitlines() if '[DRAW:sketch' in l)
        self.assertIn('never a redraw, a second picture', sketch)
        self.assertIn('molecule or orbital is 3D', atticus.DRAWING)


class CardNameTests(unittest.TestCase):
    def setUp(self):
        self.dir = scratch_dir(self)
        p = patch.object(atticus, 'screens', return_value=[['Main', 0, 0, 1728, 1117]]); p.start(); self.addCleanup(p.stop)
        e = patch.dict(os.environ, {'ATTICUS_SCREEN': 'Main'}); e.start(); self.addCleanup(e.stop)

    def test_a_card_names_each_thing_once(self):   # 11:31 Dec 12: "Bond" four times and "H" four times
        text = ''.join(f'[DRAW:line 300,190 {x},{y} blue:Bond:card] ' for x, y in ((300, 60), (180, 290), (430, 290))) + 'Three bonds. [DRAW:circle 300,48 16 green fill:H:card] [DRAW:circle 168,300 16 green fill:H:card] Two hydrogens.'
        steps = atticus.InlineDrawing().feed(text, final=True)[1][-1][1]['steps']
        names = [s['text'] for step in steps for s in step['shapes'] if s['kind'] == 'label']
        self.assertEqual(names, ['Bond', 'H'])
        self.assertEqual(len([s for step in steps for s in step['shapes'] if s['kind'] in ('line', 'circle')]), 5)   # every mark stays

    def test_a_follow_up_hears_the_built_in_figure_and_the_sketch_itself(self):
        atticus.InlineDrawing().feed('[DRAW:3d {"title":"Heart","model":"heart","show":["chambers"]}] The heart.', final=True)
        note = atticus.card_note()
        self.assertIn('built-in {"model": "heart"}', note); self.assertIn('not shown yet: ', note); self.assertIn('aorta', note)
        atticus.InlineDrawing().feed(SKETCH + ' A bicycle.', final=True)
        self.assertIn('<circle cx="150" cy="250" r="60"/>', atticus.card_note())   # the frame the next strokes go in
        steps = atticus.InlineDrawing().feed('[DRAW:add] [DRAW:3d {"title":"Heart","model":"heart","show":["chambers"]}] Back to the heart.', final=True)[1]
        self.assertTrue(steps)


HARNESS = r'''import Cocoa
import WebKit
final class Harness: NSObject, WKScriptMessageHandler {
    var posts: [Any] = [], web: WKWebView!
    func userContentController(_ c: WKUserContentController, didReceive m: WKScriptMessage) {
        posts.append(m.body)
        guard m.body as? String == "ready" else { return }
        web.callAsyncJavaScript(CommandLine.arguments[2], arguments: [:], in: nil, in: .page) { r in
            switch r {
            case .success(let x):
                let config = WKSnapshotConfiguration()
                self.web.takeSnapshot(with: config) { image, _ in
                    if let image, let tiff = image.tiffRepresentation, let png = NSBitmapImageRep(data: tiff)?.representation(using: .png, properties: [:]) {
                        try? png.write(to: URL(fileURLWithPath: CommandLine.arguments[3]))
                    }
                    let out = try! JSONSerialization.data(withJSONObject: ["result": x ?? NSNull(), "posts": self.posts])
                    print(String(data: out, encoding: .utf8)!); exit(0)
                }
            case .failure(let e): print(e); exit(1)
            }
        }
    }
}
NSApplication.shared.setActivationPolicy(.prohibited)
let h = Harness(), cfg = WKWebViewConfiguration()
cfg.userContentController.add(h, name: "scene3d")
let window = NSWindow(contentRect: NSRect(x: -4000, y: -4000, width: 600, height: 380), styleMask: [.borderless], backing: .buffered, defer: false)
h.web = WKWebView(frame: NSRect(x: 0, y: 0, width: 600, height: 380), configuration: cfg)
window.contentView = h.web; window.orderFrontRegardless()
h.web.loadHTMLString(try! String(contentsOfFile: CommandLine.arguments[1], encoding: .utf8), baseURL: nil)
DispatchQueue.main.asyncAfter(deadline: .now() + 50) { print("timeout"); exit(1) }
NSApplication.shared.run()
'''


@unittest.skipUnless(sys.platform == 'darwin', 'macOS WebKit page check')
class ScenePageTests(unittest.TestCase):
    def test_sample_scene_renders_and_steps_build_on_it(self):
        page = (ROOT / 'ui/scene3d.html').read_text().replace('/*THREE*/', (ROOT / 'ui/vendor/three.min.js').read_text())
        fan, door = (atticus.parse_draw(t)['shapes'][0]['text'] for t in (FAN, OPEN))
        nozzle = json.dumps({'base': [json.loads(fan)], 'parts': [{'id': 'nozzle', 'shape': 'cone', 'at': [-3, 0, 0], 'size': [0.4, 0.6], 'color': '#fed7aa'}]})
        script = 'scene3d.show(%s, false); await new Promise(r => setTimeout(r, 300));' % json.dumps([fan]) + r'''
const c = document.querySelector('canvas'), gl = c.getContext('webgl2') || c.getContext('webgl');
const px = new Uint8Array(4 * c.width * c.height); gl.readPixels(0, 0, c.width, c.height, gl.RGBA, gl.UNSIGNED_BYTE, px);
let ink = 0; for (let i = 3; i < px.length; i += 4) if (px[i] > 0) ink++;
const first = {parts: scene3d.parts(), names: [...document.querySelectorAll('.name')].map(n => n.textContent), ink: ink / (c.width * c.height),
               title: document.getElementById('title').textContent};
''' + 'scene3d.show(%s, false);' % json.dumps([fan, door]) + r'''
const second = {parts: scene3d.parts().length};
scene3d.show(FAN1, false); const back = scene3d.parts().length;   // Back to step 1, then Next again: the jet is all there

scene3d.show(FANDOOR, true); const forward = scene3d.parts().length;

scene3d.clear(); scene3d.show(NOZZLE, true); const followed = scene3d.parts();

const big = JSON.stringify({title: 'Heart', parts: [{id: 'h', shape: 'sphere', at: [0, 0, 0], size: [6], color: '#fecaca'}]});
scene3d.clear(); scene3d.show([big], false); await new Promise(r => setTimeout(r, 1200));
const fit = scene3d.view();
// 22:18 Dec 11: they turned the skeleton's first step by hand, then the legs came and fell off the card.
const head = JSON.stringify({title: 'Skeleton', parts: [{id: 'skull', shape: 'sphere', at: [0, 4, 0], size: [0.5], color: '#cbd5e1'}]});
const legs = JSON.stringify({parts: [{id: 'legs', shape: 'capsule', at: [0, -1, 0], size: [0.2, 7], color: '#cbd5e1'}]});
scene3d.clear(); scene3d.show([head], false);
document.querySelector('canvas').dispatchEvent(new WheelEvent('wheel', {deltaY: -400, cancelable: true}));   // zoomed in by hand
const zoomed = scene3d.view().radius;
scene3d.show([head, legs], false); const handled = scene3d.view();
const tall = JSON.stringify({title: 'Skeleton', parts: [{id: 's', shape: 'capsule', at: [0, 0, 0], size: [0.3, 8], color: '#cbd5e1'}]});
scene3d.clear(); scene3d.show([tall], true); const grown = scene3d.view();   // measured at full size while it is still growing in
scene3d.clear(); scene3d.show([CROWD], false); const crowd = scene3d.labels();
scene3d.show([CROWD, MOVEGROUP], false); const moved = scene3d.parts().length;
// The heart flow: an x-ray body, a vessel and a flow inside it, names written out in turn, then the solid closing shot.
const blob = JSON.stringify({title: 'Heart', parts: [{id: 'body', shape: 'blob', size: [0.5], balls: [[-0.7, 0, 0, 1.1, 1.5, 1], [0.7, 0, 0, 1.2, 1.6, 1]], color: '#d9463b', xray: true}]});
const vessel = JSON.stringify({parts: [{id: 'vc', shape: 'tube', size: [0.25], path: [[-1, 4, 0], [-1, 2, 0.2], [-0.8, 1, 0.3]], color: '#3c5a7d', label: 'Vena cava'}],
  arrows: [{from: [-0.8, 1, 0.4], to: [-0.4, -1, 0.4], path: [[-0.8, 1, 0.4], [-0.6, 0, 0.5], [-0.4, -1, 0.4]], kind: 'flow', color: '#3c5a7d', label: 'Into the ventricle'}]});
scene3d.clear(); scene3d.show([blob], false);
const xrayed = scene3d.xray();
scene3d.show([blob, vessel], true);
const typing = scene3d.advance(0.5), half = scene3d.labels();
scene3d.advance(4); const written = scene3d.labels();
const W = document.querySelector('canvas').clientWidth, H = document.querySelector('canvas').clientHeight;
scene3d.setKeepOut([[0, 0, W / 2, H]]); scene3d.advance(1); const keptOff = {labels: scene3d.labels(), half: W / 2};   // a photo behind the left half
scene3d.setKeepOut([]);
scene3d.show([blob, vessel, JSON.stringify({solid: ['body'], view: 'front'})], true); scene3d.settle();
const closing = {xray: scene3d.xray(), view: scene3d.view()};
scene3d.show([], false);
return {xrayed, typing, half, written, keptOff, closing, first, second, back, forward, followed, fit, grown, zoomed, handled, crowd, moved, cleared: scene3d.parts().length};
'''
        crowd = json.dumps([{'id': f'c{i}', 'shape': 'ellipsoid', 'at': [0.1 * i, 0, 0], 'size': [1, 1.3, 0.8], 'color': '#fecaca', 'group': 'heart', 'label': f'Chamber {i}'} for i in range(8)]
                           + [{'id': 'lv', 'shape': 'lathe', 'size': [1], 'profile': [[0, 0], [0.9, 0.6], [1.1, 1.6], [0.7, 2.4]], 'at': [2, -2, 0], 'color': '#fecaca', 'label': 'Left ventricle'},
                              {'id': 'ao', 'shape': 'tube', 'size': [0.3], 'radii': [0.4, 0.2], 'path': [[0, 1, 0], [1, 3, 0], [3, 2, 0]], 'color': '#fecaca', 'label': 'Aorta'}])
        crowd = json.dumps({'title': 'Crowded', 'parts': json.loads(crowd)})
        movegroup = json.dumps({'move': [{'id': 'heart', 'to': [-2, 0, 0], 'turn': [0, 30, 0]}]})
        script = script.replace('CROWD', json.dumps(crowd)).replace('MOVEGROUP', json.dumps(movegroup))
        script = script.replace('FAN1', json.dumps([fan])).replace('FANDOOR', json.dumps([fan, door])).replace('NOZZLE', json.dumps([nozzle]))
        with tempfile.TemporaryDirectory() as tmp:
            src, binary, html = Path(tmp, 'h.swift'), Path(tmp, 'h'), Path(tmp, 'scene.html')
            src.write_text(HARNESS); html.write_text(page)
            built = subprocess.run(['swiftc', str(src), '-o', str(binary)], capture_output=True, text=True)
            self.assertEqual(built.returncode, 0, built.stderr)
            shot = os.environ.get('SCENE3D_PNG') or str(Path(tmp, 'scene.png'))
            run = subprocess.run([str(binary), str(html), script, shot], capture_output=True, text=True, timeout=60)
        self.assertEqual(run.returncode, 0, run.stdout + run.stderr)
        got = json.loads(run.stdout.strip().splitlines()[-1])
        self.assertEqual([p for p in got['posts'] if isinstance(p, str) and p.startswith('error')], [])
        first = got['result']['first']
        self.assertEqual(first['parts'], ['body', 'fan', 'door', 'pipe', 'wing'])
        self.assertEqual(sorted(first['names']), ['Fuselage', 'Lift fan', 'Thrust'])
        self.assertEqual(first['title'], 'Lift fan')
        self.assertGreater(first['ink'], 0.02)   # the scene really drew, on a clear background
        self.assertLess(first['ink'], 0.9)
        self.assertEqual(got['result']['second']['parts'], 5)   # a step moves parts; it never rebuilds them away
        self.assertEqual((got['result']['back'], got['result']['forward']), (5, 5))
        self.assertEqual(got['result']['followed'], ['body', 'fan', 'door', 'pipe', 'wing', 'nozzle'])
        fit = got['result']['fit']   # a sphere of radius 6 seen whole: camera well outside it, the whole sphere in view
        self.assertGreater(fit['radius'], 6 / __import__('math').sin(__import__('math').radians(17.5)))
        shown = [l for l in got['result']['crowd'] if l['shown']]
        self.assertGreaterEqual(len(shown), 4)   # eight names on one spot: most find room, none on another
        for i, a in enumerate(shown):
            for b in shown[i + 1:]:
                ax, ay, aw, ah = a['box']; bx, by, bw, bh = b['box']
                self.assertFalse(ax < bx + bw and bx < ax + aw and ay < by + bh and by < ay + ah, (a, b))
        self.assertGreater(got['result']['grown']['goal'], 4.3 / __import__('math').sin(__import__('math').radians(17.5)))   # 22:12 Dec 11: only the legs showed
        handled = got['result']['handled']
        self.assertGreaterEqual(handled['radius'], handled['goal'] - 1e-6)   # pulled back so the new legs show whole
        self.assertGreater(handled['radius'], got['result']['zoomed'])
        self.assertEqual(got['result']['moved'], 10)   # a group moves as one; nothing lost
        self.assertEqual(got['result']['cleared'], 0)
        r = got['result']
        self.assertEqual(r['xrayed'], ['body'])
        self.assertIsNotNone(r['typing']['pointer'])   # the pointer is out, flying to the new part
        self.assertNotEqual([l['text'] for l in r['half']], ['Vena cava', 'Into the ventricle'])   # names are still being written
        self.assertEqual(sorted(l['text'] for l in r['written'] if l['shown']), ['Into the ventricle', 'Vena cava'])
        kept = [l for l in r['keptOff']['labels'] if l['shown']]
        self.assertTrue(kept)
        for l in kept: self.assertGreaterEqual(l['box'][0], r['keptOff']['half'] - 1, l)   # names moved to the clear column
        self.assertEqual(r['closing']['xray'], [])   # the body turned solid
        self.assertAlmostEqual(r['closing']['view']['theta'], 0, delta=0.1)   # and faces them
        self.assertGreater(r['closing']['view']['phi'], 1.25)


if __name__ == '__main__':
    unittest.main()


def run_page(test, page, handler, script):
    """A page in a hidden WebKit view (HARNESS): the script's result and the page's posts."""
    with tempfile.TemporaryDirectory() as tmp:
        src, binary, html = Path(tmp, 'h.swift'), Path(tmp, 'h'), Path(tmp, 'page.html')
        src.write_text(HARNESS.replace('name: "scene3d"', f'name: "{handler}"')); html.write_text(page)
        built = subprocess.run(['swiftc', str(src), '-o', str(binary)], capture_output=True, text=True)
        test.assertEqual(built.returncode, 0, built.stderr)
        run = subprocess.run([str(binary), str(html), script, str(Path(tmp, 'shot.png'))], capture_output=True, text=True, timeout=60)
    test.assertEqual(run.returncode, 0, run.stdout + run.stderr)
    got = json.loads(run.stdout.strip().splitlines()[-1])
    test.assertEqual([p for p in got['posts'] if isinstance(p, str) and p.startswith('error')], [])
    return got['result']


@unittest.skipUnless(sys.platform == 'darwin', 'macOS WebKit page check')
class StepPageTests(unittest.TestCase):
    def test_a_sketch_step_waits_for_the_last_one_instead_of_snapping_it_done(self):   # 12:20 Dec 12: one tire, then the whole bicycle
        page = (ROOT / 'ui/sketch.html').read_text().replace('/*ROUGH*/', (ROOT / 'ui/vendor/rough.js').read_text()).replace('/*FREEHAND*/', (ROOT / 'ui/vendor/perfect-freehand.js').read_text())
        wheels = '<svg viewBox="0 0 600 380"><circle cx="140" cy="250" r="75" fill="none" stroke="#e5e7eb"/><circle cx="460" cy="250" r="75" fill="none" stroke="#e5e7eb"/></svg>'
        frame = '<svg viewBox="0 0 600 380"><path d="M140 250 L250 250 L320 150 L200 150 Z" fill="none" stroke="#bfdbfe" stroke-width="5"/></svg>'
        one, two = json.dumps([wheels]), json.dumps([wheels, frame])
        got = run_page(self, page, 'sketch', f"""
const a = sketch.show({one}, true), first = sketch.state();
sketch.show({one}, false); const redraw = sketch.state();
sketch.seek(0.5); const midway = sketch.state();
const b = sketch.show({two}, true), next = sketch.state();
sketch.show({one}, false); const back = sketch.state();
return {{a, first, redraw, midway, b, next, back}};""")
        self.assertGreater(got['a'], 1)   # two wheels take a while to draw
        self.assertEqual(got['redraw'], got['first'])   # the same step again keeps drawing where it was
        self.assertEqual(got['next']['layers'], 2)
        self.assertGreater(got['b'], got['a'] + 0.3)   # the frame is drawn after the wheels, not instead of finishing them
        self.assertEqual(got['next']['playhead'], 0.5)   # nothing jumped ahead
        self.assertEqual(got['back'], {'playhead': 0, 'ends': 0, 'layers': 1})   # Back: step 1 shown whole, at once

    def test_a_later_name_never_lands_on_an_earlier_one_and_boxes_hold_their_words(self):   # 12:20 Dec 12: "The gears" over the title
        page = (ROOT / 'ui/sketch.html').read_text().replace('/*ROUGH*/', (ROOT / 'ui/vendor/rough.js').read_text()).replace('/*FREEHAND*/', (ROOT / 'ui/vendor/perfect-freehand.js').read_text())
        a = '<svg viewBox="0 0 600 380"><text x="30" y="50" font-size="34" fill="#f4f4f5">How a bicycle works</text><rect x="40" y="320" width="120" height="36" fill="#bfdbfe"/><text x="52" y="345" font-size="22" fill="#1f2937">Two wheels, one frame</text></svg>'
        b = '<svg viewBox="0 0 600 380"><text x="30" y="50" font-size="34" fill="#f4f4f5">The gears</text><rect x="60" y="320" width="230" height="40" fill="#fde68a"/><text x="72" y="348" font-size="22" fill="#1f2937">Big gear</text></svg>'
        got = run_page(self, page, 'sketch', 'sketch.show(%s, false); sketch.show(%s, true); return sketch.names();' % (json.dumps([a]), json.dumps([a, b])))
        title, wheels, gears, big = got
        self.assertGreaterEqual(wheels[2], 180)   # the box grew past its 120 to hold its words
        overlap = lambda p, q: p[0] < q[0] + q[2] and q[0] < p[0] + p[2] and p[1] < q[1] + q[3] and q[1] < p[1] + p[3]
        for i, p in enumerate(got):
            for q in got[i + 1:]: self.assertFalse(overlap(p, q), (p, q))
        self.assertTrue(all(0 <= p[1] and p[1] + p[3] <= 380 for p in got))   # still on the card

    def test_the_built_in_heart_draws_every_part(self):
        page = (ROOT / 'ui/scene3d.html').read_text().replace('/*THREE*/', (ROOT / 'ui/vendor/three.min.js').read_text())
        layers = [atticus.parse_draw('[DRAW:3d ' + json.dumps(l) + ']', {'model': 'heart'})['shapes'][0]['text']
                  for l in ({'title': 'Heart', 'model': 'heart', 'show': ['chambers']}, {'show': ['vessels']}, {'show': ['flow', 'valves'], 'xray': ['outside']})]
        got = run_page(self, page, 'scene3d', 'const L = %s; for (let i = 1; i <= L.length; i++) scene3d.show(L.slice(0, i), false); scene3d.settle(); return {parts: scene3d.parts(), xray: scene3d.xray()};' % json.dumps(layers))
        self.assertEqual(len(got['parts']), 21)
        self.assertIn('rv', got['xray'])

class BesideTests(unittest.TestCase):
    """[DRAW:beside …]: the card sits next to its subject, never over it, and stays on the display."""
    DISPLAY = [0, 0, 1728, 1117]

    def test_tag_parses_to_a_subject_box(self):
        self.assertEqual(atticus.parse_draw('[DRAW:beside 500,300 100,100]'), {'screen': None, 'beside': [100, 100, 400, 200], 'shapes': []})
        self.assertEqual(atticus.parse_draw('[DRAW:beside 10,10 50,60:screen 2]')['screen'], 2)
        self.assertIsNone(atticus.parse_draw('[DRAW:beside 10,10]'))

    def test_picks_the_roomiest_side_and_never_covers_the_subject(self):
        for subject in ([40, 200, 500, 400], [1200, 200, 480, 400], [100, 60, 1500, 300], [100, 700, 1500, 380]):
            card = atticus.beside_card(subject, self.DISPLAY, (600, 380))
            self.assertIsNotNone(card, subject)
            x, y, w, h = card; sx, sy, sw, sh = subject
            self.assertTrue(x + w <= sx or x >= sx + sw or y + h <= sy or y >= sy + sh, (subject, card))
            self.assertTrue(0 <= x and x + w <= 1728 and 40 <= y and y + h <= 1117, (subject, card))
        self.assertEqual(atticus.beside_card([40, 200, 500, 400], self.DISPLAY, (600, 380))[0], 556)   # right of it

    def test_shrinks_to_fit_or_gives_up(self):
        w = atticus.beside_card([0, 0, 1100, 1117], self.DISPLAY, (960, 608))[2]
        self.assertLess(w, 960); self.assertGreaterEqual(w, 960 * 0.6)
        self.assertIsNone(atticus.beside_card([20, 50, 1690, 1050], self.DISPLAY, (600, 380)))   # full screen: usual spot

    def test_place_card_keeps_off_every_kept_area(self):
        subject, video = [40, 200, 500, 400], [560, 150, 600, 500]   # the photo, and a video right of it
        card = atticus.place_card((600, 380), [subject, video], self.DISPLAY, subject=subject)
        self.assertIsNotNone(card)
        for kept in (subject, video): self.assertEqual(atticus._overlap(card, kept), 0, (card, kept))
        self.assertGreaterEqual(card[2], 600 * 0.6)

    def test_place_card_with_no_subject_avoids_kept_areas_near_the_point(self):
        kept = [[0, 0, 1728, 600]]   # the top of the screen matters
        card = atticus.place_card((600, 380), kept, self.DISPLAY, near=(864, 300))
        self.assertEqual(atticus._overlap(card, kept[0]), 0)
        self.assertIsNone(atticus.place_card((600, 380), [], [0, 0, 100, 100]))   # too small a display

    def test_beside_card_takes_extra_keep_out(self):
        card = atticus.beside_card([40, 200, 500, 400], self.DISPLAY, (600, 380), keep_out=[[540, 0, 700, 1117]])
        self.assertEqual(atticus._overlap(card, [540, 0, 700, 1117]), 0)

    def test_an_answer_places_its_card_beside_the_subject(self):
        root = scratch_dir(self)
        (root / 'draw-screens.json').write_text(json.dumps({'screens': {'1': {'frame': self.DISPLAY, 'pixels': [3456, 2234], 'name': 'Main'}}}))
        with patch.dict(os.environ, {'ATTICUS_ASK': str(root), 'ATTICUS_SCREEN': 'Main'}), patch.object(atticus, 'DIR', str(root)):
            inline = atticus.InlineDrawing()
            inline.shapes('[DRAW:beside 80,400 1080,1200]')   # pixels: 40,200 to 540,600 in points
            inline.shapes('[DRAW:sketch <svg viewBox="0 0 600 380"><circle cx="9" cy="9" r="5"/></svg>]')
            self.assertEqual(inline.card[:3], [556, 200, 600])
            payload = inline.payload([{'say': 'x', 'shapes': []}])
            self.assertEqual(payload['keepOut'], [[40.0, 200.0, 500.0, 400.0]])   # Swift keeps the steps box off the subject
            plain = atticus.InlineDrawing()
            plain.shapes('[DRAW:sketch <svg viewBox="0 0 600 380"><circle cx="9" cy="9" r="5"/></svg>]')
            self.assertEqual(plain.card[0], (1728 - 600) / 2)   # no subject: the usual spot

    def test_with_no_beside_tag_the_card_goes_beside_what_they_pointed_at(self):
        root = scratch_dir(self)
        (root / 'draw-screens.json').write_text(json.dumps({'screens': {'1': {'frame': self.DISPLAY, 'pixels': [3456, 2234], 'name': 'Main'}},
                                                             'pointed': [40, 200, 500, 400]}))
        with patch.dict(os.environ, {'ATTICUS_ASK': str(root), 'ATTICUS_SCREEN': 'Main'}), patch.object(atticus, 'DIR', str(root)):
            inline = atticus.InlineDrawing()
            inline.shapes(FAN)   # a 3D answer that forgot [DRAW:beside]
            x, y, w, h = inline.card
            self.assertGreaterEqual(x, 540)   # right of the circled photo, not over it
            self.assertIn('keepOut', inline.payload([{'say': 'x', 'shapes': []}]))

    def test_swift_keeps_the_steps_box_off_the_subject_and_folds_the_notch(self):
        swift = (ROOT / 'Atticus.swift').read_text()
        self.assertIn('var keepOut: [[Double]]?', swift)
        self.assertIn('(r.keepOut ?? []).filter { $0.count == 4 }.map(Self.rect)', swift)
        self.assertIn('cardShown?(card != nil || r.teaching)', swift)
