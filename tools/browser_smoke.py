#!/usr/bin/env python3
"""Offline Chromium fixture: parsed HTML, base64 resource attributes, no inline concatenation or external network."""
from pathlib import Path
from urllib.parse import urlsplit,unquote
import mimetypes, os, re, sys, argparse
from contextlib import contextmanager
from common import *
from browser_glass import PRESET_CSS, glass_checks
from browser_mix import mix_checks
from browser_reference import reference_checks
from reference_page import reference_page_findings
from regression_catalog import reconcile
from uxui_cli.kernel import exit_code
from uxui_cli.tokens import resolved_bundle
HOST='https://rulebook-fixture.invalid'
ALLOWED_EXT={'.html','.css','.js','.svg','.png','.webp','.jpg'}
def open_fixture(browser,root,width=1280,height=900,mutations=None,**context):
    # Navigation to local/synthetic origins is blocked in some environments.
    # Keep resource bytes separate from HTML grammar: use parsed attribute
    # replacement + base64 data URLs, never concatenate into style/script tags.
    from bs4 import BeautifulSoup
    import base64
    root=Path(root).resolve();ctx=browser.new_context(viewport={'width':width,'height':height},device_scale_factor=1,service_workers='block',**context);log={'blocked':[],'errors':[]};mutations=mutations or {}
    def deny(r):log['blocked'].append(r.request.url);r.abort()
    ctx.route('http://**/*',deny);ctx.route('https://**/*',deny)
    html=read(root/'src/index.html');config=root/'design.config.json'
    strict=reference_page_findings(html,load(config)['modes'] if config.is_file() else None);require(not strict,'Reference page: '+'; '.join(strict))
    soup=BeautifulSoup(html,'html.parser')
    require(soup.head is not None,'Fixture missing head')
    csp=soup.new_tag('meta',attrs={'http-equiv':'Content-Security-Policy','content':"default-src 'none'; style-src data:; script-src data:; img-src data:; font-src 'none'; connect-src 'none'; base-uri 'none'; form-action 'none'; frame-src 'none'"});soup.head.insert(0,csp)
    def resource(rel):
        require(not urlsplit(rel).scheme and not urlsplit(rel).netloc,'Nonlocal resource '+rel)
        f=(root/'src'/unquote(urlsplit(rel).path)).resolve();require(f.is_relative_to(root),'Resource escapes fixture');path=f.relative_to(root).as_posix();require(path.startswith('src/') or path in ('vendor/rulebook/tokens/tokens.css','vendor/rulebook/tokens/runtime.css',PRESET_CSS),'Resource not allowed');inside(root,path)
        require(f.is_file() and f.suffix in ALLOWED_EXT,'Unsupported resource');content=mutations.get(path,f.read_bytes());ctype=mimetypes.guess_type(f.name)[0] or 'application/octet-stream'
        if f.suffix=='.js':ctype='text/javascript'
        if f.suffix in ('.html','.css','.js'):ctype+=';charset=utf-8'
        return 'data:'+ctype+';base64,'+base64.b64encode(content).decode('ascii')
    for link in soup.find_all('link',rel='stylesheet'):link['href']=resource(link['href'])
    for el in soup.find_all(['script','img','source']):
        if el.get('src'):el['src']=resource(el['src'])
        if el.get('srcset'):
            require(',' not in el['srcset'] and len(el['srcset'].split())==1,'Offline adapter supports one source per picture')
            el['srcset']=resource(el['srcset'])
        if el.name=='script':require(el.get('src') and not el.get_text(strip=True),'Inline script unsupported')
    page=ctx.new_page();page.set_default_timeout(3500);page.on('pageerror',lambda e:log['errors'].append(str(e)));page.set_content(str(soup),wait_until='load');return ctx,page,log

def rgb(token):return 'rgb('+', '.join(str(round(x*255)) for x in token['$value']['components'])+')'
def set_mode(page,b,t,d):page.evaluate('([b,t,d])=>{Object.assign(document.documentElement.dataset,{brand:b,theme:t,density:d}); for(const [id,v] of [["theme",t],["density",d]]){const el=document.getElementById(id);if(el)el.value=v;}}',[b,t,d]);page.mouse.move(0,0)
def computed(page,selector,prop):return page.locator(selector).evaluate('(el,p)=>getComputedStyle(el).getPropertyValue(p)',prop)
# Optional Chromium binary; unset = the Chromium build that the pinned Playwright installs.
CHROMIUM_PATH_ENV='CHROMIUM_PATH'
# Set to exactly "1" only when running inside a container that forbids the Chromium sandbox
# (Story 1.4, TP-08). Nothing else turns the sandbox off or adds the no-sandbox flag.
CONTAINER_NO_SANDBOX_ENV='UXUI_BROWSER_CONTAINER_NO_SANDBOX'
def launch_options(env=None):
    env=os.environ if env is None else env;opts={'headless':True,'chromium_sandbox':True}
    if env.get(CHROMIUM_PATH_ENV):opts['executable_path']=env[CHROMIUM_PATH_ENV]
    if env.get(CONTAINER_NO_SANDBOX_ENV)=='1':opts.update(chromium_sandbox=False,args=['--no-sandbox'])
    return opts
