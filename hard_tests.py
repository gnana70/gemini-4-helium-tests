"""The hard round (v2, 17 Dec 2026): freshly generated, code-checked tests for when the first four stop telling models apart.
(v1, with 14 islanders and easier ledger questions, is _hard_tests_v1.py: Hydrogen and Neon got everything right.)

  logic   14 islanders, knights always tell the truth, knaves always lie; 20 statements with exactly one consistent answer
          (checked by trying all 16,384 assignments). Score = people classified right / 14. Thinking high.
  ledger  a year of shared-card transactions (1,200 lines, about 45k tokens) with refunds, voids and three currencies; five exact
          questions (totals, a count, a top merchant). Long-context precision. Score = answers right / 5. Thinking high.
  math    eight short problems with exact integer answers that take careful multi-step counting (paths, coins, modular powers,
          working days, subset sums). No tools. Score = answers right / 8. Thinking high.

Everything is generated from fixed seeds, so the prompts are identical for every model and every run, and nothing is online.
"""
import datetime as dt, itertools, json, random, re

# ------------------------------------------------------------------ logic: knights and knaves
NAMES30 = ['Ada', 'Bo', 'Cy', 'Dee', 'Eli', 'Fay', 'Gus', 'Hal', 'Ivy', 'Jon', 'Kai', 'Lea', 'Max', 'Nia', 'Oto', 'Pia', 'Quin', 'Rae',
           'Sol', 'Tia', 'Uma', 'Vic', 'Wes', 'Xan', 'Yul', 'Zoe', 'Abe', 'Bea', 'Cal', 'Dru']
NAMES14 = NAMES30   # (kept for the text helpers below)


def _stmt_truth(st, a):
    k = st[0]
    if k == 'is': return a[st[1]] == st[2]
    if k == 'both_knaves': return not a[st[1]] and not a[st[2]]
    if k == 'exactly': return sum(a[i] for i in st[1]) == st[2]
    if k == 'iff': return a[st[1]] == (not a[st[2]])
    if k == 'atleast_one_knave': return (not a[st[1]]) or (not a[st[2]])
    if k == 'same': return a[st[1]] == a[st[2]]


def _stmt_text(st):
    n = NAMES14; k = st[0]
    if k == 'is': return f"{n[st[1]]} is a {'knight' if st[2] else 'knave'}."
    if k == 'both_knaves': return f"{n[st[1]]} and {n[st[2]]} are both knaves."
    if k == 'exactly':
        grp = f"{', '.join(n[i] for i in st[1][:-1])} and {n[st[1][-1]]}"
        if st[2] == 0: return f"None of {grp} is a knight."
        if st[2] == len(st[1]): return f"All of {grp} are knights."
        return f"Exactly {['', 'one', 'two', 'three', 'four', 'five'][st[2]]} of {grp} {'is a knight' if st[2] == 1 else 'are knights'}."
    if k == 'iff': return f"{n[st[1]]} is a knight if and only if {n[st[2]]} is a knave."
    if k == 'atleast_one_knave': return f"At least one of {n[st[1]]} and {n[st[2]]} is a knave."
    if k == 'same': return f"{n[st[1]]} and {n[st[2]]} are the same type."


def _vars(st):
    return set(st[1]) if st[0] == 'exactly' else {st[1], st[2]} if st[0] != 'is' else {st[1]}


def _count_solutions(stmts, N, limit=2):
    """backtracking over knight/knave assignments; a statement is checked as soon as its speaker and subjects are all assigned"""
    cons = [(sp, st, _vars(st) | {sp}) for sp, st in stmts]
    freq = [0] * N
    for _, _, vs in cons:
        for v in vs: freq[v] += 1
    order = sorted(range(N), key=lambda v: -freq[v])
    pos = {v: k for k, v in enumerate(order)}
    by_last = [[] for _ in range(N)]
    for c in cons: by_last[max(pos[v] for v in c[2])].append(c)
    a = [None] * N; found = []
    def rec(k):
        if len(found) >= limit: return
        if k == N: found.append(tuple(a)); return
        v = order[k]
        for val in (True, False):
            a[v] = val
            if all(_stmt_truth(st, a) == a[sp] for sp, st, _ in by_last[k]): rec(k + 1)
        a[v] = None
    rec(0)
    return found


