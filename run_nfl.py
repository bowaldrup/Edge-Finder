import json, sys, numpy as np, pandas as pd
from engine import *
import tracker
SPLIT = 2020      # search 2006-2019, hide 2020 onward (about the last third)
SIMS = 1000
d = pd.read_csv('data/games.csv', low_memory=False)
d = d[d.season >= 2005].sort_values(['gameday','gametime','game_id']).reset_index(drop=True)
d['played'] = d.result.notna()

# ---------- features: only things known before kickoff ----------
long = []
for side, opp in (('home','away'),('away','home')):
    s = 1 if side == 'home' else -1
    long.append(pd.DataFrame(dict(g=d.index, season=d.season, day=d.gameday, team=d[side+'_team'], home=int(side=='home'),
        rest=d[side+'_rest'], qb=d[side+'_qb_id'], line=s*d.spread_line, margin=s*d.result, total=d.total, tl=d.total_line)))
L = pd.concat(long).sort_values(['team','g']).reset_index(drop=True)
L['ats'] = np.sign(L.margin - L.line)          # +1 covered
G = L.groupby(['team','season'])
L['last'] = G.margin.shift(1)
L['form'] = G.margin.transform(lambda x: x.shift(1).rolling(3).mean())
L['cov3'] = G.ats.transform(lambda x: (x.shift(1) > 0).where(x.shift(1).notna()).astype(float).rolling(3).sum())
L['avgtot'] = G.total.transform(lambda x: x.shift(1).expanding(3).mean())
L['winp'] = G.margin.transform(lambda x: (x.shift(1) > 0).where(x.shift(1).notna()).astype(float).expanding(3).mean())
pq = G.qb.shift(1); L['newqb'] = np.where(pq.notna() & L.qb.notna(), (pq != L.qb).astype(float), np.nan)
o = L[['g','home','rest','last','form','cov3','avgtot','winp','newqb']].copy(); o['home'] = 1 - o.home
L = L.merge(o, on=['g','home'], suffixes=('','_o'))
gm = d[['week','div_game','game_type','weekday','gametime','roof']].copy()
gm['playoff'] = (gm.game_type != 'REG').astype(int)
gm['night_game'] = (pd.to_numeric(gm.gametime.str[:2], errors='coerce') >= 19).astype(int)
gm['indoor'] = gm.roof.isin(['dome','closed']).astype(int)
L = L.merge(gm[['week','div_game','playoff','night_game','indoor']], left_on='g', right_index=True)
L['restdiff'] = L.rest - L.rest_o; L['windiff'] = L.winp - L.winp_o
team_ids = {t:i for i,t in enumerate(sorted(L.team.unique()))}; days = {x:i for i,x in enumerate(sorted(d.gameday.unique()))}

def common(t):
    t['train'] = t.season < SPLIT; t['night'] = t.day.map(days); return t
T = L.copy(); T['who'] = T.team.map(team_ids)
T['sp'] = np.where(T.home==1, d.home_spread_odds[T.g], d.away_spread_odds[T.g]); T['sp_o'] = np.where(T.home==1, d.away_spread_odds[T.g], d.home_spread_odds[T.g])
T['ml'] = np.where(T.home==1, d.home_moneyline[T.g], d.away_moneyline[T.g]); T['ml_o'] = np.where(T.home==1, d.away_moneyline[T.g], d.home_moneyline[T.g])
T = common(T)
H = L[L.home==1].copy(); H['who'] = H.team.map(team_ids)
H['ov'] = d.over_odds[H.g].values; H['un'] = d.under_odds[H.g].values
H['gap'] = H.tl - (H.avgtot + H.avgtot_o)/2; H['bigspread'] = H.line.abs()
H['restmin'] = H[['rest','rest_o']].min(axis=1); H['restmax'] = H[['rest','rest_o']].max(axis=1)
H['formsum'] = H.form + H.form_o; H['anynewqb'] = H[['newqb','newqb_o']].max(axis=1); H['homefav'] = H.line
H = common(H)

