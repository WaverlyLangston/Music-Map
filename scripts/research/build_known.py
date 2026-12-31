"""Builds the lookup tables that known.py reads (temp folder). Run once per session and after every pull."""
import tempfile
from pathlib import Path
import pandas as pd
from norm import norm
TODAY=pd.Timestamp.now(tz="America/New_York").strftime("%Y-%m-%d")
R=str(Path(__file__).resolve().parents[2])+'/'
OUT=Path(tempfile.gettempdir())/'musicmap-known'; OUT.mkdir(exist_ok=True)
v=pd.read_parquet(R+'data/dedupe/venues.parquet',columns=['venue_id','name','address','borough','website','status','music_candidate','merged_into','music_evidence_n'])
v=v[v.merged_into.isna()]
c=pd.read_parquet(R+'data/core/venues.parquet')
v=v.merge(c[['venue_id','aliases','website']].rename(columns={'website':'cweb'}),on='venue_id',how='left'); v['core']=v.venue_id.isin(c.venue_id)
p=pd.read_parquet(R+'data/linking/event_points.parquet'); p=p[p.date.astype(str)>=TODAY]
v['mapped']=v.venue_id.map(p.groupby('venue_id').size()).fillna(0).astype(int)
import glob,os
v['reader']=v.venue_id.isin([os.path.basename(f)[:-5] for f in glob.glob(R+'config/venuesites/v_*.yaml')])
v['n']=v.name.map(norm); v['web']=v.cweb.fillna(v.website)
v.drop(columns=['cweb','website','merged_into']).to_pickle(OUT/'venues.pkl')
d=pd.read_parquet(R+'data/eventdisplay/event_display.parquet'); e=pd.read_parquet(R+'data/eventdedupe/events.parquet',columns=['event_id','title','venue_name','headliner']).rename(columns={'venue_name':'vraw'})
d=d.merge(e,on='event_id'); d['on_map']=d.event_id.isin(p.event_id); d['date']=d.date.astype(str).str[:10]; d=d[d.date>=TODAY]
d['vn']=d.venue_name.fillna(d.vraw).map(norm)
d[['event_id','title','name','performers','date','start','venue_name','vraw','vn','borough','sources','n_sources','displayable','not_displayable_reasons','fit_class','fit_category','on_map']].to_pickle(OUT/'events.pkl')
print(len(v),v.core.sum(),v.mapped.gt(0).sum(),len(d))
