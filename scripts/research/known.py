#!/usr/bin/env python3
"""Usage: known.py venue "Name|address(optional)" ["Name2|addr2" ...]   -> what we already hold for each venue
          known.py events "venue name" [YYYY-MM-DD]                    -> upcoming shows we already collected there
          known.py file rows.csv                                       -> csv with venue,date,title: overlap stats
Statuses: MAPPED(n shows on live map) > CORE(confident venue, no shows mapped) > DATASET(we hold the place, not confident/not used) > ABSENT.
'collected' = upcoming listings we collected with that venue name, whether or not on the map."""
import sys,re,pandas as pd
from rapidfuzz import process,fuzz
from norm import norm
import tempfile,json
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2]; T=Path(tempfile.gettempdir())/'musicmap-known'
WIN=json.load(open(ROOT/'config/window.json')); TODAY=pd.Timestamp.now(tz='America/New_York').strftime('%Y-%m-%d')
V=pd.read_pickle(T/'venues.pkl'); E=pd.read_pickle(T/'events.pkl')
def num(a):
    m=re.match(r'\s*(\d+[-\d]*)',str(a or '')); return m.group(1).replace('-','') if m else None
def look(q):
    nm,_,ad=q.partition('|'); n=norm(nm); hits=process.extract(n,V.n,scorer=fuzz.ratio,limit=12,score_cutoff=86)
    x=V.loc[[h[2] for h in hits]].copy(); x['s']=[h[1] for h in hits]
    if len(n)>=6:
        y=V[V.n.str.contains(r'\b'+re.escape(n)+r'\b')&(V.core|V.music_candidate)].head(10).copy(); y['s']=84; x=pd.concat([x,y]).drop_duplicates('venue_id')
    if num(ad):
        z=V[(V.address.fillna('').map(lambda a:num(a)==num(ad)))&(V.address.fillna('').str.lower().str.contains(re.escape(' '.join(ad.lower().split()[1:2]) or '~')))&(V.core|V.music_candidate)].head(6).copy(); z['s']=80; x=pd.concat([x,z]).drop_duplicates('venue_id')
        if not x.empty: x['s']+=x.address.map(lambda a:12 if num(a)==num(ad) else 0)
    x['r']=x.s+x.mapped.gt(0)*15+x.core*8+x.music_candidate.fillna(False).astype(bool)*3; x=x.sort_values('r',ascending=False).head(3)
    evs=E[(E.vn==n)|(E.vn.map(lambda t:len(n)>5 and n in t))]
    st='ABSENT' if x.empty else ('MAPPED(%d)'%x.iloc[0].mapped if x.iloc[0].mapped else 'CORE' if x.iloc[0].core else 'DATASET(status=%s,music=%s)'%(x.iloc[0].status,x.iloc[0].music_candidate))
    print(f"{nm.strip()} => {st}; collected={len(evs)} on_map={int(evs.on_map.sum())}")
    for _,r in x.iterrows(): print(f"    {r.venue_id} {r['name']} | {r.address} | {r.borough} | core={r.core} mapped={r.mapped} reader={r.reader} web={r.web}")
if len(sys.argv)<3: print(__doc__); sys.exit()
m=sys.argv[1]
if m=='venue': [look(q) for q in sys.argv[2:]]
elif m=='events':
    n=norm(sys.argv[2]); x=E[E.vn.map(lambda t:n in t or fuzz.ratio(n,t)>=88)]
    if len(sys.argv)>3: x=x[x.date==sys.argv[3]]
    for _,r in x.sort_values('date').iterrows(): print(r.date,r.start,'|',r.title,'|',r.venue_name or r.vraw,'|',r.sources,'| on_map' if r.on_map else '| HELD '+str(r.not_displayable_reasons))
elif m=='file':
    f=pd.read_csv(sys.argv[2],dtype=str).dropna(subset=['date']); f['date']=f.date.str[:10]; f=f[(f.date>=max(TODAY,WIN['start']))&(f.date<=WIN['end'])]
    res=[]
    for _,r in f.iterrows():
        c=E[E.date==r.date]; vn=norm(r.venue); t=norm(r.title)
        c=c.assign(vs=c.vn.map(lambda z:max(fuzz.ratio(vn,z),fuzz.token_set_ratio(vn,z)-5 if min(len(vn),len(z))>5 else 0)),ts=[max(fuzz.token_set_ratio(t,norm(a)),fuzz.token_set_ratio(t,norm(b))) for a,b in zip(c.title,c.performers)])
        h=c[((c.vs>=85)&(c.ts>=60))|((c.ts>=92)&(c.vs>=60))]
        res.append('new' if h.empty else 'on_map' if h.on_map.any() else 'held')
    f['overlap']=res; print('in window',len(f)); print(f.overlap.value_counts().to_string()); 
    print('venues in sample',f.venue.nunique(),'| new-event venues:',f[f.overlap=='new'].venue.value_counts().head(40).to_dict())
    print('nights:',f.date.nunique()); f.to_csv(sys.argv[2].replace('.csv','_overlap.csv'),index=False)
