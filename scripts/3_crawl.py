#!/usr/bin/env python3
"""Step 3 SCAN: fetch each business homepage (30 threads, 8s timeout, 300KB cap) and extract public signals.
Resumable: appends to data/crawl.jsonl. Collects no emails/phones.
Usage: python3 scripts/3_crawl.py [--workers 30] [--limit N]"""
import json,re,sys,os,html,argparse,time,random,requests,warnings
from concurrent.futures import ThreadPoolExecutor,as_completed
warnings.filterwarnings('ignore')
ap=argparse.ArgumentParser(); ap.add_argument('--workers',type=int,default=24); ap.add_argument('--limit',type=int,default=0); a=ap.parse_args()
UA='Mozilla/5.0 (compatible; sirak-uk-sample/0.1; student research; polite, single homepage fetch)'
rows=json.load(open('data/floor_pass.json'))
done=set()
if os.path.exists('data/crawl.jsonl'):
    for l in open('data/crawl.jsonl'):
        try: done.add(json.loads(l)['osm'])
        except: pass
todo=[r for r in rows if r['osm'] not in done]
if a.limit: todo=todo[:a.limit]
R=lambda p:re.compile(p,re.I)
MKT={'Meta/Facebook Pixel':R(r"fbq\(|connect\.facebook\.net|facebook\.com/tr\b"),'Google Ads tag':R(r"AW-\d{6,}|googleadservices|doubleclick\.net"),
 'Google Tag Manager':R(r"googletagmanager\.com/gtm"),'TikTok pixel':R(r"analytics\.tiktok\.com|ttq\.load"),
 'Email marketing tool':R(r"klaviyo|mailchimp|list-manage\.com|mailerlite|sendinblue|brevo|hubspot|activecampaign|convertkit"),
 'Instagram link':R(r"instagram\.com/[a-z0-9_.]+"),'TikTok link':R(r"tiktok\.com/@"),'YouTube link':R(r"youtube\.com/(@|channel|c/|user)"),
 'Blog/news section':R(r'href=["\'][^"\']*/(blog|news|journal|stories|press|magazine)(/|["\'#?])')}
HIGH=R(r"\b(bespoke|luxury|luxurious|handcrafted|hand-crafted|hand made|handmade|boutique|award[- ]winning|michelin|aa rosette|rosette|5[- ]star|five[- ]star|premium|made[- ]to[- ]measure|couture|artisan|exclusive|fine dining|tailor[- ]made|heritage|master craftsm[ae]n|signature|high[- ]end|designer)\b")
GROW=R(r"(now open(?! (daily|from|mon|tue|wed|thu|fri|sat|sun|at |until|every|for|late|\d|7 days|on |all|to the public|by appointment))|new (location|branch|studio|showroom|store|shop|site|venue|clinic|office)|opening soon|coming soon to|we(?:'|’)?re expanding|expanding|second (site|location|studio|branch)|recently opened|grand opening|we(?:'|’)?re hiring|now hiring|careers|join our team|vacancies|just opened|new for 202[5-9])")
REC=R(r"\b(events?|weddings?|private hire|private dining|seasonal|christmas|new season|classes|memberships?|timetable|subscriptions?|festival|afternoon tea|supper club|retreats?)\b")
OWN=R(r"\b(founder|founded by|family[- ]run|family[- ]owned|family business|independent(?:ly)?|owner[- ]run|owner[- ]managed|our story|meet the team|established|est\.?)\b")
YEAR=R(r"(?:est\.?|established|since|founded(?: in)?|opened in)\s*(?:in\s*)?(19\d\d|20[0-2]\d)")
PARK=R(r"domain (is )?(for sale|may be for sale)|buy this domain|parked (free|domain)|this site can.t be reached|account suspended|coming soon\W*$|under construction|website is currently unavailable|sedoparking|godaddy\.com/forsale|hugedomains")
PRICE=re.compile(r"£\s?(\d{1,3}(?:,\d{3})+|\d{2,6})(?:\.\d\d)?")
def strip(h):
    h=re.sub(r'(?is)<(script|style|noscript|svg)\b.*?</\1>',' ',h); h=re.sub(r'(?s)<[^>]+>',' ',h); return re.sub(r'\s+',' ',html.unescape(h)).strip()
