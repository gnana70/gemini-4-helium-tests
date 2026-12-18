# exact TSP by MIP (HiGHS via scipy) with iterative subtour elimination
import math, random, json, sys, time, itertools
import numpy as np
from scipy.optimize import milp, LinearConstraint, Bounds
from scipy.sparse import lil_matrix, csr_matrix, vstack

def points(seed, n):
    rng = random.Random(seed)
    return [(rng.randint(0, 100), rng.randint(0, 100)) for _ in range(n)]

def solve(P):
    n = len(P); E = [(i, j) for i in range(n) for j in range(i + 1, n)]; idx = {e: k for k, e in enumerate(E)}
    c = np.array([math.dist(P[i], P[j]) for i, j in E])
    A = lil_matrix((n, len(E)))
    for k, (i, j) in enumerate(E): A[i, k] = 1; A[j, k] = 1
    rows = [csr_matrix(A)]; lo = [np.full(n, 2.0)]; hi = [np.full(n, 2.0)]
    it = 0
    while True:
        it += 1
        res = milp(c, constraints=[LinearConstraint(vstack(rows), np.concatenate(lo), np.concatenate(hi))],
                   integrality=np.ones(len(E)), bounds=Bounds(0, 1), options={'disp': False, 'mip_rel_gap': 0})
        x = res.x
        adj = {i: [] for i in range(n)}
        for k, (i, j) in enumerate(E):
            if x[k] > 0.5: adj[i].append(j); adj[j].append(i)
        seen = set(); comps = []
        for s in range(n):
            if s in seen: continue
            comp = []; st = [s]; seen.add(s)
            while st:
                u = st.pop(); comp.append(u)
                for v in adj[u]:
                    if v not in seen: seen.add(v); st.append(v)
            comps.append(comp)
        print('iter', it, 'obj', round(res.fun, 3), 'components', len(comps), flush=True)
        if len(comps) == 1:
            t = [0]; prev = None
            while len(t) < n:
                nxt = [v for v in adj[t[-1]] if v != prev][0]; prev = t[-1]; t.append(nxt)
            return res.fun, t
        for comp in comps:                      # sum of edges inside comp <= |comp| - 1
            row = lil_matrix((1, len(E))); cs = sorted(comp)
            for a, b in itertools.combinations(cs, 2): row[0, idx[(a, b)]] = 1
            rows.append(csr_matrix(row)); lo.append(np.array([-np.inf])); hi.append(np.array([len(comp) - 1.0]))

if __name__ == '__main__':
    seed, n = int(sys.argv[1]), int(sys.argv[2])
    P = points(seed, n); t0 = time.time()
    L, t = solve(P)
    Lc = sum(math.dist(P[t[i]], P[t[(i + 1) % n]]) for i in range(n))
    print('optimum', round(L, 4), 'check', round(Lc, 4), 'secs', round(time.time() - t0, 1))
    json.dump({'seed': seed, 'n': n, 'P': P, 'opt': Lc, 'tour': t}, open(f'route_{seed}_{n}.json', 'w'))