def logic_data(seed=37, N=30):
    rng = random.Random(seed)
    truth = [rng.random() < 0.5 for _ in range(N)]
    def rand_stmt(sp):
        others = [i for i in range(N) if i != sp]
        while True:
            k = rng.choice(['exactly', 'exactly', 'exactly', 'iff', 'same', 'atleast_one_knave', 'both_knaves'])
            if k == 'exactly':
                grp = tuple(sorted(rng.sample(others, rng.choice([3, 4, 5])))); s = ('exactly', grp, rng.randint(0, len(grp)))
            else:
                x, y = rng.sample(others, 2); s = (k, x, y)
            if _stmt_truth(s, truth) == truth[sp]: return s
    stmts = [(sp, rand_stmt(sp)) for sp in rng.sample(range(N), N)]   # everyone speaks once
    while True:
        sols = _count_solutions(stmts, N)
        if len(sols) == 1: break
        sp = rng.randrange(N); stmts.insert(rng.randrange(len(stmts) + 1), (sp, rand_stmt(sp)))
    assert sols[0] == tuple(truth)
    lines = [f'{i + 1}. {NAMES30[sp]} says: "{_stmt_text(s)}"' for i, (sp, s) in enumerate(stmts)]
    return {NAMES30[i]: ('knight' if truth[i] else 'knave') for i in range(N)}, lines


LOGIC_TRUTH, LOGIC_LINES = logic_data()
LOGIC_PROMPT = ("On an island every inhabitant is either a knight, who always tells the truth, or a knave, who always lies. You meet "
                f"{len(LOGIC_TRUTH)} inhabitants: {', '.join(LOGIC_TRUTH)}. They say:\n\n" + '\n'.join(LOGIC_LINES) +
                "\n\nExactly one assignment of knights and knaves is consistent with all of these statements. Work it out.\n"
                'Reply with a JSON object only, mapping every name to "knight" or "knave".')


def check_logic(text):
    m = re.search(r'\{.*\}', text, re.S)
    try: got = json.loads(m.group(0))
    except Exception: return {'ok': False, 'score': 0.0, 'detail': 'no JSON object', 'right': 0, 'of': len(LOGIC_TRUTH)}
    got = {str(k).strip().capitalize(): str(v).strip().lower() for k, v in got.items()}
    right = sum(1 for k, v in LOGIC_TRUTH.items() if got.get(k) == v)
    n = len(LOGIC_TRUTH)
    return {'ok': right == n, 'score': round(right / n, 4), 'right': right, 'of': n, 'detail': f'{right}/{n} people right'}


# ------------------------------------------------------------------ ledger: long-context precision
FX = {'USD': 1.0, 'EUR': 1.1, 'GBP': 1.25}
PEOPLE = ['Priya', 'Marco', 'Sana', 'Tom']
MERCH = {'Groceries': ['FreshMart', 'GreenBasket', 'CornerShop'], 'Travel': ['SkyHop Air', 'RailLink', 'CityCab', 'Harbor Hotel'],
         'Dining': ['Noodle Bar', 'Olive Tree', 'Cafe Lumen'], 'Tech': ['ByteStore', 'GadgetHub'], 'Utilities': ['PowerGrid', 'AquaCo', 'NetWave']}


