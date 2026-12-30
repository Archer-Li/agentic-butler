"""Minimal, opt-in MCP stdio bridge for a single named session."""
import json
import sys

from . import __version__, dashboard, planner

STATUSES = ['running', 'idle', 'waiting', 'completed', 'failed']


def tool(name, description, field, choices):
    return dict(name=name, description=description, inputSchema=dict(
        type='object', properties={field: dict(type='string', enum=list(choices))},
        required=[field], additionalProperties=False))


TOOLS = [tool('butler_plan', 'Suggest advisory stages without running any actions.', 'kind', planner.WORKFLOWS),
         tool('butler_status', 'Report this session status to the local monitor.', 'status', STATUSES)]


def serve(conn, config, project, agent, session):
    if project not in {p['name'] for p in config['projects']}:
        raise ValueError('unknown project')
    phase = 'new'

    def reply(key, **body):
        print(json.dumps(dict(jsonrpc='2.0', id=key, **body)), flush=True)

    stream = sys.stdin.buffer
    while line := stream.readline(65537):
        if len(line) > 65536:
            return 2
        try:
            msg = json.loads(line.decode('utf8'))
        except (ValueError, RecursionError):
            reply(None, error=dict(code=-32700, message='Invalid JSON'))
            continue
        if not isinstance(msg, dict) or msg.get('jsonrpc') != '2.0' or not isinstance(msg.get('method'), str):
            reply(None, error=dict(code=-32600, message='Invalid request'))
            continue
        method, params = msg['method'], msg.get('params', {})
        if 'id' not in msg:
            if method == 'notifications/initialized' and phase == 'starting':
                phase = 'ready'
            continue
        key = msg['id']
        if type(key) not in (int, str) or not isinstance(params, dict):
            reply(None, error=dict(code=-32600, message='Invalid request'))
        elif method == 'ping':
            reply(key, result={})
        elif method == 'initialize' and phase == 'new':
            phase = 'starting'
            reply(key, result=dict(protocolVersion='2025-06-18', capabilities={'tools': {}},
                                   serverInfo=dict(name='agentic-butler', version=__version__)))
        elif phase != 'ready':
            reply(key, error=dict(code=-32600, message='Initialize first'))
        elif method == 'tools/list':
            reply(key, result=dict(tools=TOOLS))
        elif method == 'tools/call':
            name, args = params.get('name'), params.get('arguments')
            try:
                if not isinstance(args, dict):
                    raise ValueError
                if name == 'butler_status' and set(args) == {'status'}:
                    data = dashboard.report(conn, config, project, agent, session, args['status'])
                elif name == 'butler_plan' and set(args) == {'kind'}:
                    stages = planner.plan(args['kind'], 'template', planner.discover(), {}, [])
                    data = [dict(stage=s['label'], agent=s['agent'], effort=s['effort'],
                                 requires_approval=True) for s in stages]
                else:
                    raise ValueError
                reply(key, result=dict(content=[dict(type='text', text=json.dumps(data))]))
            except ValueError:
                reply(key, error=dict(code=-32602, message='Invalid tool or arguments'))
        else:
            reply(key, error=dict(code=-32601, message='Unknown method'))
    return 0
