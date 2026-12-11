"""[DRAW:3d {json}]: the 3D scene tag is checked JSON, never code, and ui/scene3d.html draws it."""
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
        self.assertEqual(scene['parts'][1]['color'], '#bfdbfe')   # names become the sketch card's soft fills
        self.assertEqual(scene['arrows'][0]['kind'], 'thrust')

    def test_bad_parts_are_dropped_and_the_rest_kept(self):
        scene = atticus.scene3d('3d {"parts":[{"shape":"teapot","size":[1]},{"shape":"box","size":[1,1]},'
                                '{"shape":"box","size":[1,1,-1]},{"shape":"box","size":[1,1,1],"at":[1e9,0,0]},'
                                '{"shape":"tube","size":[0.1],"path":[[0,0,0]]},{"shape":"sphere","size":[1],"color":"url(x)"},'
                                '{"id":"x y","shape":"cone","size":[1,2],"label":"' + 'a' * 200 + '"}]}')
        self.assertEqual([p['shape'] for p in scene['parts']], ['sphere', 'cone'])
        self.assertEqual(scene['parts'][0]['color'], '#cbd5e1')   # anything but a name or #rrggbb falls back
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
        self.assertLess(len(line), 1500)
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

    def test_an_old_scene_is_not_continued(self):
        self.shapes(atticus.InlineDrawing(), FAN)
        with patch.object(atticus.time, 'time', return_value=time.time() + 601):
            got = json.loads(self.shapes(atticus.InlineDrawing(), OPEN)[0]['text'])
        self.assertNotIn('base', got)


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
scene3d.show([], false);
return {first, second, back, forward, followed, fit, grown, zoomed, handled, crowd, moved, cleared: scene3d.parts().length};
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


if __name__ == '__main__':
    unittest.main()
