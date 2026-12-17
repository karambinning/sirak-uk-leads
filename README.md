# Sirak UK Leads

A static lead-generation dashboard. It scans UK businesses listed on OpenStreetMap that have a website, filters them, and scores them against Sirak Studios' ideal customer profile (ICP).

## How it works

1. **Find:** named UK businesses with a website are pulled from OpenStreetMap across consumer, hospitality, trades and events categories.
2. **Floor:** chains, franchises, wholesalers, social-only pages, aggregators, brand-tagged entries and duplicate domains are removed.
3. **Scan:** each homepage is fetched once and checked for public signals, such as ad tags, active social links, blog sections, premium language and growth notices.
4. **Score:** a Two-of-Three test sorts businesses into three tiers: **Prime** (all three signals), **Qualified** (two) and **Watch** (fewer).

## View it

https://karambinning.github.io/sirak-uk-leads/

The site is served by GitHub Pages from `index.html`. The empty `.nojekyll` file tells Pages to serve files as they are.

## Re-run the pipeline

Run from the folder root with Python 3 and `requests` installed. Step 3 also calls `curl`.

```
python3 scripts/1_fetch_osm.py --area GB   # Overpass API download to data/osm_raw.json
python3 scripts/1b_merge.py                # only if step 1 was run in parts
python3 scripts/2_floor_filter.py          # writes data/floor_pass.json
python3 scripts/3_crawl.py                 # resumable; appends to data/crawl.jsonl
python3 scripts/4_score.py                 # writes leads.json, leads.js, stats.json, data/detail/
```

## Data sources and limits

- Business data: OpenStreetMap contributors. Map data is © OpenStreetMap contributors, licensed under the ODbL.
- Signals are indicators read from public homepages. They are not verified facts.
- Company-level data only. The crawler collects no personal emails or phone numbers.
- Coverage depends on what is tagged in OpenStreetMap, and each site is checked once.
- Large raw working files in `data/` are git-ignored. Re-run the pipeline to regenerate them.

An independent sample prepared by Karam Binning, December 2026. Not affiliated with or endorsed by Sirak Studios.
