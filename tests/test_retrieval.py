from copy import deepcopy
import sqlite3
import unittest

from proactive_coding_orchestrator import memory
from proactive_coding_orchestrator.settings import DEFAULTS


class RetrievalTests(unittest.TestCase):
    def setUp(self):
        conn = sqlite3.connect(':memory:')
        self.addCleanup(conn.close)
        conn.row_factory = sqlite3.Row
        config = deepcopy(DEFAULTS)
        config['projects'] = [{'name': name, 'workspace': name} for name in ('one', 'two')]
        config['memory'].update(enabled=True, projects=['one', 'two'])
        self.args = conn, config, 'one'

    def add(self, *texts, pinned=False, project='one'):
        args = *self.args[:2], project
        change = memory.propose(*args, [
            {'action': 'add', 'record': {'text': text, 'kind': 'fact', 'pinned': pinned},
             'reason': 'test'} for text in texts], allow_pinned=pinned)
        for action in ('approve', 'apply'):
            memory.act(*args, change['id'], action, change['scope_hash'])

    def hybrid(self, query, **kwargs):
        return memory.read(*self.args, query=query, retrieval='hybrid', **kwargs)

    def test_pin_budget_and_revision(self):
        self.add('always', 'pinned', pinned=True)
        self.add('retry', 'retry retry', 'irrelevant')
        result = self.hybrid('retry', limit=1)
        self.assertEqual([r['text'] for r in result['records']], ['always', 'pinned'])
        self.assertEqual(len(result['omitted']), 3)
        self.assertTrue(memory.bundle_valid(*self.args[:2], result))
        self.args[1]['memory']['bundle_bytes'] = 20
        with self.assertRaises(memory.MemoryCapacityError):
            self.hybrid('retry')

    def test_keyword_order_unchanged_hybrid_ranks_rare_terms(self):
        self.add('deploy', 'deploy logs', 'deploy rules', 'artifact')
        kw = memory.read(*self.args, query='deploy artifact', limit=1)
        self.assertEqual(kw['records'][0]['text'], 'deploy')
        best = self.hybrid('deploy artifact', limit=1)
        self.assertEqual(best['records'][0]['text'], 'artifact')

    def test_offline_character_vectors_and_no_overlap(self):
        self.add('tokens', 'migrations')
        self.assertEqual(self.hybrid('migrate')['records'][0]['text'], 'migrations')
        self.assertFalse(self.hybrid('xyz')['records'])
        self.assertEqual(len(self.hybrid('')['records']), 2)

    def test_custom_embeddings_only_receive_active_project_reviewed_records(self):
        self.add('sign in', 'compile')
        self.add('foreign', project='two')
        memory.checkpoint(*self.args, session='one', delivery_id='delivery', notes=[
            dict(kind='fact', text='pending', conditions='', verified=False,
                 incident_id='one', verification='')])
        vectors = {'login': [1, 0], 'sign in': [1, 0], 'compile': [0, 1]}
        result = self.hybrid('login', embed=lambda text: vectors[text.strip()])
        self.assertEqual([r['text'] for r in result['records']], ['sign in'])
        self.assertNotIn('pending', result['text'])
        self.assertIn('pending', memory.read(*self.args)['text'])

    def test_invalid_options(self):
        for kwargs in ({'retrieval': 'remote'}, {'limit': True}, {'limit': 0}):
            with self.assertRaises(ValueError):
                memory.read(*self.args, **kwargs)
