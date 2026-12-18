"""The graded round (17 Dec 2026): no pass/fail, so strong models still come out with different numbers.

Hydrogen and Neon scored 100% on everything pass/fail (the four original tests and the hard round: logic, ledger, fiendish
Sudoku). These three are optimisation problems, scored by how close the answer gets to the best one, which code computes:

  route   30 cities on a map: the shortest round trip from city 0 through every city and back. Score = best known length /
          the model's length (best known = the shortest of 400 two-opt + or-opt restarts; above it counts as 100%).
  pack    40 items, weight limit: the most total value. Values track weights closely (a "strongly correlated" knapsack, where
          the value-per-weight shortcut fails). Score = model value / optimum (exact dynamic programming). Over the limit = 0.
  sched   16 jobs on one machine, each with a length, a deadline and a weight: the order with the least total weighted
          lateness. Score = optimum / model's total (exact subset DP). Any invalid order = 0.

All fresh from fixed seeds, identical for every model and run, thinking high, no tools.
"""
import json, math, random, re

# ------------------------------------------------------------------ route
def _tour_len(t, P):
    return sum(math.dist(P[t[i]], P[t[(i + 1) % len(t)]]) for i in range(len(t)))


def _two_opt(t, P):
    n = len(t); D = [[math.dist(P[i], P[j]) for j in range(len(P))] for i in range(len(P))]
    improved = True
    while improved:
        improved = False
        for i in range(1, n - 1):
            for j in range(i + 1, n):
                a, b, c, d = t[i - 1], t[i], t[j], t[(j + 1) % n]
                if D[a][c] + D[b][d] < D[a][b] + D[c][d] - 1e-9:
                    t[i:j + 1] = reversed(t[i:j + 1]); improved = True
        for seg in (1, 2, 3):                       # or-opt: move a short segment elsewhere
            for i in range(1, n - seg):
                s = t[i:i + seg]; rest = t[:i] + t[i + seg:]
                base = _tour_len(t, P)
                for k in range(1, len(rest)):
                    for cand in (rest[:k] + s + rest[k:], rest[:k] + s[::-1] + rest[k:]):
                        if _tour_len(cand, P) < base - 1e-9:
                            t[:] = cand; base = _tour_len(t, P); improved = True
                            break
                    else: continue
                    break
    return t


def route_data(seed=71, n=30, restarts=400):
    rng = random.Random(seed)
    P = [(rng.randint(0, 100), rng.randint(0, 100)) for _ in range(n)]
    best = None
    for k in range(restarts):
        r = random.Random(1000 + k)
        t = [0] + r.sample(range(1, n), n - 1)
        t = _two_opt(t, P)
        L = _tour_len(t, P)
        if best is None or L < best[0]: best = (L, t[:])
    return P, best


def _route_cached(seed=71, n=30, restarts=400):
    import os
    f = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'graded_route_cache.json')
    key = f'{seed}-{n}-{restarts}'
    if os.path.exists(f):
        c = json.load(open(f))
        if c.get('key') == key: return [tuple(x) for x in c['P']], (c['best'], c['tour'])
    P, (L, t) = route_data(seed, n, restarts)
    json.dump({'key': key, 'P': P, 'best': L, 'tour': t}, open(f, 'w'))
    return P, (L, t)


ROUTE_P, (ROUTE_BEST, ROUTE_BEST_TOUR) = _route_cached()
ROUTE_PROMPT = ("A courier starts at city 0, visits every other city exactly once, and returns to city 0. Distance is the straight-line "
                "(Euclidean) distance between coordinates. Find the shortest round trip you can.\n\nCities (id: x, y):\n" +
                '\n'.join(f'{i}: {x}, {y}' for i, (x, y) in enumerate(ROUTE_P)) +
                '\n\nReply with a JSON object only: {"tour": [0, ...]} listing all 30 city ids once each, starting with 0 (the return to 0 is implied).')


