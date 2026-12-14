"""Turn phases with fake clocks, scratch logs and no app/window access."""
import contextlib
import io
import json
import os
from pathlib import Path
import tempfile
import threading
import unittest
from unittest.mock import Mock, patch

import joeylistens


class TurnTimingTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.clock = 100.0
        self.stack = contextlib.ExitStack()
        self.addCleanup(self.stack.close)
        self.stack.enter_context(patch.multiple(joeylistens, DIR=self.tmp.name, TURN={}))
        self.stack.enter_context(patch.object(joeylistens.time, 'monotonic', side_effect=lambda: self.clock))
        self.wall = self.stack.enter_context(patch.object(joeylistens.time, 'time', side_effect=lambda: 900 + self.clock))
        self.sent = self.stack.enter_context(patch.object(joeylistens, 'posthog'))
        self.stack.enter_context(patch.object(joeylistens, 'main_model', return_value='haiku'))
        self.stack.enter_context(patch.object(joeylistens.replay, 'ran', [], create=True))
        self.stack.enter_context(contextlib.redirect_stdout(io.StringIO()))
        self.stack.enter_context(patch.dict(os.environ, {}, clear=True))

    def rows(self):
        return joeylistens.read_rows(str(Path(self.tmp.name) / 'log.jsonl'))

    def test_history_keeps_cancelled_and_failed_followups_without_answers(self):
        joeylistens.begin_turn('Plan a garden')
        joeylistens.log_turn('Plan a garden', 'Start with herbs.', 1000)
        joeylistens.begin_turn('Add a shaded bed\nInclude mint')
        joeylistens.end_turn('cancelled', emit=False)
        joeylistens.begin_turn('Try a smaller bed')
        joeylistens.end_turn('failed', emit=False)
        with patch.multiple(joeylistens, memory_rules=lambda: [], skills=lambda: {}, workflows=lambda: {},
                            plan=lambda: {}, me=lambda: {}), \
             patch('sys.argv', ['joeylistens.py', '--state']), contextlib.redirect_stdout(io.StringIO()) as output:
            joeylistens.main()
        state = json.loads(output.getvalue())
        self.assertEqual([(r['task'], r['reply'], r['status']) for r in state['asks']], [
            ('Try a smaller bed', '', 'failed'),
            ('Add a shaded bed\nInclude mint', '', 'cancelled'),
            ('Plan a garden', 'Start with herbs.', 'completed')])
        self.assertEqual(state['all']['asks'], 2)  # History does not change usage accounting.

    def test_first_answer_once_after_confirmation_and_monotonic_finish(self):
        joeylistens.begin_turn('Fixture request')
        self.clock = 102
        joeylistens.say('▸', 'Progress')
        joeylistens.say('…', '')
        self.assertNotIn('first_answer_secs', joeylistens.TURN)
        self.clock = 105  # includes transcript confirmation and overlapping helper work
        joeylistens.say('…', 'Visible fixture answer')
        self.clock = 107
        joeylistens.say('…', 'Visible fixture answer continued')
        self.wall.side_effect = None
        self.wall.return_value = -500  # wall clock adjustments cannot change elapsed phases
        self.clock = 109
        joeylistens.log_turn('Fixture request', 'Fixture answer', 1000)
        joeylistens.say('✓', 'Fixture answer')
        row = self.rows()[0]
        self.assertIn('first_answer_secs', row)
        self.assertEqual(row['first_answer_secs'], 5)
        self.assertEqual(row['done_secs'], 9)
        self.assertEqual(row['secs'], 9)
        self.assertEqual(row['outcome'], 'done')
        self.assertEqual(self.sent.call_count, 1)
        props = self.sent.call_args.args[1]
        self.assertEqual(props['first_answer_secs'], 5)
        self.assertNotIn('Fixture', json.dumps(props))

    def test_stream_ignores_unconfirmed_text_then_records_emission(self):
        commit = Path(self.tmp.name) / 'commit'
        os.environ.update(JOEYLISTENS_UI='1', JOEYLISTENS_COMMIT=str(commit))
        joeylistens.begin_turn('Fixture request')
        text = 'A fixture answer with enough characters to pass the existing streaming threshold. ' * 3
        worker = Mock(ask='', returncode=0, stdin=io.StringIO(), errors=io.StringIO())
        def stream():
            yield json.dumps({'type': 'stream_event', 'event': {'type': 'message_start'}})
            for at in (102, 106):
                self.clock = at
                if at == 106: commit.touch()
                yield json.dumps({'type': 'stream_event', 'event': {'delta': {'type': 'text_delta', 'text': text}}})
                if at == 102: self.assertNotIn('first_answer_secs', joeylistens.TURN)
            self.clock = 108
            yield json.dumps({'type': 'result', 'result': text, 'is_error': False})
        worker.stdout = stream()
        with patch.object(joeylistens, 'client', return_value='claude'), patch.object(joeylistens.threading, 'Timer'), \
             patch.object(joeylistens, 'pref', side_effect=lambda key, default=None: default):
            reply, _, _ = joeylistens.run('Fixture request', worker, main_only=True)
        joeylistens.log_turn('Fixture request', reply, 1000)
        self.assertEqual(self.rows()[0]['first_answer_secs'], 6)
        self.assertEqual(self.rows()[0]['done_secs'], 8)

    def test_streamed_drawing_logs_token_step_and_voice_times(self):
        os.environ.update(JOEYLISTENS_UI='1', JOEYLISTENS_ASK=self.tmp.name)
        joeylistens.begin_turn('Fixture request')
        parts = [(101, 'A wheel. '), (103, '[DRAW:circle 300,190 100:card] This is its rim. '), (104, '[DRAW:dot 300,190:card] This is its hub. Done.')]
        worker = Mock(ask='', returncode=0, stdin=io.StringIO(), errors=io.StringIO())
        def stream():
            yield json.dumps({'type': 'stream_event', 'event': {'type': 'message_start'}})
            for at, text in parts:
                self.clock = at
                yield json.dumps({'type': 'stream_event', 'event': {'delta': {'type': 'text_delta', 'text': text}}})
            self.clock = 108
            yield json.dumps({'type': 'result', 'result': ''.join(t for _, t in parts), 'is_error': False})
        worker.stdout = stream()
        with patch.object(joeylistens, 'client', return_value='claude'), patch.object(joeylistens.threading, 'Timer'), \
             patch.object(joeylistens, 'pref', side_effect=lambda key, default=None: default), patch.object(joeylistens, 'hands_state', return_value=''), \
             patch.object(joeylistens, 'screens', return_value=[('Built-in', 0, 0, 1440, 900, True)]):
            reply, _, _ = joeylistens.run('Fixture request', worker, main_only=True)
        joeylistens.log_turn('Fixture request', reply, 1000)
        joeylistens.say('✓', reply)
        row = self.rows()[0]
        self.assertEqual((row['first_token_secs'], row['first_voice_secs'], row['draw_step_secs'], row['started']), (1, 1, [3, 4], 1000))
        props = self.sent.call_args.args[1]
        self.assertEqual((props['first_token_secs'], props['draw_steps'], props['first_draw_secs']), (1, 2, 3))

    def test_clock_discontinuity_omits_worker_duration_but_keeps_result(self):
        joeylistens.begin_turn('Fixture request')
        brief = {'title': 'Fixture', 'brief': 'Fixture'}
        joeylistens.persist_handoff(brief, 0)
        joeylistens.log_turn('Fixture request', 'Transferred', 1000)
        self.clock = 110
        self.wall.side_effect = None
        self.wall.return_value = 2000
        joeylistens.log_handoff_result({**brief, 'status': 'stopped'})
        self.assertEqual(self.rows()[0]['outcome'], 'cancelled')
        self.assertNotIn('done_secs', self.rows()[0])

    def test_telemetry_rejects_text_in_duration_fields(self):
        joeylistens.ask_done({'status': 'completed', 'first_answer_secs': 'Fixture secret', 'done_secs': float('nan')})
        self.assertNotIn('Fixture', json.dumps(self.sent.call_args.args[1]))
        self.assertNotIn('done_secs', self.sent.call_args.args[1])

    def test_cancellation_has_no_invented_answer_and_keeps_exact_duration(self):
        joeylistens.begin_turn('Fixture request')
        self.clock = 103.25
        joeylistens.end_turn()
        row = self.rows()[0]
        self.assertEqual(row['done_secs'], 3.25)
        self.assertEqual(row['outcome'], 'cancelled')
        self.assertNotIn('first_answer_secs', row)

    def test_handoffs_join_all_workers_without_claiming_dispatch_is_done(self):
        joeylistens.begin_turn('Fixture request')
        self.clock = 104
        briefs = [{'title': 'Fixture', 'brief': 'Fixture'}, {'title': 'Fixture', 'brief': 'Fixture'}]
        for brief in briefs:
            joeylistens.persist_handoff(brief, 0)
        joeylistens.log_turn('Fixture request', 'Transferred', 1000)
        row = self.rows()[0]
        self.assertEqual(row['handoff_secs'], 4)
        self.assertEqual(row['outcome'], 'unverified')
        self.assertNotIn('done_secs', row)
        # The supervisor receives these same briefs; no worker or real app is launched.
        self.clock = 112
        joeylistens.log_handoff_result({**briefs[0], 'status': 'done'})
        self.assertNotIn('done_secs', self.rows()[0])
        self.clock = 115
        joeylistens.log_handoff_result({**briefs[1], 'status': 'failed'})
        row = self.rows()[0]
        self.assertEqual(row['done_secs'], 15)
        self.assertEqual(row['outcome'], 'not_done')
        self.assertEqual(len(row['handoff_results']), 2)
        self.assertNotIn('Fixture', json.dumps(self.sent.call_args_list, default=str))

    def test_supervisor_preserves_links_when_another_turn_steers_same_worker(self):
        manager = joeylistens.Agents.__new__(joeylistens.Agents)
        manager.lock, manager.rows, manager.offers = threading.RLock(), {}, set()
        manager.idle, manager.processes = None, {}
        manager.emit = lambda event: None
        manager.running = lambda: 3  # queued scratch agent; no process is launched
        briefs = []
        for at in (100, 102):
            self.clock = at
            joeylistens.begin_turn('Fixture request')
            brief = {'title': 'Fixture', 'brief': 'Fixture'}
            if briefs: brief['steer'] = row['id']
            joeylistens.persist_handoff(brief, 0)
            joeylistens.log_turn('Fixture request', 'Transferred', 1000)
            if briefs:
                with patch.object(manager, 'steer', return_value=row): manager.prepare(brief)
            else: row = manager.prepare(brief)
            briefs.append(brief)
        self.clock = 110
        row.update(status='stopped', ended=1010)
        manager.save(row)
        rows = self.rows()
        self.assertEqual([r['done_secs'] for r in rows], [10, 8])
        self.assertTrue(all(r['outcome'] == 'cancelled' for r in rows))
        before = (Path(self.tmp.name) / 'log.jsonl').read_text()
        manager.save(row)  # later saves cannot replace the recorded worker result
        self.assertEqual((Path(self.tmp.name) / 'log.jsonl').read_text(), before)

    def test_continuation_replaces_attempt_terminal_time_with_turn_finish(self):
        joeylistens.begin_turn('Fixture request')
        self.clock = 103
        joeylistens.end_turn('timed_out', emit=False)
        self.clock = 105
        joeylistens.checkpoint(status='running')
        self.clock = 111
        joeylistens.log_turn('Fixture request', 'Fixture answer', 1000)
        joeylistens.say('✓', 'Fixture answer')
        self.assertEqual(self.rows()[0]['done_secs'], 11)
        self.assertEqual(self.rows()[0]['outcome'], 'done')

    def test_failed_answer_telemetry_includes_first_emission(self):
        joeylistens.begin_turn('Fixture request')
        self.clock = 103
        joeylistens.end_turn('failed', emit=False)
        joeylistens.log_turn('Fixture request', 'Fixture failure', 1000)
        self.clock = 104
        joeylistens.say('!', 'Fixture failure')
        self.assertEqual(self.sent.call_count, 1)
        self.assertEqual(self.sent.call_args.args[1]['first_answer_secs'], 4)

    def test_failed_handoff_persistence_does_not_mark_turn_transferred(self):
        joeylistens.begin_turn('Fixture request')
        with patch.object(joeylistens, 'private_json', side_effect=OSError):
            with self.assertRaises(OSError):
                joeylistens.persist_handoff({'title': 'Fixture', 'brief': 'Fixture'}, 0)
        self.assertNotIn('handoff_ids', joeylistens.TURN)
        self.clock = 106
        joeylistens.log_turn('Fixture request', 'Fixture answer', 1000)
        self.assertEqual(self.rows()[0]['done_secs'], 6)
        self.assertEqual(self.rows()[0]['outcome'], 'done')

    def test_missing_monotonic_origin_stays_missing(self):
        joeylistens.log_handoff_result({'handoffId': 'fixture', 'status': 'done'})
        self.assertFalse((Path(self.tmp.name) / 'log.jsonl').exists())

    def test_action_completion_is_unverified_without_goal_receipt(self):
        joeylistens.begin_turn('Fixture request')
        self.clock = 102
        joeylistens.log_turn('Fixture request', 'Fixture answer', 1000, ran=['fixture-command'])
        self.assertEqual(self.rows()[0]['outcome'], 'unverified')
