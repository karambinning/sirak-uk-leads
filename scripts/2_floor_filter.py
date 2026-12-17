#!/usr/bin/env python3
"""Step 2 FLOOR: remove chains/franchises, wholesalers/suppliers, social-only sites, multi-site domains; dedupe by domain.
Usage: python3 scripts/2_floor_filter.py"""
import json,re,collections,random,hashlib
from urllib.parse import urlparse
raw=json.load(open('data/osm_raw.json'))
CHAINS="""premier inn|travelodge|hilton|marriott|holiday inn|ibis|novotel|mercure|radisson|hyatt|best western|ihg|crowne plaza|hampton by|sofitel|accor|jurys inn|village hotel|britannia hotel|macdonald hotel|whitbread|pandora|goldsmiths|ernest jones|h\\.? ?samuel|beaverbrooks|warren james|pravins|f\\.? ?hinds|mappin|swarovski|tiffany|cartier|rolex|swatch|foxtons|purplebricks|savills|knight frank|winkworth|hamptons|connells|countrywide|your move|reeds rains|haart|bairstow|leaders|belvoir|dexters|barnard marcus|fine & country|jackson-stops|strutt|puregym|pure gym|gym group|anytime fitness|david lloyd|virgin active|nuffield|better|everyone active|fitness first|snap fitness|bannatyne|the gym|1life|jd sports|jd gyms|next|zara|h&m|primark|topshop|topman|river island|new look|m&s|marks & spencer|monsoon|accessorize|dorothy perkins|burton|wallis|miss selfridge|boohoo|asos|superdry|jack wills|fat face|white stuff|seasalt|joules|sports direct|schuh|office shoes|clarks|dune|kurt geiger|russell & bromley|barratts|shoe zone|deichmann|timpson|specsavers|vision express|boots|superdrug|the body shop|lush|holland & barrett|nando|mcdonald|burger king|kfc|subway|domino|pizza hut|pizza express|zizzi|ask italian|prezzo|wagamama|wetherspoon|greene king|marston|stonegate|punch|mitchells|harvester|toby carvery|beefeater|brewers fayre|frankie & benny|chiquito|las iguanas|byron|five guys|gbk|gourmet burger|greggs|costa|starbucks|caffe nero|pret|itsu|yo! sushi|leon|tesco|sainsbury|asda|morrisons|aldi|lidl|co-op|waitrose|screwfix|toolstation|travis perkins|wickes|b&q|homebase|ikea|dfs|sofology|furniture village|harveys|bensons|dreams|magnet|howdens|wren|moben|benchmarx|jewson|selco|checkatrade|rentokil|british gas|homeserve|dyno|pimlico plumbers|barnes|savills|bupa|nuffield|spire|regus|wework|dentist|vets4pets|pets at home|halfords|kwik fit|ats euro|mccarthy stone|bellway|persimmon|taylor wimpey|barratt|redrow|crest nicholson|countryside|berkeley|bovis|vistry|lloyds|barclays|natwest|hsbc|santander|halifax|nationwide|ladbrokes|william hill|coral|paddy power|betfred|bet365|cex|game |gamestation|smyths|toys r us|the entertainer|waterstones|wh smith|whsmith|card factory|clintons|paperchase|hobbycraft|the works|poundland|b&m|home bargains|wilko|the range|tk maxx|matalan|peacocks|bonmarche|quiz|select|dorothy|oasis|warehouse|karen millen|coast|phase eight|hobbs|jigsaw|reiss|ted baker|allsaints|belstaff|barbour|hackett|gant|tommy hilfiger|calvin klein|ralph lauren|levi|guess|diesel|gap|uniqlo|mango|massimo dutti|cos|& other stories|arket|weekday|monki|pull&bear|bershka|stradivarius|lululemon|nike|adidas|puma|under armour|north face|patagonia|rohan|cotswold outdoor|go outdoors|blacks|millets|trespass|mountain warehouse|regatta|craghoppers|decathlon|frasers|house of fraser|debenhams|john lewis|selfridges|harrods|harvey nichols|liberty|fenwick|flannels|cruise|jd williams|jacamo|simply be|ann summers|lounge|calzedonia|intimissimi|victoria's secret|etam|la senza|bravissimo|hunkemoller|triumph|de vere|alton towers|merlin|thorpe park|legoland|center parcs|butlins|hotel du vin|malmaison|ramada|wyndham|dalata|maldron|leonardo|staycity|edwardian|principal hotel|warner|oyo|natural retreats|nuffield|spirit|joe browns|ripples|kutchenhaus|harvey jones|nolte|neptune|crown imperial|sharps|benchmarx|dream doors|betta living|hammonds|bathstore|victoria plum|bathroom city|carpetright|oak furniture land|willis & gambier|sofa workshop|marsh & parsons|chestertons|john d wood|carter jonas|bidwells|lets move|northwood|martin & co|hunters|sutton kersh|william h brown|kirkby diamond|sequence|romans|andrews|savers|mccoll|spar|nisa|londis|budgens|premier |costcutter|one stop|bargain booze|oddbins|majestic|threshers|wine rack|nicolas|jd wetherspoon|ee limited|vodafone|o2|three store|carphone|currys|pc world|argos|euronics|ao.com|jessops|snappy snaps|max spielmann|vision express|optical express|scrivens|boots opticians|leightons|tui|thomas cook|hays travel|trailfinders|kuoni|flight centre|barrhead|co-operative travel|bannatyne|spa break|champneys|thalgo|elemis|nails inc|toni & guy|supercuts|saks|rush hair|headmasters|jaks|regis|mcdonald's""".replace('\n','')
CH=re.compile(r'(?<![a-z])('+CHAINS+r')(?![a-z])',re.I)
WHOLE=re.compile(r'wholesale|distribut|\bsupplies\b|supplier|trade only|manufactur|importer|exporter|\bbulk\b|cash & carry|cash and carry|franchise',re.I)
LOW=re.compile(r'takeaway|take-away|kebab|d[oö]ner|fried chicken|chippy|fish (&|and) chips|pizza|burger|wings|noodle|sandwich|caf[eé]\b|coffee|bakery|tea ?room|bubble tea|ice cream|chinese|indian|thai|sushi',re.I)
SKIPDOM=re.compile(r'(devere|altontowers|merlinentertainments|nationaltrust|english-heritage|nuffieldhealth|virginactive|davidlloyd|facebook|instagram|twitter|linktr|tiktok|youtube|booking\.com|tripadvisor|airbnb|expedia|hotels\.com|opentable|yell\.com|google\.|wixsite|business\.site|squarespace\.com$|weebly|godaddysites|wordpress\.com|checkatrade|trustpilot|rightmove|zoopla|onthemarket|treatwell|fresha|resdiary|uk\.|nhs\.uk|gov\.uk)',re.I)
def dom(u):
    u=u.strip()
    if not u.startswith('http'): u='http://'+u
    h=urlparse(u).netloc.lower().split(':')[0]
    return h[4:] if h.startswith('www.') else h