C = Cond
TC = [C('at home','home','==',1),C('on the road','home','==',0),
 C('favored by 3+','line','>=',3,.5),C('favored by 7+','line','>=',7,.5),C('underdog of 3+','line','<=',-3,.5),C('underdog of 7+','line','<=',-7,.5),
 C('10+ days rest','rest','>=',10,1),C('6 or fewer days rest','rest','<=',6,1),C('3+ more rest days than opponent','restdiff','>=',3,1),C('3+ fewer rest days than opponent','restdiff','<=',-3,1),
 C('won last game by 14+','last','>=',14,2),C('lost last game by 14+','last','<=',-14,2),C('opponent won last by 14+','last_o','>=',14,2),C('opponent lost last by 14+','last_o','<=',-14,2),
 C('hot: last 3 avg margin +7 or better','form','>=',7,1),C('cold: last 3 avg margin -7 or worse','form','<=',-7,1),C('opponent hot (last 3 avg +7)','form_o','>=',7,1),C('opponent cold (last 3 avg -7)','form_o','<=',-7,1),
 C('covered all of last 3','cov3','==',3),C('covered none of last 3','cov3','==',0),C('opponent covered all of last 3','cov3_o','==',3),C('opponent covered none of last 3','cov3_o','==',0),
 C('better record by .250+','windiff','>=',.25,.05),C('worse record by .250+','windiff','<=',-.25,.05),
 C('new starting QB','newqb','==',1),C('opponent has new starting QB','newqb_o','==',1),
 C('total 48+','tl','>=',48,1),C('total 41 or lower','tl','<=',41,1),C('weeks 1-4','week','<=',4,1),C('week 13 or later','week','>=',13,1),
 C('division game','div_game','==',1),C('non-division game','div_game','==',0),C('night game','night_game','==',1),C('indoors','indoor','==',1),C('outdoors','indoor','==',0),C('playoffs','playoff','==',1)]
HC = [C('total 48+','tl','>=',48,1),C('total 51+','tl','>=',51,1),C('total 41 or lower','tl','<=',41,1),C('total 38 or lower','tl','<=',38,1),
 C('line 4+ above both teams\' average','gap','>=',4,1),C('line 4+ below both teams\' average','gap','<=',-4,1),
 C('spread of 7+','bigspread','>=',7,.5),C('spread of 10+','bigspread','>=',10,.5),C('spread under 3','bigspread','<=',2.5,.5),C('home favorite of 3+','homefav','>=',3,.5),C('road favorite of 3+','homefav','<=',-3,.5),
 C('a team on 6 or fewer days rest','restmin','<=',6,1),C('a team on 10+ days rest','restmax','>=',10,1),
 C('home team won last by 14+','last','>=',14,2),C('home team lost last by 14+','last','<=',-14,2),C('road team won last by 14+','last_o','>=',14,2),C('road team lost last by 14+','last_o','<=',-14,2),
 C('home team hot (last 3 avg +7)','form','>=',7,1),C('home team cold (last 3 avg -7)','form','<=',-7,1),C('road team hot (last 3 avg +7)','form_o','>=',7,1),C('road team cold (last 3 avg -7)','form_o','<=',-7,1),
 C('a new starting QB','anynewqb','==',1),C('weeks 1-4','week','<=',4,1),C('week 13 or later','week','>=',13,1),
 C('division game','div_game','==',1),C('non-division game','div_game','==',0),C('night game','night_game','==',1),C('indoors','indoor','==',1),C('outdoors','indoor','==',0),C('playoffs','playoff','==',1)]

# ---------- markets: real result + no-vig probability for fake seasons ----------
def market(tab, name, price, other, val):   # val>0 win, 0 push, <0 loss
    t = tab.copy(); t['price'] = t[price]; t['val'] = val
    ok = t[price].notna() & t[other].notna() & (t[price]!=0) & (t[other]!=0)
    t = t[ok].reset_index(drop=True); a, b = 1/dec(t[price]), 1/dec(t[other])
    t['pwin'] = a/(a+b); t['hold'] = a+b-1; t['payout'] = dec(t.price)-1
    return name, t[t.val.notna()].reset_index(drop=True), t[t.val.isna()].reset_index(drop=True)
MK = [market(T,'Spread','sp','sp_o',T.margin-T.line)+(TC,), market(T,'Moneyline','ml','ml_o',T.margin)+(TC,),
      market(H,'Over','ov','un',H.total-H.tl)+(HC,), market(H,'Under','un','ov',H.tl-H.total)+(HC,)]
