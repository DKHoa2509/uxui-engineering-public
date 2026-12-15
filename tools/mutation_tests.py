"""Negative regression suite: V-01..V-20 families. Isolated temporary copies, explicit expected failures.

Cases are declared in tools/regression-cases.json (Story 1.4, AD-25). Cases that need no browser run
first and always; cases declared needsBrowser run only when Chromium launches, else NOT_RUN.
"""
from pathlib import Path
from contextlib import contextmanager
from copy import deepcopy
from collections import Counter
import argparse, tempfile, shutil, sys, re, os
from datetime import date, timedelta
import tinycss2
from uxui_cli import tokens
from uxui_cli.release import check_link, check_svg, md_parts, package_report
from uxui_cli.kernel import UxuiError
from uxui_cli.verify import breakpoint_px
from uxui_cli.frameworkdata import build_init_lock, installed_runtime_digest, lock_file, manifest_sha256, write_lock
from build_rule_index import index
from lint_consumer import css_issues, validate_config
from browser_smoke import open_fixture, chromium, computed, set_mode, scope_probe, rgb
from regression_catalog import reconcile
from uxui_cli.kernel import aggregate_status, exit_code
from install import install
from stage_consumers import pin_installed_runtime
from release_gate import bind,validate_binding,REQUIRED
from common import *

@contextmanager
def token_copy():
    with tempfile.TemporaryDirectory(prefix='tokens-') as tmp:
        td=Path(tmp)/'tokens';shutil.copytree(ROOT/'tokens',td);yield td

def rejected(fn,match):
    try:fn()
    except (UxuiError,Invalid,ValueError,OSError,KeyError,TypeError) as e:
        require(match in str(e),f'Wrong rejection: {e}; wanted {match}');return str(e)
    raise AssertionError('Mutation unexpectedly accepted: '+match)

# Story 6.9 (Rule EXC-002): a live register entry expires at most 365 days ahead; fixtures use today + 30.
LIVE_EXCEPTION_DAYS=30

def consumer_run(root,release=False):
    # Story 3.2: `uxui verify --json --project <root>` of the installed CLI (status, issues, error of the Envelope).
    code,env=uxui_verify(root,release)
    return code,{**env,'error':env.get('error') or ''}

def package_copy_run(root):
    # Story 3.2: Verify gói of the `release` barrel on an edited copy (V-05, V-12); no script of the copy runs.
    r=package_report(root,version=VERSION);return (0 if r['status']=='PASS' else 2),r.get('error','')

def without_media(css,term):
    return tinycss2.serialize([r for r in tinycss2.parse_stylesheet(css) if not(r.type=='at-rule' and r.lower_at_keyword=='media' and term in tinycss2.serialize(r.prelude))]).encode('utf-8')

