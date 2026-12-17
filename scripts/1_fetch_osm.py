#!/usr/bin/env python3
"""Step 1 FIND: pull named UK businesses with a website from OpenStreetMap (Overpass API).
Usage: python3 scripts/1_fetch_osm.py [--area GB] [--out data/osm_raw.json]
Re-point at another region by changing --area to an ISO3166-1 code (e.g. US, AE) or --areaname."""
import requests, json, time, sys, argparse, random
ap=argparse.ArgumentParser(); ap.add_argument('--area',default='GB'); ap.add_argument('--out',default='data/osm_raw.json'); ap.add_argument('--cats',default='')
a=ap.parse_args()
MIRRORS=["https://maps.mail.ru/osm/tools/overpass/api/interpreter","https://overpass.openstreetmap.fr/api/interpreter","https://overpass-api.de/api/interpreter","https://overpass.kumi.systems/api/interpreter"]
DEAD=set()
CATS={
 'jewellery':['["shop"="jewelry"]'],
 'fashion':['["shop"~"^(clothes|boutique|shoes|bag|fashion_accessories|tailor)$"]'],
 'hotel':['["tourism"~"^(hotel|guest_house)$"]'],
 'events_venue':['["amenity"="events_venue"]','["name"~"wedding",i]'],
 'restaurant_bar':['["amenity"~"^(restaurant|bar)$"]'],
 'fitness':['["leisure"~"^(fitness_centre|sports_centre)$"]'],
 'beauty_spa':['["shop"="beauty"]','["amenity"="spa"]','["leisure"="spa"]'],
 'estate_agent':['["office"="estate_agent"]','["shop"="estate_agent"]'],
 'law':['["office"="lawyer"]'],
 'trades':['["craft"~"^(roofer|plumber|electrician|builder|carpenter)$"]'],
 'home':['["shop"~"^(kitchen|bathroom_furnishing|interior_decoration)$"]'],
 'events2':['["amenity"="events_venue"]','["amenity"="conference_centre"]','["wedding"="yes"]','["amenity"="wedding_venue"]'],
 'production':['["office"="company"]["name"~"(events?|production|staging|festival|experiential)",i]'],
}
KEEP=['name','website','contact:website','url','brand','brand:wikidata','operator','addr:city','addr:town','addr:postcode','addr:street','addr:housenumber','start_date','opening_date','wedding']
def run(q,tries=4):
    for attempt in range(tries):
        m=[x for x in MIRRORS if x not in DEAD][attempt%max(1,len([x for x in MIRRORS if x not in DEAD]))]
        try:
            r=requests.post(m,data={'data':q},headers={'User-Agent':'sirak-uk-sample/0.1 (student project)'},timeout=(8,170))
            if r.status_code==200 and r.text.lstrip().startswith('{'):
                j=r.json()
                if 'elements' in j and not j.get('remark','').startswith('runtime error'): return j['elements']
            print('  retry',m,r.status_code,r.text[:100].replace('\n',' '),flush=True)
        except requests.exceptions.ConnectTimeout: DEAD.add(m); print('  dead mirror',m,flush=True)
        except Exception as e: print('  err',m,str(e)[:80],flush=True)
        time.sleep(2+random.random()*3)
    return None
def q_for(filt,bbox=None):
    box=f'({bbox})' if bbox else ''
    return f'[out:json][timeout:360];area["ISO3166-1"="{a.area}"]->.a;(nwr{filt}["name"]["website"](area.a){box};nwr{filt}["name"]["contact:website"](area.a){box};);out tags center;'
def tiles(n=4):
    la0,la1,lo0,lo1=49.8,61.0,-8.7,1.9
    for i in range(n):
        for j in range(n):
            yield f"{la0+(la1-la0)*i/n:.2f},{lo0+(lo1-lo0)*j/n:.2f},{la0+(la1-la0)*(i+1)/n:.2f},{lo0+(lo1-lo0)*(j+1)/n:.2f}"
BUDGET=14*60  # seconds per category; remaining tiles are skipped and logged
SKIP=[0]
def fetch(f,bbox,depth=0):
    if time.time()>DEADLINE[0]: SKIP[0]+=1; return []
    els=run(q_for(f,bbox),tries=3 if depth<3 else 8)
    if els is not None: return els
    la0,lo0,la1,lo1=map(float,bbox.split(','))
    if depth>=4: print('  GIVE UP',bbox,flush=True); return []
    ml,mo=(la0+la1)/2,(lo0+lo1)/2; r=[]
    for b in ((la0,lo0,ml,mo),(la0,mo,ml,lo1),(ml,lo0,la1,mo),(ml,mo,la1,lo1)):
        r+=fetch(f,','.join(f'{x:.3f}' for x in b),depth+1)
    return r
DEADLINE=[0]
import os
out=json.load(open(a.out+'.part')) if os.path.exists(a.out+'.part') else {}
for cat,filts in CATS.items():
    if cat in out or (a.cats and cat not in a.cats.split(',')): continue
    rows={}; DEADLINE[0]=time.time()+BUDGET; SKIP[0]=0
    for f in filts:
        els=run(q_for(f),tries=1) if cat in ('jewellery','law','estate_agent','events_venue','production','home','events2') else None
        if els is None:
            print(cat,f,'whole-area failed; tiling',flush=True); els=[]
            from concurrent.futures import ThreadPoolExecutor
            with ThreadPoolExecutor(3) as ex:
                for part in ex.map(lambda t:fetch(f,t),list(tiles(4))): els+=part
        for e in els: rows[(e['type'],e['id'])]=e
    out[cat]=[]
    for e in rows.values():
        t=e.get('tags',{}); c=e.get('center') or {'lat':e.get('lat'),'lon':e.get('lon')}
        d={k:t[k] for k in KEEP if k in t}; d.update(osm=f"{e['type']}/{e['id']}",lat=c.get('lat'),lon=c.get('lon'),cat=cat)
        d['kind']=next((f"{k}={t[k]}" for k in ('shop','tourism','amenity','leisure','office','craft') if k in t),'')
        out[cat].append(d)
    print(cat,len(out[cat]),'skipped_tiles',SKIP[0],flush=True); json.dump(out,open(a.out+'.part','w'))
json.dump(out,open(a.out,'w'))
print('total',sum(len(v) for v in out.values()))