rng = np.random.default_rng(17); NG = len(d)
P = []; base = {}
for name, t, up, cs in MK:
    p = prepare(t, build(t, cs, name)); p.update(name=name, up=up); P.append(p)
    v = t.val.to_numpy(); p['graded'] = v != 0; p['ret'] = np.where(v>0, t.payout, np.where(v<0, -1., 0.))
    base[name] = dict(bets=int(p['graded'].sum()), roi=p['ret'].sum()/p['graded'].sum(), hold=t.hold.mean(), ideas=len(p['ideas']))
real = [funnel(p, p['ret'], p['graded']) for p in P]
R = [sum(len(r[0][k]) for r in real) for k in range(4)]
F = np.zeros((SIMS,4), int)
for s in range(SIMS):
    um, ut = rng.random(NG), rng.random(NG)      # one margin draw and one total draw per game, shared by every bet on it
    for p in P:
        t = p['table']; g = t.g.to_numpy(); q = t.pwin.to_numpy()
        if p['name'] in ('Spread','Moneyline'): h = t.home.to_numpy()==1; w = np.where(h, um[g] < q, um[g] >= 1-q)
        else: w = ut[g] < q if p['name']=='Over' else ut[g] >= 1-q
        ret = np.where(p['graded'], np.where(w, t.payout, -1.), 0.)
        f,_ = funnel(p, ret, p['graded'])
        F[s] += [len(x) for x in f]
print('baseline', json.dumps(base, indent=1)); print('ideas', sum(len(p['ideas']) for p in P)); print('real', R); print('fake mean', F.mean(0), 'fake median', np.median(F,0)); print('share fakes >= real', (F>=R).mean(0))
leads=[]; watch=[]
for p,(f,(n1,p1,n2,p2)) in zip(P, real):
    t=p['table']
    for i in f[3]:
        co=p['ideas'][i]['conds']; m=p['ideas'][i]['mask']&p['graded']; r=p['ret'][m]
        by=pd.Series(r).groupby(t.season[m].values).agg(['sum','count'])
        L_=dict(market=p['name'], rule=[c.label for c in co], defs=[[c.label,c.feat,c.op,float(c.val)] for c in co], n1=int(n1[i]), roi1=float(p1[i]/n1[i]), n2=int(n2[i]), roi2=float(p2[i]/n2[i]),
            w=int((r>0).sum()), l=int((r<0).sum()), t=float(r.mean()/r.std()*len(r)**.5), seasons=[[int(a),round(float(b['sum']),2),int(b['count'])] for a,b in by.iterrows()])
        leads.append(L_); u=p['up']
        if len(u):
            for _,x in u[np.logical_and.reduce([c.mask(u) for c in co])].iterrows():
                g=d.loc[x.g]; watch.append(dict(lead=len(leads)-1, day=g.gameday, game=f'{g.away_team} at {g.home_team}', market=p['name'], team=x.team, line=float(x.line), tl=float(x.tl), price=int(x.price)))
order=sorted(range(len(leads)), key=lambda i:-leads[i]['t']); inv={o:i for i,o in enumerate(order)}
for w in watch: w['lead']=inv[w['lead']]
leads=[leads[i] for i in order]
d['gid']=d.game_id; d['date']=d.gameday; d['home']=d.home_team; d['away']=d.away_team
d['start_utc']=pd.to_datetime(d.gameday+' '+d.gametime.fillna('13:00')).dt.tz_localize('America/New_York').map(lambda x: x.tz_convert('UTC').isoformat())
tracker.log('nfl', leads, {p['name']: p['up'] for p in P}, d)
q=d[d.played&d.season.ge(2006)]
json.dump(dict(base=base, ideas=sum(len(p['ideas']) for p in P), real=R, fake=F.mean(0).tolist(), pge=(F>=R).mean(0).tolist(), hist=np.bincount(F[:,3]).tolist(), sims=SIMS, leads=leads, watch=watch, last=q.gameday.max(), games=int(len(q)), split=SPLIT), open('results.json','w'), indent=1)
for l in leads: print(l['market'],l['rule'],l['n1'],round(l['roi1'],3),l['n2'],round(l['roi2'],3),round(l['t'],2))
print(len(watch),watch[:12])