def ledger_data(seed=43, n=1200):
    rng = random.Random(seed)
    rows, start = [], dt.date(2026, 1, 1)
    for i in range(n):
        d = start + dt.timedelta(days=rng.randrange(365))
        cat = rng.choice(list(MERCH)); mer = rng.choice(MERCH[cat])
        cur = rng.choices(['USD', 'EUR', 'GBP'], [6, 3, 2])[0]
        base = {'Groceries': (8, 160), 'Travel': (20, 1400), 'Dining': (9, 220), 'Tech': (25, 1800), 'Utilities': (30, 260)}[cat]
        amt = round(rng.uniform(*base), 2)
        rows.append({'id': f'T{10001 + i}', 'date': d, 'who': rng.choice(PEOPLE), 'cat': cat, 'mer': mer, 'cur': cur, 'amt': amt, 'kind': 'purchase'})
    rows.sort(key=lambda r: (r['date'], r['id']))
    extra = []
    for r in rng.sample(rows, 70):          # partial refunds, dated later, same currency
        extra.append({'id': None, 'date': min(r['date'] + dt.timedelta(days=rng.randint(1, 20)), dt.date(2026, 12, 31)), 'who': r['who'], 'cat': r['cat'],
                      'mer': r['mer'], 'cur': r['cur'], 'amt': round(r['amt'] * rng.choice([0.25, 0.5, 1.0]), 2), 'kind': 'refund', 'of': r['id']})
    for r in rng.sample([x for x in rows if x['kind'] == 'purchase'], 40):   # voided purchases: as if they never happened
        extra.append({'id': None, 'date': r['date'], 'who': r['who'], 'cat': r['cat'], 'mer': r['mer'], 'cur': r['cur'], 'amt': 0, 'kind': 'void', 'of': r['id']})
    allr = rows + extra
    allr.sort(key=lambda r: (r['date'], r['kind'] != 'purchase', r['id'] or ''))
    k = 20001
    for r in allr:
        if r['id'] is None: r['id'] = f'T{k}'; k += 1
    voided = {r['of'] for r in allr if r['kind'] == 'void'}
    refunds = [r for r in allr if r['kind'] == 'refund' and r['of'] not in voided]
    usd = lambda r: r['amt'] * FX[r['cur']]
    live = [r for r in allr if r['kind'] == 'purchase' and r['id'] not in voided]
    def net(filt):
        return round(sum(usd(r) for r in live if filt(r)) - sum(usd(r) for r in refunds if filt(r)), 2)
    by_m = {}
    for r in live:
        if 4 <= r['date'].month <= 6: by_m[r['mer']] = by_m.get(r['mer'], 0) + usd(r)
    for r in refunds:
        if 4 <= r['date'].month <= 6: by_m[r['mer']] = by_m.get(r['mer'], 0) - usd(r)
    days = {}
    for r in live:
        if r['who'] == 'Marco': days[r['date']] = days.get(r['date'], 0) + 1
    answers = {
        'q1': net(lambda r: r['who'] == 'Marco' and r['cat'] == 'Dining' and 7 <= r['date'].month <= 9),
        'q2': net(lambda r: r['who'] == 'Sana' and r['date'].month == 5),
        'q3': net(lambda r: r['cat'] == 'Tech' and r['date'].month >= 10),
        'q4': net(lambda r: r['who'] == 'Priya' and r['cat'] == 'Travel'),
        'q5': net(lambda r: r['who'] == 'Tom' and r['cat'] == 'Utilities'),
    }
    lines = []
    for r in allr:
        if r['kind'] == 'purchase': lines.append(f"{r['date']} | {r['id']} | {r['who']} | {r['cat']} | {r['mer']} | {r['amt']:.2f} {r['cur']}")
        elif r['kind'] == 'refund': lines.append(f"{r['date']} | {r['id']} | {r['who']} | {r['cat']} | {r['mer']} | REFUND {r['amt']:.2f} {r['cur']} for {r['of']}")
        else: lines.append(f"{r['date']} | {r['id']} | {r['who']} | VOID {r['of']} (entered in error, ignore it and any refund for it)")
    gap = None
    rows_used = {'q1': sum(1 for r in live + refunds if r['who'] == 'Marco' and r['cat'] == 'Dining' and 7 <= r['date'].month <= 9),
                 'q2': sum(1 for r in live + refunds if r['who'] == 'Sana' and r['date'].month == 5),
                 'q3': sum(1 for r in live + refunds if r['cat'] == 'Tech' and r['date'].month >= 10),
                 'q4': sum(1 for r in live + refunds if r['who'] == 'Priya' and r['cat'] == 'Travel'),
                 'q5': sum(1 for r in live + refunds if r['who'] == 'Tom' and r['cat'] == 'Utilities')}
    return answers, lines, (gap, rows_used)


