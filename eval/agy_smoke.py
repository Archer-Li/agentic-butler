"""Explicit opt-in live smoke test. Run only with a trusted, logged-in agy CLI."""
import argparse
import json
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile
import time


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--approve-synthetic-agy', action='store_true', required=True,
                        help='send one fixed arithmetic example to Antigravity using your account')
    parser.parse_args()
    exe = shutil.which('agy')
    if not exe or not Path(exe).is_absolute() or Path(exe).suffix.lower() in ('.cmd', '.bat'):
        raise SystemExit('A trusted native agy executable is required')
    with tempfile.TemporaryDirectory() as directory:
        root = Path(directory)
        work = root / 'empty'
        work.mkdir()
        config = root / 'demo.json'
        cli = [sys.executable, '-m', 'proactive_coding_orchestrator.cli']

        def call(*args):
            raw = subprocess.check_output(cli + ['--config', str(config), *args], timeout=20)
            return json.loads(raw)

        subprocess.check_output(cli + ['config-init', str(config)], timeout=10)
        settings = json.loads(config.read_text())
        settings['projects'] = [dict(name='demo', workspace=str(work), tools=[])]
        config.write_text(json.dumps(settings), encoding='utf8')
        plan = call('plan', 'ci', '--mode', 'custom', '--overrides', '{"diagnose":{"agent":"agy"}}')
        step = next(s for s in plan['stages'] if s['id'] == 'diagnose')
        assert step['agent'] == 'agy' and step['requires_approval']
        args = (plan['id'], 'diagnose')
        brief = call('handoff', *args)['text']
        prompt = (brief + ' Synthetic CI: add(2,2) expected 4, got 0. Code: return a-b. '
                  'Respond with only the corrected expression, using variables a and b.')
        report = ('session-report', '--project', 'demo', '--agent', 'agy', '--session', 'synthetic')
        call(*report, 'running')
        start = time.monotonic()
        proc = subprocess.run([exe, '--no-server', '--sandbox', '--mode', 'plan',
                               '--disable-slash-commands', '--print-timeout', '45s', '--print', prompt],
                              cwd=work, timeout=75, stdin=subprocess.DEVNULL, capture_output=True)
        elapsed = int((time.monotonic() - start) * 1000)
        success = proc.returncode == 0 and bool(re.search(rb'\ba\s*\+\s*b\b', proc.stdout))
        call(*report, 'completed' if success else 'failed')
        call('outcome', *args, 'success' if success else 'failure', '--duration-ms', str(elapsed))
        state = call('brief')
        assert state['outcomes'][0]['success'] == success
        print(json.dumps(dict(session=state['sessions'][0], outcome=state['outcomes'][0])))
        return 0 if success else 1


if __name__ == '__main__':
    sys.exit(main())
