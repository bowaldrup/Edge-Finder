"""Turns results.json / results_nba.json into index.html / nba.html."""
import json, os, html, re, datetime as dt
from zoneinfo import ZoneInfo
e=html.escape
def money(x): return f'{x*100:+.1f}%'.replace('-','−')
def build(src, out, sport, unit, old, new, notes, nav):
    low=sport if sport[:3].isupper() else sport[0].lower()+sport[1:]; r=json.load(open(src)); real,fake=r['real'],r['fake']; n=real[3]; lk=round(fake[3]); p=r['pge'][3]
    few='less than 1' if fake[3]<.95 else lk
    if n==0: verdict=f'No {low} angles survived. Luck alone leaves {few}.'; sub='Every idea failed at least one check, so there is nothing here to bet or track.'
    elif p>.2: verdict=f'{n} {low} angle{'' if n==1 else 's'} survived. Luck alone leaves {lk}.'; sub='That is no evidence of an edge. Treat every angle below as something to paper track, not a bet.'
    elif p>.05: verdict=f'{n} {low} angle{'' if n==1 else 's'} survived. Luck alone leaves {lk}.'; sub='Slightly better than luck, but not convincing yet. Keep paper tracking.'
    else: verdict=f'{n} {low} angle{'' if n==1 else 's'} survived, more than luck’s {lk}.'; sub=f'Some may be real, but expect around {lk} of them to be luck. Paper track before betting.'
    mx=max(real[0],fake[0],1)
    st=[('Looked like an edge','Made 5% or more on 150+ bets, '+old),('Won on hidden games','Still made money, '+new),('Survived a nudge','Moved each cutoff up and down'),('Survived losing its best','Best team or player out, best day out')]
    fun=''.join(f'<li><div><b>{a}</b><small>{b}</small></div><div class=bars><p><i style="width:{real[k]/mx*84:.1f}%"></i><b>{real[k]}</b></p><p class=f><i style="width:{fake[k]/mx*84:.1f}%"></i><span>{round(fake[k],1) if fake[k]<3 else round(fake[k])}</span></p></div></li>' for k,(a,b) in enumerate(st))
    h=r['hist']; bw=5 if len(h)>40 else 1; H=[sum(h[i:i+bw]) for i in range(0,len(h),bw)]
    while len(H)>1 and H[-1]<=r['sims']*.002: H[-2]+=H.pop()
    hm=max(H); hist=''.join(f'<i class="{"me" if min(n//bw,len(H)-1)==i else ""}" style="height:{max(v/hm*100,1):.1f}%" title="{i*bw} to {i*bw+bw-1} survivors: {v} runs"></i>' for i,v in enumerate(H))
    more=round(p*100)
    base=''.join(f'<li><b>{money(v["roi"])}</b><span>every {k.lower()}<small>{v["bets"]:,} bets</small></span></li>' for k,v in r['base'].items())
    rows=''
    for i,l in enumerate(r['leads']):
        m=max(abs(s[1]) for s in l['seasons']) or 1
        sp=''.join(f'<i class="{"d" if s[1]<0 else ""}" style="--h:{abs(s[1])/m*50:.0f}%" title="{s[0]}: {s[1]:+.1f} units on {s[2]} bets"></i>' for s in l['seasons'])
        rows+=f'<li data-m="{l["market"]}"><div><b>{e(l["market"])}: {e(", ".join(l["rule"]))}</b><small>{l["w"]}–{l["l"]} overall</small></div><p><b>{money(l["roi1"])}</b><small>{l["n1"]} bets, searched</small></p><p><b>{money(l["roi2"])}</b><small>{l["n2"]} bets, hidden</small></p><div class=sp aria-hidden=true>{sp}</div></li>'
    mk=[m for m in r['base'] if any(l['market']==m for l in r['leads'])]
    btn=''.join(f'<button id="f{i}" data-f="{m}" aria-pressed="{"true" if i==0 else "false"}">{m}</button>' for i,m in enumerate(['All']+mk))
    w=''
    if r['watch']:
        by={}
        for x in r['watch']: by.setdefault((x['day'],x['game']),[]).append(x)
        for (d,g),xs in sorted(by.items()):
            t=[]
            for x in xs:
                pr=f'{x["price"]:+d}'.replace('-','−'); ln=-x['line']
                t.append((f'{x["market"]} {x["tl"]:g}' if x['market'] in('Over','Under') else f'{x["team"]} '+('to win' if x['market'] in('Moneyline','To win') else f'{ln:+g}'.replace('-','−')))+f' ({pr})')
            sides={x['market'] for x in xs}; cl={'Over','Under'}<=sides or any(len({x['team'] for x in xs if x['market']==q})>1 for q in sides-{'Over','Under','Draw'})
            w+=f'<li><b>{e(g)}</b><small>{d}</small><span>{e(", ".join(t))}</span>{"<em>Angles disagree</em>" if cl else ""}</li>'
        w=f'<section class=wk><div class=in><h2>Upcoming games that match</h2><p>For paper tracking only. Lines are as of the last data pull; some games may have started. Where angles land on opposite sides of the same game, that is what noise looks like.</p><ul>{w}</ul></div></section>'
    doc=f'''<!DOCTYPE html><html lang=en><head><meta charset=utf-8><meta name=viewport content="width=device-width,initial-scale=1"><title>{sport} edge finder</title>
<meta name="claude:search" content="Backtest report for {sport} betting angles. Shows how many ideas survive each check compared with fake seasons where no edge exists, then lists every surviving angle with its return on searched and hidden games. Sky blue, white and orange sports report look.">
<link rel=stylesheet href="https://fonts.googleapis.com/css2?family=Inter:wght@400;600&family=Outfit:wght@600&display=swap">
<style>:root{{color-scheme:light dark;--bg:light-dark(#fff,#0b1726);--ink:light-dark(#10223a,#eaf3fb);--mut:light-dark(#4c5d73,#a3b6ca);--sky:light-dark(#4fb3e8,#12507a);--soft:light-dark(#e3f3fc,#12253a);--or:#ff7a1a;--ln:light-dark(#d3dfe9,#24394f)}}
:root[data-theme=light]{{color-scheme:light}}:root[data-theme=dark]{{color-scheme:dark}}*{{box-sizing:border-box;min-width:0}}
body{{margin:0;background:var(--bg);color:var(--ink);font:16px/1.5 Inter,system-ui,sans-serif;overflow-x:clip}}h1,h2{{font-family:Outfit,system-ui,sans-serif;font-weight:600;line-height:1.08;margin:0;text-wrap:balance}}h1{{font-size:clamp(32px,6vw,52px);max-width:17ch}}h2{{font-size:28px}}
.in{{max-width:1080px;margin:auto;padding:40px 20px}}ul{{list-style:none;margin:0;padding:0}}small{{display:block;font-size:13px;color:var(--mut)}}p{{max-width:66ch}}a{{color:inherit}}</style></head><body>
<style>.top{{background:var(--sky)}}.top .in{{padding-bottom:32px}}.top p{{font-size:18px;margin:14px 0 0}}nav{{display:flex;flex-wrap:wrap;gap:4px 20px;margin:-14px 0 20px}}nav a{{padding:11px 0;font-weight:600;text-decoration:none}}nav [aria-current]{{border-bottom:3px solid var(--ink)}}.fn{{background:var(--bg);border-radius:14px;padding:8px 18px;margin-top:26px}}.key{{display:flex;gap:18px;flex-wrap:wrap;font-size:14px;padding:10px 0}}.key i{{display:inline-block;width:12px;height:12px;margin-right:6px;background:var(--or)}}.key span+span i{{background:var(--mut)}}
.fn li{{display:grid;grid-template-columns:minmax(0,1fr) minmax(0,1.6fr);gap:14px;padding:12px 0;border-top:1px solid var(--ln);align-items:center}}.bars p{{display:flex;align-items:center;gap:8px;margin:0;font-size:16px;line-height:1.35}}.bars i{{height:16px;background:var(--or);flex:none}}.bars .f i{{background:var(--mut)}}@media(max-width:480px){{.fn li{{grid-template-columns:minmax(0,1fr);gap:6px}}}}</style>
<header class=top><div class=in>{nav}<h1>{verdict}</h1><p>{sub}</p><div class=fn><div class=key><span><i></i>Real games</span><span><i></i>Fake seasons with no edge, average of {r["sims"]:,}</span></div><ul>{fun}</ul></div><p>{r["ideas"]:,} ideas tested on {r["games"]:,} games, through {r["last"]}.</p></div></header>
<style>.two{{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(100%,320px),1fr));gap:40px}}.hi{{display:flex;align-items:flex-end;gap:2px;height:170px;margin-top:20px;border-bottom:1px solid var(--mut)}}.hi i{{flex:1;background:var(--sky)}}.hi .me{{background:var(--or)}}.ax{{display:flex;justify-content:space-between;font-size:13px;color:var(--mut)}}.bs li{{display:flex;gap:16px;align-items:center;padding:10px 0;border-top:1px solid var(--ln)}}.bs{{margin-top:20px}}.bs>li>b{{font:600 26px Outfit,sans-serif;width:96px;flex:none}}</style>
<section><div class="in two"><div><h2>{more} in 100 luck-only histories did at least as well</h2><p>Each bar counts fake histories by how many angles survived. The orange bar is where the real one landed.</p><div class=hi>{hist}</div><div class=ax><span>0 survivors</span><span>{(len(H)-1)*bw}+</span></div></div>
<div><h2>What you pay with no angle at all</h2><p>Return from betting every game blindly at the listed prices. An angle has to climb out of this first.</p><ul class=bs>{base}</ul></div></div></section>
<style>.ld{{background:var(--soft)}}.fl{{display:flex;flex-wrap:wrap;gap:8px;margin:18px 0}}button{{font:600 16px Inter,sans-serif;min-height:44px;padding:0 16px;border:1px solid var(--mut);border-radius:22px;background:none;color:inherit;cursor:pointer}}button[aria-pressed=true]{{background:var(--ink);color:var(--bg)}}button:focus-visible{{outline:3px solid var(--or);outline-offset:2px}}
.ls li{{display:grid;grid-template-columns:minmax(0,1fr) 130px 130px 150px;gap:16px;padding:14px 0;border-top:1px solid var(--ln);align-items:center}}.ls li[hidden]{{display:none}}.ls p{{margin:0}}.ls p b{{font:600 20px Outfit,sans-serif}}.sp{{display:flex;height:46px;gap:2px;background:linear-gradient(var(--mut),var(--mut)) 0 50%/100% 1px no-repeat}}.sp i{{flex:1;height:var(--h);background:var(--sky);align-self:flex-start;margin-top:calc(23px - var(--h)*.46)}}.sp i{{height:calc(var(--h)*1);position:relative}}.sp i.d{{background:var(--or)}}@media(max-width:760px){{.ls li{{grid-template-columns:1fr 1fr;gap:8px 16px}}.ls li>div{{grid-column:1/-1}}}}</style>
<section class=ld><div class=in><h2>{f'The {n} left standing' if n else 'None left standing'}</h2><p>{f'Strongest overall record first. Small bars are units won or lost each {unit}: blue up, orange down.' if n else 'New angles can still show up as more games come in.'}</p>{f'<div class=fl>{btn}</div><ul class=ls>{rows}</ul>' if n else ''}</div></section>
<style>.wk li{{display:grid;grid-template-columns:minmax(0,170px) minmax(0,1fr) auto;gap:2px 20px;padding:12px 0;border-top:1px solid var(--ln)}}.wk li small{{grid-row:2}}.wk li span{{grid-row:1/3;grid-column:2}}.wk em{{font-style:normal;font-weight:600;border-bottom:3px solid var(--or);align-self:start}}@media(max-width:560px){{.wk li{{grid-template-columns:1fr}}.wk li>*{{grid-column:1!important;grid-row:auto!important}}.wk em{{justify-self:start}}}}</style>{w}
<section><div class=in><h2>How it was tested</h2>{notes}</div></section>
<script>{{const b=[...document.querySelectorAll('[data-f]')],l=[...document.querySelectorAll('[data-m]')];b.forEach(x=>x.addEventListener('click',()=>{{b.forEach(y=>y.setAttribute('aria-pressed',y===x));l.forEach(i=>i.hidden=x.dataset.f!=='All'&&i.dataset.m!==x.dataset.f)}}))}}</script></body></html>'''
    # signed bars: up from the middle line, down from the middle line
    doc=doc.replace('align-self:flex-start;margin-top:calc(23px - var(--h)*.46)}.sp i{height:calc(var(--h)*1);position:relative}.sp i.d{','position:relative;top:calc(50% - var(--h))}.sp i.d{top:50%;')
    open(out,'w',encoding='utf8').write(doc)
