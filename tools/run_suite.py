"""Execute source + installed consumer + browser + mutation checks and seal evidence."""
import argparse, sys
from pathlib import Path
from common import *
from release import manifest
from stage_consumers import stage
from browser_smoke import run_browser
from mutation_tests import run as run_mutations
from release_gate import bind,validate_binding
from uxui_cli.release import verify_package

def package(root):
    # Verify gói through the `release` barrel (Story 3.2); raises on the first failed check, like alpha.1.
    return verify_package(root,version=VERSION)

def run(dist,out):
    dist=Path(dist).resolve();out=Path(out).resolve();require(not out.exists(),'Evidence output exists; use a new directory');out.mkdir(parents=True);require(not out.is_relative_to(dist),'Evidence must not be written to distribution');started=now();consumer=check_manifest(dist);require(consumer['kind']=='consumer','Not consumer distribution');c=sha(dist/'MANIFEST.json')
    if (ROOT/'MANIFEST.json').is_file():s=sha(ROOT/'MANIFEST.json');check_manifest(ROOT)
    else:
        source_manifest=manifest(ROOT,'source');put(out/'source-manifest-local.json',source_manifest);s=sha(out/'source-manifest-local.json')
    def seal_report(name,report):
        report.update(version=VERSION,timestamp=now(),sourceManifestSha256=s,consumerManifestSha256=c);put(out/name,report);return report
    p=seal_report('package-results.json',package(ROOT));print('Package:',p['status'],p['rules'],p['contrastChecks'],flush=True)
    staged=stage(dist,out/'tested-consumers');all_ok=p['status']=='PASS'
    for name,root in staged.items():
        # Story 3.2: `uxui verify` of the installed CLI; nothing in the staged Runtime is run.
        code,env=uxui_verify(root);r=seal_report('consumer-'+name+'.json',env);print('Consumer',name,r['status'],flush=True);all_ok=all_ok and code==0 and r['status']=='PASS'
    for name,fn in [('browser-results.json',lambda:run_browser(staged,out)),('mutation-results.json',lambda:run_mutations(staged,dist,out))]:
        try:r=fn()
        except Exception as e:r={'status':'NOT RUN','error':type(e).__name__+': '+str(e)};print(name,r,flush=True)
        r=seal_report(name,r);all_ok=all_ok and r['status']=='PASS'
    record=bind(out,s,c,started);put(out/'evidence-binding.json',record)
    try:validate_binding(out,record,s,c);binding='PASS'
    except Exception as e:binding='FAIL';print('Binding',str(e),flush=True)
    result={'version':VERSION,'status':'PASS' if all_ok and binding=='PASS' else 'FAIL','evidenceBinding':binding,'scope':'Executed local candidate suite only, not production approval','productionReady':False,'environment':environment(),'timestamp':now()};put(out/'suite-results.json',result);print('Suite',result,flush=True);return result
if __name__=='__main__':
    ap=argparse.ArgumentParser();ap.add_argument('--dist',type=Path,required=True);ap.add_argument('--out',type=Path,required=True);a=ap.parse_args();r=run(a.dist,a.out);sys.exit(0 if r['status']=='PASS' else 2)
