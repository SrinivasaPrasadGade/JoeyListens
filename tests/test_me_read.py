"""Dec 14 "what do you know about me?": reading the saved facts counted as an action to verify, so the ask ended `unverified`,
offered "Not what you wanted?" for a minute, and its late ✓ read the old answer out again over the next ask."""
import shlex
import unittest

import joeylistens


class ReadingWhatJoeyKnowsIsNotAnAction(unittest.TestCase):
    def read(self, *words):
        return shlex.join(['python3', joeylistens.ME, '--me', *words])

    def test_plain_reads_are_recognised(self):
        for words in (('all',), ('basics',), ('school_work',), ('find', 'my', 'dentist')):
            self.assertTrue(joeylistens.me_read_command(self.read(*words)), words)

    def test_writes_loops_and_other_helpers_are_not(self):
        for command in (self.read('add', 'basics', 'name', 'Sam'), self.read('drop', 'f1', 'forget it'), self.read('set', 'f1', 'x'),
                        self.read('all') + ' > out', self.read('all') + '; rm x',
                        'for c in basics notes; do python3 ' + shlex.quote(joeylistens.ME) + ' --me "$c"; done',
                        shlex.join(['python3', joeylistens.ME, '--hands', 'type', 'x']), 'echo hi', None):
            self.assertFalse(joeylistens.me_read_command(command), command)

    def test_a_read_only_ask_is_done_a_write_stays_unverified(self):
        row = {'status': 'completed', 'ran': [self.read('all')]}
        self.assertEqual(joeylistens.turn_outcome(row), 'done')
        row['ran'].append(self.read('add', 'basics', 'name', 'Sam'))
        self.assertEqual(joeylistens.turn_outcome(row), 'unverified')


if __name__ == '__main__':
    unittest.main()
