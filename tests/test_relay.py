import json
import unittest
from unittest.mock import patch
import sys
import test_live_agent as fixtures
from proactive_coding_orchestrator import live_agent as live, dashboard


class RelayTests(unittest.TestCase):
    setUp = fixtures.LiveAgentTests.setUp
    tearDown = fixtures.LiveAgentTests.tearDown
    save = fixtures.LiveAgentTests.save
    approve = fixtures.LiveAgentTests.approve

    def start(self, first='codex', second='claude'):
        self.config['agent']['provider'] = 'codex+claude'
        self.save()
        plan = dashboard.workflow(self.conn, 'plan', dict(kind='review', mode='custom',
            overrides={'review': {'agent': first}, 'draft': {'agent': second}}))
        return live.stage(self.conn, self.path, 'personal', plan['id'], context='synthetic diff')

    def advance(self, job):
        return live.stage(self.conn, self.path, 'personal', job['scope']['relay']['plan'], previous=job['id'])

    @patch('shutil.which', return_value=sys.executable)
    def test_boundary(self, which):
        first = self.start()
        with self.assertRaises(ValueError):
            self.advance(first)
        self.approve(first)
        with patch.object(live, 'invoke', return_value=('completed', 'Review: check sign')) as run:
            live.run(self.conn, first['id'])
            second = self.advance(first)
            self.assertEqual(run.call_count, 1)
            self.assertEqual(second['status'], 'pending')
            self.assertEqual(second['scope']['provider'], 'claude')
            self.assertIn('check sign', second['scope']['prompt'])
            self.assertIn('synthetic diff', second['scope']['prompt'])
            with self.assertRaises(ValueError):
                self.advance(first)
            with self.assertRaises(ValueError):
                live.run(self.conn, second['id'])
            with self.assertRaises(ValueError):
                live.decide(self.conn, second['id'], 'approve', first['scope_hash'])
            self.approve(second)
            with self.conn:
                self.conn.execute("UPDATE agent_jobs SET output='changed' WHERE id=?", (first['id'],))
            with self.assertRaises(ValueError):
                live.run(self.conn, second['id'])
            self.assertEqual(run.call_count, 1)

    @patch('shutil.which', return_value=sys.executable)
    def test_complete_and_stop(self, which):
        first = self.start()
        with patch.object(live, 'invoke', return_value=('completed', 'result')):
            self.approve(first)
            live.run(self.conn, first['id'])
            second = self.advance(first)
            self.approve(second)
            self.assertEqual(live.run(self.conn, second['id'])['status'], 'completed')
            with self.assertRaises(ValueError):
                self.advance(second)

    @patch('shutil.which', return_value=sys.executable)
    def test_provider_opt_in_and_flags(self, which):
        plan = dashboard.workflow(self.conn, 'plan', dict(kind='review', mode='custom',
            overrides={'review': {'agent': 'claude'}}))
        with self.assertRaises(ValueError):
            live.stage(self.conn, self.path, 'personal', plan['id'], context='input')
        with self.assertRaises(ValueError):
            self.start('agy')
        job = self.start('claude')
        argv = live.command(job['scope'])
        self.assertEqual(argv[argv.index('--tools') + 1], '')
        self.assertIn('--strict-mcp-config', argv)
        self.assertNotIn('--dangerously-skip-permissions', argv)
        self.assertIn('Anthropic', job['scope']['data_disclosure'])
        self.assertEqual(live.claude_output(b'{"type":"result","subtype":"success","is_error":false,"result":"ok","num_turns":1}'), ('completed', 'ok'))
        for raw in (b'{}', b'{"type":"result","is_error":true}', b'not json'):
            self.assertEqual(live.claude_output(raw)[0], 'failed')

    @patch('shutil.which', return_value=sys.executable)
    def test_real_subprocess_handoff_with_synthetic_adapters(self, which):
        def command(scope):
            if scope['provider'] == 'codex':
                events = [dict(type='item.completed', item=dict(type='agent_message', text='first evidence')),
                          dict(type='turn.completed')]
                return [sys.executable, '-c', 'import sys; sys.stdin.read(); print(' +
                        repr(chr(10).join(map(json.dumps, events))) + ')']
            result = dict(type='result', subtype='success', is_error=False, num_turns=1, result='second result')
            return [sys.executable, '-c', 'import sys,os; assert not os.listdir(); '
                    'assert "first evidence" in sys.stdin.read(); print(' + repr(json.dumps(result)) + ')']
        first = self.start()
        with patch.object(live, 'command', side_effect=command):
            self.approve(first)
            self.assertEqual(live.run(self.conn, first['id'])['output'], 'first evidence')
            second = live.advance(self.conn, self.path, first['id'])
            self.approve(second)
            self.assertEqual(live.run(self.conn, second['id'])['output'], 'second result')