def run(fixtures,dist,out):
    fixtures={k:Path(v) for k,v in fixtures.items()};dist=Path(dist);out=Path(out);rows=[]
    known={tokens.css_name(k) for k in tokens.get_base(ROOT/'tokens')[1]};bundle=tokens.resolved_bundle(dist/'tokens',version=VERSION)  # Story 8.5: no bundle file in the Runtime
    def case(id,title,fn):
        try:obs=fn();rows.append({'id':id,'name':title,'status':'PASS','observed':obs})
        except Exception as e:rows.append({'id':id,'name':title,'status':'FAIL','observed':type(e).__name__+': '+str(e)});print('FAIL',id,title,str(e),flush=True)
    def expect(ok,obs):require(ok,'Unexpected result: '+str(obs));return obs
    def shrink():
        with token_copy() as td:
            p=td/'contrast-pairs.json';put(p,load(p)[:1]);return rejected(lambda:tokens.contrast(td,tokens.get_base(td)[1],tokens.overlays(td,tokens.get_base(td)[1])),'Missing or weakened required contrast pair')
    case('V-01','remove required contrast pairs',shrink)
    def weaken():
        with token_copy() as td:
            p=td/'contrast-pairs.json';x=load(p);next(k for k in x if k['minimum']==4.5)['minimum']=3;put(p,x);return rejected(lambda:tokens.contrast(td,tokens.get_base(td)[1],tokens.overlays(td,tokens.get_base(td)[1])),'Missing or weakened required contrast pair')
    case('V-01','weaken threshold',weaken)
    def bad_border():
        with token_copy() as td:
            p=td/'semantic.json';d=load(p);d['semantic']['color']['border']['control']['$value']='{primitive.color.neutral.200}';put(p,d);b=tokens.get_base(td)[1];return rejected(lambda:tokens.contrast(td,b,tokens.overlays(td,b)),'Contrast FAIL')
    case('V-02','control border fails contrast',bad_border)
    def val(v,t='number'):return {'$type':t,'$value':v,'$description':'Fixture'}
    for name,data,msg in [('cycle',{'a':val('{b}'),'b':val('{a}')},'Alias cycle'),('missing',{'a':val('{b}')},'Missing reference'),('type mismatch',{'a':val('{b}'),'b':val({'value':2,'unit':'px'},'dimension')},'Alias type mismatch')]:case('V-03',name,lambda data=data,msg=msg:rejected(lambda:tokens.resolve(data),msg))
    case('V-03','duplicate JSON key',lambda:rejected(lambda:parse('{"x":1,"x":2}'),'Duplicate JSON key'))
    def collision():
        with token_copy() as td:
            p=td/'primitive.json';d=load(p);d['primitive']['x-y']={'z':val(1)};d['primitive']['x']={'y-z':val(2)};put(p,d);return rejected(lambda:tokens.get_base(td),'CSS name collision')
    case('V-03','CSS name collision',collision)
    def dtcg_meta():
        color={'colorSpace':'srgb','components':[0,0,0],'hex':'#000000'};shadow={'color':color,'offsetX':{'value':0,'unit':'px'},'offsetY':{'value':1,'unit':'px'},'blur':{'value':2,'unit':'px'},'spread':{'value':0,'unit':'px'}};doc={'$description':'Group','$extensions':{'example':{}},'$deprecated':False,'$type':'shadow','one':{'$value':[shadow,shadow],'$description':'Layered'}};flat=tokens.flatten(doc);res=tokens.resolve(flat);return expect(', ' in tokens.css_val('shadow',res['one']) and flat['one']['$deprecated'] is False,'metadata + layered shadow serialized')
    case('V-03','valid metadata and shadow array',dtcg_meta)
    def css_raw():
        rows=css_issues('.x { color:#abc; padding:13px; }',known,'fixture.css');m=[x['message'] for x in rows];return expect(any('Raw color' in x for x in m) and any('Raw design length' in x for x in m),rows)
    case('V-04','raw color and design length',css_raw)
    case('V-04','allowed structural math',lambda:expect(not css_issues('.x { margin:0; width:calc(100% - var(--ds-semantic-space-card-padding)); }',known,'fixture.css'),'zero/math accepted'))
    # Story 6.6: a real syntax error (unclosed bracket) stays rejected; a media query width off the breakpoint tokens is rejected.
    case('V-04','unclosed bracket rejected',lambda:(lambda x:expect(any(y['property']=='parse' for y in x),x))(css_issues('.x ( color: red; }\n.y { opacity: 1; }\n',known,'fixture.css')))
    breakpoints=breakpoint_px(tokens.get_base(ROOT/'tokens')[1])
    case('V-04','media query width off breakpoint token',lambda:(lambda x:expect([y['value'] for y in x if 'breakpoint token' in y['message']]==['47.99rem'],x))(css_issues('@media (max-width: 47.99rem) { .x { opacity: 1; } }\n@media (width < 48rem) { .x { opacity: 1; } }\n',known,'fixture.css',breakpoints)))
    def css_primitive():
        x=css_issues('.x { color:var(--ds-primitive-color-white); padding:var(--ds-semantic-absent); }',known,'fixture.css');return expect(any('Direct primitive' in y['message'] for y in x) and any('Unknown token' in y['message'] for y in x),x)
    case('V-05','primitive and unknown variable',css_primitive)
    def generated_drift():
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/'package';shutil.copytree(dist,p);f=p/'tokens/tokens.css';write(f,read(f)+'\n/* edit */\n');c,o=package_copy_run(p);return expect(c!=0 and 'Generated token drift' in o,o)
    case('V-05','generated CSS edited',generated_drift)
    def md_test(kind):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d);f=root/'one.md';write(f,'# Hello world\n\n'+{'anchor':'[broken](#wrong)','ref':'[broken][absent]','escape':'[escape](../missing.md)','valid':'[go][here]\n\n[here]: #hello-world'}[kind]+'\n')
            if kind=='valid':return expect(all(check_link(root,f,x)=='local' for x in md_parts(f)[1]) and len(md_parts(f)[1])==1,'valid reference and anchor accepted')
            return rejected(lambda:[check_link(root,f,x) for x in md_parts(f)[1]],{'anchor':'Missing Markdown anchor','ref':'Unresolved Markdown reference','escape':'Link escapes package'}[kind])
    for k in ('anchor','ref','escape','valid'):case('V-06',k,lambda k=k:md_test(k))
    def svg_test(kind):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/'test.svg';payload={'event':'<rect onload="void(0)"/>','foreign':'<foreignObject/>','ref':'<rect fill="url(https://example.invalid/x)"/>','doctype':'<rect/>','good':'<defs><linearGradient id="g"><stop offset="0" stop-color="#fff"/></linearGradient></defs><rect fill="url(#g)"/>'}[kind];write(p,('<!DOCTYPE svg>' if kind=='doctype' else '')+'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 10 10">'+payload+'</svg>')
            if kind=='good':return expect(check_svg(p),'local gradient accepted')
            return rejected(lambda:check_svg(p),{'event':'disallowed attribute','foreign':'disallowed element','ref':'external content','doctype':'Active XML construct'}[kind])
    for k in ('event','foreign','ref','doctype','good'):case('V-07',k,lambda k=k:svg_test(k))
    def rule_mutation(kind):
        with tempfile.TemporaryDirectory() as d:
            r=Path(d)
            for f in ('core','patterns','profiles','governance'):shutil.copytree(ROOT/f,r/f)
            p=r/'core/foundations.md';s=read(p);m=load(r/'governance/rule-metadata.json');b=load(r/'governance/rule-baseline.json')
            if kind=='duplicate':write(p,s+'\n### FND-001 — MUST — Duplicate\n\nRequirement\n\n**Verify:** Test\n');msg='Duplicate rule ID'
            elif kind=='delete':write(p,re.sub(r'^### FND-001[^\n]*\n.*?(?=^### |\Z)','',s,count=1,flags=re.M|re.S));msg='Rule metadata drift'
            elif kind=='profile':m['FND-001']['profiles']=['unknown'];put(r/'governance/rule-metadata.json',m);msg='Invalid profiles'
            elif kind=='verify':m['FND-001']['passWhen']='';put(r/'governance/rule-metadata.json',m);msg='Missing verification metadata'
            else:
                write(p,s.replace('**Verify:**','\n```css\n.x { color: var(--ds-semantic-color-text-primary); }\n```\n\n**Verify:**',1))
                actual = {rule['id']: rule for rule in index(r)['rules']}
                return expect(sorted(actual) == sorted(b['requiredIds']) and
                              '.x { color: var(--ds-semantic-color-text-primary); }' in actual['FND-001']['requirement'],
                              'multiline rule indexed with its fenced CSS and every required ID')
            return rejected(lambda:index(r),msg)
    for k in ('duplicate','delete','profile','verify','multiline'):case('V-12',k,lambda k=k:rule_mutation(k))
    def index_drift():
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/'package';shutil.copytree(dist,p);x=load(p/'rule-index.json');x['rules'][0]['title']='Changed';put(p/'rule-index.json',x);c,o=package_copy_run(p);return expect(c!=0 and 'Rule index drift' in o,o)
    case('V-12','generated rule index drift',index_drift)
    def lock_pin_mutation(p):
        # Story 2.12 (AD-9): the Pin lives in the Lock only. A Lock written by frameworkdata pins the installed
        # Runtime (verify passes), then its Pin is edited: verify refuses with PIN_MISMATCH.
        v=p/'vendor/rulebook';lock=build_init_lock(load(v/'MANIFEST.json')['version'],hosts=[],asset_name='mutation-fixture',asset_sha256=None,manifest_sha256=manifest_sha256(v),runtime_digest=installed_runtime_digest(v))
        write_lock(lock_file(p),lock);code,r=consumer_run(p);require(code==0,'Lock pinning the installed Runtime rejected: '+str(r))
        write_lock(lock_file(p),{**lock,'runtimeDigest':'0'*64});code,r=consumer_run(p)
        return expect(code!=0 and r.get('reasonCode')=='PIN_MISMATCH' and 'digest mismatch' in r.get('error',''),r)
    def cfg_test(kind):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/'repo';shutil.copytree(fixtures['enterprise'],p);f=p/'design.config.json';c=load(f)
            if kind=='owner':del c['owner'];msg='Config schema'
            elif kind=='version':return lock_pin_mutation(p)
            elif kind=='profile':c['profiles']=['unknown'];msg='Config schema'  # Story 5.1: Profile names are a schema enum
            elif kind=='expiry':
                # Story 6.9 (FR-25): an expired entry is no config error but an Issue naming it: FAIL, exit 1.
                put(p/c['exceptionRegisterRef'],[dict(id='EX-TEST',ruleId='FND-001',file='src/app.css',property='padding',value='13px',reason='Test',owner='A',reviewer='B',expires='2000-01-01',mitigation='Test')])
                code,r=consumer_run(p);return expect(code==1 and r['status']=='FAIL' and r['reasonCode']=='EXCEPTION_EXPIRED' and any('EX-TEST' in x['message'] for x in r['issues']),r)
            else:msg='Unapproved config'
            put(f,c);code,r=consumer_run(p,kind=='draft');return expect(code!=0 and msg in r.get('error',''),r)
    for k in ('owner','version','profile','expiry','draft'):case('V-13',k,lambda k=k:cfg_test(k))
    def tiers():
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/'repo';shutil.copytree(fixtures['enterprise'],p);f=p/'design.config.json';c=load(f);observed={}
            for tier in ('lite','standard','strict'):
                c['tier']=tier;put(f,c);code,r=consumer_run(p);require(code==0 and r['status']=='PASS','Valid '+tier+' rejected');observed[tier]='PASS'
            a=p/'src/app.css';write(a,read(a)+'\n.test-exception { padding:13px; }\n');put(p/c['exceptionRegisterRef'],[dict(id='EX-TEST',ruleId='FND-001',file='src/app.css',property='padding',value='13px',reason='Fixture',owner='A',reviewer='B',expires=(date.today()+timedelta(days=LIVE_EXCEPTION_DAYS)).isoformat(),mitigation='Fixture')]);c['tier']='standard';put(f,c);code,r=consumer_run(p);require(code==0 and r['acceptedRisks'] and r['status']=='NO_NEW_ISSUES' and r['reasonCode']=='EXCEPTIONS_ACTIVE','Scoped exception not accounted for');c['tier']='strict';put(f,c);code,r=consumer_run(p);require(code!=0 and any('Strict tier' in x['message'] for x in r['issues']),'Strict tier accepted exception');observed['strictException']='rejected';c['tier']='lite';put(f,c);write(a,read(a)+'\n.test-invalid { color:#abc; }\n');code,r=consumer_run(p);require(code!=0 and any('Raw color' in x['message'] for x in r['issues']),'Lite tier bypassed base policy');observed['liteRawColor']='rejected';return observed
    case('V-13','tier floor and strict accepted-risk gate',tiers)
    def thin():
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/'repo';shutil.copytree(fixtures['marketing'],p);pin=sha(dist/'MANIFEST.json');dest=install(dist,p,pin);pin_installed_runtime(p);before=sha(dest/'MANIFEST.json');reject=rejected(lambda:install(dist,p,'0'*64),'External manifest SHA-256 pin mismatch');c,r=consumer_run(p);return expect(not (dest/'archive').exists() and c==0 and r['status']=='PASS' and sha(dest/'MANIFEST.json')==before==pin,{'reinstall':r['status'],'wrongPin':reject,'archive':False})
    case('V-15','thin install/reinstall and wrong digest',thin)
    def mode(kind):
        with token_copy() as td:
            f=td/'modes.json';x=load(f)
            if kind=='add':shutil.copyfile(td/'density/compact.json',td/'density/focus.json');x['density']['focus']='density/focus.json';put(f,x);m=tokens.resolved_bundle(td,version=VERSION)['modes'];return expect(len(m)==16 and 'default/light/focus' in m,{'modes':len(m)})
            del x['density']['compact'];(td/'density/compact.json').unlink();put(f,x);b=tokens.get_base(td)[1];return rejected(lambda:tokens.contrast(td,b,tokens.overlays(td,b)),'Missing required density mode')
    for k in ('add','remove'):case('V-16',k,lambda k=k:mode(k))
    def unicode_io():
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/'Thử tiếng Việt.json';p.write_bytes('{"tên":"Đồng bộ"}\r\n'.encode('utf-8'));x=load(p);put(p,x);first=sha(p);put(p,x);require(first==sha(p) and b'\r' not in p.read_bytes(),'Non-deterministic UTF-8/line endings');p.write_bytes(b'\xff');r=rejected(lambda:read(p),'utf-8');return {'value':x,'normalizedLF':True,'badUTF8':r}
    case('V-17','UTF-8 Unicode path and LF normalization',unicode_io)
    def missing_scan(kind):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/'repo';shutil.copytree(fixtures['enterprise'],p);f=p/'design.config.json';c=load(f)
            # Story 3.4a (MV-15): the Reason code, not the message text, says why the run could not check.
            if kind=='empty':(p/'empty').mkdir();c['sourceRoots']=['empty'];want='NO_SUPPORTED_FILES'
            elif kind=='adapter':c['adapters']=[];want='CONFIG_INVALID'
            else:return unsupported_scan(p)
            put(f,c);code,r=consumer_run(p);return expect(code!=0 and r.get('reasonCode')==want,r)
    def unsupported_scan(p):
        # Story 6.2 (FR-21): an unsupported File UI is listed and the run goes on (PARTIAL), never NOT_RUN; a `.ts`
        # file is not File UI, so it changes neither the File UI denominator nor `unsupportedFiles`.
        write(p/'src/test.vue','<template><p/></template>');code,r=consumer_run(p)
        listed=lambda e:[u.get('file') for u in e.get('unsupportedFiles',[])];seen=lambda e:sorted(e.get('checkedFiles',[])+listed(e))
        ok=code==0 and r.get('status')=='PARTIAL' and r.get('reasonCode')=='UNSUPPORTED_SOURCE_FILE' and listed(r)==['src/test.vue'] and 'src/app.css' in r.get('checkedFiles',[])
        write(p/'src/test.ts','export {};');code2,r2=consumer_run(p)
        return expect(ok and (code2,seen(r2),listed(r2))==(0,seen(r),['src/test.vue']),{'vue':r,'vueAndTs':r2})
    for k in ('empty','adapter','unsupported'):case('V-18',k,lambda k=k:missing_scan(k))
    def evidence(kind):
        with tempfile.TemporaryDirectory() as d:
            r=Path(d);start=now();s='a'*64;c='b'*64
            for p in REQUIRED.values():put(r/p,{'version':VERSION,'status':'PASS','timestamp':now(),'sourceManifestSha256':s,'consumerManifestSha256':c,'checks':[{'status':'PASS'}],'families':[{'id':f'V-{i:02}','status':'PASS','cases':[{}]} for i in range(1,21)]})
            record=bind(r,s,c,start);require(validate_binding(r,record,s,c),'Valid evidence rejected')
            if kind=='missing':del record['reports']['browser'];msg='Missing required evidence'
            elif kind=='version':record['artifactVersion']='0.0.0';msg='Evidence release version mismatch'
            elif kind=='time':record['sealedAt']='2000-01-01T00:00:00+00:00';msg='timestamp outside'
            elif kind=='digest':record['consumerManifestSha256']='c'*64;msg='Evidence artifact digest mismatch'
            else:write(r/'browser-results.json','{}');msg='Evidence SHA-256 mismatch'
            return rejected(lambda:validate_binding(r,record,s,c),msg)
    for k in ('missing','version','time','digest','altered'):case('V-19',k,lambda k=k:evidence(k))
    def browser_cases(browser):
        def browser_case(name,fixture,mutation,fn):
            ctx,p,log=open_fixture(browser,fixtures[fixture],mutations=mutation)
            try:return fn(p,log)
            finally:ctx.close()
        def breakout():
            r=fixtures['enterprise'];c=(r/'src/app.css').read_bytes()+b'\n/* </style><div id="css-sentinel"> */';j=(r/'src/app.js').read_bytes()+b'\nconst sentinel="</script><div id=js-sentinel>";\n';return browser_case('boundary','enterprise',{'src/app.css':c,'src/app.js':j},lambda p,l:expect(p.locator('#css-sentinel,#js-sentinel').count()==0 and not l['errors'] and not l['blocked'],'sentinels never became DOM, no page errors/network'))
        case('V-08','harmless closing-tag sentinel contained',breakout)
        runtime=(dist/'tokens/runtime.css');rtext=read(runtime)
        def motion(p,l):p.emulate_media(reduced_motion='reduce');x=computed(p,'#primary-demo','transition-duration');return expect(x!='0s',{'mutatedTransition':x,'expectedPositive':'0s'})
        case('V-09','remove reduced motion CSS',lambda:browser_case('motion','enterprise',{'vendor/rulebook/tokens/runtime.css':without_media(rtext,'prefers-reduced-motion')},motion))
        def forced(p,l):p.emulate_media(forced_colors='active');x=computed(p,'.hero .cta','border-top-style');return expect(x!='solid',{'mutatedBorder':x,'expectedPositive':'solid'})
        case('V-10','remove forced colors CSS',lambda:browser_case('forced','marketing',{'vendor/rulebook/tokens/runtime.css':without_media(rtext,'forced-colors')},forced))
        def scoped():
            css=read(dist/'tokens/tokens.css');target='[data-brand="emerald"][data-theme="dark"][data-density="compact"]';bad=tinycss2.serialize([r for r in tinycss2.parse_stylesheet(css) if not(r.type=='qualified-rule' and tinycss2.serialize(r.prelude).strip()==target)]).encode('utf-8');return browser_case('scope','enterprise',{'vendor/rulebook/tokens/tokens.css':bad},lambda p,l:(lambda s:expect(any(not x["pass"] for x in s),s))(scope_probe(p,bundle)))
        case('V-11','remove nested scope alias declarations',scoped)
        def brand():
            with token_copy() as td:
                p=td/'primitive.json';x=load(p);x['primitive']['color']['brand']['600']['$value']={'colorSpace':'srgb','components':[29/255,78/255,216/255],'alpha':1};put(p,x);base=tokens.get_base(td)[1];checks=tokens.contrast(td,base,tokens.overlays(td,base));built=tokens.build_outputs(td,version=VERSION);new=tokens.resolved_bundle(td,version=VERSION);expected='rgb(29, 78, 216)';require(rgb(new['modes']['default/light/comfortable']['component.button.primary.bg'])==expected,'Changed brand not resolved');return browser_case('brand','enterprise',{'vendor/rulebook/tokens/tokens.css':built['tokens.css'].encode('utf-8')},lambda p,l:expect(computed(p,'#primary-demo','background-color')==expected,{'expected':expected,'observed':computed(p,'#primary-demo','background-color'),'contrastChecks':len(checks)}))
        case('V-14','change blue to independent valid brand value',brand)
        def fallback():
            src=read(fixtures['enterprise']/'src/app.js');changed=src.replace("else $('main').focus();",'else {}');require(changed!=src,'Mutation did not modify file')
            def probe(p,l):p.locator('#dialog-open').click();p.locator('#dialog-open').evaluate('e=>e.remove()');p.keyboard.press('Escape');p.wait_for_timeout(100);x=p.evaluate('document.activeElement.id');return expect(x!='main',{'actual':x,'required':'main'})
            return browser_case('fallback','enterprise',{'src/app.js':changed.encode('utf-8')},probe)
        case('V-20','remove dialog fallback focus',fallback)
    with chromium() as (browser,why):
        # Only cases declared needsBrowser run here; without Chromium reconcile() reports them NOT_RUN.
        if browser is not None:browser_cases(browser)
    r=reconcile('negative',rows,why);families=[]
    for id in dict.fromkeys(x['id'] for x in r['cases']):
        cases=[x for x in r['cases'] if x['id']==id];families.append({'id':id,'status':aggregate_status(x['status'] for x in cases).value,'cases':cases})
    result={'version':VERSION,'timestamp':now(),'status':r['status'],'families':families,'declared':r['declared'],'ran':r['ran'],'summary':dict(Counter(x['status'] for x in families)),'caseSummary':r['summary'],'limitations':['Local regression fixtures, not complete fuzzing; evidence tamper fixtures test aggregator logic only. No actual Windows/macOS, real AT or network delivery. V-20 long text/mixed controls positive in browser suite. V-08 restricted local fixtures; not a sandbox for arbitrary untrusted code.']};put(out/'mutation-results.json',result);print('Mutation:',result['summary'],result['caseSummary'],f"ran {r['ran']}/{r['declared']} declared",flush=True);return result
if __name__=='__main__':
    a=argparse.ArgumentParser();a.add_argument('--fixtures',required=True,type=Path);a.add_argument('--dist',required=True,type=Path);a.add_argument('--out',required=True,type=Path);x=a.parse_args();r=run({n:x.fixtures/n for n in ('marketing','enterprise')},x.dist,x.out);sys.exit(exit_code(r['status']))
