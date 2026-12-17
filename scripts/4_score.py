#!/usr/bin/env python3
"""Step 4 SCORE: apply Sirak's ICP rules (Floor -> Two signals -> Two-of-Three) to crawl results; write site data.
Rule-based only (no LLM). Usage: python3 scripts/4_score.py"""
import json,math,collections,datetime,os
rows={r['osm']:r for r in json.load(open('data/floor_pass.json'))}
crawl={}
for l in open('data/crawl.jsonl'):
    try: c=json.loads(l); crawl[c['osm']]=c
    except: pass
SECT={'jewellery':'Jewellery & watches','fashion':'Fashion & retail','hotel':'Hotels & stays','restaurant_bar':'Restaurants & bars','events_venue':'Events & venues','fitness':'Fitness & wellness','beauty_spa':'Beauty & spa','estate_agent':'Real estate','law':'Law firms','trades':'Home services & trades','home':'Premium home (kitchens, bathrooms, interiors)','production':'Events & production'}
CITIES=[("London","London",51.507,-0.128),("Manchester","North West",53.481,-2.243),("Birmingham","West Midlands",52.486,-1.890),("Leeds","Yorkshire",53.80,-1.549),("Liverpool","North West",53.408,-2.992),("Bristol","South West",51.454,-2.588),("Sheffield","Yorkshire",53.381,-1.470),("Newcastle","North East",54.978,-1.618),("Nottingham","East Midlands",52.954,-1.150),("Leicester","East Midlands",52.636,-1.133),("Southampton","South East",50.909,-1.404),("Brighton","South East",50.822,-0.137),("Portsmouth","South East",50.819,-1.088),("Oxford","South East",51.752,-1.258),("Reading","South East",51.454,-0.978),("Cambridge","East of England",52.205,0.119),("Norwich","East of England",52.630,1.297),("Ipswich","East of England",52.056,1.148),("Milton Keynes","South East",52.041,-0.759),("Canterbury","South East",51.280,1.080),("Guildford","South East",51.236,-0.570),("Exeter","South West",50.726,-3.527),("Plymouth","South West",50.375,-4.142),("Bath","South West",51.381,-2.360),("Bournemouth","South West",50.720,-1.880),("Cheltenham","South West",51.900,-2.078),("Truro","South West",50.263,-5.051),("Coventry","West Midlands",52.408,-1.510),("Stoke-on-Trent","West Midlands",53.003,-2.179),("Shrewsbury","West Midlands",52.708,-2.754),("Derby","East Midlands",52.922,-1.477),("Lincoln","East Midlands",53.234,-0.538),("Hull","Yorkshire",53.744,-0.332),("York","Yorkshire",53.959,-1.081),("Harrogate","Yorkshire",53.992,-1.541),("Preston","North West",53.759,-2.703),("Lancaster","North West",54.047,-2.801),("Chester","North West",53.190,-2.890),("Carlisle","North West",54.892,-2.944),("Durham","North East",54.777,-1.575),("Edinburgh","Scotland",55.953,-3.188),("Glasgow","Scotland",55.864,-4.252),("Aberdeen","Scotland",57.149,-2.094),("Dundee","Scotland",56.462,-2.971),("Inverness","Scotland",57.478,-4.225),("Stirling","Scotland",56.117,-3.937),("Cardiff","Wales",51.481,-3.179),("Swansea","Wales",51.621,-3.944),("Newport","Wales",51.584,-2.998),("Bangor","Wales",53.228,-4.129),("Belfast","Northern Ireland",54.597,-5.930),("Derry","Northern Ireland",54.997,-7.309),("Peterborough","East of England",52.573,-0.243),("Colchester","East of England",51.889,0.903),("Chelmsford","East of England",51.736,0.469),("Luton","East of England",51.879,-0.418),("Swindon","South West",51.556,-1.779),("Salisbury","South West",51.069,-1.795),("Winchester","South East",51.063,-1.308),("Tunbridge Wells","South East",51.132,0.263),("Worcester","West Midlands",52.192,-2.221),("Hereford","West Midlands",52.056,-2.716),("Gloucester","South West",51.864,-2.244),("Isle of Wight","South East",50.69,-1.30)]
def hav(a,b,c,d):
    p=math.pi/180; x=math.sin((c-a)*p/2)**2+math.cos(a*p)*math.cos(c*p)*math.sin((d-b)*p/2)**2; return 12742*math.asin(math.sqrt(x))
def place(r):
    la,lo=r.get('lat'),r.get('lon')
    if la is None: return r.get('addr:city') or r.get('addr:town') or 'Unknown','Unknown'
    best=min(CITIES,key=lambda c:hav(la,lo,c[2],c[3])); d=hav(la,lo,best[2],best[3])
    city=r.get('addr:city') or r.get('addr:town') or (best[0] if d<35 else best[0]+' area')
    return city.strip(),best[1]
