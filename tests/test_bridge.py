import json
import subprocess
import sys
import tempfile
import unittest
from copy import deepcopy
from pathlib import Path

from proactive_coding_orchestrator.settings import DEFAULTS


class BridgeTest(unittest.TestCase):
    def test_stdio_capabilities_are_scoped(self):
        with tempfile.TemporaryDirectory() as root:
            config = deepcopy(DEFAULTS)
            config['database'] = str(Path(root) / 'demo.sqlite3')
            config['projects'] = [dict(name='demo', workspace=root, tools=[])]
            path = Path(root) / 'pco.json'
            path.write_text(json.dumps(config), encoding='utf8')
            cli = [sys.executable, '-m', 'proactive_coding_orchestrator.cli', '--config', str(path)]
            requests = [
                ('tools/list', {}),
                ('initialize', dict(protocolVersion='2025-06-18', capabilities={}, clientInfo=dict(name='test', version='1'))),
                ('notifications/initialized', {}),
                ('tools/list', {}),
                ('tools/call', dict(name='butler_plan', arguments={'kind': 'review'})),
                ('tools/call', dict(name='butler_status', arguments={'status': 'running'})),
                ('tools/call', dict(name='butler_status', arguments={'status': 'idle', 'project': 'other'})),
                ('tools/call', dict(name='approve', arguments={})),
            ]
            data = ''.join(json.dumps(dict(jsonrpc='2.0', method=m, params=p,
                        **({} if m.startswith('notifications/') else dict(id=i)))) + '\n'
                        for i, (m, p) in enumerate(requests))
            proc = subprocess.run(cli + ['mcp', '--project', 'demo', '--agent', 'agy', '--session', 's1'],
                                  input=data, capture_output=True, text=True, timeout=15)
            self.assertEqual(proc.returncode, 0, proc.stderr)
            replies = {r['id']: r for r in map(json.loads, proc.stdout.splitlines())}
            self.assertNotIn(2, replies)
            self.assertIn('error', replies[0])
            self.assertEqual(replies[1]['result']['protocolVersion'], '2025-06-18')
            self.assertEqual({t['name'] for t in replies[3]['result']['tools']}, {'butler_status', 'butler_plan'})
            self.assertIn('Review changes', replies[4]['result']['content'][0]['text'])
            self.assertNotIn(root, proc.stdout)
            self.assertIn('result', replies[5])
            for i in [6, 7]:
                self.assertIn('error', replies[i])
            brief = json.loads(subprocess.check_output(cli + ['brief'], timeout=10))
            self.assertEqual(brief['sessions'][0]['status'], 'running')