stats=collections.Counter(); keep=[]
for cat,rows in raw.items():
    for r in rows:
        stats['raw']+=1
        w=r.get('website') or r.get('contact:website') or r.get('url')
        if not w or '.' not in w: stats['no_site']+=1; continue
        r['website']=w if w.startswith('http') else 'http://'+w.strip()
        r['domain']=dom(w)
        if SKIPDOM.search(r['domain']): stats['social_or_aggregator']+=1; continue
        if r.get('brand') or r.get('brand:wikidata'): stats['brand_tag']+=1; continue
        nm=r.get('name','')
        if CH.search(nm) or CH.search(r.get('operator','')): stats['chain_name']+=1; continue
        if WHOLE.search(nm): stats['wholesale_name']+=1; continue
        if cat=='restaurant_bar' and LOW.search(nm): stats['low_price_food_name']+=1; continue
        keep.append(r)
dc=collections.Counter(r['domain'] for r in keep)
out=[];seen=set()
for r in keep:
    d=r['domain']
    if dc[d]>=3: stats['multisite_domain']+=1; continue   # same site on 3+ OSM objects = chain/franchise/group
    if d in seen: stats['duplicate_domain']+=1; continue
    seen.add(d); out.append(r)
# cap very large categories so crawl stays tractable (random sample, seeded)
random.seed(7); CAP={'restaurant_bar':6000,'trades':3000,'fitness':3000,'beauty_spa':3000,'fashion':4000,'hotel':4000}
bycat=collections.defaultdict(list)
for r in out: bycat[r['cat']].append(r)
final=[]
for c,l in bycat.items():
    if len(l)>CAP.get(c,10**9): stats['capped_'+c]=len(l)-CAP[c]; l.sort(key=lambda r:hashlib.md5(r['osm'].encode()).hexdigest()); l=l[:CAP[c]]
    final+=l
stats['after_floor']=len(final); stats['by_cat']=dict(collections.Counter(r['cat'] for r in final))
json.dump(final,open('data/floor_pass.json','w')); json.dump(stats,open('data/floor_stats.json','w'),indent=1); print(json.dumps(stats,indent=1))
