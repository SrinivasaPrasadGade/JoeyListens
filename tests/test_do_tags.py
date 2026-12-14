"""[do …] action tags run in this process as their text streams in, through the gate: fake Claude streams, helpers stubbed."""
import contextlib
import io
import json
import os
import shlex
import tempfile
import unittest
from pathlib import Path
from unittest.mock import Mock, patch

import joeylistens
from tests.test_stream import message


class Input(io.StringIO):
    def close(self): pass


class DoTagTests(unittest.TestCase):
    def setUp(self):
        self.root = tempfile.TemporaryDirectory(); self.addCleanup(self.root.cleanup)
        self.ask = Path(self.root.name, 'ask'); self.ask.mkdir()
        patcher = patch.multiple(joeylistens, DIR=self.root.name, HOME=self.root.name, PREFS=str(Path(self.root.name) / 'settings.json'))
        patcher.start(); self.addCleanup(patcher.stop)
        self.calls, self.place_many = [], joeylistens.place_many
        for name, reply in (('show', 'opened Safari'), ('place_many', 'Safari window -> left of laptop'), ('hands', ('clicked', True))):
            stub = patch.object(joeylistens, name, side_effect=lambda *a, n=name, r=reply: self.calls.append((n, a)) or r)
            stub.start(); self.addCleanup(stub.stop)
        stub = patch.object(joeylistens, 'free_focus'); stub.start(); self.addCleanup(stub.stop)
        joeylistens.run.alongside = []

    def run_turns(self, *turns, task='Request: fixture'):
        """turns: (reply text, final result text) per model turn."""
        rows = []
        for text, final in turns:
            rows += message(text) + [{'type': 'result', 'result': final, 'total_cost_usd': .001}]
        p = Mock(); p.stdin = Input(); p.ask = str(self.ask); p.returncode = 0; p.relaying = True; p.stdout = map(json.dumps, rows)
        with patch.dict(os.environ, {'JOEYLISTENS_UI': '1', 'JOEYLISTENS_COMMIT': '', 'JOEYLISTENS_ASK': str(self.ask)}), \
             patch.object(joeylistens.threading, 'Timer'), patch.object(joeylistens, 'preview_commands'), patch.object(joeylistens, 'step_screen', return_value=None), \
             contextlib.redirect_stdout(io.StringIO()) as out:
            reply, _, steps = joeylistens.run(task, p)
        sent = [json.loads(line) for line in p.stdin.getvalue().splitlines()]
        return reply, steps, sent, out.getvalue()

    def test_tags_run_once_in_order_in_one_turn(self):
        text = 'Opening it. [do --show "Safari"] [do --place Safari left laptop] Safari is on the left. [done]'
        reply, steps, sent, out = self.run_turns((text, text))
        self.assertEqual(self.calls, [('show', ('Safari', True)), ('place_many', (['Safari', 'left', 'laptop'],))])
        self.assertEqual(len(sent), 1)   # one model turn: nothing went back
        self.assertEqual(reply, 'Opening it. Safari is on the left.')
        self.assertEqual(len(steps), 2)
        self.assertIn('▸ ', out)
        # booked as the Bash command it stands for: learnable and replayable like before
        self.assertEqual(joeylistens.run.cmds, [shlex.join([joeylistens.ME, '--show', 'Safari']), shlex.join([joeylistens.ME, '--place', 'Safari', 'left', 'laptop'])])
        self.assertTrue(joeylistens.run.ok)

    def test_denied_tag_is_refused_and_the_rest_stop(self):
        text = '[do --hands label "Send"] [do --show Safari] Done. [done]'
        reply, _, sent, _ = self.run_turns((text, text), ('It was not allowed.', 'It was not allowed.'))
        self.assertEqual(self.calls, [])   # the gate refused the first; the second never ran
        self.assertEqual(len(sent), 2)
        back = sent[1]['message']['content'][0]['text']
        self.assertIn('--hands label "Send"] failed: Use joeylistens.py --hands', back)
        self.assertIn('--show Safari] failed: not run', back)
        self.assertEqual(reply, 'It was not allowed.')

    def test_video_promises_through_the_model_path(self):
        moved = []
        with patch.multiple(joeylistens, place_many=self.place_many, proc_of=lambda app: app, request_screen=lambda: 'current',
                            place=lambda app, where='full', screen='current', title='': moved.append((app, where)) or f'{app} window -> {where} of {screen}',
                            search=lambda q: f'1. result for {q}', window_text=lambda app, offset=0, ocr=False: 'Window text: fixture page'):
            text = '[do --place "Google Chrome" left current + Terminal right current] Chrome left, Terminal right. [done]'
            self.assertEqual(self.run_turns((text, text))[0], 'Chrome left, Terminal right.')
            self.assertEqual(moved, [('Google Chrome', 'left'), ('Terminal', 'right')])
            for tag, seen in (('--search "weather today"', 'result for weather today'), ('--window', 'fixture page')):
                first = f'[do {tag}]'
                reply, _, sent, _ = self.run_turns((first, first), ('Answer from it. [done]', 'Answer from it. [done]'))
                self.assertIn(seen, sent[1]['message']['content'][0]['text']); self.assertEqual(reply, 'Answer from it.')

    RESEARCH = '[agent {"title":"Rome research","brief":"Research ancient Rome and write a note about it"%s}]\n'

    def test_an_alongside_agent_starts_and_the_ask_keeps_working_here(self):
        text = self.RESEARCH % ',"alongside":true' + 'Minimizing Safari here. [do --place Safari minimize] Safari is minimized; the agent has Rome. [done]'
        reply, _, sent, out = self.run_turns((text, text), task='Request: minimize Safari and research ancient Rome')
        self.assertIn('⤵ ', out); self.assertNotIn('⤴ ', out)   # started without ending the ask
        self.assertFalse((self.ask / 'handed-off').exists())   # its tools stay live
        self.assertEqual(self.calls, [('place_many', (['Safari', 'minimize'],))])
        self.assertEqual(len(sent), 1)   # it worked after the tag: no nudge
        self.assertEqual(reply, 'Minimizing Safari here. Safari is minimized; the agent has Rome.')
        [agent] = joeylistens.run.alongside
        self.assertTrue(agent['alongside'] and agent['accepted']); self.assertEqual(agent['app'], '')   # never the window this ask works in
        self.assertEqual(agent['brief'], 'Research ancient Rome and write a note about it')
        [pending] = Path(self.root.name, 'pending-handoffs').iterdir()   # a dead box can't lose it
        self.assertEqual(json.loads(pending.read_text())['brief']['handoffId'], agent['handoffId'])

    def test_meanwhile_makes_an_agent_alongside_and_a_stop_at_the_tag_gets_one_nudge(self):
        first = self.RESEARCH % '' + 'Started the research.'
        rest = 'Minimizing. [do --place Safari minimize] Safari is minimized and the agent is on Rome. [done]'
        reply, _, sent, out = self.run_turns((first, first), (rest, rest), task='Request: minimize Safari and meanwhile research ancient Rome')
        self.assertEqual(out.count('⤵ '), 1); self.assertNotIn('⤴ ', out); self.assertFalse((self.ask / 'handed-off').exists())
        self.assertEqual(len(sent), 2)
        nudge = sent[1]['message']['content'][0]['text']
        self.assertIn('“Rome research” now runs as a background agent: never start it again', nudge)
        self.assertIn('do every other part of the request here yourself', nudge)
        self.assertEqual(self.calls, [('place_many', (['Safari', 'minimize'],))])
        self.assertEqual(reply, 'Minimizing. Safari is minimized and the agent is on Rome.')

    def test_the_nudge_comes_once_and_a_repeated_tag_starts_no_second_agent(self):
        first = self.RESEARCH % ',"alongside":true' + 'Started.'
        reply, _, sent, out = self.run_turns((first, first), (first, first), task='Request: research ancient Rome in parallel')
        self.assertEqual(out.count('⤵ '), 1); self.assertEqual(len(joeylistens.run.alongside), 1)
        self.assertEqual(len(sent), 2)   # the request, one nudge; the second stop ends the ask
        self.assertEqual(reply, 'Started.')

    def test_a_plain_agent_tag_without_parallel_words_still_hands_off_the_whole_ask(self):
        text = self.RESEARCH % ''
        reply, _, _, out = self.run_turns((text, text), task='Request: research ancient Rome')
        self.assertEqual(reply, ''); self.assertIn('⤴ ', out); self.assertNotIn('⤵ ', out)
        self.assertTrue((self.ask / 'handed-off').exists())
        self.assertEqual(joeylistens.run.alongside, [])

    def test_the_box_keeps_working_while_an_alongside_agent_starts(self):
        root = Path(joeylistens.__file__).parent
        swift, box = (root / 'JoeyListens.swift').read_text(), (root / 'ui' / 'ui.html').read_text()
        handler = swift[swift.index('if line.hasPrefix("⤵ ")'):swift.index('if line.hasPrefix("⤴ ")')]
        self.assertIn('agentsUI.prepare(brief)', handler)
        for ends_the_ask in ('busy = false', '"finished"', 'moveSource'): self.assertNotIn(ends_the_ask, handler)
        accept = swift[swift.index('    func accept(_ id:String'):swift.index('    func launch()')]
        self.assertIn('if alongside { app.js("agentAlongside",row); return }', accept)
        self.assertLess(accept.index('if alongside {'), accept.index('app.js("agentStarted",row)'))   # never the hand-off reply, hide or unpin
        self.assertIn('if !alongside { app.pinned = false }', accept)
        self.assertIn("agentAlongside(row){", box); self.assertIn("'Agent started: “'", box)
        self.assertIn("'turn_timing', 'alongside')", Path(joeylistens.__file__).read_text())   # the supervisor keeps the flag on the row

    def test_a_retry_is_told_which_agents_already_run(self):
        started = [{'title': 'Rome research', 'brief': 'Research Rome'}]
        for task in ('Request: x', 'Request: x' + joeylistens.MODEL_OFFER):
            noted = joeylistens.alongside_note(task, started)
            self.assertIn('Already running as background agents (never start them again; do the rest here): Rome research', noted)
            self.assertEqual(noted.endswith(joeylistens.MODEL_OFFER), task.endswith(joeylistens.MODEL_OFFER))
            self.assertEqual(joeylistens.alongside_note(noted, started), noted)   # once

    def test_a_shell_command_in_a_tag_never_runs_shows_or_passes_as_done(self):
        # Dec 9: "[do open -a Safari …]" matched no helper flag, ran nothing, was spoken, and the reply claimed Safari opened.
        first = '[do open -a Safari "https://www.youtube.com/results?search_query=osteoporosis"]\n[do --show "https://example.com"] Opening Safari now.'
        then = '[do --show --bg "https://www.youtube.com/results?search_query=osteoporosis"] It is open. [done]'
        reply, _, sent, out = self.run_turns((first, first), (then, then))
        self.assertEqual(self.calls, [('show', ('https://www.youtube.com/results?search_query=osteoporosis', True))])   # only the retried, valid tag ran
        self.assertEqual(len(sent), 2)   # the bad tag went back as a failed action, so the model had to do it for real
        back = sent[1]['message']['content'][0]['text']
        self.assertIn('[do open -a Safari "https://www.youtube.com/results?search_query=osteoporosis"] failed: not run: a [do] tag takes a helper --flag', back)
        self.assertIn('[do --show "https://example.com"] failed: not run', back)   # a failure stops the tags after it
        self.assertEqual(reply, 'It is open.')
        self.assertNotIn('open -a', out)   # never shown or spoken
        self.assertEqual(joeylistens.unspent('[do open -a X] Hi [do --look] there [do echo hi]'), ' Hi there')

    def test_unlisted_flag_never_runs(self):
        self.assertEqual(joeylistens.do_action(['--fast', 'open Safari']), ('--fast is not an action; use Bash.', True))

    def test_risky_tag_waits_for_the_allow_card(self):
        with patch.object(joeylistens, 'risky', return_value='Click this?'), patch.object(joeylistens, 'ask_user', return_value=None) as card, \
             patch.dict(os.environ, {'JOEYLISTENS_ASK': str(self.ask), 'JOEYLISTENS_COMMIT': ''}):
            out, failed = joeylistens.do_action(['--hands', 'click', 'Buy'])
        self.assertTrue(failed); self.assertIn('The user said no', out)
        self.assertEqual(card.call_args[0][0]['q'], 'Click this?')
        self.assertEqual(self.calls, [])

    def test_cancel_during_a_tag_ends_the_ask(self):
        def cancelled():
            joeylistens.STOPPING = True   # what stop_workers does on the app's SIGTERM, then sys.exit(0)
            raise SystemExit(0)
        with patch.object(joeylistens, 'STOPPING', False), patch.object(joeylistens, 'main', side_effect=cancelled), \
             patch.dict(os.environ, {'JOEYLISTENS_ASK': str(self.ask), 'JOEYLISTENS_COMMIT': ''}), self.assertRaises(SystemExit):
            joeylistens.do_action(['--show', 'Safari'])

    def test_box_events_from_a_tag_reach_the_relay_not_the_model(self):
        target = '▣ ' + json.dumps({'app': 'Safari', 'window': 'Start'})
        with patch.object(joeylistens, 'show', side_effect=lambda *a: joeylistens.emit([target]) or 'opened Safari'), \
             patch.dict(os.environ, {'JOEYLISTENS_ASK': str(self.ask), 'JOEYLISTENS_COMMIT': '', 'JOEYLISTENS_RELAY_OWNER': str(os.getpid())}):
            out, failed = joeylistens.do_action(['--show', 'Safari'])
        self.assertEqual((out, failed), ('opened Safari', False))
        self.assertEqual([p.read_text() for p in self.ask.glob('hands-*')], [target])

    def test_a_job_that_needs_the_result_gets_its_second_turn(self):
        first = 'Checking. [do --hands click "Play"]'
        reply, _, sent, _ = self.run_turns((first, first), ('It is playing. [do --show Safari] [done]', 'It is playing. [do --show Safari] [done]'))
        self.assertEqual([c[0] for c in self.calls], ['hands', 'show'])
        self.assertEqual(len(sent), 2)
        self.assertIn('[do --hands click "Play"] ok: clicked', sent[1]['message']['content'][0]['text'])
        self.assertEqual(reply, 'It is playing.')


if __name__ == '__main__':
    unittest.main()
