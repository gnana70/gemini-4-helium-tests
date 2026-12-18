import json, math, random, subprocess, sys, time
import numpy as np
from route_exact import points, solve

def sched_inst(seed, n):
    rng = random.Random(seed)
    p = [rng.randint(2, 20) for _ in range(n)]; total = sum(p)
    d = [rng.randint(total // 5, total * 3 // 5) for _ in range(n)]
    w = [rng.randint(1, 9) for _ in range(n)]
    return p, d, w

def sched_exact(p, d, w):
    inp = f"{len(p)}\n" + '\n'.join(f'{a} {b} {c}' for a, b, c in zip(p, d, w))
    out = subprocess.run(['./wt'], input=inp, capture_output=True, text=True).stdout.split('\n')
    return int(out[0]), [int(x) for x in out[1].split()]

def wt(order, p, d, w):
    t = tot = 0
    for j in order: t += p[j]; tot += w[j] * max(0, t - d[j])
    return tot

def pack2_inst(seed, n):
    rng = random.Random(seed)
    W = [rng.randint(10, 60) for _ in range(n)]; U = [rng.randint(10, 60) for _ in range(n)]
    V = [(W[i] + U[i]) // 2 + rng.randint(6, 12) for i in range(n)]
    return W, U, V, sum(W) * 2 // 5, sum(U) * 2 // 5

def pack2_exact(W, U, V, cw, cu):
    n = len(W); dp = np.zeros((cw + 1, cu + 1), dtype=np.int32); keep = np.zeros((n, cw + 1, cu + 1), dtype=bool)
    for i in range(n):
        cand = np.full_like(dp, -1); cand[W[i]:, U[i]:] = dp[:cw + 1 - W[i], :cu + 1 - U[i]] + V[i]
        k = cand > dp; keep[i] = k; dp = np.where(k, cand, dp)
    a, b, chosen = cw, cu, []
    for i in range(n - 1, -1, -1):
        if keep[i, a, b]: chosen.append(i); a -= W[i]; b -= U[i]
    return int(dp[cw, cu]), sorted(chosen)

if __name__ == '__main__':
    rs, rn, ss, sn, ps, pn = 83, 50, 89, 25, 97, 50
    out = {}
    t0 = time.time(); P = points(rs, rn); L, tour = solve(P)
    L = sum(math.dist(P[tour[i]], P[tour[(i + 1) % rn]]) for i in range(rn))
    out['route'] = {'seed': rs, 'n': rn, 'P': P, 'opt': L, 'tour': tour}
    print('route', rn, 'opt', round(L, 2), round(time.time() - t0, 1), 's')
    # check the 16-job generator against the old Python DP result (703) before trusting C
    p, d, w = sched_inst(79, 16); o, _ = sched_exact(p, d, w); print('sched check seed79 n16 ->', o, '(expect 703)')
    t0 = time.time(); p, d, w = sched_inst(ss, sn); o, order = sched_exact(p, d, w)
    assert wt(order, p, d, w) == o and sorted(order) == list(range(sn))
    out['sched'] = {'seed': ss, 'n': sn, 'p': p, 'd': d, 'w': w, 'opt': o, 'order': order}
    print('sched', sn, 'opt', o, round(time.time() - t0, 1), 's')
    W, U, V, cw, cu = pack2_inst(ps, pn); t0 = time.time(); opt, ch = pack2_exact(W, U, V, cw, cu)
    assert sum(W[i] for i in ch) <= cw and sum(U[i] for i in ch) <= cu and sum(V[i] for i in ch) == opt
    out['pack'] = {'seed': ps, 'n': pn, 'W': W, 'U': U, 'V': V, 'cap_w': cw, 'cap_u': cu, 'opt': opt, 'items': ch}
    print('pack2', pn, 'opt', opt, 'items', len(ch), 'caps', cw, cu, round(time.time() - t0, 1), 's')
    json.dump(out, open('graded_xl_data.json', 'w'))
