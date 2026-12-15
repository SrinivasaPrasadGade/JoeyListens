"""Joey calls itself Joey wherever it talks about itself; the app keeps its name, JoeyListens."""
from pathlib import Path
import re
import unittest

import joeylistens

ROOT = Path(__file__).resolve().parents[1]


class JoeyNameTests(unittest.TestCase):
    def test_spoken_self_introductions_say_joey(self):
        swift = (ROOT / 'JoeyListens.swift').read_text()
        self.assertNotRegex(swift, r'I[’\']m JoeyListens')
        for line in re.findall(r'.*testVoice.*', swift):
            if 'streamSpeech' in line: self.assertIn('Hi, I’m Joey.', line)

    def test_the_answers_and_tips_name_joey(self):
        self.assertIn('never JoeyListens', joeylistens.SYSTEM.splitlines()[0])
        self.assertFalse([t for t in joeylistens.TIPS if 'JoeyListens' in t])


if __name__ == '__main__':
    unittest.main()
