"""Run with python eval/benchmark.py. Uses only synthetic data in memory."""
import json
from pathlib import Path
from statistics import mean
import sys
from time import perf_counter_ns

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'src'))
from proactive_coding_orchestrator import memory, retrieval

# Each row supplies a reference and two independently phrased lookup tasks.
CASES = {
    'encoding': ('Use UTF-8 for Windows console output.', 'Fix garbled Windows output', 'Encoding errors on consoles'),
    'migrations': ('Back up SQLite before database migrations.', 'Prepare database migration', 'Safely migrate SQLite'),
    'locking': ('Enable WAL for concurrent SQLite readers.', 'Unblock concurrent readers', 'SQLite locks while reading'),
    'retries': ('Retry HTTP 429 with exponential backoff.', 'Repeated HTTP 429', 'Back off on rate limits'),
    'cache': ('Invalidate cache entries after dependency updates.', 'Old dependency cache', 'Caches stale after upgrading'),
    'timeout': ('Set a timeout on each HTTP request.', 'HTTP request hanging', 'Configure timeouts'),
    'hooks': ('Deduplicate webhook deliveries by event ID.', 'Webhook delivered twice', 'Duplicate events'),
    'timezone': ('Convert timestamps to UTC before comparisons.', 'Timestamp comparison bug', 'Normalize time zones'),
    'secrets': ('Redact credentials in CI logs.', 'Logs include credentials', 'Mask secrets from CI'),
    'build': ('Use pinned Python versions in CI builds.', 'CI Python versions', 'Reproduce a failed build'),
    'shell': ('Pass subprocess arguments without a shell.', 'Escape shell arguments', 'Quoting issue in subprocesses'),
    'tests': ('Use temporary directories for test fixtures.', 'Fixtures clutter the project', 'Isolate tests on disk'),
    'rollback': ('Roll back releases using signed tags.', 'Restore previous release', 'Which tags for rollback'),
    'approval': ('Expire approval when the scope changes.', 'Approval scope changed', 'Revoke stale approvals'),
    'release': ('Publish wheels only after checksum verification.', 'Verify a wheel checksum', 'Publishing wheels'),
    'auth': ('Rotate refresh tokens after login.', 'Refresh token rotation', 'Security after logging in'),
    'pager': ('Follow pagination links until no next page.', 'Handle paginated responses', 'Missing next page'),
    'notify': ('Coalesce duplicate notifications per session.', 'Notification flood', 'Multiple alerts in one session'),
}
TASKS = [(query, {key}) for key, (_, *queries) in CASES.items() for query in queries] + [
    ('SQLite migration with concurrent reads', {'migrations', 'locking'}),
    ('Retry a request with a timeout', {'timeout', 'retries'}),
    ('Verify wheel and roll back a release', {'release', 'rollback'}),
    ('Clean CI logs before a Python build', {'build', 'secrets'}),
]
RECORDS = [dict(id=key, kind='lesson', text=row[0], conditions='', pinned=False)
           for key, row in CASES.items()]


def evaluate(mode, k=3):
    recalls, complete, tokens, latency = [], [], [], []
    for query, gold in TASKS:
        start = perf_counter_ns()
        ranked = [] if mode == 'none' else retrieval.rank(RECORDS, query, mode)
        selected = [r for r, eligible in ranked if eligible][:k]
        latency.append((perf_counter_ns() - start) / 1e6)
        found = {r['id'] for r in selected}
        recalls.append(len(found & gold) / len(gold))
        complete.append(gold <= found)
        lines = ''.join(memory._record_line(r) for r in selected)
        tokens.append((len(lines.encode()) + 3) // 4)
    return {'tasks': len(TASKS), f'recall@{k}': round(mean(recalls), 4),
            'all_evidence_proxy': round(mean(complete), 4),
            'mean_estimated_context_tokens': round(mean(tokens), 1),
            'mean_ranking_ms': round(mean(latency), 4)}


if __name__ == '__main__':
    print(json.dumps({mode: evaluate(mode) for mode in ('none', 'keyword', 'hybrid')}, indent=2))
