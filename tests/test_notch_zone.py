"""Dec 14: the penguin sketch was placed top-centre, right where the notch opens its words, so every step's text covered it."""
import unittest

import joeylistens

DISPLAY = [0, 25, 1512, 957]   # a notched laptop's visible area, Quartz points
CARD = (600, 380)


class SketchStaysClearOfTheNotch(unittest.TestCase):
    def test_zone_is_centred_at_the_top_and_inside_the_display(self):
        x, y, w, h = joeylistens.notch_zone(DISPLAY)
        self.assertEqual(y, DISPLAY[1]); self.assertAlmostEqual(x + w / 2, DISPLAY[0] + DISPLAY[2] / 2)
        self.assertLessEqual(w, DISPLAY[2]); self.assertLess(h, DISPLAY[3] / 2)

    def test_the_old_default_spot_is_inside_the_zone_and_the_new_one_is_not(self):
        zone = joeylistens.notch_zone(DISPLAY)
        old = [DISPLAY[0] + (DISPLAY[2] - CARD[0]) / 2, DISPLAY[1] + 64, *CARD]
        self.assertGreater(joeylistens._overlap(old, zone), 0)
        spot = joeylistens.place_card(CARD, [zone], DISPLAY, near=(old[0] + CARD[0] / 2, old[1] + CARD[1] / 2))
        self.assertEqual(joeylistens._overlap(spot, zone), 0)

    def test_a_subject_in_the_top_left_gets_its_card_nearby_not_in_the_opposite_corner(self):
        subject = [20, 60, 200, 80]
        spot = joeylistens.beside_card(subject, DISPLAY, CARD, keep_out=[joeylistens.notch_zone(DISPLAY)])
        self.assertEqual(joeylistens._overlap(spot, joeylistens.notch_zone(DISPLAY)), 0)
        self.assertEqual(joeylistens._overlap(spot, subject), 0)
        self.assertLess(spot[0], DISPLAY[2] / 2); self.assertLess(spot[1], DISPLAY[3] / 2)   # left half, upper half

    def test_kept_always_lists_the_notch_first(self):
        class Fake(joeylistens.InlineDrawing):
            def __init__(self): pass
            def regions(self, frame): return [{'kind': 'window', 'rect': [i, i, 5, 5]} for i in range(20)]
        kept = Fake().kept(DISPLAY)
        self.assertEqual(kept[0], joeylistens.notch_zone(DISPLAY)); self.assertLessEqual(len(kept), 8)


if __name__ == '__main__':
    unittest.main()