def launch(pw):return pw.chromium.launch(**launch_options())
@contextmanager
def chromium():
    """Yield (browser, None), or (None, reason) when Playwright, BeautifulSoup or Chromium is unavailable."""
    try:
        import bs4  # noqa: F401  open_fixture parses fixtures with it
        from playwright.sync_api import Error as PlaywrightError, sync_playwright
    except ImportError as e:
        yield None,type(e).__name__+': '+str(e);return
    with sync_playwright() as pw:
        try:b=launch(pw)
        except PlaywrightError as e:b,why=None,type(e).__name__+': '+str(e).strip().splitlines()[0]
        if b is None:
            yield None,why;return
        try:yield b,None
        finally:b.close()
def scope_probe(page,bundle):
    page.evaluate('''() => {const host=document.createElement('section');host.id='scope-probe';document.body.append(host);const make=(id,b,t,d,parent)=>{const s=document.createElement('section');s.id=id;Object.assign(s.dataset,{brand:b,theme:t,density:d});const el=document.createElement('button');el.className='primary';el.textContent='Scope';const card=document.createElement('div');card.className='panel';card.append(document.createElement('p'));s.append(el,card);parent.append(s);return s;};const dark=make('probe-dark','emerald','dark','compact',host);make('probe-reset','default','light','touch',dark);make('probe-sibling','default','light','comfortable',host);make('probe-portal','emerald','dark','compact',document.body);}''')
    result=[]
    try:
        for id,key in [('probe-dark','emerald/dark/compact'),('probe-reset','default/light/touch'),('probe-sibling','default/light/comfortable'),('probe-portal','emerald/dark/compact')]:
            mode=bundle['modes'][key];el='#'+id+' > button';expected=rgb(mode['component.button.primary.bg']);actual=computed(page,el,'background-color');height=page.locator(el).evaluate('e=>e.getBoundingClientRect().height');minimum=mode['component.button.height']['$value']['value'];cs=computed(page,'#'+id,'color-scheme');text=[computed(page,'#'+id+' > .panel > p','color'),computed(page,'#'+id,'background-color')];wanted=[rgb(mode[k]) for k in ('semantic.color.text.primary','semantic.color.bg.page')];result.append({'id':id,'expected':expected,'observed':actual,'height':height,'minimum':minimum,'colorScheme':cs,'inheritedText':text,'expectedText':wanted,'pass':actual==expected and text==wanted and height>=minimum and cs==key.split('/')[1]})
    finally:page.evaluate("document.querySelector('#scope-probe').remove();document.querySelector('#probe-portal').remove()")
    return result

def run_browser(fixtures,out):
    out=Path(out);out.mkdir(parents=True,exist_ok=True);shots=out/'screenshots';shots.mkdir(exist_ok=True);rows=[]
    # Story 8.5: the Runtime ships no resolved bundle file; `tokens` resolves the installed token sources.
    bundle=resolved_bundle(fixtures['enterprise']/'vendor/rulebook/tokens',version=VERSION)
    def check(cid,scope,ok,expected,observed):
        rows.append({'checkId':cid,'scope':scope,'status':'PASS' if ok else 'FAIL','expected':expected,'observed':observed,'method':'Chromium computed style/interaction','artifactVersion':VERSION,'timestamp':now()})
        if not ok:print('FAIL',cid,scope,observed,flush=True)
    env={'browser':None,'engine':'Chromium','headless':True,**environment()};error=None
    with chromium() as (b,why):
        if b is not None:
            env['browser']=b.version
            # A crash mid-run is recorded; reconcile() turns every case it left unexecuted into FAIL.
            try:checks(b,fixtures,bundle,shots,check);glass_checks(b,fixtures['enterprise']/'vendor/rulebook/tokens',shots,check,open_fixture);mix_checks(b,check);reference_checks(b,fixtures,check,open_fixture)
            except Exception as e:error=type(e).__name__+': '+str(e);print('ERROR',error,flush=True)
    r=reconcile('browser',rows,why)
    result={'status':r['status'],'version':VERSION,'environment':env,'checks':r['cases'],'declared':r['declared'],'ran':r['ran'],'summary':r['summary'],'error':error,'limitations':['Headless Chromium only; parsed HTML with base64 resource attributes, exact CSS/JS/image bytes (not navigation/HTTP delivery). Root font-size resize approximation, not browser zoom/AT. No backend/field performance. Visual review separate.']};put(out/'browser-results.json',result);print('Browser:',result['summary'],f"ran {r['ran']}/{r['declared']} declared",flush=True);return result