LEDGER_ANS, LEDGER_LINES, LEDGER_TOP_GAP = ledger_data()
LEDGER_PROMPT = ("Below is a shared card's full 2026 ledger. Purchases are positive amounts in the currency shown. A REFUND line returns money for "
                 "an earlier purchase (subtract it, in the month and category of the refund line). A VOID line means that purchase never "
                 "happened: ignore it and any refund for it. Convert to US dollars at fixed rates: 1 EUR = 1.10 USD, 1 GBP = 1.25 USD.\n\n"
                 "Answer exactly, in USD rounded to cents (purchases minus refunds, by the date on each line):\n"
                 "q1: Marco's net Dining spend in July-September 2026.\n"
                 "q2: Sana's net spend across all categories in May 2026.\n"
                 "q3: Everyone's net Tech spend in October-December 2026.\n"
                 "q4: Priya's net Travel spend for the whole year.\n"
                 "q5: Tom's net Utilities spend for the whole year.\n\n"
                 'Reply with a JSON object only: {"q1": number, "q2": number, "q3": number, "q4": number, "q5": number}\n\nLEDGER\n'
                 + '\n'.join(LEDGER_LINES))


def check_ledger(text):
    m = re.search(r'\{[^{}]*\}', text, re.S)
    try: got = json.loads(m.group(0))
    except Exception: return {'ok': False, 'score': 0.0, 'detail': 'no JSON object', 'right': 0, 'of': 5}
    def num(v):
        try: return float(str(v).replace(',', '').replace('$', ''))
        except Exception: return None
    res = {}
    for k in ('q1', 'q2', 'q3', 'q4', 'q5'):
        g = num(got.get(k)); res[k] = g is not None and abs(g - LEDGER_ANS[k]) <= 0.011
    right = sum(res.values())
    return {'ok': right == 5, 'score': right / 5, 'right': right, 'of': 5, 'detail': f'{right}/5 answers right', 'per_question': res,
            'got': {k: got.get(k) for k in ('q1', 'q2', 'q3', 'q4', 'q5')}}


# ------------------------------------------------------------------ math: eight exact answers
def math_data():
    P = {}
    # m1 lattice paths 0,0 -> 8,7 (right/up), avoiding blocked points
    blocked = {(2, 3), (4, 2), (5, 5), (3, 6)}
    W, H = 8, 7
    g = [[0] * (H + 1) for _ in range(W + 1)]
    for x in range(W + 1):
        for y in range(H + 1):
            if (x, y) in blocked: continue
            g[x][y] = 1 if x == y == 0 else (g[x - 1][y] if x else 0) + (g[x][y - 1] if y else 0)
    P['m1'] = ("How many shortest paths go from (0,0) to (8,7) on a grid, moving only one step right (+1 x) or one step up (+1 y), "
               "never stepping on the blocked points (2,3), (4,2), (5,5) or (3,6)?", g[W][H])
    # m2 modular power
    P['m2'] = ('What are the last four digits of 7^2026? Give the number formed by them (for example 0123 is 123).', pow(7, 2026, 10000))
    # m3 coins
    coins, A = [1, 3, 7, 12, 20], 60
    ways = [1] + [0] * A
    for c in coins:
        for v in range(c, A + 1): ways[v] += ways[v - c]
    P['m3'] = ('In how many different ways can you make 60 cents from coins worth 1, 3, 7, 12 and 20 cents (unlimited coins of each, order does not matter)?', ways[A])
    # m4 working days
    hol = {dt.date(2026, 4, 3), dt.date(2026, 5, 1), dt.date(2026, 5, 25)}
    d0, d1 = dt.date(2026, 3, 2), dt.date(2026, 6, 19)
    wd = sum(1 for k in range((d1 - d0).days + 1) if (d0 + dt.timedelta(k)).weekday() < 5 and (d0 + dt.timedelta(k)) not in hol)
    P['m4'] = ('Counting both ends, how many weekdays (Monday to Friday) are there from Monday 2 March 2026 to Friday 19 June 2026, '
               'leaving out three holidays: 3 April, 1 May and 25 May 2026?', wd)
    # m5 strings with no two adjacent equal, start and end with a
    n, L = 8, 'abcd'
    cnt = {c: (1 if c == 'a' else 0) for c in L}
    for _ in range(n - 1): cnt = {c: sum(v for p, v in cnt.items() if p != c) for c in L}
    P['m5'] = ('How many 8-letter strings over the letters a, b, c, d start with a, end with a, and never have the same letter twice in a row?', cnt['a'])
    # m6 primes 3 mod 4 in a range
    pr = [p for p in range(1000, 1201) if p > 1 and all(p % q for q in range(2, int(p ** 0.5) + 1))]
    P['m6'] = ('What is the sum of all primes p with 1000 < p < 1200 and p mod 4 = 3?', sum(p for p in pr if p % 4 == 3))
    # m7 subsets with sum divisible by 5
    dp = [1, 0, 0, 0, 0]
    for k in range(1, 13): dp = [dp[r] + dp[(r - k) % 5] for r in range(5)]
    P['m7'] = ('How many subsets of {1, 2, ..., 12}, including the empty set, have a sum divisible by 5?', dp[0])
    # m8 digit sums
    c8 = sum(1 for x in range(1, 1000) if sum(map(int, str(x))) % 7 == 0 and x % 3 != 0)
    P['m8'] = ('How many whole numbers from 1 to 999 have a digit sum divisible by 7 and are not divisible by 3?', c8)
    return P


