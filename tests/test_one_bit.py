"""One-Bit Desktop (ui/to what kind of ui to change/): three inks, no glass, VT323 bundled, overlays on paper."""
import re
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
TOKENS = (ROOT / 'ui/tokens.css').read_text()
SWIFT = (ROOT / 'JoeyListens.swift').read_text()


class OneBitTests(unittest.TestCase):
    def test_three_inks_only(self):
        default, _, themes = TOKENS.partition(':root[data-colors=')   # Settings → Colours: One-Bit is the default; the others swap the same three inks
        inks = dict(re.findall(r'--(ink|paper|quiet)-rgb:\s*([\d,\s]+);', default))
        for theme in re.findall(r'\{([^}]*)\}', ':root[data-colors=' + themes if themes else ''):
            self.assertEqual(sorted(re.findall(r'--([a-z0-9-]+)-rgb:', theme)), ['ink', 'paper', 'quiet'], theme)
        self.assertEqual({k: v.replace(' ', '') for k, v in inks.items()}, {'ink': '0,0,0', 'paper': '255,255,255', 'quiet': '85,85,85'})
        for name, value in re.findall(r'--([a-z0-9-]+)-rgb:\s*([^;]+);', default):
            if name not in inks:
                self.assertRegex(value.strip(), r'^var\(--(ink|paper|quiet)-rgb\)$', f'--{name}-rgb must fold onto one of the three inks')

    def test_no_dark_variant_and_no_glass_in_pages(self):
        self.assertNotIn('prefers-color-scheme: dark', TOKENS)
        self.assertRegex(TOKENS, r'backdrop-filter:\s*none\s*!important')
        for page in ('ui.html', 'agents.html', 'meeting.html'):
            self.assertIn('class="flip"', (ROOT / 'ui' / page).read_text(), f'{page} was dark glass: its white channels must mean ink')

    def test_font_bundled_with_its_licence(self):
        self.assertTrue((ROOT / 'ui/vendor/VT323.ttf').stat().st_size > 10000)
        self.assertIn('SIL Open Font License', (ROOT / 'licenses/VT323-OFL.txt').read_text())
        self.assertIn('VT323', TOKENS)
        self.assertIn('oneBitFontFace', SWIFT)

    def test_no_native_glass(self):
        self.assertNotIn('.hudWindow', SWIFT)
        self.assertNotIn('.underWindowBackground', SWIFT)

    def test_drawing_colours_become_line_styles(self):
        for colour in ('yellow', 'green', 'red', 'white'):
            self.assertIn(f'case "{colour}"', SWIFT)
        self.assertIn('haloLayer(for:', SWIFT)


if __name__ == '__main__':
    unittest.main()