def checks(b,fixtures,bundle,shots,check):
    ctx,p,log=open_fixture(b,fixtures['enterprise']);check('B-LOAD','enterprise','Enterprise reference' in p.title(),'Expected title',p.title())
    p.locator('#theme').select_option('dark');p.locator('#density').select_option('compact');p.wait_for_timeout(150);observed=p.evaluate('()=>[document.documentElement.dataset.theme,document.documentElement.dataset.density,document.querySelector("#theme").value,document.querySelector("#density").value]');check('B-PREFERENCES','actual controls',observed==['dark','compact','dark','compact'],'Controls update root and selected value',observed)
    p.emulate_media(reduced_motion='reduce')
    for key,mode in bundle['modes'].items():
        brand,t,d=key.split('/');set_mode(p,brand,t,d);p.evaluate('()=>new Promise(r=>requestAnimationFrame(()=>requestAnimationFrame(r)))')
        actual=[computed(p,'body','background-color'),computed(p,'#primary-demo','background-color'),computed(p,'#remove-open','background-color'),computed(p,'#remove-open','border-top-color'),computed(p,'#email','border-top-color'),computed(p,'html','color-scheme')];expected=[rgb(mode[k]) for k in ['semantic.color.bg.page','component.button.primary.bg','component.button.danger.bg','component.button.danger.border','component.input.border']]+[t]
        check('B-MODE',key,actual==expected,expected,actual)
        for w in (320,390,768,1280,1440):
            p.set_viewport_size({'width':w,'height':900});m=p.evaluate('''() => ({width:document.documentElement.clientWidth,scroll:document.documentElement.scrollWidth,control:document.querySelector('#primary-demo').getBoundingClientRect().height,pad:parseFloat(getComputedStyle(document.querySelector('#primary-demo')).paddingBlockStart),tableScroll:document.querySelector('.tablewrap').scrollWidth,tableWidth:document.querySelector('.tablewrap').clientWidth})''')
            check('B-REFLOW',f'enterprise/{key}/{w}',m['scroll']<=m['width']+1 and m['control']>=mode['component.button.height']['$value']['value'] and m['pad']>0,'No global overflow; minimum and block padding',m)
    p.emulate_media(reduced_motion='no-preference')
    p.set_viewport_size({'width':1280,'height':900});set_mode(p,'default','light','comfortable');p.wait_for_timeout(150);res=scope_probe(p,bundle);check('V-11-positive','nested scopes/portal',all(x['pass'] for x in res),'CSS/JSON parity, reset and sibling isolation',res)
    p.screenshot(path=str(shots/'enterprise-light.png'),full_page=True,animations='disabled');set_mode(p,'default','dark','compact');p.wait_for_timeout(150);p.screenshot(path=str(shots/'enterprise-dark.png'),full_page=True,animations='disabled');p.set_viewport_size({'width':390,'height':844});set_mode(p,'default','light','touch');p.wait_for_timeout(150);p.screenshot(path=str(shots/'enterprise-mobile.png'),full_page=True,animations='disabled')
    p.set_viewport_size({'width':1280,'height':900});set_mode(p,'default','light','comfortable');p.wait_for_timeout(120)
    p.locator('#primary-demo').click();first=p.locator('#button-result').inner_text();p.locator('#primary-demo').click();second=p.locator('#button-result').inner_text();check('B-STATUS','repeat action',first!=second and 'Lần 2' in second,'New operation status text (not AT)',[first,second])
    p.locator('#email').fill('bad');p.locator('#email').press('Tab');check('B-FORM','invalid email',p.locator('#email-error').is_visible() and p.locator('#email').get_attribute('aria-invalid')=='true','Error and aria-invalid',p.locator('#email').get_attribute('aria-invalid'));p.get_by_role('button',name='Kiểm tra email').click();check('B-FORM','invalid submit',p.evaluate('document.activeElement.id')=='email','Field focused',p.evaluate('document.activeElement.id'));p.locator('#email').fill('sample@example.test');p.get_by_role('button',name='Kiểm tra email').click();check('B-FORM','valid submit',not p.locator('#email-error').is_visible() and 'chưa gửi' in p.locator('#form-status').inner_text(),'Simulated success only',p.locator('#form-status').inner_text())
    for q in ['đồng bộ','dong bo','  DONG   BO  ']:
        p.locator('#search').fill(q);check('B-SEARCH',q,p.locator('#rows tr:visible').count()==1,'One result',p.locator('#rows tr:visible').count())
    p.locator('#search').fill('not found');check('B-EMPTY','enterprise',p.locator('#empty').is_visible() and p.locator('#rows tr:visible').count()==0,'No results state',p.locator('#search-status').inner_text());p.locator('#clear').click();check('B-CLEAR','enterprise',p.locator('#rows tr:visible').count()==3 and p.evaluate('document.activeElement.id')=='search','3 rows and focus',p.locator('#rows tr:visible').count())
    p.locator('#dialog-open').click();seq=[]
    for _ in range(8):p.keyboard.press('Tab');seq.append(p.evaluate('document.activeElement.id||document.activeElement.tagName'))
    check('B-DIALOG','mixed tabbables',set(['modal-note','modal-choice','A','modal-cancel'])<=set(seq) and all(x in ['modal-note','modal-choice','A','modal-cancel'] for x in seq),'All mixed controls reachable, no background focus',seq);p.keyboard.press('Escape');p.wait_for_timeout(100);check('B-DIALOG','Escape restore',not p.locator('#modal').evaluate('e=>e.open') and p.evaluate('document.activeElement.id')=='dialog-open','Closed, opener focus',p.evaluate('document.activeElement.id'))
    p.locator('#remove-open').click();p.keyboard.press('Shift+Tab');check('B-DIALOG','destructive reverse wrap',p.evaluate('document.activeElement.id')=='modal-confirm','Confirm focused',p.evaluate('document.activeElement.id'));p.locator('#modal-cancel').click();p.locator('#remove-open').click();p.locator('#modal-confirm').click();check('B-DANGER','simulation','mô phỏng xóa' in p.locator('#button-result').inner_text(),'Simulated confirmation',p.locator('#button-result').inner_text());p.locator('#option').select_option('200000');check('B-PRICE','simulation','700.000' in p.locator('#total').inner_text(),'700.000 VND estimate',p.locator('#total').inner_text())
    p.locator('#draft').fill('');p.locator('#approve-open').click();check('B-AI','empty draft',not p.locator('#modal').evaluate('e=>e.open') and 'trống' in p.locator('#draft-status').inner_text(),'No approval modal',p.locator('#draft-status').inner_text());p.locator('#draft-reset').click();p.locator('#approve-open').click();p.locator('#modal-confirm').click();check('B-AI','approval','Chưa gửi' in p.locator('#draft-status').inner_text(),'Approved remains unsent',p.locator('#draft-status').inner_text());p.locator('#dialog-open').click();p.locator('#dialog-open').evaluate('e=>e.remove()');p.keyboard.press('Escape');p.wait_for_timeout(100);check('V-20-positive','removed trigger',p.evaluate('document.activeElement.id')=='main','Fallback focus to main',p.evaluate('document.activeElement.id'))
    p.emulate_media(reduced_motion='no-preference');normal=computed(p,'#primary-demo','transition-duration');p.emulate_media(reduced_motion='reduce');reduced=computed(p,'#primary-demo','transition-duration');check('V-09-positive','actual transition',normal!='0s' and reduced=='0s','Nonzero default; zero reduced',[normal,reduced]);p.emulate_media(reduced_motion='no-preference')
    p.locator('#primary-demo').focus();p.keyboard.press('Tab');p.keyboard.press('Shift+Tab');check('B-FOCUS','dual ring',computed(p,'#primary-demo','outline-style')!='none' and computed(p,'#primary-demo','box-shadow')!='none','Visible outline + ring',[computed(p,'#primary-demo','outline-style'),computed(p,'#primary-demo','box-shadow')]);p.set_viewport_size({'width':320,'height':900});p.evaluate("document.documentElement.style.fontSize='200%'");m=p.evaluate('''()=>({width:document.documentElement.clientWidth,scroll:document.documentElement.scrollWidth,buttonScroll:document.querySelector('#primary-demo').scrollHeight,buttonClient:document.querySelector('#primary-demo').clientHeight})''');check('B-TEXT-200','enterprise 320px',m['scroll']<=m['width']+1 and m['buttonScroll']<=m['buttonClient']+1,'Root text resize approximation, no clipping',m);check('B-NETWORK','enterprise',not log['blocked'] and not log['errors'],'No external network or page errors',log);ctx.close()
    ctx,p,log=open_fixture(b,fixtures['marketing']);check('B-LOAD','marketing','Marketing reference' in p.title(),'Expected title',p.title())
    for theme in ('light','dark'):
        set_mode(p,'emerald',theme,'comfortable')
        for w in (320,390,768,1280,1440):
            p.set_viewport_size({'width':w,'height':900})
            p.evaluate('()=>new Promise(r=>requestAnimationFrame(()=>requestAnimationFrame(()=>{const i=document.querySelector(".hero img");if(i&&i.decode){i.decode().catch(()=>{}).finally(r);}else{r();}})))')
            p.wait_for_timeout(150)
            m=p.evaluate('''()=>{const h=document.querySelector('.hero'),r=h.getBoundingClientRect(),a=h.querySelector('.cta').getBoundingClientRect(),i=h.querySelector('img'),s=getComputedStyle(document.querySelector('main')),mr=document.querySelector('main').getBoundingClientRect();return {width:r.width,available:mr.width-parseFloat(s.paddingLeft)-parseFloat(s.paddingRight),height:r.height,cta:a.left>=r.left&&a.right<=r.right+1&&a.bottom<=r.bottom+1,scroll:document.documentElement.scrollWidth,viewport:document.documentElement.clientWidth,image:i.complete&&i.naturalWidth>0,mobileSource:i.currentSrc===h.querySelector('source').srcset}}''');check('B-HERO',f'{theme}/{w}',abs(m['width']-m['available'])<=1 and m['cta'] and m['image'] and m['scroll']<=m['viewport']+1 and m['mobileSource']==(w<768),'Full container; CTA/image; correct source; no global overflow',m)
    set_mode(p,'emerald','light','comfortable');p.set_viewport_size({'width':1440,'height':900});p.wait_for_timeout(150);p.screenshot(path=str(shots/'marketing-desktop.png'),full_page=True,animations='disabled');p.locator('#hero').screenshot(path=str(shots/'marketing-hero.png'),animations='disabled');p.set_viewport_size({'width':390,'height':844});p.wait_for_timeout(150);p.screenshot(path=str(shots/'marketing-mobile.png'),full_page=True,animations='disabled');set_mode(p,'emerald','dark','comfortable');p.wait_for_timeout(150);p.screenshot(path=str(shots/'marketing-dark-mobile.png'),full_page=True,animations='disabled')
    p.emulate_media(forced_colors='none');default=computed(p,'.hero .cta','border-top-style');p.emulate_media(forced_colors='active');forced=[computed(p,'.hero .cta','border-top-style'),computed(p,'.hero .cta','border-top-width'),computed(p,'.hero .cta','border-top-color')];check('V-10-positive','actual forced colors CTA boundary',default=='none' and forced[0]=='solid' and forced[1]!='0px','Visible forced-color border',[default,forced]);p.emulate_media(forced_colors='none');p.locator('#booking button').click();check('B-BOOK','invalid',p.locator('#name-error').is_visible() and p.evaluate('document.activeElement.id')=='name','Error, input focus',p.evaluate('document.activeElement.id'));p.locator('#name').fill('Khách mẫu');p.locator('#booking button').click();check('B-BOOK','valid','Chưa gửi' in p.locator('#booking-status').inner_text(),'Local only',p.locator('#booking-status').inner_text())
    p.set_viewport_size({'width':320,'height':900});p.evaluate("document.documentElement.style.fontSize='200%'; document.querySelector('.hero .cta').textContent='Khám phá trải nghiệm và xem thông tin chi tiết trước khi tiếp tục'");m=p.evaluate('''()=>{const e=document.querySelector('.hero .cta'),r=e.getBoundingClientRect(),h=document.querySelector('.hero').getBoundingClientRect();return{width:document.documentElement.clientWidth,scroll:document.documentElement.scrollWidth,ctaFits:r.right<=h.right+1&&r.bottom<=h.bottom+1,scrollHeight:e.scrollHeight,clientHeight:e.clientHeight}}''');check('B-TEXT-200','marketing long CTA 320px',m['scroll']<=m['width']+1 and m['ctaFits'] and m['scrollHeight']<=m['clientHeight']+1,'Long CTA visible with simulated 200% text',m);check('B-NETWORK','marketing',not log['blocked'] and not log['errors'],'No external network or page errors',log);ctx.close()
if __name__=='__main__':
    ap=argparse.ArgumentParser();ap.add_argument('--fixtures',type=Path,required=True);ap.add_argument('--out',type=Path,required=True);a=ap.parse_args();r=run_browser({n:a.fixtures/n for n in ('marketing','enterprise')},a.out);sys.exit(exit_code(r['status']))