PROPS='<p>Prices are Kalshi’s last two-sided quote before tip, plus an estimated fee. Stats are ESPN box scores. Averages use earlier games only.</p><p>In a fake season each prop is decided by chance at its own fair price, then goes through the same search and checks. A player’s props on one night are assumed to share some luck.</p>'
NFL='<p>Odds, scores and starters come from nflverse, 2006 on. Every bet is graded at its listed price, never an assumed −110. If your book charges more than these prices, your results would be worse.</p><p>Team form uses only earlier games from the same season. Games from 2020 on were hidden from the search. Weather is left out because the file holds game-time readings, not the forecast you would have had. The starting quarterback is treated as known before kickoff.</p><p>In a fake season each game is decided by chance at its own no-vig price, then goes through the same search and the same checks.</p><p>Not tested: whether the price moves your way after you bet, and whether each angle has a sensible reason. Those need live tracking and your judgment.</p>'
ESPN="""<p>Scores and odds come from ESPN’s public feed, {first} on, one book per game: whichever has the most bet types priced, with DraftKings and ESPN BET first in ties. ESPN doesn’t say exactly when each price was recorded, so treat them as near-closing. Every bet is graded at its listed price, never an assumed −110.</p><p>Team form uses only earlier games from the same season. Games from {split} on were hidden from the search. Every cutoff was set from the searched games alone.</p><p>In a fake season each game is decided by chance at its own no-vig price, then goes through the same search and the same checks.</p><p>{gap} Also not tested: whether the price moves your way after you bet, and whether each angle has a sensible reason.</p>"""
SOC="""<p>Eight leagues (England’s top two, Spain, Germany, Italy, France, Netherlands, Portugal) from football-data.co.uk, graded at Bet365 closing odds, {first} on. Totals are over or under 2.5 goals.</p><p>Team form uses only earlier league games from the same season; cup games aren’t in the file. Games from {split} on were hidden from the search. Every cutoff was set from the searched games alone.</p><p>In a fake season each match is decided by chance at its own no-vig price, then goes through the same search and the same checks.</p><p>Not tested: lineups, injuries, whether the price moves your way after you bet, and whether each angle has a sensible reason.</p>"""
GAP=dict(mlb='Many 2023 run lines were listed on the wrong side and were corrected using the prices. Not included: starting pitchers, the park and the weather, which matter a lot in baseball.', nhl='Not included: the starting goalie, which matters a lot in hockey.', nba='Not included: injuries and lineups.', cfb='Not included: injuries and starting quarterbacks.', cbb='Not included: injuries and lineups.')
PAGES=[('NFL','results.json','index.html'),('NBA','results_nbagames.json','nba-games.html'),('NBA props','results_nba.json','nba.html'),('NHL','results_nhl.json','nhl.html'),('MLB','results_mlb.json','mlb.html'),('College football','results_cfb.json','cfb.html'),('College basketball','results_cbb.json','cbb.html'),('Soccer','results_soccer.json','soccer.html')]

