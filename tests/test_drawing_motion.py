"""Motion marks: a pointer that glides a path (move) and arrowheads that stream along one (flow)."""
import unittest

import joeylistens


class MotionTagTests(unittest.TestCase):
    def test_flow_tag_keeps_its_path_and_names_it(self):
        out = joeylistens.parse_draw('[DRAW:flow 210,300 260,180 330,170 red:Oxygen-poor blood]')
        flow, label = out['shapes']
        self.assertEqual(flow, {'kind': 'flow', 'points': [[210, 300], [260, 180], [330, 170]], 'color': 'red'})
        self.assertEqual((label['kind'], label['text'], label['at']), ('label', 'Oxygen-poor blood', [330, 170]))

    def test_move_tag_loops_back_and_forth_when_asked(self):
        shape = joeylistens.parse_draw('[DRAW:move 100,100 160,100 loop yellow:Biceps shortens]')['shapes'][0]
        self.assertEqual((shape['kind'], shape.get('loop')), ('move', True))
        self.assertNotIn('loop', joeylistens.parse_draw('[DRAW:move 100,100 160,100]')['shapes'][0])

    def test_click_move_waits_where_the_pointer_stops(self):
        out = joeylistens.parse_draw('[DRAW:move 40,40 300,20 yellow click:Layers]')
        self.assertTrue(out['wait'])
        self.assertEqual(joeylistens._click_area(out['shapes'], []), [290, 10, 20, 20])

    def test_aliases_and_card(self):
        self.assertEqual(joeylistens.parse_draw('[DRAW:trace 10,10 50,50:card]')['shapes'][0]['kind'], 'move')
        self.assertEqual(joeylistens.parse_draw('[DRAW:stream 10,10 50,50:card]')['screen'], 'card')
        self.assertIsNone(joeylistens.parse_draw('[DRAW:move 10,10]'))   # motion needs a path


class ClickRunTests(unittest.TestCase):
    def test_clicks_tag_waits_and_counts_every_spot(self):
        out = joeylistens.parse_draw('[DRAW:clicks 100,100 200,100 200,200 100,100]')
        self.assertTrue(out['wait'])
        self.assertEqual(out['shapes'], [{'kind': 'clicks', 'points': [[100, 100], [200, 100], [200, 200], [100, 100]], 'color': 'green'}])
        self.assertEqual(joeylistens._click_area(out['shapes'], []), [90, 90, 120, 120])

    def test_clicks_limits(self):
        step = lambda shape: {'steps': [{'say': 'Click the corners.', 'wait': True, 'hit': [0, 0, 10, 10], 'shapes': [shape]}]}
        joeylistens.drawing(step({'kind': 'clicks', 'points': [[0, 0]] * 24}))
        for bad in ({'kind': 'clicks', 'points': [[0, 0]] * 25}, {'kind': 'clicks', 'points': [[0, 0], [1, 1]], 'loop': True}):
            with self.subTest(bad=bad), self.assertRaises(ValueError): joeylistens.drawing(step(bad))

    def test_walkthrough_teaches_one_action_and_click_runs(self):
        self.assertIn('clicks x1,y1', joeylistens.WALKTHROUGH)
        self.assertIn('Never tell later steps', joeylistens.WALKTHROUGH)


class MotionValidationTests(unittest.TestCase):
    def step(self, *shapes):
        return {'steps': [{'say': 'Blood leaves the heart.', 'shapes': list(shapes)}]}

    def test_motion_maps_to_screen_points(self):
        mapping = {'1': {'frame': [-200, 100, 200, 200], 'pixels': [100, 100]}}
        payload = {'steps': [{'screen': 1, 'say': 'It flows.', 'shapes': [{'kind': 'flow', 'points': [[20, 40], [80, 40]], 'loop': True}]}]}
        shape = joeylistens.drawing(payload, mapping)['steps'][0]['shapes'][0]
        self.assertEqual(shape['points'], [[-160, 180], [-40, 180]])

    def test_limits(self):
        joeylistens.drawing(self.step({'kind': 'move', 'points': [[0, 0]] * 64}))
        for bad in ({'kind': 'move', 'points': [[0, 0]]},
                    {'kind': 'flow', 'points': [[0, 0]] * 65},
                    {'kind': 'move', 'points': [[0, 0], [1, 1]], 'loop': 'yes'},
                    {'kind': 'flow', 'points': [[0, 0], [1, 1]], 'fill': True},
                    {'kind': 'line', 'points': [[0, 0], [1, 1]], 'loop': True}):
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                joeylistens.drawing(self.step(bad))

    def test_prompts_teach_motion(self):
        self.assertIn("flow x1,y1", joeylistens.DRAWING)
        self.assertIn('move/flow', joeylistens.DRAW_HELP)


if __name__ == '__main__':
    unittest.main()
