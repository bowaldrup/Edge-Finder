"""Same test as run_nfl.py for any team sport: python run_games.py nhl"""
import json, os, sys, numpy as np, pandas as pd
from engine import *
import tracker
SIMS = 300
CFG = {  # name of the spread bet, games in "form", rest situations worth testing
 'nba':('Spread',10,(0,3)), 'nhl':('Puck line',10,(0,3)), 'mlb':('Run line',10,()), 'cfb':('Spread',3,(12,)), 'cbb':('Spread',5,(1,6)), 'soccer':(None,5,(2,7))}
def run(s, d, nx=None, track=False):
    spn, nf, rests = CFG[s]; soc = s == 'soccer'
    d = pd.concat([d, nx]) if nx is not None and len(nx) else d.copy()
    for c in ['hs','as','line','h_sp','a_sp','h_ml','a_ml','tl','ov','un','o_h','o_d','o_a','neutral','post']:
        d[c] = pd.to_numeric(d[c], errors='coerce') if c in d else np.nan
    if 'start' not in d: d['start'] = d.date
    d['start_utc'] = d.start; d['start'] = d.start.fillna(d.date); d['gid'] = d.home+'|'+d.away+'|'+d.season.astype(int).astype(str) if soc else d.id.astype(str) if 'id' in d else d.index.astype(str)
    d = d.sort_values(['date','start']).reset_index(drop=True)
    if soc: d['tl'] = 2.5
    else:
        for a in ('h_sp','a_sp','h_ml','a_ml','ov','un'): d[a+'_us'] = d[a]; d[a] = dec(d[a])
    if soc: inv = 1/d[['o_h','o_d','o_a']]; tot = inv.sum(axis=1, skipna=False); d['ph'], d['pd'], d['pa'] = inv.o_h/tot, inv.o_d/tot, inv.o_a/tot; d['mlhold'] = tot-1; d['h_ml'], d['a_ml'] = d.o_h, d.o_a
    else: a, b = 1/d.h_ml, 1/d.a_ml; d['ph'], d['pa'] = a/(a+b), b/(a+b); d['mlhold'] = a+b-1
    if s in ('mlb','nhl'):
        # Some feeds list the home team at +1.5 even when it lays 1.5. Covering -1.5 is always less likely than
        # winning and covering +1.5 always more likely, so the prices say which side the line belongs to.
        x, y = 1/d.h_sp, 1/d.a_sp; gap = d.ph-x/(x+y); fix = d.line.abs().eq(1.5) & gap.abs().gt(.02) & (np.sign(gap) != np.sign(d.line))
        d.loc[fix,'line'] *= -1; print(s, 'run/puck line signs repaired:', int(fix.sum()), 'by season', d[fix].groupby('season').size().to_dict())
    d['day'] = pd.to_datetime(d.date); long = []
    for me, op, k in (('home','away',1),('away','home',-1)):
        p = 'h' if k == 1 else 'a'
        long.append(pd.DataFrame(dict(g=d.index, season=d.season, date=d.date, day=d.day, team=d[me], home=int(k==1), neutral=d.neutral.fillna(0), margin=k*(d.hs-d['as']), total=d.hs+d['as'], tl=d.tl, line=k*d.line, imp=d['p'+p], ml=d[p+'_ml'], sp=d[p+'_sp'], sp_o=d[('a' if k==1 else 'h')+'_sp'])))
    L = pd.concat(long).sort_values(['team','g']).reset_index(drop=True); G = L.groupby(['team','season']); sh = lambda f: G[f].shift(1)
    L['rest'] = (L.day-sh('day')).dt.days-1; L['last'] = sh('margin'); L['form'] = G.margin.transform(lambda x: x.shift(1).rolling(nf).mean())
    L['avgtot'] = G.total.transform(lambda x: x.shift(1).expanding(nf).mean()); L['winp'] = G.margin.transform(lambda x: (x.shift(1)>0).where(x.shift(1).notna()).astype(float).expanding(max(nf,5)).mean())
    def streak(x):
        out=[]; c=0
        for v in x: out.append(c); c = 0 if not v == v or v == 0 else (c+1 if v>0 and c>=0 else c-1 if v<0 and c<=0 else int(np.sign(v)))
        return pd.Series(out, index=x.index, dtype=float)
    L['streak'] = G.margin.transform(streak)
    o = L[['g','home','rest','last','form','avgtot','winp','streak']].copy(); o['home'] = 1-o.home; L = L.merge(o, on=['g','home'], suffixes=('','_o'))
    L = L.merge(d[['post']].fillna(0), left_on='g', right_index=True); L['windiff'] = L.winp-L.winp_o; L['restdiff'] = L.rest.clip(upper=10)-L.rest_o.clip(upper=10); L['gn'] = L.groupby(['team','season']).cumcount()+1
    L['at'] = np.where(L.neutral==1, -1, L.home)
    done = sorted(d.date[d.hs.notna()].unique()); split = done[int(len(done)*2/3)]; L['train'] = L.date < split
    L['who'] = pd.factorize(L.team)[0]; L['night'] = pd.factorize(L.date, sort=True)[0]
    tr = L[L.train & L.margin.notna()]; C = Cond; r5 = lambda v: round(v*2)/2
    def hi(f, q, step=None):                                   # cutoffs come from the searched games only
        v = r5(tr[f].quantile(q)); return v, step or max(.5, r5(abs(tr[f].quantile(q)-tr[f].quantile(.5))/4))
    H = L[L.home==1].copy(); H['gap'] = H.tl-(H.avgtot+H.avgtot_o)/2; H['ov'] = d.ov[H.g].values; H['un'] = d.un[H.g].values; H['restmin'] = H[['rest','rest_o']].min(axis=1); H['favp'] = H[['imp']].join(1-H.imp.rename('x')).max(axis=1)
    lm, ls = hi('last',.85); fm, fs = hi('form',.85); th, ts_ = hi('tl',.85); tl, _ = hi('tl',.15)
    TC = [C('at home','at','==',1),C('on the road','at','==',0),C('heavy favorite (65%+ to win)','imp','>=',.65,.02),C('favorite (55%+ to win)','imp','>=',.55,.02),C('underdog (45% or less to win)','imp','<=',.45,.02),C('big underdog (35% or less to win)','imp','<=',.35,.02),
      C(f'won last game by {lm:g}+','last','>=',lm,ls),C(f'lost last game by {lm:g}+','last','<=',-lm,ls),C(f'opponent won last by {lm:g}+','last_o','>=',lm,ls),C(f'opponent lost last by {lm:g}+','last_o','<=',-lm,ls),
      C(f'hot: last {nf} avg margin +{fm:g}','form','>=',fm,fs),C(f'cold: last {nf} avg margin -{fm:g}','form','<=',-fm,fs),C(f'opponent hot (last {nf} avg +{fm:g})','form_o','>=',fm,fs),C(f'opponent cold (last {nf} avg -{fm:g})','form_o','<=',-fm,fs),
      C('won 3+ straight','streak','>=',3,1),C('lost 3+ straight','streak','<=',-3,1),C('opponent won 3+ straight','streak_o','>=',3,1),C('opponent lost 3+ straight','streak_o','<=',-3,1),
      C('better win rate by .200+','windiff','>=',.2,.03),C('worse win rate by .200+','windiff','<=',-.2,.03),C('early season (first 15%)','gn','<=',max(3,round(L.gn.quantile(.15))),1),C('postseason','post','==',1)]
    HC = [C('home team favored 65%+','imp','>=',.65,.02),C('road team favored 55%+','imp','<=',.45,.02),C('close game (neither side over 55%)','favp','<=',.55,.01),
      C(f'home team hot (last {nf} avg +{fm:g})','form','>=',fm,fs),C(f'home team cold (last {nf} avg -{fm:g})','form','<=',-fm,fs),C(f'road team hot (last {nf} avg +{fm:g})','form_o','>=',fm,fs),C(f'road team cold (last {nf} avg -{fm:g})','form_o','<=',-fm,fs),
      C(f'home team won last by {lm:g}+','last','>=',lm,ls),C(f'home team lost last by {lm:g}+','last','<=',-lm,ls),C(f'road team won last by {lm:g}+','last_o','>=',lm,ls),C(f'road team lost last by {lm:g}+','last_o','<=',-lm,ls),
      C('home team won 3+ straight','streak','>=',3,1),C('home team lost 3+ straight','streak','<=',-3,1),C('road team won 3+ straight','streak_o','>=',3,1),C('road team lost 3+ straight','streak_o','<=',-3,1),C('early season (first 15%)','gn','<=',max(3,round(L.gn.quantile(.15))),1),C('postseason','post','==',1)]
    ex = (.02 if soc else None); H['gapr'] = H.gap; gt = H[H.train].gap; gu, gd = r5(gt.quantile(.85)), r5(gt.quantile(.15)); gs = max(.25 if soc else .5, r5((gu-gd)/8))
    HC += [C(f'line {gu:g}+ above both teams\' average' if gu>=0 else f'line within {-gu:g} below both teams\' average','gap','>=',gu,gs),C(f'line {abs(gd):g}+ below both teams\' average','gap','<=',gd,gs)]
    if not soc: TC += [C(f'total {th:g}+','tl','>=',th,ts_),C(f'total {tl:g} or lower','tl','<=',tl,ts_)]; HC += [C(f'total {th:g}+','tl','>=',th,ts_),C(f'total {tl:g} or lower','tl','<=',tl,ts_)]
    if s in ('nba','cfb','cbb'): TC += [C('favored by 10+','line','>=',10,1),C('underdog of 10+','line','<=',-10,1)]
    for q in rests:
        nm, op, step = ('no rest day','==',None) if q == 0 else (f'{q}+ rest days','>=',1); TC += [C(nm,'rest',op,q,step),C('opponent on '+nm,'rest_o',op,q,step)]; HC += [C('either team on '+nm if q==0 else f'both teams on {q}+ rest days','restmin',op,q,step)]
    if rests: TC += [C('2+ more rest days than opponent','restdiff','>=',2,1),C('2+ fewer rest days than opponent','restdiff','<=',-2,1)]
    # (market, table, decimal price, fair chance, book's cut, win/push/loss, conditions, who wins the draw in a fake season)
    M = []
    def add(name, tab, price, pw, hold, val, cs):
        t = tab.copy(); t['payout'] = np.asarray(price, float)-1; t['pwin'] = np.asarray(pw, float); t['hold'] = np.asarray(hold, float); t['val'] = np.asarray(val, float)
        t = t[np.isfinite(t.payout) & np.isfinite(t.pwin) & (t.payout > 0)]; M.append((name, t[t.val.notna()].reset_index(drop=True), t[t.val.isna()].reset_index(drop=True), cs))
    if not soc: a, b = 1/L.sp, 1/L.sp_o; add(spn, L, L.sp, a/(a+b), a+b-1, L.margin-L.line, TC)
    add('To win' if soc else 'Moneyline', L, L.ml, L.imp, d.mlhold[L.g], (L.margin-.5 if soc else L.margin), TC)
    if soc: add('Draw', H, d.o_d[H.g], d.pd[H.g], d.mlhold[H.g], (.5-H.margin.abs()), HC)
    a, b = 1/H.ov, 1/H.un; add('Over', H, H.ov, a/(a+b), a+b-1, H.total-H.tl, HC); add('Under', H, H.un, b/(a+b), a+b-1, H.tl-H.total, HC)
    M = [m for m in M if len(m[1]) >= 500]
    if not M: sys.exit(f'{s}: not enough games with odds to test honestly yet.')
    rng = np.random.default_rng(17); P = []; base = {}
    for name, t, up, cs in M:
        p = prepare(t, build(t, cs, name)); v = t.val.to_numpy(); p.update(name=name, up=up, graded=v != 0, ret=np.where(v>0, t.payout, np.where(v<0, -1., 0.))); P.append(p)
        base[name] = dict(bets=int(p['graded'].sum()), roi=float(p['ret'].sum()/p['graded'].sum()), hold=float(t.hold.mean()), ideas=len(p['ideas']))
    real = [funnel(p, p['ret'], p['graded']) for p in P]; R = [sum(len(r[0][k]) for r in real) for k in range(4)]; F = np.zeros((SIMS,4), int)
    for k in range(SIMS):
        um, ut = rng.random(len(d)), rng.random(len(d))
        for p in P:
            t = p['table']; g = t.g.to_numpy(); q = t.pwin.to_numpy(); u = ut[g] if p['name'] in ('Over','Under') else um[g]
            if p['name'] == 'Draw': ph = d.ph.to_numpy()[g]; w = (u >= ph) & (u < ph+q)
            elif p['name'] in ('Over','Under'): w = u < q if p['name'] == 'Over' else u >= 1-q
            else: w = np.where(t.home==1, u < q, u >= 1-q)
            F[k] += [len(x) for x in funnel(p, np.where(p['graded'], np.where(w, t.payout, -1.), 0.), p['graded'])[0]]
    leads = []
    for p,(f,(n1,p1,n2,p2)) in zip(P, real):
        t = p['table']; per = pd.to_datetime(t.date).dt.year*10+(pd.to_datetime(t.date).dt.month+2)//3       # quarters
        for i in f[3]:
            co = p['ideas'][i]['conds']; m = p['ideas'][i]['mask'] & p['graded']; r = p['ret'][m]; by = pd.Series(r).groupby(per[m].values).agg(['sum','count']); w = []; u = p['up']
            if len(u):
                for _, x in u[np.logical_and.reduce([c.mask(u) for c in co])].iterrows():
                    y = d.loc[x.g]; b = x.payout; w.append(dict(day=y.date, game=f'{y.away} at {y.home}', market=p['name'], team=x.team, line=float(x.line), tl=float(x.tl), price=int(round(b*100 if b>=1 else -100/b))))
            leads.append(dict(market=p['name'], rule=[c.label for c in co], defs=[[c.label,c.feat,c.op,float(c.val)] for c in co], n1=int(n1[i]), roi1=float(p1[i]/n1[i]), n2=int(n2[i]), roi2=float(p2[i]/n2[i]), w=int((r>0).sum()), l=int((r<0).sum()), t=float(r.mean()/r.std()*len(r)**.5), seasons=[[int(a),round(float(z['sum']),2),int(z['count'])] for a,z in by.iterrows()], up=w))
    leads.sort(key=lambda l: -l['t']); watch = []; dup = set()
    for l in leads:
        for w in l.pop('up'):
            k = (w['day'],w['game'],w['market'],w['team'] if w['market'] not in ('Over','Under','Draw') else '')
            if k not in dup: dup.add(k); watch.append(w)
    if track: tracker.log(s, leads, {p['name']: p['up'] for p in P}, d, ahead=int(soc))
    pl = d[d.hs.notna() & d.ph.notna()]
    res = dict(base=base, ideas=sum(len(p['ideas']) for p in P), real=R, fake=F.mean(0).tolist(), pge=(F>=R).mean(0).tolist(), hist=np.bincount(F[:,3]).tolist(), sims=SIMS, leads=leads, watch=watch, last=pl.date.max(), first=pl.date.min(), games=len(pl), split=split)
    print(s, 'games', len(pl), 'ideas', res['ideas'], 'real', R, 'luck', F.mean(0).round(1), {k:(v['bets'],round(v['roi'],3),round(v['hold'],3)) for k,v in base.items()}); return res
if __name__ == '__main__':
    s = sys.argv[1]; f = f'data/{s}.csv'; n = f'data/{s}_next.csv'
    if not os.path.exists(f): sys.exit(f'No {f}. Run the collector first.')
    json.dump(run(s, pd.read_csv(f), pd.read_csv(n) if os.path.exists(n) else None, track=True), open('results_nbagames.json' if s=='nba' else f'results_{s}.json','w'), indent=1)