NAMES=dict(nfl='NFL',nba='NBA',nhl='NHL',mlb='MLB',cfb='College football',cbb='College basketball',soccer='Soccer')
def us(o): b=o-1; return (f'+{b*100:.0f}' if b>=1 else f'−{100/b:.0f}')
def un(x): return f'{x:+.1f}'.replace('-','−') if abs(x)>=.05 else '0.0'
def pick(r):
    if r.market in('Over','Under'): t=f'{r.market} {r.line:g}'
    elif r.market=='Draw': t='Draw'
    else: t=short(r.side)+(' to win' if r.market in('Moneyline','To win') else ' '+(f'{-r.line:+g}'.replace('-','−') if r.line else 'pick’em'))
    return f'{t} ({us(r.odds)})'
def short(t): return re.sub(r'^(E0|E1|SP1|D1|I1|F1|N1|P1) ','',str(t))
def track_page(nav):
    import tracker as tk, pandas as pd
    A=tk.angles(); P=tk.picks(); flat=[a for v in A.values() for a in v]; since=min((a['since'] for a in flat),default='')
    U=P.drop_duplicates(['game_id','side','market','line','odds']) if len(P) else P      # one bet even when several angles land on it
    s=tk.summary(U) if len(U) else dict(n=0,w=0,l=0,u=0,ex=0,sd=0,z=0,open=0,beat=0,cl=0); D=dt.date.fromisoformat(since) if since else dt.date.today()
    if s['n']<100: h1=f'{len(flat)} angles on trial since {D:%B} {D.day}'; sub=f'{s["n"]} picks graded, {s["open"]} waiting on results. Nothing here means much before about 100 graded picks.'
    elif s['z']>2: h1=f'{un(s["u"])} units, ahead of luck'; sub='Better than luck would usually do. Look for the angles below that also beat the closing price.'
    elif s['z']<-2: h1=f'{un(s["u"])} units, worse than luck'; sub='These angles are losing by more than the book’s cut explains.'
    else: h1=f'{un(s["u"])} units, about what luck gives'; sub=f'Luck alone would land between {un(s["ex"]-2*s["sd"])} and {un(s["ex"]+2*s["sd"])} units on these picks.'
    lo,hi=s['ex']-2*s['sd'],s['ex']+2*s['sd']; cards=[('Record',f'{s["w"]}–{s["l"]}','wins and losses, one unit each'),('Units',un(s['u']),f'luck range {un(lo)} to {un(hi)}' if s['n'] else 'nothing graded yet'),('Beat the close',f'{s["beat"]/s["cl"]*100:.0f}%' if s['cl'] else '–',f'of {s["cl"]} picks where the price moved')]
    op=P[P.status=='open'].copy() if len(P) else P; ol=''
    if len(op):
        op['p']=op.apply(pick,axis=1); op=op.sort_values('start')
        for (sp,gid),q in op.groupby(['sport','game_id'],sort=False):
            r=q.iloc[0]; t=dt.datetime.fromisoformat(r.start).astimezone(ZoneInfo('America/Chicago')); c=q.groupby('p',sort=False).size(); sd=set(q.market); clash={'Over','Under'}<=sd or any(q[q.market==m].side.nunique()>1 for m in sd-{'Over','Under','Draw'})
            ol+=f'<li><b>{e(short(r.away))} at {e(short(r.home))}</b><small>{NAMES[sp]}, {t:%a} {t.strftime("%I:%M %p").lstrip("0")} Central</small><span>{e(", ".join(x+(f" on {n} angles" if n>1 else "") for x,n in c.items()))}</span>{"<em>Angles disagree</em>" if clash else ""}</li>'
    rows=''; sm=[(sp,a,tk.summary(P[P.angle==a['id']]) if len(P) else None) for sp,v in A.items() for a in v]; sm.sort(key=lambda x:(-(x[2]['n'] if x[2] else 0),-(x[2]['u'] if x[2] else 0)))
    for sp,a,q in sm:
        n=q['n'] if q else 0; v='No results yet' if n==0 else f'Too early ({n} of 50)' if n<50 else 'Ahead of luck' if q['z']>2 else 'Worse than luck' if q['z']<-2 else 'Within luck'
        cl=f'Beat the close {q["beat"]} of {q["cl"]}' if q and q['cl'] else (f'{q["open"]} open' if q and q['open'] else 'Waiting for a match')
        rows+=f'<li data-m="{NAMES[sp]}"><div><b>{e(a["market"])}: {e(", ".join(a["rule"]))}</b><small>{NAMES[sp]}, tracked since {a["since"]}</small></div><p><b>{f"{q['w']}–{q['l']}" if n else "–"}</b><small>{un(q["u"])+" units" if n else "record"}</small></p><p><b class=v>{v}</b><small>{cl}</small></p></li>'
    dn=U[U.status.isin(['won','lost','push','void'])].sort_values('start',ascending=False).head(40) if len(U) else U
    rec=''.join(f'<li><b>{e(short(r.away))} at {e(short(r.home))}</b><small>{NAMES[r.sport]}, {r.date}</small><span>{e(pick(r))}</span><em class="{r.status}">{r.status.capitalize()} {un(r.profit) if r.status in("won","lost") else ""}</em></li>' for r in dn.itertuples())
    sps=[NAMES[k] for k,v in A.items() if v]; btn=''.join(f'<button id="t{i}" data-f="{m}" aria-pressed="{"true" if i==0 else "false"}">{m}</button>' for i,m in enumerate(['All']+sps))
    none=[NAMES[k] for k,v in A.items() if not v]; base=open_css()
    doc=f"""<!DOCTYPE html><html lang=en><head><meta charset=utf-8><meta name=viewport content="width=device-width,initial-scale=1"><title>Edge finder tracker</title>
<meta name="claude:search" content="Forward test of betting angles. Logs each matching pick before the game, grades it afterward, and compares the record with what luck would give. Sky blue, white and orange sports report look.">
{base}<style>.st{{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:4px 20px;background:var(--bg);border-radius:14px;padding:18px;margin-top:26px}}.st b{{display:block;font:600 clamp(20px,5.6vw,40px)/1.1 Outfit,sans-serif;white-space:nowrap}}.st div>span{{font-size:14px;font-weight:600}}@media(max-width:480px){{.st{{gap:10px;padding:16px 14px}}}}
.g li{{display:grid;grid-template-columns:minmax(0,260px) minmax(0,1fr) auto;gap:2px 20px;padding:12px 0;border-top:1px solid var(--ln)}}.g li small{{grid-row:2}}.g li span{{grid-row:1/3;grid-column:2}}.g em{{font-style:normal;font-weight:600;align-self:start}}.op em,.g .won{{border-bottom:3px solid var(--or)}}@media(max-width:620px){{.g li{{grid-template-columns:minmax(0,1fr)}}.g li>*{{grid-column:1!important;grid-row:auto!important}}.g em{{justify-self:start}}}}
.ld{{background:var(--soft)}}.fl{{display:flex;flex-wrap:wrap;gap:8px;margin:18px 0}}button{{font:600 16px Inter,sans-serif;min-height:44px;padding:0 16px;border:1px solid var(--mut);border-radius:22px;background:none;color:inherit;cursor:pointer}}button[aria-pressed=true]{{background:var(--ink);color:var(--bg)}}button:focus-visible{{outline:3px solid var(--or);outline-offset:2px}}
.ls li{{display:grid;grid-template-columns:minmax(0,1fr) 130px 210px;gap:16px;padding:14px 0;border-top:1px solid var(--ln);align-items:center}}.ls li[hidden]{{display:none}}.ls p{{margin:0}}.ls p b{{font:600 20px Outfit,sans-serif}}.ls p b.v{{font-size:17px}}@media(max-width:760px){{.ls li{{grid-template-columns:1fr 1.5fr;gap:8px 16px}}.ls li>div{{grid-column:1/-1}}}}</style></head><body>
<header class=top><div class=in>{nav}<h1>{h1}</h1><p>{sub}</p><div class=st>{"".join(f"<div><span>{a}</span><b>{b}</b><small>{c}</small></div>" for a,b,c in cards)}</div></div></header>
<section class=op><div class=in><h2>Open picks</h2><p>Logged automatically before the game, at the price listed then. For paper tracking, not advice to bet.</p><ul class=g>{ol or "<li><span style='grid-column:1/-1'>No picks waiting right now.</span></li>"}</ul></div></section>
<section class=ld><div class=in><h2>Every angle on trial</h2><p>{len(flat)} angles, so expect about one to look ahead of luck by accident.{" None survived for "+" or ".join(none)+", so nothing is tracked there." if none else ""}</p><div class=fl>{btn}</div><ul class=ls>{rows}</ul></div></section>
<section><div class=in><h2>Latest results</h2><ul class=g>{rec or "<li><span style='grid-column:1/-1'>The first results show up after the next daily run.</span></li>"}</ul></div></section>
<section class=ld><div class=in><h2>How the tracker works</h2><p>The angles were locked on day one and never change, even when the daily backtest finds different ones. Picks can’t be added or removed after a game starts.</p><p>Each pick is one unit. When several angles land on the same bet, the totals up top count it once. The luck range is what those exact prices would return if every bet were decided at the no-vig odds, covering about 95 in 100 outcomes.</p><p>Beat the close means the line or price got worse after the pick was logged. If an angle keeps doing that, it may be seeing something early. Picks only count when the same book has both prices.</p></div></section>
<script>{{const b=[...document.querySelectorAll('[data-f]')],l=[...document.querySelectorAll('[data-m]')];b.forEach(x=>x.addEventListener('click',()=>{{b.forEach(y=>y.setAttribute('aria-pressed',y===x));l.forEach(i=>i.hidden=x.dataset.f!=='All'&&i.dataset.m!==x.dataset.f)}}))}}</script></body></html>"""
    open('tracker.html','w',encoding='utf8').write(doc)
