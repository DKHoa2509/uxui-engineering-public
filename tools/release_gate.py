"""Bind raw results to the staged distribution. Promotion requires independent evidence."""
from pathlib import Path
from datetime import datetime,timezone,timedelta
from common import *
REQUIRED={'package':'package-results.json','marketing':'consumer-marketing.json','enterprise':'consumer-enterprise.json','browser':'browser-results.json','mutations':'mutation-results.json'}
def bind(out, source_digest,consumer_digest,started):
    out=Path(out);return {'artifactVersion':VERSION,'sourceManifestSha256':source_digest,'consumerManifestSha256':consumer_digest,'startedAt':started,'sealedAt':now(),'reports':{k:{'path':p,'sha256':sha(out/p)} for k,p in REQUIRED.items()}}
def validate_binding(out,record,source_digest,consumer_digest):
    out=Path(out);require(record['artifactVersion']==VERSION,'Evidence release version mismatch');require(record['sourceManifestSha256']==source_digest and record['consumerManifestSha256']==consumer_digest,'Evidence artifact digest mismatch');require(set(record['reports'])==set(REQUIRED),'Missing required evidence');start=datetime.fromisoformat(record['startedAt']);end=datetime.fromisoformat(record['sealedAt']);current=datetime.now(timezone.utc);require(start<=end<=current+timedelta(minutes=2) and end>=current-timedelta(days=7),'Evidence timestamp outside accepted window')
    for k,p in REQUIRED.items():
        ref=record['reports'][k];require(ref['path']==p,'Unexpected evidence path');f=inside(out,p);require(sha(f)==ref['sha256'],'Evidence SHA-256 mismatch '+k);r=load(f);require(r.get('version')==VERSION,'Evidence report version mismatch '+k);require(r.get('status')=='PASS','Required job did not PASS '+k)
        timestamp=datetime.fromisoformat(r['timestamp']);require(start<=timestamp<=end,'Evidence report timestamp outside run '+k)
        require(r.get('consumerManifestSha256')==consumer_digest and r.get('sourceManifestSha256')==source_digest,'Evidence report artifact mismatch '+k)
    browser=load(out/REQUIRED['browser']);mut=load(out/REQUIRED['mutations']);require(browser.get('checks') and all(x['status']=='PASS' for x in browser['checks']),'Browser checks absent or failed');require({x['id'] for x in mut['families']}=={f'V-{i:02}' for i in range(1,21)} and all(x['status']=='PASS' and x['cases'] for x in mut['families']),'Mutation family missing or failed');return True
