"""Edge-killer engine. Sport-agnostic: give it bet tables + conditions, it searches,
then tries to destroy everything it finds. See run_nfl.py / run_nba.py."""
import itertools, numpy as np, pandas as pd

MIN_BETS, MIN_ROI = 150, 0.05

def dec(o):
    """American odds -> decimal"""
    o = np.asarray(o, float); return np.where(o > 0, 1 + o/100, 1 + 100/np.abs(np.where(o == 0, np.nan, o)))

class Cond:
    """One situation. Numeric conditions carry a nudge step; yes/no ones don't."""
    def __init__(s, label, feat, op, val, step=None): s.label, s.feat, s.op, s.val, s.step = label, feat, op, val, step
    def mask(s, df, shift=0):
        x = df[s.feat].to_numpy(float); v = s.val + shift*(s.step or 0)
        return (x >= v) if s.op == '>=' else (x <= v) if s.op == '<=' else (x == v)

def build(table, conds, market):
    """All ideas for one market: singles + pairs (never two on the same feature)."""
    combos = [(c,) for c in conds] + [p for p in itertools.combinations(conds, 2) if p[0].feat != p[1].feat]
    base = {c.label: c.mask(table) for c in conds}
    ideas = []
    seen = set()
    for co in combos:
        m = np.logical_and.reduce([base[c.label] for c in co])
        k = m.tobytes()
        if k in seen: continue            # identical bet lists count once
        seen.add(k); ideas.append(dict(market=market, conds=co, mask=m))
    return ideas

def nudges(table, co):
    out = []
    for i, c in enumerate(co):
        if c.step is None: continue
        for sh in (-1, 1):
            out.append(np.logical_and.reduce([d.mask(table, sh if j == i else 0) for j, d in enumerate(co)]))
    return out

def prepare(table, ideas):
    tr = table['train'].to_numpy(bool)
    M = np.array([i['mask'] for i in ideas], np.float32)
    return dict(table=table, ideas=ideas, tr=tr, Mtr=M[:, tr], Mte=M[:, ~tr], cache={})

def funnel(P, ret, graded):
    """Run one season-set through every check. ret = profit per 1 unit, 0 when push.
    Returns indices alive after each stage."""
    tr, ideas = P['tr'], P['ideas']
    g = graded.astype(np.float32); r = ret.astype(np.float32)
    n1, p1 = P['Mtr'] @ g[tr], P['Mtr'] @ r[tr]
    n2, p2 = P['Mte'] @ g[~tr], P['Mte'] @ r[~tr]
    s1 = np.where((n1 >= MIN_BETS) & (p1 >= MIN_ROI*np.maximum(n1, 1)))[0]
    s2 = [i for i in s1 if p2[i] > 0]
    s3 = []
    for i in s2:
        if i not in P['cache']: P['cache'][i] = nudges(P['table'], ideas[i]['conds'])
        if all(ret[m].sum() > 0 for m in P['cache'][i]): s3.append(i)
    s4 = []
    for i in s3:
        m = ideas[i]['mask']; tot = ret[m].sum(); ok = True
        for key in ('who', 'night'):
            ok &= tot - np.bincount(P['table'][key].to_numpy()[m], ret[m]).max() > 0
        if ok: s4.append(i)
    return (s1, s2, s3, s4), (n1, p1, n2, p2)