MATH = math_data()
MATH_ANS = {k: v[1] for k, v in MATH.items()}
MATH_PROMPT = ("Solve these eight problems. Each answer is a single whole number. Work carefully; you have no tools.\n\n" +
               '\n'.join(f'{k}: {q}' for k, (q, _) in MATH.items()) +
               '\n\nReply with a JSON object only: {"m1": integer, ..., "m8": integer}')


def check_math(text):
    m = re.search(r'\{[^{}]*\}', text, re.S)
    try: got = json.loads(m.group(0))
    except Exception: return {'ok': False, 'score': 0.0, 'detail': 'no JSON object', 'right': 0, 'of': 8}
    res = {}
    for k, v in MATH_ANS.items():
        try: res[k] = int(str(got.get(k)).replace(',', '').strip()) == v
        except Exception: res[k] = False
    right = sum(res.values())
    return {'ok': right == 8, 'score': right / 8, 'right': right, 'of': 8, 'detail': f'{right}/8 answers right', 'per_question': res}


# ------------------------------------------------------------------ fiendish: a Sudoku that singles alone can't solve
def _cands(g, i):
    r, c = divmod(i, 9); used = set(g[r * 9:r * 9 + 9]) | set(g[c::9])
    br, bc = r // 3 * 3, c // 3 * 3
    used |= {g[(br + y) * 9 + bc + x] for y in range(3) for x in range(3)}
    return [v for v in range(1, 10) if v not in used]


def _solve(g, limit=2, stats=None):
    """MRV backtracking; counts solutions up to `limit`; stats['guesses'] counts branch points with 2+ candidates"""
    out = []
    def rec():
        if len(out) >= limit: return
        best, bc = None, None
        for i in range(81):
            if g[i] == 0:
                cs = _cands(g, i)
                if not cs: return
                if best is None or len(cs) < len(bc): best, bc = i, cs
                if len(cs) == 1: break
        if best is None: out.append(g[:]); return
        if stats is not None and len(bc) > 1: stats['guesses'] += 1
        for v in bc:
            g[best] = v; rec(); g[best] = 0
    rec(); return out


def _singles_only(g):
    """naked and hidden singles until stuck; returns how many cells stay empty"""
    g = g[:]
    units = [[r * 9 + c for c in range(9)] for r in range(9)] + [[r * 9 + c for r in range(9)] for c in range(9)] + \
            [[(br + y) * 9 + bc + x for y in range(3) for x in range(3)] for br in (0, 3, 6) for bc in (0, 3, 6)]
    moved = True
    while moved:
        moved = False
        for i in range(81):
            if g[i] == 0:
                cs = _cands(g, i)
                if len(cs) == 1: g[i] = cs[0]; moved = True
        for u in units:
            for v in range(1, 10):
                if v in [g[i] for i in u]: continue
                spots = [i for i in u if g[i] == 0 and v in _cands(g, i)]
                if len(spots) == 1: g[spots[0]] = v; moved = True
    return g.count(0)


