import json, time, math, urllib.request, urllib.parse, concurrent.futures
from pathlib import Path
SYMBOLS = ['^KS11','^KQ11','^IXIC','KRW=X','DX-Y.NYB','^TNX','CL=F','GC=F','^VIX']
PATH = Path(__file__).with_name('market-data.json')
def finite(v): return isinstance(v,(int,float)) and not isinstance(v,bool) and math.isfinite(v)
def collect(symbol):
    url='https://query1.finance.yahoo.com/v8/finance/chart/'+urllib.parse.quote(symbol,safe='')+'?interval=5m&range=1d'
    req=urllib.request.Request(url,headers={'User-Agent':'Mozilla/5.0','Accept':'application/json'})
    with urllib.request.urlopen(req,timeout=12) as response: j=json.load(response)
    r=j['chart']['result'][0]; m=r['meta']
    if not finite(m.get('regularMarketPrice')) or not finite(m.get('regularMarketTime')) or m['regularMarketTime']<=0: raise ValueError('invalid quote')
    ts=r.get('timestamp') or []; closes=(r.get('indicators',{}).get('quote') or [{}])[0].get('close') or []
    points=[(t,c) for t,c in zip(ts,closes) if finite(t) and finite(c)]
    meta={k:m[k] for k in ['regularMarketPrice','regularMarketTime','chartPreviousClose','previousClose','currentTradingPeriod'] if k in m}
    return {'receivedAt':int(time.time()*1000),'result':{'meta':meta,'timestamp':[t for t,c in points],'indicators':{'quote':[{'close':[c for t,c in points]}]}}}
def main():
    try: old=json.loads(PATH.read_text()).get('quotes',{})
    except (OSError,ValueError): old={}
    quotes={k:v for k,v in old.items() if k in SYMBOLS}; successes=0
    with concurrent.futures.ThreadPoolExecutor(max_workers=3) as pool:
        futures={pool.submit(collect,s):s for s in SYMBOLS}
        for f in concurrent.futures.as_completed(futures):
            s=futures[f]
            try: quotes[s]=f.result(); successes+=1; print(s,'OK')
            except Exception as e:
                print(s,'FAILED',str(e))
                if s in quotes: quotes[s]['failed']=True
    if not successes: raise SystemExit('All requests failed; existing snapshot retained')
    tmp=PATH.with_suffix('.tmp'); tmp.write_text(json.dumps({'version':1,'generatedAt':int(time.time()*1000),'quotes':quotes},ensure_ascii=False,allow_nan=False,separators=(',',':'))+'\n'); tmp.replace(PATH)
if __name__=='__main__': main()
