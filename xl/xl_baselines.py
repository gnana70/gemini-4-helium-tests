import json, math, random
D = json.load(open('graded_xl_data.json'))
R, S, K = D['route'], D['sched'], D['pack']
P = R['P']; n = len(P)
def L(t): return sum(math.dist(P[t[i]], P[t[(i + 1) % n]]) for i in range(n))
nn = [0]; left = set(range(1, n))
while left: j = min(left, key=lambda j: math.dist(P[nn[-1]], P[j])); nn.append(j); left.remove(j)
def two_opt(t):
    t = t[:]; imp = True
    while imp:
        imp = False
        for i in range(1, n - 1):
            for j in range(i + 1, n):
                a, b, c, d = t[i - 1], t[i], t[j], t[(j + 1) % n]
                if math.dist(P[a], P[c]) + math.dist(P[b], P[d]) < math.dist(P[a], P[b]) + math.dist(P[c], P[d]) - 1e-9:
                    t[i:j + 1] = reversed(t[i:j + 1]); imp = True
    return t
print('route opt', round(R['opt'], 1), '| NN', round(R['opt'] / L(nn), 4), '| NN+2opt', round(R['opt'] / L(two_opt(nn)), 4))
rs = [R['opt'] / L(two_opt([0] + random.Random(k).sample(range(1, n), n - 1))) for k in range(30)]
print('   random+2opt mean', round(sum(rs) / len(rs), 4), 'min', round(min(rs), 4), 'max', round(max(rs), 4))
p, d, w = S['p'], S['d'], S['w']; m = len(p)
def wt(o):
    t = tot = 0
    for j in o: t += p[j]; tot += w[j] * max(0, t - d[j])
    return tot
def api(o):
    o = o[:]; imp = True
    while imp:
        imp = False
        for i in range(m - 1):
            q = o[:]; q[i], q[i + 1] = q[i + 1], q[i]
            if wt(q) < wt(o): o = q; imp = True
    return o
def ins(o):   # best-improvement insertion moves
    o = o[:]; imp = True
    while imp:
        imp = False; best = wt(o)
        for i in range(m):
            for k in range(m):
                if i == k: continue
                q = o[:]; x = q.pop(i); q.insert(k, x)
                if wt(q) < best: best, bo = wt(q), q; imp = True
        if imp: o = bo
    return o
edd = sorted(range(m), key=lambda j: d[j]); wspt = sorted(range(m), key=lambda j: p[j] / w[j])
print('sched opt', S['opt'], '| EDD', round(S['opt'] / wt(edd), 4), '| WSPT', round(S['opt'] / wt(wspt), 4),
      '| EDD+swaps', round(S['opt'] / wt(api(edd)), 4), '| WSPT+swaps', round(S['opt'] / wt(api(wspt)), 4),
      '| EDD+moves', round(S['opt'] / wt(ins(edd)), 4), '| WSPT+moves', round(S['opt'] / wt(ins(wspt)), 4))
W, U, V, cw, cu = K['W'], K['U'], K['V'], K['cap_w'], K['cap_u']; k = len(W)
def val(s): return sum(V[i] for i in s)
def ok(s): return sum(W[i] for i in s) <= cw and sum(U[i] for i in s) <= cu
order = sorted(range(k), key=lambda i: -V[i] / (W[i] / cw + U[i] / cu)); g = []
for i in order:
    if ok(g + [i]): g.append(i)
def swap1(s):
    s = set(s); imp = True
    while imp:
        imp = False
        for a in list(s):
            for b in range(k):
                if b in s: continue
                t = (s - {a}) | {b}
                if ok(t) and val(t) > val(s): s = t; imp = True; break
            if imp: break
        for b in range(k):
            if b not in s and ok(s | {b}): s |= {b}; imp = True
    return s
print('pack2 opt', K['opt'], '| greedy', round(val(g) / K['opt'], 4), '| greedy+swaps', round(val(swap1(g)) / K['opt'], 4))
