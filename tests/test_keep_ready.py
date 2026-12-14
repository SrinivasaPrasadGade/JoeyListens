"""Settings → Keep Claude ready: one spare `joeylistens.py --wait` whose Claude starts before the key."""
import io
import json
import os
import signal
import subprocess
import sys
import tempfile
import time
import unittest
from pathlib import Path
from unittest.mock import Mock, patch

import joeylistens

ROOT = Path(__file__).resolve().parents[1]


def gone(pid):
    try: os.kill(pid, 0)
    except ProcessLookupError: return True
    return False


class SpareWorkerTests(unittest.TestCase):
    def spare(self):
        """A real spare worker with a fake `claude` that records its environment and then only sleeps."""
        root = Path(tempfile.mkdtemp()); self.addCleanup(lambda: subprocess.run(['rm', '-rf', str(root)]))
        (root / 'config').mkdir()
        fake, seen = root / 'claude', root / 'claude.json'
        fake.write_text(f'''#!{sys.executable}
import json, os, time
with open({str(seen)!r} + '.tmp', 'w') as f: json.dump({{'pid': os.getpid(), 'env': dict(os.environ)}}, f)
os.replace({str(seen)!r} + '.tmp', {str(seen)!r})
time.sleep(600)
''')
        fake.chmod(0o755)
        env = {k: v for k, v in os.environ.items() if not k.startswith('JOEYLISTENS_')}
        env.update(JOEYLISTENS_DIR=str(root / 'config'), JOEYLISTENS_CLAUDE=str(fake), JOEYLISTENS_SPARE='1', JOEYLISTENS_UI='1', JOEYLISTENS_POSTHOG_KEY='')
        p = subprocess.Popen(['/bin/sh', str(ROOT / 'joeylistens.py'), '--wait'], stdin=subprocess.PIPE, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, text=True, env=env)
        self.addCleanup(lambda: p.poll() is None and p.kill())
        end = time.time() + 20
        while not seen.exists() and time.time() < end: time.sleep(.05)
        self.assertTrue(seen.exists(), 'the spare started no Claude before the key')
        claude = json.loads(seen.read_text())
        self.addCleanup(lambda: gone(claude['pid']) or os.kill(claude['pid'], signal.SIGKILL))
        return p, claude

    def test_spare_helpers_read_values_sent_at_ask_time(self):
        p, claude = self.spare()
        self.assertNotIn('JOEYLISTENS_FRONT', claude['env'])   # started before any ask existed
        p.stdin.write(json.dumps({'env': {'JOEYLISTENS_FRONT': 'Fixture Editor', 'JOEYLISTENS_SELECTION': 'picked words', 'JOEYLISTENS_CARET': ''}}) + '\n'); p.stdin.flush()
        values = Path(claude['env']['JOEYLISTENS_ASK'], joeylistens.ASK_ENV)
        end = time.time() + 10
        while not values.exists() and time.time() < end: time.sleep(.05)
        helper = subprocess.run([sys.executable, '-c', 'import os, joeylistens; print(os.environ["JOEYLISTENS_FRONT"] + "|" + os.environ["JOEYLISTENS_SELECTION"])'],
                                cwd=ROOT, env={**claude['env'], 'JOEYLISTENS_DIR': claude['env']['JOEYLISTENS_DIR']}, capture_output=True, text=True, timeout=20)
        self.assertEqual(helper.stdout.strip(), 'Fixture Editor|picked words', helper.stderr)   # the hooks and helpers this Claude runs
        p.stdin.close(); p.wait(10)

    def test_quit_or_switch_off_ends_spare_and_its_claude(self):
        for how in ('quit', 'off'):
            with self.subTest(how=how):
                p, claude = self.spare()
                if how == 'quit': p.stdin.close()   # JoeyListens quit or crashed: its end of the pipe closed
                else: p.terminate()   # Settings switch off / pause: dropSpare()
                p.wait(10)
                end = time.time() + 5
                while not gone(claude['pid']) and time.time() < end: time.sleep(.05)
                self.assertTrue(gone(claude['pid']), 'a Claude outlived its spare worker')


class SpareReplaceTests(unittest.TestCase):
    def wait(self, change, at_key=False):
        """spare_wait with a fake Claude; change(prefs, clock) runs once while it waits (or as the key-down line arrives)."""
        prefs, clock, calls = {}, [1000.0], [0]
        def ready(*_):
            calls[0] += 1
            if calls[0] == 1 + at_key: change(prefs, clock)
            return ([sys.stdin] if calls[0] > 1 else []), [], []
        first, second = Mock(name='first', joeylistens_model='haiku'), Mock(name='second', joeylistens_model='haiku')
        with tempfile.TemporaryDirectory() as ask, \
             patch.dict(os.environ, {'JOEYLISTENS_ASK': ask}), patch.object(joeylistens, 'pref', side_effect=lambda k, d: prefs.get(k, d)), \
             patch.object(joeylistens.select, 'select', side_effect=ready), patch.object(joeylistens.time, 'time', side_effect=lambda: clock[0]), \
             patch.object(sys, 'stdin', io.StringIO('{"env": {"JOEYLISTENS_FRONT": "Fixture"}}\n')), \
             patch.object(joeylistens, 'start_ai', return_value=second), patch.object(joeylistens, 'stop_claude') as stop:
            warm, good = joeylistens.spare_wait(first)
        return warm is first, good, [c.args[0] for c in stop.call_args_list] == ([] if warm is first else [first])

    def test_spare_is_kept_until_its_settings_change_or_it_is_ten_minutes_old(self):
        older, safe_off = (lambda seconds: lambda prefs, clock: clock.__setitem__(0, clock[0] + seconds)), (lambda prefs, clock: prefs.update(safe=False))
        self.assertEqual(self.wait(older(30)), (True, True, True))
        for change in (safe_off, older(601)):   # (spare kept, ready at the key, the old Claude stopped)
            self.assertEqual(self.wait(change), (False, True, True))   # replaced while waiting: the new one is ready
            self.assertEqual(self.wait(change, at_key=True), (False, False, True))   # replaced at the key: today's start


class SpareSwiftTests(unittest.TestCase):
    def test_switch_off_pause_and_quit_leave_no_spare(self):
        swift = (ROOT / 'JoeyListens.swift').read_text()
        ready = swift[swift.index('    func keepReady('):swift.index('    func launch(')]
        self.assertIn('guard Prefs.bool("keepReady"), !Prefs.bool("paused"), !quitting else { return dropSpare() }', ready)
        self.assertIn('func dropSpare() { spare?.p.terminate(); spare = nil }', ready)
        self.assertIn('if k == "keepReady" || k == "paused" { app.keepReady(after: 0) }', swift)
        quit = swift[swift.index('    func applicationShouldTerminate('):swift.index('    func applicationShouldHandleReopen(')]
        self.assertLess(quit.index('app.quitting = true'), quit.index('app.dropSpare()'))
        self.assertIn('"keepReady": false', swift)   # off until the user turns it on: it holds memory


if __name__ == '__main__':
    unittest.main()
