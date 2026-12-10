"""Small GBIF search API pilot. A search API snapshot is not a DOI download."""
import csv
import json
import time
from datetime import datetime, timezone
from pathlib import Path
import requests

API = 'https://api.gbif.org/v1'
COLUMNS = ['key','speciesKey','species','decimalLongitude','decimalLatitude','year','coordinateUncertaintyInMeters','basisOfRecord','establishmentMeans','occurrenceStatus','datasetKey','license','issues','countryCode']


def fetch(name, out, limit=1500, country='CN', kingdom='Plantae', geometry=None, years=None):
    if limit < 1 or limit > 100000:
        raise ValueError('limit must be in 1..100000')
    out = Path(out); out.parent.mkdir(parents=True, exist_ok=True)
    s = requests.Session(); s.headers['User-Agent'] = 'SouthClimateResearchPrototype/0.1 (GBIF pilot)'
    match = s.get(API + '/species/match', params={'name':name, 'kingdom':kingdom}, timeout=30)
    match.raise_for_status(); match = match.json()
    if match.get('matchType') != 'EXACT' or match.get('rank') != 'SPECIES':
        raise ValueError('No exact species-level match: review taxon manually')
    key = match['usageKey']; rows=[]; offset=0; total=None
    while len(rows)<limit:
        params={'taxonKey':key, 'country':country, 'hasCoordinate':'true', 'hasGeospatialIssue':'false', 'limit':min(300,limit-len(rows)), 'offset':offset}
        if geometry is not None: params['geometry']=geometry
        if years is not None: params['year']=years
        r=s.get(API+'/occurrence/search', params=params, timeout=60); r.raise_for_status(); payload=r.json()
        total=payload['count']; batch=payload.get('results',[]); rows.extend(batch); offset+=len(batch)
        if not batch or payload.get('endOfRecords'): break
        time.sleep(0.15)
    with out.open('w', encoding='utf-8', newline='') as f:
        w=csv.DictWriter(f,fieldnames=COLUMNS); w.writeheader()
        for row in rows:
            clean={k:row.get(k,'') for k in COLUMNS}; clean['issues']=';'.join(row.get('issues',[])); w.writerow(clean)
    meta={'requested_name':name,'match':match,'query':{'taxonKey':key,'country':country,'kingdom':kingdom,'hasCoordinate':True,'hasGeospatialIssue':False,'max_records':limit},'total_api_at_query':total,'downloaded':len(rows),'query_geometry':geometry,'query_years':years,'queried_utc':datetime.now(timezone.utc).isoformat(),'truncated_at_limit':bool(total is not None and len(rows)<total),'note':'Search API convenience sample in server order, not a GBIF DOI download; API results may change and may not be redistributable.'}
    out.with_suffix('.meta.json').write_text(json.dumps(meta,ensure_ascii=False,indent=2),encoding='utf-8')
    return meta
