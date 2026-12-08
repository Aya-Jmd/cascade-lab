"""Public Gamma availability preview only; not a SandBase capture or a forecast."""
import json
from pathlib import Path
import sys
from datetime import timezone
from urllib.parse import urlencode

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from cascade.market import get_json,GAMMA
from cascade.prediction_batch import date_window,select_markets

day=sys.argv[1]
start,end=date_window(day)
raw=[];complete=False
for offset in range(0,1000,100):
    parameters={'limit':100,'offset':offset,'active':'true','closed':'false',
                'end_date_min':start.astimezone(timezone.utc).isoformat(),'end_date_max':end.astimezone(timezone.utc).isoformat(),'order':'liquidity','ascending':'false'}
    page=get_json(GAMMA+'/markets?'+urlencode(parameters))
    if not isinstance(page,list):raise ValueError('Market listing is not a list')
    raw.extend(page)
    chosen,report=select_markets(raw,day)
    from cascade.prediction_batch import event_family
    if len(page)<100:complete=True;break
    if len({event_family(m) for m in chosen})>=20:break
chosen,report=select_markets(raw,day)
report['listing_complete']=complete
if not complete and len(chosen)<20:raise ValueError('Incomplete listing at ten-page cap')
directory=ROOT/'output'/('availability-'+day);directory.mkdir(parents=True,exist_ok=True)
(directory/'raw.json').write_text(json.dumps(raw,ensure_ascii=False),encoding='utf-8')
(directory/'preview.json').write_text(json.dumps({'source':'Direct public Gamma preview, not SandBase','report':report,'markets':chosen},ensure_ascii=False,indent=2),encoding='utf-8')
print(json.dumps({'source':'Direct public Gamma preview; no forecasts','report':report,'markets':[{'slug':m['slug'],'question':m['question'],'endDate':m['endDate']} for m in chosen]},ensure_ascii=False))
