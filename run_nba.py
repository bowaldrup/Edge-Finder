import json, os, sys, numpy as np, pandas as pd
from engine import *
from collect_nba import norm
SIMS = 200
if not os.path.exists('data/odds.csv'): sys.exit('Run collect_nba.py first.')
s = pd.read_csv('data/stats.csv'); o = pd.read_csv('data/odds.csv')
s['k'] = s.name.map(norm); o['k'] = o.name.map(norm)
s = s.sort_values(['player_id','date']); G = s.groupby('player_id')
s['rest'] = (pd.to_datetime(s.date)-pd.to_datetime(G.date.shift(1))).dt.days-1
s['mins'] = G.MIN.transform(lambda x: x.shift(1).expanding(5).mean())
for c in ('PTS','REB','AST','FG3'):
    s['avg_'+c] = G[c].transform(lambda x: x.shift(1).expanding(5).mean()); s['l5_'+c] = G[c].transform(lambda x: x.shift(1).rolling(5).mean())
t = o.merge(s.drop(columns='name'), on=['date','k'], how='left', indicator=True)
bad = int((t._merge!='both').sum()); t = t[t._merge=='both']
pick = lambda p: t.apply(lambda r: r[p+r.stat], axis=1).astype(float)
t['actual'], t['avg'], t['l5'] = pick(''), pick('avg_'), pick('l5_')
agree = ((t.actual > t.line) == (t.result=='yes')); print(f'matched {len(t)}, unmatched {bad}, box score disagrees with settlement on {int((~agree).sum())} (dropped)')
t = t[agree].copy()
a = t.avg.where(t.avg > 0); t['lva'] = t.line/a-1; t['form'] = t.l5/a-1
for c in ('PTS','REB','AST','FG3'): t['is'+c] = (t.stat==c).astype(int)
t['g'] = np.arange(len(t)); t['who'] = pd.factorize(t.player_id)[0]; t['night'] = pd.factorize(t.date, sort=True)[0]; t['pg'] = pd.factorize(t.date+t.player_id.astype(str))[0]
if len(t) < 1500: sys.exit(f'Only {len(t)} matched props. Too few to test honestly; keep collecting.')
days = sorted(t.date.unique()); split = days[int(len(days)*2/3)]; t['train'] = t.date < split; t = t.reset_index(drop=True)
C = Cond
CS = [C({'PTS':'points','REB':'rebounds','AST':'assists','FG3':'threes'}[c],'is'+c,'==',1) for c in ('PTS','REB','AST','FG3')] + [
 C('at home','home','==',1),C('on the road','home','==',0),C('no rest (back to back)','rest','==',0),C('2+ days rest','rest','>=',2,1),
 C('team favored by 7+','spread','>=',7,1),C('team favored by 3+','spread','>=',3,1),C('team underdog by 3+','spread','<=',-3,1),C('team underdog by 7+','spread','<=',-7,1),
 C('game total 235+','total','>=',235,2),C('game total 222 or lower','total','<=',222,2),
 C('line 15%+ above his average','lva','>=',.15,.03),C('line 15%+ below his average','lva','<=',-.15,.03),
 C('hot: last 5 at 15%+ above average','form','>=',.15,.03),C('cold: last 5 at 15%+ below average','form','<=',-.15,.03),
 C('averages 32+ minutes','mins','>=',32,1),C('averages 24 minutes or fewer','mins','<=',24,1),C('wide market: 5+ cent gap','width','>=',.05,.01)]
P=[]; base={}
for name, cost, oth, win in (('Over','over_cost','under_cost',t.result=='yes'),('Under','under_cost','over_cost',t.result=='no')):
    x=t.copy(); x['payout']=1/x[cost]-1; x['pwin']=x[cost]/(x[cost]+x[oth]); p=prepare(x, build(x,CS,name)); p.update(name=name, graded=np.ones(len(x),bool), ret=np.where(win, x.payout, -1.))
    P.append(p); base[name]=dict(bets=len(x), roi=float(p['ret'].mean()), hold=float((x[cost]+x[oth]-1).mean()), ideas=len(p['ideas']))
real=[funnel(p,p['ret'],p['graded']) for p in P]; R=[sum(len(r[0][k]) for r in real) for k in range(4)]
# Fake seasons: every prop decided at its fair price. A player's props on one night share part of
# their luck (weight .3, an assumption) because minutes drive all of them.
from math import erf
rng=np.random.default_rng(17); F=np.zeros((SIMS,4),int); pg=t.pg.to_numpy(); Phi=np.vectorize(lambda z:.5*(1+erf(z/2**.5)))
for k in range(SIMS):
    u=Phi(.3**.5*rng.standard_normal(pg.max()+1)[pg]+.7**.5*rng.standard_normal(len(t)))
    for p in P:
        x=p['table']; w = u<x.pwin.to_numpy() if p['name']=='Over' else u>=1-x.pwin.to_numpy()
        F[k]+=[len(z) for z in funnel(p,np.where(w,x.payout,-1.),p['graded'])[0]]
leads=[]
for p,(f,(n1,p1,n2,p2)) in zip(P,real):
    for i in f[3]:
        m=p['ideas'][i]['mask']; r=p['ret'][m]; by=pd.Series(r).groupby(pd.to_datetime(p['table'].date[m]).dt.strftime('%Y%m').astype(int).values).agg(['sum','count'])
        leads.append(dict(market=p['name'],rule=[c.label for c in p['ideas'][i]['conds']],n1=int(n1[i]),roi1=float(p1[i]/n1[i]),n2=int(n2[i]),roi2=float(p2[i]/n2[i]),w=int((r>0).sum()),l=int((r<0).sum()),t=float(r.mean()/r.std()*len(r)**.5),seasons=[[int(a),round(float(b['sum']),2),int(b['count'])] for a,b in by.iterrows()]))
leads.sort(key=lambda l:-l['t'])
json.dump(dict(base=base,ideas=sum(len(p['ideas']) for p in P),real=R,fake=F.mean(0).tolist(),pge=(F>=R).mean(0).tolist(),hist=np.bincount(F[:,3]).tolist(),sims=SIMS,leads=leads,watch=[],last=days[-1],games=int(t.game.nunique()),split=split),open('results_nba.json','w'),indent=1)
print('ideas',sum(len(p['ideas']) for p in P),'real',R,'luck',F.mean(0))