HIVAL={'jewellery','estate_agent','law','home','hotel','production','events_venue'}
PRICE_HI={'jewellery':1500,'fashion':250,'hotel':180,'home':4000,'beauty_spa':120,'fitness':0}
REC_CAT={'restaurant_bar','hotel','events_venue','fitness','beauty_spa','production'}
THIS=datetime.date.today().year
leads=[];stats=collections.Counter()
for osm,c in crawl.items():
    r=rows.get(osm)
    if not r: continue
    stats['crawled']+=1
    if not c.get('ok'):
        stats['blocked_429_403' if c.get('status') in (403,429,503) else 'dead_or_parked' if (c.get('parked') or (c.get('status') or 0)>=400) else 'unreachable']+=1; continue
    stats['scanned_ok']+=1
    cat=r['cat']; mk=c.get('marketing',[]); hi=[w for w in c.get('high',[]) if cat in('hotel','restaurant_bar') or not w.replace('-',' ') in('5 star','five star','fine dining','michelin','rosette','aa rosette')]; gr=c.get('growth',[]); rc=c.get('recurring',[]); ow=c.get('owner',[]); yr=c.get('year')
    paid=[m for m in mk if m in('Meta/Facebook Pixel','Google Ads tag','TikTok pixel')]
    AMBIG={'now open','new shop','coming soon to','new site','expanding','new store'}
    strong_g=[g for g in gr if g not in AMBIG and not any(k in g for k in('careers','join our team','vacancies','hiring'))]
    hire=[g for g in gr if g not in strong_g and g not in AMBIG]
    A=('indicated' if strong_g else 'confirm'); A_ev=('Public sign on website: "'+'", "'.join(strong_g[:3])+'"') if strong_g else ('Hiring/careers page found; hiring suggests growth but not a stated goal.' if hire else 'No public sign found. Confirm on first call.')
    pm=c.get('price_med'); pmax=c.get('price_max'); th=PRICE_HI.get(cat,0)
    price_hi=bool(th and pm and pm>=th)
    STRONGW={'bespoke','luxury','luxurious','handcrafted','hand-crafted','boutique','award-winning','award winning','michelin','aa rosette','rosette','5-star','5 star','five-star','five star','made-to-measure','made to measure','couture','master craftsman','master craftsmen','fine dining'}
    sh=[w for w in hi if w in STRONGW]; wk=[w for w in hi if w not in STRONGW]
    B_ok=len(sh)>=2 or (len(sh)>=1 and len(wk)>=1) or (len(sh)>=1 and price_hi) or (price_hi and pm>=th*1.5)
    B_ev=[]
    if hi: B_ev.append('Premium language: '+', '.join(hi[:5]))
    if price_hi: B_ev.append(f'Typical £ price on homepage about £{pm:,}')
    Cc=len(paid)>=1 or len(mk)>=3
    C_ev=('Ad pixels / marketing stack: '+', '.join(mk[:6])) if mk else 'No ad pixels, email tool or social links detected on homepage.'
    one_off= cat in HIVAL or B_ok or (pmax or 0)>=th>0
    recurring= len(rc)>=3 or (cat in REC_CAT and len(rc)>=1)
    sig_ok= one_off or recurring
    tests={'growth':A=='indicated','premium':B_ok,'marketing':Cc}
    n=sum(tests.values())
    # floor: own live domain, not chain (already filtered), consumer-facing; registered status/revenue unverified
    floor='pass' if (c.get('sells_online') or c.get('has_booking') or cat in('jewellery','fashion','hotel','restaurant_bar','fitness','beauty_spa','events_venue','home','estate_agent','law','trades')) else 'unclear'
    tier='Prime' if (n==3 and sig_ok and floor=='pass') else 'Qualified' if (n>=2 and sig_ok) else 'Watch'
    if n==0 and not (ow or yr): stats['no_signal_dropped']+=1; continue
    young = bool(yr and 1<=THIS-yr<=5)
    score=20*n+(8 if one_off else 0)+(8 if recurring else 0)+(8 if ow else 0)+(6 if young else 0)+(4 if c.get('sells_online') or c.get('has_booking') else 0)+(3 if A=='indicated' and len(strong_g)>1 else 0)+(2 if len(mk)>=5 else 0)+(2 if len(hi)>=4 else 0)
    if floor=='unclear': score-=8
    score=max(0,min(100,score))
    # angle
    if cat in('events_venue','production') or (cat in('hotel','restaurant_bar','beauty_spa','fitness') and len([x for x in rc if x in('events','event','weddings','wedding','private hire','private dining','festival')])>=2):
        ang,why='Live Event Production','Recurring events, weddings or private hire mean repeat live-production needs.'
    elif B_ok and not Cc:
        ang,why='Brand Infrastructure','Premium positioning but little visible marketing system: brand and content infrastructure is the gap.'
    elif Cc and A=='indicated':
        ang,why='Marketing Management','Already spends on marketing and shows growth signals: a managed, measured programme is the natural next step.'
    elif Cc or B_ok:
        ang,why='Media Production','Brand-led business that would benefit from consistent photo/video content.'
    elif not (c.get('sells_online') or c.get('has_booking')):
        ang,why='Digital Presence & Systems / AI automation','No online booking or ordering found on the homepage: systems and automation could capture demand.'
    else: ang,why='Growth Diagnostic','Few clear signals either way: a diagnostic is the lowest-risk first conversation.'
    fp=[]
    fp.append(f"{r['name']} is a business in the {SECT[cat].lower()} sector, based in {place(r)[0]}.")
    if n: fp.append(f"It shows {n} of the 3 Two-of-Three signals publicly ({', '.join(k for k,v in tests.items() if v)}).")
    if one_off and recurring: fp.append('It has both a sizeable one-off/retainer potential and a recurring need.')
    elif one_off: fp.append('It has one-off/retainer potential.')
    elif recurring: fp.append('It has a recurring need.')
    if ow: fp.append('Owner-led signals: '+', '.join(ow[:3])+'.')
    if young: fp.append(f'Founding year around {yr}, so roughly {THIS-yr} years old.')
    if A!='indicated': fp.append('Growth goal not public; confirm on first call.')
    q={'indicated':f'You mention {strong_g[0]!r} on your site: what does the next 12 months look like, and what is the revenue or location goal behind it?' if strong_g else '',
       'confirm':'What is the main growth goal for the next 12 months (new site, new market or revenue target), and what is getting in the way?'}[A]
    city,region=place(r)
    sector=SECT[cat]
    leads.append(dict(osm=osm,name=r['name'],city=city,region=region,sector=sector,cat=cat,kind=r.get('kind',''),website=c.get('final') or r['website'],domain=r['domain'],
      lat=r.get('lat'),lon=r.get('lon'),postcode=r.get('addr:postcode',''),street=' '.join(x for x in (r.get('addr:housenumber',''),r.get('addr:street','')) if x),
      title=c.get('title',''),desc=c.get('desc',''),tier=tier,score=score,n=n,floor=floor,sig_oneoff=one_off,sig_recurring=recurring,
      growth={'status':A,'evidence':A_ev},premium={'status':'indicated' if B_ok else 'not seen','evidence':'; '.join(B_ev) or 'No premium language or high price points found on homepage.'},
      marketing={'status':'indicated' if Cc else 'not seen','evidence':C_ev},
      owner=ow[:6],year=yr,recurring=rc[:8],platform=c.get('platform',[]),sells_online=c.get('sells_online',False),booking=c.get('has_booking',False),
      angle=ang,why_angle=why,why=' '.join(fp),question=q,osm_url='https://www.openstreetmap.org/'+osm))
