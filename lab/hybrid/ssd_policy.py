"""Build an in-memory launch profile. No application files, directories or budgets are written."""
import argparse
import copy
import json
from pathlib import Path

GIB = 1 << 30
MIB = 1 << 20


def capture_bound(tokens):
    """Current local AgentCheckpoints.capture reservation, in bytes."""
    if type(tokens) is not int or tokens < 0:
        raise ValueError("invalid token count")
    return 384 * MIB + 16500 * tokens


def options(cfg):
    if not isinstance(cfg, dict):
        raise ValueError("expected launch object")
    candidates = []
    def find(node):
        if not isinstance(node, dict):
            return
        if 'session_cache' in node:
            candidates.append(node)
        for value in node.values():
            if isinstance(value, dict):
                find(value)
    find(cfg)
    if len(candidates) != 1:
        raise ValueError("exactly one engine profile is required")
    engine, = candidates
    args = engine.get('args', [])
    key = '--conversation-spill-mib'
    if (not isinstance(args,list) or args.count(key)!=1 or
            any(str(x).startswith(key+'=') for x in args) or
            args[args.index(key)+1:args.index(key)+2] != ['0']):
        raise ValueError("verify native spill is explicitly disabled before using this overlay")
    opts = engine['session_cache']
    if not isinstance(opts, dict) or not opts.get('root') or not opts.get('marker'):
        raise ValueError('missing existing removable storage binding')
    return opts


def prepare(cfg, mode='no-scratch'):
    """Use only an already trusted baseline. Never redirect snapshots to a new volume."""
    result = copy.deepcopy(cfg)
    opts = options(result)
    if mode == 'no-scratch':
        opts.pop('agent_scratch',None)
        opts.pop('agent_daily_bytes',None)
    elif mode == 'limited':
        if not opts.get('agent_scratch'):
            raise ValueError('no existing scratch location')
        current = opts.get('agent_daily_bytes', 8 * GIB)
        if type(current) is not int or not 0 < current <= 8 * GIB:
            raise ValueError('invalid original rolling limit')
        opts['agent_daily_bytes'] = min(2 * GIB, current)
    elif mode != 'original':
        raise ValueError("unknown mode")
    return result


def preview(cfg):
    for mode in ('original', 'limited', 'no-scratch'):
        if mode == 'limited' and not options(cfg).get('agent_scratch'):
            continue
        opts=options(prepare(cfg, mode))
        limit=opts.get('agent_daily_bytes', 8*GIB) if opts.get('agent_scratch') else 0
        print(mode, 'scratch_cap_bytes', limit, 'reservation_98304', capture_bound(98304),
              'can_fit_empty_budget', capture_bound(98304)<=limit)


if __name__ == '__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('profile', type=Path)
    preview(json.loads(parser.parse_args().profile.read_bytes()))