def meta(h,n):
    m=re.search(r'<meta[^>]+(?:name|property)=["\']'+n+r'["\'][^>]*content=["\']([^"\']*)',h,re.I) or re.search(r'<meta[^>]+content=["\']([^"\']*)["\'][^>]*(?:name|property)=["\']'+n+r'["\']',h,re.I)
    return html.unescape(m.group(1)).strip() if m else ''
import subprocess
def curl(url):
    p=subprocess.Popen(['curl','-sLi','--compressed','-m','9','--connect-timeout','6','--max-redirs','5','-k','-A',UA,'-H','Accept-Language: en-GB,en',url],stdout=subprocess.PIPE,stderr=subprocess.DEVNULL)
    try: buf=p.stdout.read(420000)
    finally:
        p.kill(); p.wait()
    txt=buf.decode('utf-8',errors='ignore')
    sts=re.findall(r'(?m)^HTTP/[\d.]+ (\d{3})',txt)
    if not sts: return None,''
    i=txt.rfind('HTTP/'); body=txt[i:].split('\r\n\r\n',1)[-1] if '\r\n\r\n' in txt[i:] else txt[i:].split('\n\n',1)[-1]
    return int(sts[-1]),body
def scan(r):
    out={'osm':r['osm'],'ok':False}
    try:
        for attempt in range(2):
            status,h=curl(r['website'])
            if status in (429,503) and attempt==0: time.sleep(4+random.random()*4); continue
            break
        out['status']=status
        if status is None: out['err']='Unreachable'; return out
        if status>=400: return out
    except Exception as e:
        out['err']=type(e).__name__; return out
    resp=type('R',(),{'url':r['website']})
    t=re.search(r'(?is)<title[^>]*>(.*?)</title>',h); title=html.unescape(re.sub(r'\s+',' ',t.group(1))).strip() if t else ''
    txt=strip(h); low=txt.lower()
    if len(txt)<200 or PARK.search(low[:1500]) or PARK.search(title.lower()): out['parked']=True; return out
    desc=meta(h,'description') or meta(h,'og:description')
    out.update(ok=True,title=title[:140],desc=desc[:260],final=resp.url[:200],textlen=len(txt))
    out['marketing']=[k for k,p in MKT.items() if p.search(h)]
    hi=sorted(set(m.group(1).lower() for m in HIGH.finditer(txt))); out['high']=hi[:8]
    pr=[int(x.replace(',','')) for x in PRICE.findall(txt)][:60]; out['price_max']=max(pr) if pr else None
    if pr: s=sorted(pr); out['price_med']=s[len(s)//2]
    gm=sorted(set(m.group(0).lower() for m in GROW.finditer(txt))); out['growth']=gm[:6]
    rm=sorted(set(m.group(1).lower() for m in REC.finditer(txt))); out['recurring']=rm[:8]
    om=sorted(set(m.group(1).lower() for m in OWN.finditer(txt))); out['owner']=om[:6]
    y=[int(x) for x in YEAR.findall(txt)]; out['year']=min(y) if y else None
    pl=[]; hl=h.lower()
    if 'cdn.shopify.com' in hl: pl.append('Shopify')
    if 'woocommerce' in hl: pl.append('WooCommerce')
    if 'wix.com' in hl or 'wixstatic' in hl: pl.append('Wix')
    if 'squarespace' in hl: pl.append('Squarespace')
    out['platform']=pl
    out['sells_online']=bool(re.search(r'add to (basket|cart|bag)|checkout',low))
    out['has_booking']=bool(re.search(r'book (now|a table|online|a (room|stay|consultation|viewing|class))|reserve',low))
    return out
t0=time.time(); n=0
with open('data/crawl.jsonl','a') as f, ThreadPoolExecutor(a.workers) as ex:
    futs=[ex.submit(scan,r) for r in todo]
    for fu in as_completed(futs):
        try: f.write(json.dumps(fu.result())+'\n')
        except Exception as e: pass
        n+=1
        if n%500==0: f.flush(); print(n,len(todo),round(time.time()-t0),'s',flush=True)
print('done',n,round(time.time()-t0),'s')