def open_css():
    """Shared look, lifted from build() so both kinds of page stay in step."""
    s=open(__file__,encoding='utf8').read(); a=s.index('<link rel=stylesheet'); b=s.index('</style></head><body>',a); t=s.index('.top{{background',b); u=s.index('.fn{{background',t); return (s[a:b]+s[t:u]).replace('{{','{').replace('}}','}')+'</style>'
live=[p for p in PAGES if os.path.exists(p[1])]
tabs=([('Tracker','tracker.html')] if os.path.exists('data/angles.json') else [])+[(n,o) for n,_,o in live]
def navbar(out): return '<nav aria-label="Pages">'+''.join(f'<a href="{o}"{" aria-current=page" if o==out else ""}>{n}</a>' for n,o in tabs)+'</nav>' if len(tabs)>1 else ''
if os.path.exists('data/angles.json'): track_page(navbar('tracker.html'))
for name,src,out in live:
    nav=navbar(out)
    r=json.load(open(src))
    if name=='NFL': build(src,out,name,'season','2006–2019','2020 to now',NFL,nav)
    elif name=='NBA props': build(src,out,'NBA prop','month','first two thirds of the season','last third',PROPS,nav)
    else: build(src,out,name,'quarter',f'{r["first"][:7]} to {r["split"][:7]}',f'{r["split"][:7]} to now',(SOC if name=='Soccer' else ESPN).format(first=r['first'],split=r['split'],gap=GAP.get(src[8:11],'')),nav)
