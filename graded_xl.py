"""The XL graded round (17 Dec 2026): bigger versions of route, pack and sched, so that no model should reach 100%.

At the first sizes (30 cities, 40 items, 16 jobs) Hydrogen and Neon found the best answer almost every time, so the
graded round only split them by fractions of a point. Here code still knows the exact best answer, but finding it by
reasoning alone is out of reach:

  route_xl  50 cities. Exact optimum by integer programming with subtour cuts (HiGHS): 602.33.
            Score = optimum / the model's length. Shortcuts: nearest neighbour 85.3%, nearest neighbour + 2-opt 94.9%.
  pack_xl   50 items and TWO limits, weight and volume. Exact optimum by 2-D dynamic programming: value 900 (25 items).
            Score = value / 900; over either limit = 0. Shortcuts: greedy 93.6%, greedy + swaps 98.8%.
  sched_xl  25 jobs, weighted lateness. Exact optimum by subset dynamic programming over 2^25 sets (C): 4015.
            Score = 4015 / the model's total. Shortcuts: earliest deadline 55.3%, + pair swaps 92.9%, + moves 99.0%.

The instances and optima are in graded_xl_data.json (built by xl/xl_build.py; xl/xl_baselines.py gives the shortcut
scores). Same prompt for every model and run, thinking high, no tools.
"""
import json, math, os, re

_D = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'graded_xl_data.json')))
R, K, S = _D['route'], _D['pack'], _D['sched']
RP = [tuple(x) for x in R['P']]


def _obj(text):
    m = re.search(r'\{.*\}', text, re.S)
    return json.loads(m.group(0))


# ------------------------------------------------------------------ route_xl
def _len(t): return sum(math.dist(RP[t[i]], RP[t[(i + 1) % len(t)]]) for i in range(len(t)))


ROUTE_XL_PROMPT = ("A courier starts at city 0, visits every other city exactly once, and returns to city 0. Distance is the straight-line "
                   "(Euclidean) distance between coordinates. Find the shortest round trip you can.\n\nCities (id: x, y):\n" +
                   '\n'.join(f'{i}: {x}, {y}' for i, (x, y) in enumerate(RP)) +
                   f'\n\nReply with a JSON object only: {{"tour": [0, ...]}} listing all {len(RP)} city ids once each, starting with 0 (the return to 0 is implied).')


def check_route_xl(text):
    try: t = [int(x) for x in _obj(text)['tour']]
    except Exception: return {'ok': False, 'score': 0.0, 'detail': 'no tour'}
    if t and t[-1] == 0 and len(t) == len(RP) + 1: t = t[:-1]
    if sorted(t) != list(range(len(RP))) or t[0] != 0: return {'ok': False, 'score': 0.0, 'detail': 'invalid tour (missing or repeated cities)'}
    L = _len(t)
    return {'ok': L <= R['opt'] + 1e-6, 'score': round(min(1.0, R['opt'] / L), 4), 'length': round(L, 2), 'best': round(R['opt'], 2),
            'detail': f"{L:.1f} vs best {R['opt']:.1f}"}


# ------------------------------------------------------------------ pack_xl (two limits)
PACK_XL_PROMPT = (f"Choose items to pack into a crate that holds at most {K['cap_w']} kg AND at most {K['cap_u']} litres in total, to make the "
                  "total value as high as possible. Each item can be taken once or not at all.\n\nItems (id: weight kg, volume litres, value):\n" +
                  '\n'.join(f'{i}: {w}, {u}, {v}' for i, (w, u, v) in enumerate(zip(K['W'], K['U'], K['V']))) +
                  '\n\nReply with a JSON object only: {"items": [ids of the items you pack]}')


def check_pack_xl(text):
    try: ids = sorted(set(int(x) for x in _obj(text)['items']))
    except Exception: return {'ok': False, 'score': 0.0, 'detail': 'no item list'}
    if any(i < 0 or i >= len(K['W']) for i in ids): return {'ok': False, 'score': 0.0, 'detail': 'unknown item id'}
    w = sum(K['W'][i] for i in ids); u = sum(K['U'][i] for i in ids); v = sum(K['V'][i] for i in ids)
    if w > K['cap_w'] or u > K['cap_u']:
        return {'ok': False, 'score': 0.0, 'detail': f"over a limit ({w}/{K['cap_w']} kg, {u}/{K['cap_u']} l)", 'weight': w, 'volume': u, 'value': v}
    return {'ok': v == K['opt'], 'score': round(v / K['opt'], 4), 'value': v, 'opt': K['opt'], 'weight': w, 'volume': u,
            'detail': f"value {v} vs best {K['opt']}"}


# ------------------------------------------------------------------ sched_xl
def _wt(o):
    t = tot = 0
    for j in o: t += S['p'][j]; tot += S['w'][j] * max(0, t - S['d'][j])
    return tot


N_JOBS = len(S['p'])
SCHED_XL_PROMPT = (f"One machine must process {N_JOBS} jobs, one at a time, starting at time 0 with no gaps. A job that finishes after its deadline "
                   "costs (finish time - deadline) x its weight. Find the order with the lowest total cost.\n\nJobs (id: length, deadline, weight):\n" +
                   '\n'.join(f'{j}: {a}, {b}, {c}' for j, (a, b, c) in enumerate(zip(S['p'], S['d'], S['w']))) +
                   f'\n\nReply with a JSON object only: {{"order": [all {N_JOBS} job ids in processing order]}}')


def check_sched_xl(text):
    try: o = [int(x) for x in _obj(text)['order']]
    except Exception: return {'ok': False, 'score': 0.0, 'detail': 'no order'}
    if sorted(o) != list(range(N_JOBS)): return {'ok': False, 'score': 0.0, 'detail': 'invalid order (missing or repeated jobs)'}
    c = _wt(o)
    return {'ok': c == S['opt'], 'score': round(S['opt'] / c, 4) if c else 1.0, 'cost': c, 'opt': S['opt'], 'detail': f"cost {c} vs best {S['opt']}"}


XL_PROMPTS = {'route_xl': ROUTE_XL_PROMPT, 'pack_xl': PACK_XL_PROMPT, 'sched_xl': SCHED_XL_PROMPT}
XL_CHECK = {'route_xl': check_route_xl, 'pack_xl': check_pack_xl, 'sched_xl': check_sched_xl}

if __name__ == '__main__':
    print('self-check', check_route_xl(json.dumps({'tour': R['tour']}))['score'], check_pack_xl(json.dumps({'items': K['items']}))['score'],
          check_sched_xl(json.dumps({'order': S['order']}))['score'])
    print('prompt sizes (chars):', {k: len(v) for k, v in XL_PROMPTS.items()})
    print('bad inputs:', check_route_xl('{"tour":[0,1]}')['detail'], '|', check_pack_xl(json.dumps({'items': list(range(50))}))['detail'], '|',
          check_sched_xl('nothing')['detail'])