def check_route(text):
    m = re.search(r'\{.*\}', text, re.S)
    try: t = [int(x) for x in json.loads(m.group(0))['tour']]
    except Exception: return {'ok': False, 'score': 0.0, 'detail': 'no tour'}
    if t and t[-1] == 0 and len(t) == len(ROUTE_P) + 1: t = t[:-1]
    if sorted(t) != list(range(len(ROUTE_P))) or t[0] != 0: return {'ok': False, 'score': 0.0, 'detail': 'invalid tour (missing or repeated cities)'}
    L = _tour_len(t, ROUTE_P); sc = min(1.0, ROUTE_BEST / L)
    return {'ok': L <= ROUTE_BEST + 1e-6, 'score': round(sc, 4), 'length': round(L, 2), 'best': round(ROUTE_BEST, 2), 'detail': f'{L:.1f} vs best {ROUTE_BEST:.1f}'}


# ------------------------------------------------------------------ pack (strongly correlated knapsack)
def pack_data(seed=73, n=40):
    rng = random.Random(seed)
    W = [rng.randint(10, 60) for _ in range(n)]
    V = [w + rng.randint(8, 14) for w in W]           # values track weights: the ratio shortcut barely helps
    cap = sum(W) * 2 // 5
    dp = [0] * (cap + 1); keep = [[False] * (cap + 1) for _ in range(n)]
    for i in range(n):
        for c in range(cap, W[i] - 1, -1):
            if dp[c - W[i]] + V[i] > dp[c]: dp[c] = dp[c - W[i]] + V[i]; keep[i][c] = True
    c, chosen = cap, []
    for i in range(n - 1, -1, -1):
        if keep[i][c]: chosen.append(i); c -= W[i]
    return W, V, cap, dp[cap], sorted(chosen)


PACK_W, PACK_V, PACK_CAP, PACK_OPT, PACK_OPT_SET = pack_data()
PACK_PROMPT = (f"Choose items to pack into a bag that holds at most {PACK_CAP} kg in total, to make the total value as high as possible. Each item can be taken once or not at all.\n\n"
               "Items (id: weight kg, value):\n" + '\n'.join(f'{i}: {w}, {v}' for i, (w, v) in enumerate(zip(PACK_W, PACK_V))) +
               '\n\nReply with a JSON object only: {"items": [ids of the items you pack]}')


def check_pack(text):
    m = re.search(r'\{.*\}', text, re.S)
    try: ids = sorted(set(int(x) for x in json.loads(m.group(0))['items']))
    except Exception: return {'ok': False, 'score': 0.0, 'detail': 'no item list'}
    if any(i < 0 or i >= len(PACK_W) for i in ids): return {'ok': False, 'score': 0.0, 'detail': 'unknown item id'}
    w = sum(PACK_W[i] for i in ids); v = sum(PACK_V[i] for i in ids)
    if w > PACK_CAP: return {'ok': False, 'score': 0.0, 'detail': f'over the limit ({w} kg > {PACK_CAP})', 'weight': w, 'value': v}
    return {'ok': v == PACK_OPT, 'score': round(v / PACK_OPT, 4), 'value': v, 'opt': PACK_OPT, 'weight': w, 'detail': f'value {v} vs best {PACK_OPT}'}