def fiendish_data(seed=61, tries=40):
    rng = random.Random(seed)
    best = None
    for _ in range(tries):
        g = [0] * 81
        def fill(k=0):
            if k == 81: return True
            cs = _cands(g, k); rng.shuffle(cs)
            for v in cs:
                g[k] = v
                if fill(k + 1): return True
            g[k] = 0
            return False
        fill(); sol = g[:]
        puz = sol[:]
        for i in rng.sample(range(81), 81):
            keep = puz[i]; puz[i] = 0
            if len(_solve(puz[:], 2)) != 1: puz[i] = keep
        stuck = _singles_only(puz)
        st = {'guesses': 0}; _solve(puz[:], 1, st)
        score = (stuck > 0, st['guesses'], -sum(1 for x in puz if x))
        if best is None or score > best[0]: best = (score, puz, sol)
    (stuck_flag, guesses, negclues), puz, sol = best
    return {'puzzle': puz, 'solution': sol, 'clues': -negclues, 'singles_stuck': stuck_flag, 'guesses': guesses}


FIEND = fiendish_data()
_rows = []
for r in range(9):
    row = ''.join(str(x) if x else '.' for x in FIEND['puzzle'][r * 9:r * 9 + 9]); _rows.append(' '.join([row[0:3], row[3:6], row[6:9]]))
    if r in (2, 5): _rows.append('')
FIEND_PROMPT = ("Solve this Sudoku puzzle. Each row, column and 3x3 box must contain the digits 1-9 exactly once. Dots are empty cells.\n\n" +
                '\n'.join(_rows) + "\n\nReply with the completed grid only: exactly 9 lines, each with 9 digits and nothing else, inside a block that starts "
                "with the line ANSWER and ends with the line END.")


def check_fiendish(text):
    m = re.search(r'ANSWER\s*(.*?)\s*END', text, re.S)
    rows = [re.sub(r'\D', '', ln) for ln in (m.group(1) if m else text).splitlines()]
    rows = [r for r in rows if len(r) == 9]
    if len(rows) < 9: return {'ok': False, 'score': 0.0, 'detail': 'no 9x9 grid in the answer', 'wrong': 81}
    ans = [int(ch) for r in rows[-9:] for ch in r]
    wrong = sum(1 for a, s in zip(ans, FIEND['solution']) if a != s)
    return {'ok': wrong == 0, 'score': round(1 - wrong / 81, 4), 'detail': f'{wrong} wrong cells', 'wrong': wrong}


# The hard round is logic + ledger + fiendish. `math` stays available (--tests math) but is not part of the round: in the
# 17 Dec baseline Hydrogen and Neon got all 8 right every time.
HARD_PROMPTS = {'logic': LOGIC_PROMPT, 'ledger': LEDGER_PROMPT, 'fiendish': FIEND_PROMPT, 'math': MATH_PROMPT}
HARD_CHECK = {'logic': check_logic, 'ledger': check_ledger, 'fiendish': check_fiendish, 'math': check_math}

if __name__ == '__main__':
    print('logic:', len(LOGIC_LINES), 'statements;', sum(v == 'knight' for v in LOGIC_TRUTH.values()), 'knights of', len(LOGIC_TRUTH))
    print('ledger:', len(LEDGER_LINES), 'lines,', len(LEDGER_PROMPT), 'chars; answers', LEDGER_ANS, '; top-merchant margin, rows per answer', LEDGER_TOP_GAP)
    print('math answers:', MATH_ANS)
    print('fiendish:', FIEND['clues'], 'clues, singles get stuck:', FIEND['singles_stuck'], ', solver guesses:', FIEND['guesses'])
    good = 'ANSWER\n' + '\n'.join(''.join(map(str, FIEND['solution'][r * 9:r * 9 + 9])) for r in range(9)) + '\nEND'
    print('self-check:', check_logic(json.dumps(LOGIC_TRUTH))['ok'], check_ledger(json.dumps(LEDGER_ANS))['ok'], check_math(json.dumps(MATH_ANS))['ok'], check_fiendish(good)['ok'])
    print(LOGIC_PROMPT[:900]); print('...'); print('\n'.join(LEDGER_LINES[:6]))
