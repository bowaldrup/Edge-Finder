"""Forward test. Locks the surviving angles once, then logs each matching pick before the game and grades it after.
data/angles.json  the locked angles (delete it, and data/picks.csv, to start over)
data/picks.csv    every pick, never edited after logging except to fill in the result and closing price"""
import json, os, csv, datetime as dt
from zoneinfo import ZoneInfo
import numpy as np, pandas as pd
from engine import Cond, dec
AF, PF = 'data/angles.json', 'data/picks.csv'
COLS = ['angle','sport','game_id','date','start','game','home','away','market','side','line','odds','fair','book','logged','status','profit','close_line','close_odds','beat']
now = lambda: dt.datetime.now(dt.timezone.utc)
def angles(): return json.load(open(AF)) if os.path.exists(AF) else {}
def picks(): return pd.read_csv(PF, dtype=dict(game_id=str, status=str, book=str), keep_default_na=True) if os.path.exists(PF) else pd.DataFrame(columns=COLS)
def save(p): p.reindex(columns=COLS).to_csv(PF, index=False)

def lock(sport, leads):
    a = angles()
    if sport in a: return a[sport]
    day = now().astimezone(ZoneInfo('America/Chicago')).date().isoformat()
    a[sport] = [dict(id=f'{sport}-{i+1}', market=l['market'], rule=l['rule'], defs=l['defs'], since=day, back=l['roi2']) for i, l in enumerate(leads)]
    json.dump(a, open(AF,'w'), indent=1); print('locked', len(leads), sport, 'angles'); return a[sport]

def log(sport, leads, ups, d, at=None, ahead=0):
    """ups: {market: table of games not yet played}. Only games starting later than now, and only once the
    teams' previous games are in the data (today's games; soccer may look a day ahead)."""
    at = at or now(); today = at.astimezone(ZoneInfo('America/New_York')).date(); P = picks(); have = set(zip(P.angle, P.game_id, P.side)); new = []
    for a in lock(sport, leads):
        u = ups.get(a['market'])
        if u is None or not len(u): continue
        m = np.logical_and.reduce([Cond(l, f, o, v).mask(u) for l, f, o, v in a['defs']])
        for _, x in u[m].iterrows():
            g = d.loc[x.g]
            try: st = dt.datetime.fromisoformat(str(g.start_utc).replace('Z','+00:00'))
            except ValueError: continue
            if st <= at or not 0 <= (st.astimezone(ZoneInfo('America/New_York')).date()-today).days <= ahead: continue
            side = a['market'] if a['market'] in ('Over','Under','Draw') else x.team; k = (a['id'], str(g.gid), side)
            if k in have: continue
            have.add(k); ln = x.tl if a['market'] in ('Over','Under') else x.line if a['market'] not in ('Moneyline','To win','Draw') else np.nan
            new.append(dict(angle=a['id'], sport=sport, game_id=str(g.gid), date=g['date'], start=st.isoformat(), game=f'{g.away} at {g.home}', home=g.home, away=g.away, market=a['market'], side=side, line=ln,
                odds=round(x.payout+1,4), fair=round(x.pwin,4), book=g.get('book'), logged=at.isoformat(timespec='minutes'), status='open'))
    if new: save(pd.concat([P, pd.DataFrame(new)]) if len(P) else pd.DataFrame(new))
    print(sport, 'tracker: logged', len(new), 'picks')

