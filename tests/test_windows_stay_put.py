"""Only the notch follows you to every desktop; drawings can be dragged, sized, pinched and saved as a PNG.

Host-safe: reads the source. The Mac behaviour itself is covered in tests/test_screen_draw.py (moveCard) and by hand.
"""
import re
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SWIFT = (ROOT / 'JoeyListens.swift').read_text()


class WindowsStayPutTests(unittest.TestCase):
    def test_only_the_notch_and_its_short_lived_helpers_join_every_desktop(self):
        # Each window that still joins every desktop, known by a word just above it. A new one is added here on purpose.
        allowed = ('static let followsYou',   # the helper itself (the agents shelf uses it)
                   'final class NotchPanel', 'NotchPanel(',   # the notch
                   'TalkPen(',   # the talk pen's few-second strokes
                   'func pointAt(', 'func lead(from',   # the ring and leader line: a few seconds each
                   'ShelfPanel(contentRect:frame',   # a chip's flight into the shelf
                   'loadPage(web, "ui.html")')   # the box that drops from the notch
        lines = SWIFT.splitlines()
        for n, line in enumerate(lines):
            if '.canJoinAllSpaces' not in line:
                continue
            around = '\n'.join(lines[max(0, n - 40):n + 3])
            self.assertTrue(any(a in around for a in allowed), f'line {n + 1} joins every desktop: {line.strip()}')

    def test_the_agents_window_drawings_notes_and_meeting_stay_put(self):
        self.assertIn('surface == "view" ? Spaces.staysPutCycles : Spaces.followsYou', SWIFT)
        self.assertIn('w.collectionBehavior = Spaces.staysPutCycles; w.isFloatingPanel = false', SWIFT)   # pinned notes
        self.assertIn('p.collectionBehavior = Spaces.staysPutCycles; applySharing(p)', SWIFT)   # meeting panel
        self.assertGreaterEqual(SWIFT.count('collectionBehavior = Spaces.staysPut'), 3)   # pointing, guide steps, guide card
        self.assertIn('panel.setFrameAutosaveName("JoeyListensAgents")', SWIFT)
        self.assertNotIn('.canJoinAllSpaces', re.search(r'static let staysPut\b[^\n]*', SWIFT).group(0))

    def test_card_handles_pinch_and_download_are_wired(self):
        for needle in ('override func magnify(with event: NSEvent) { zoom(event.magnification) }',   # 3D
                       'web.run("sketch.zoomBy(', 'web.run("sketch.panBy(',
                       'view.cardMoved = { [weak self] from, to in self?.moveCard(from:from,to:to) }',
                       'view.download = { [weak self, weak view] in if let view { self?.saveCard(view) } }',
                       'view.handles = r.card != nil; view.showChrome(view.card)',
                       'r = placed(r)', 'if !replacing { cardMoves = nil }',
                       'FileManager.default.urls(for:.downloadsDirectory'):
            self.assertIn(needle, SWIFT)
        # no + and - zoom buttons: pinch only
        self.assertNotRegex(SWIFT, r'zoomIn|zoomOut')

    def test_pages_take_a_pinch(self):
        sketch = (ROOT / 'ui' / 'sketch.html').read_text()
        scene = (ROOT / 'ui' / 'scene3d.html').read_text()
        self.assertIn('zoomBy(f, x, y)', sketch)
        self.assertIn('panBy(dx, dy)', sketch)
        self.assertIn('zoomReset();   // a new picture starts whole', sketch)
        self.assertIn('zoomBy(f) {', scene)
        self.assertIn("addEventListener('resize', () => draw())", scene)

    def test_screenshots_choice_defaults_to_nothing_hidden(self):
        self.assertIn('"hideWhenSharing": false, "sharingChoice": true', SWIFT)
        self.assertIn('if saved["sharingChoice"] == nil { values["hideWhenSharing"] = false }', SWIFT)
        settings = (ROOT / 'ui' / 'settings.html').read_text()
        self.assertIn('data-k="hideWhenSharing" data-bool', settings)
        self.assertIn('Everything hidden', settings)
        self.assertIn('Nothing hidden', settings)

    def test_english_is_the_default_interface_language(self):
        self.assertIn('"uiLanguage": "en", "englishByDefault": true', SWIFT)
        self.assertIn('if saved["englishByDefault"] == nil', SWIFT)


if __name__ == '__main__':
    unittest.main()