# ------------------------------------------------------------------ sched (total weighted tardiness, exact DP)
def sched_data(seed=79, n=16):
    rng = random.Random(seed)
    p = [rng.randint(2, 20) for _ in range(n)]
    total = sum(p)
    d = [rng.randint(total // 5, total * 3 // 5) for _ in range(n)]   # tight deadlines: some lateness is unavoidable
    w = [rng.randint(1, 9) for _ in range(n)]
    N = 1 << n; INF = float('inf'); f = [INF] * N; f[0] = 0; arg = [-1] * N
    C = [0] * N
    for S in range(1, N):
        low = S & -S; j = low.bit_length() - 1; C[S] = C[S ^ low] + p[j]
    for S in range(1, N):
        cs = C[S]; best = INF; bj = -1; T = S
        while T:
            low = T & -T; j = low.bit_length() - 1; T ^= low
            v = f[S ^ low] + w[j] * max(0, cs - d[j])
            if v < best: best, bj = v, j
        f[S], arg[S] = best, bj
    order, S = [], N - 1
    while S: j = arg[S]; order.append(j); S ^= 1 << j
    return p, d, w, f[N - 1], order[::-1]


SCHED_P, SCHED_D, SCHED_W, SCHED_OPT, SCHED_OPT_ORDER = sched_data()


def _wt(order):
    t = tot = 0
    for j in order: t += SCHED_P[j]; tot += SCHED_W[j] * max(0, t - SCHED_D[j])
    return tot


SCHED_PROMPT = ("One machine must process 16 jobs, one at a time, starting at time 0 with no gaps. A job that finishes after its deadline "
                "costs (finish time - deadline) x its weight. Find the order with the lowest total cost.\n\nJobs (id: length, deadline, weight):\n" +
                '\n'.join(f'{j}: {a}, {b}, {c}' for j, (a, b, c) in enumerate(zip(SCHED_P, SCHED_D, SCHED_W))) +
                '\n\nReply with a JSON object only: {"order": [all 16 job ids in processing order]}')


def check_sched(text):
    m = re.search(r'\{.*\}', text, re.S)
    try: o = [int(x) for x in json.loads(m.group(0))['order']]
    except Exception: return {'ok': False, 'score': 0.0, 'detail': 'no order'}
    if sorted(o) != list(range(len(SCHED_P))): return {'ok': False, 'score': 0.0, 'detail': 'invalid order (missing or repeated jobs)'}
    c = _wt(o)
    return {'ok': c == SCHED_OPT, 'score': round(SCHED_OPT / c, 4) if c else 1.0, 'cost': c, 'opt': SCHED_OPT, 'detail': f'cost {c} vs best {SCHED_OPT}'}


GRADED_PROMPTS = {'route': ROUTE_PROMPT, 'pack': PACK_PROMPT, 'sched': SCHED_PROMPT}
GRADED_CHECK = {'route': check_route, 'pack': check_pack, 'sched': check_sched}

if __name__ == '__main__':
    print('route best', round(ROUTE_BEST, 2), '| pack opt', PACK_OPT, 'cap', PACK_CAP, 'items', len(PACK_OPT_SET), '| sched opt', SCHED_OPT, 'order', SCHED_OPT_ORDER)
    # how good are the obvious shortcuts? (if these score ~100%, the test is too easy)
    nn = [0]; left = set(range(1, len(ROUTE_P)))
    while left: nxt = min(left, key=lambda j: math.dist(ROUTE_P[nn[-1]], ROUTE_P[j])); nn.append(nxt); left.remove(nxt)
    print('route nearest-neighbour', check_route(json.dumps({'tour': nn}))['score'])
    g, wsum = [], 0
    for i in sorted(range(len(PACK_W)), key=lambda i: -PACK_V[i] / PACK_W[i]):
        if wsum + PACK_W[i] <= PACK_CAP: g.append(i); wsum += PACK_W[i]
    print('pack greedy by value/weight', check_pack(json.dumps({'items': g}))['score'])
    edd = sorted(range(len(SCHED_P)), key=lambda j: SCHED_D[j]); print('sched earliest-deadline-first', check_sched(json.dumps({'order': edd}))['score'])
    wspt = sorted(range(len(SCHED_P)), key=lambda j: SCHED_P[j] / SCHED_W[j]); print('sched weighted-shortest-first', check_sched(json.dumps({'order': wspt}))['score'])
    print('self-check', check_route(json.dumps({'tour': ROUTE_BEST_TOUR}))['score'], check_pack(json.dumps({'items': PACK_OPT_SET}))['score'], check_sched(json.dumps({'order': SCHED_OPT_ORDER}))['score'])