seen=set();_l=[]
for l in sorted(leads,key=lambda l:-l['score']):
    k=(l['name'].lower(),l['city'].lower())
    if k in seen: stats['dup_name_city']+=1; continue
    seen.add(k);_l.append(l)
leads=_l
for i,l in enumerate(leads): l['id']=i
# outputs: index (light) + detail chunks
os.makedirs('data/detail',exist_ok=True)
for f in os.listdir('data/detail'): os.remove('data/detail/'+f)
IDX=['id','name','city','region','sector','tier','score','n','domain','lat','lon','floor','angle','year']
idx=[]
for l in leads:
    o={k:l[k] for k in IDX}
    o['g']=int(l['growth']['status']=='indicated'); o['p']=int(l['premium']['status']=='indicated'); o['m']=int(l['marketing']['status']=='indicated')
    o['own']=int(bool(l['owner'])); o['rec']=int(l['sig_recurring']); o['one']=int(l['sig_oneoff']); o['on']=int(l['sells_online'] or l['booking'])
    idx.append(o)
json.dump(idx,open('leads.json','w'),separators=(',',':'),ensure_ascii=False)
CH=500
for i in range(0,len(leads),CH):
    chunk=json.dumps({l['id']:l for l in leads[i:i+CH]},separators=(',',':'),ensure_ascii=False)
    open(f'data/detail/d{i//CH}.js','w').write('window.DET=window.DET||{};window.DET['+str(i//CH)+']='+chunk+';')
fs=json.load(open('data/floor_stats.json'))
meta=json.load(open('data/run_meta.json')) if os.path.exists('data/run_meta.json') else {}
st=dict(meta,raw=fs['raw'],after_floor=fs['after_floor'],floor_removed={k:v for k,v in fs.items() if k not in('raw','after_floor','by_cat') and not k.startswith('capped')},capped={k:v for k,v in fs.items() if k.startswith('capped')},crawled=stats['crawled'],scanned_ok=stats['scanned_ok'],dead=stats['dead_or_parked'],blocked=stats['blocked_429_403'],unreachable=stats['unreachable'],no_signal_dropped=stats['no_signal_dropped'],dup_name_city=stats['dup_name_city'],total=len(leads),
  tiers=dict(collections.Counter(l['tier'] for l in leads)),sectors=dict(collections.Counter(l['sector'] for l in leads)),regions=dict(collections.Counter(l['region'] for l in leads)),chunk=CH)
json.dump(st,open('stats.json','w'),indent=1)
open('leads.js','w').write('window.LEADS='+json.dumps(idx,separators=(',',':'),ensure_ascii=False)+';window.STATS='+json.dumps(st,ensure_ascii=False)+';')
print(json.dumps(st,indent=1))