def settle(r, g):
    """Result, closing line and price for pick r from finished game g (odds columns decimal, line = home favored by)."""
    home = r.side == r.home; k = 1 if home else -1; mg = k*(g.hs-g['as']); tot = g.hs+g['as']; cl = np.nan
    if r.market in ('Over','Under'): v = (tot-r.line)*(1 if r.market=='Over' else -1); cl, co = g.tl, g.ov if r.market=='Over' else g.un
    elif r.market == 'Draw': v = 1 if mg == 0 else -1; co = g.o_d
    elif r.market == 'To win': v = 1 if mg > 0 else -1; co = g.o_h if home else g.o_a
    elif r.market == 'Moneyline': v = mg; co = g.h_ml if home else g.a_ml
    else: v = mg-r.line; cl, co = k*g.line, g.h_sp if home else g.a_sp
    st = 'won' if v > 0 else 'lost' if v < 0 else 'push'; pr = r.odds-1 if v > 0 else -1. if v < 0 else 0.
    beat = np.nan; same = r.sport in ('nfl','soccer') or str(g.get('book')) == str(r.book)
    if same and np.isfinite(co):
        d = 0. if np.isnan(r.line) or not np.isfinite(cl) else (cl-r.line)*(-1 if r.market == 'Under' else 1)   # a better number than the close beats any price
        beat = float(np.sign(d)) if abs(d) > 1e-9 else float(np.sign(round(r.odds-co, 3)))
    return st, round(pr, 4), cl, co, beat

def results(sport):
    """Finished games in one shape: gid, date, home, away, hs, as, line, tl and decimal odds."""
    if sport == 'nfl':
        g = pd.read_csv('data/games.csv', low_memory=False); g = g.rename(columns=dict(game_id='gid', gameday='date', home_team='home', away_team='away', home_score='hs', away_score='as', spread_line='line', home_spread_odds='h_sp', away_spread_odds='a_sp', home_moneyline='h_ml', away_moneyline='a_ml', total_line='tl', over_odds='ov', under_odds='un'))
        g = g.loc[:, ~g.columns.duplicated()]
    else: g = pd.read_csv(f'data/{sport}.csv', low_memory=False)
    for c in ('hs','as','line','tl','h_sp','a_sp','h_ml','a_ml','ov','un','o_h','o_d','o_a'):
        if c in g: g[c] = pd.to_numeric(g[c], errors='coerce')
    if sport == 'soccer': g['gid'] = g.home+'|'+g.away+'|'+g.season.astype(str); g['tl'] = 2.5
    else:
        if 'gid' not in g: g['gid'] = g.id.astype(str)
        for c in ('h_sp','a_sp','h_ml','a_ml','ov','un'): g[c] = dec(g[c])
        if sport == 'mlb' or sport == 'nhl':
            x, y, a, b = 1/g.h_sp, 1/g.a_sp, 1/g.h_ml, 1/g.a_ml; q = a/(a+b)-x/(x+y); g.loc[g.line.abs().eq(1.5) & q.abs().gt(.02) & (np.sign(q) != np.sign(g.line)), 'line'] *= -1
    return g[g.hs.notna()].drop_duplicates('gid', keep='last').set_index('gid')

def grade():
    P = picks()
    if not len(P): print('tracker: no picks yet'); return
    for c in ('status','market','side'): P[c] = P[c].astype(object)
    n = 0
    for s, q in P[P.status == 'open'].groupby('sport'):
        try: G = results(s)
        except FileNotFoundError: continue
        for i, r in q.iterrows():
            if r.game_id in G.index: P.loc[i, ['status','profit','close_line','close_odds','beat']] = settle(r, G.loc[r.game_id]); n += 1
            elif now()-dt.datetime.fromisoformat(r.start) > dt.timedelta(days=10): P.loc[i, ['status','profit']] = 'void', 0.
    save(P); print('tracker: graded', n, '| open', int((P.status=='open').sum()))
def summary(q):
    """Record of graded picks, plus what fair-odds luck would give on the same bets."""
    z = q[q.status.isin(['won','lost'])]; b = z.odds-1
    ex = float((z.fair*b-(1-z.fair)).sum()); sd = float(np.sqrt((z.fair*(1-z.fair)*z.odds**2).sum())); c = q.beat.dropna(); c = c[c != 0]
    return dict(n=len(z), w=int((z.status=='won').sum()), l=int((z.status=='lost').sum()), u=float(z.profit.sum()), ex=ex, sd=sd, z=(float(z.profit.sum())-ex)/sd if sd else 0., open=int((q.status=='open').sum()), beat=int((c>0).sum()), cl=len(c))
if __name__ == '__main__': grade()
