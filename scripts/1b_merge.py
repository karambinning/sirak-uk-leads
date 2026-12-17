#!/usr/bin/env python3
"""Merge partial OSM downloads (when step 1 was run in several processes with --cats) into data/osm_raw.json."""
import json,sys,glob
out={}
for f in sys.argv[1:] or glob.glob('data/osm_*.json*'):
    try: d=json.load(open(f))
    except Exception: continue
    for k,v in d.items():
        if k=='events2':
            k='events_venue'
            for x in v: x['cat']='events_venue'
        if k in out and k=='events_venue': out[k]=out[k]+[x for x in v if x['osm'] not in {y['osm'] for y in out[k]}]
        else: out.setdefault(k,v)
json.dump(out,open('data/osm_raw.json','w')); print({k:len(v) for k,v in out.items()})
