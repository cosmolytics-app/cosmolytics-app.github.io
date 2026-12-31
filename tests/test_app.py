"""Run: pip install playwright && playwright install chromium && python tests/test_app.py   (made-up cards only)"""
import http.server,threading,functools,shutil,tempfile,os,json
from playwright.sync_api import sync_playwright
SRC=os.path.dirname(os.path.dirname(os.path.abspath(__file__)));D=tempfile.mkdtemp()
for f in('index.html','sw.js'):shutil.copy(os.path.join(SRC,f),D)
CSV='\ufeffCard,Set,Number,Category,Variant,PSA 10,Total PSA,Gem rate,Snapshot date\r\nTestmon,AAA,1,Cosmos,Blue Box,2,"1,000",0.20%,"Oct 20-27, 2026"\r\nZeromon,AAA,2,Promos,Tin,0,0,,Unknown\r\nFakechu,BBB,3,Stamped,"Red, Box",9,10,90%,2026-12-19*\r\nFakechu,BBB,3,Stamped,"Red, Box",9,10,90%,2026-12-19*\r\n'
tick=1700000000
def cat(t):
    p=D+'/catalog.csv'
    if t is None:
        if os.path.exists(p):os.remove(p)
    else:
        open(p,'w',newline='',encoding='utf-8').write(t)
        # the test server compares dates to the second, so give each version its own second
        global tick;tick+=5;os.utime(p,(tick,tick))
log=[]
class H(http.server.SimpleHTTPRequestHandler):
    def log_message(s,*a):pass
    def do_GET(s):log.append(s.path);super().do_GET()
srv=http.server.ThreadingHTTPServer(('127.0.0.1',0),functools.partial(H,directory=D));P=srv.server_port;threading.Thread(target=srv.serve_forever,daemon=True).start()
bad=0
def ok(n,c,x=''):
    global bad;bad+=not c;print('PASS' if c else 'FAIL',n,'' if c else x)
with sync_playwright() as p:
    b=p.chromium.launch();c=b.new_context(viewport={'width':390,'height':844},accept_downloads=True);g=c.new_page();U=f'http://127.0.0.1:{P}/';reqs=[];errs=[]
    c.on('request',lambda r:reqs.append(r.url));g.on('pageerror',lambda e:errs.append(str(e)));g.on('console',lambda m:errs.append(m.text) if 'Content Security' in m.text else None);g.on('dialog',lambda d:d.accept())
    S=lambda:g.inner_text('#sum')
    cat(None);g.goto(U);g.wait_for_selector('#err:visible');ok('missing catalog shows error',g.locator('#bar').is_hidden() and g.locator('#list li').count()==0)
    cat('<html>oops</html>');g.click('#retry');g.wait_for_timeout(400);ok('broken catalog shows error',g.locator('#err').is_visible(),g.inner_text('#errMsg'))
    g.wait_for_function('navigator.serviceWorker.controller')
    cat(CSV);g.click('#retry');g.wait_for_selector('li h2');ok('retry loads catalog',S().startswith('0 of 3'),S());ok('duplicate reported','1 duplicate' in g.inner_text('#note'))
    ok('gem rates',g.locator('.gem').all_inner_texts()==['0.2%','90.0%','–'],g.locator('.gem').all_inner_texts())
    g.fill('#q','testmon');f=g.locator('li').first
    for k,n in(('raw',3),('psa',2)):
        for _ in range(n):f.locator(f'[data-k={k}][data-d="1"]').click()
    f.locator('[data-k=raw][data-d="-1"]').click();want='1 of 3 cards · 2 raw · 2 PSA 10';ok('counters',S()==want,S())
    g.reload();g.wait_for_selector('li h2');ok('counts survive reload',S()==want,S())
    c.set_offline(True);srv.shutdown();srv.server_close()
    g.reload();g.wait_for_selector('li h2');ok('offline reload',S()==want,S())
    g.fill('#q','red box');ok('offline search',g.locator('li h2').all_inner_texts()==['Fakechu']);g.fill('#q','')
    g.select_option('#sort','name');ok('offline sort',g.locator('li h2').all_inner_texts()==['Fakechu','Testmon','Zeromon'])
    g.select_option('#mine','own');ok('offline filter',g.locator('li h2').all_inner_texts()==['Testmon']);g.select_option('#mine','')
    with g.expect_download() as d:g.click('#exp')
    d.value.save_as(D+'/b.json');ok('offline backup',json.load(open(D+'/b.json'))['mine']=={'aaa|1|blue box':{'raw':2,'psa':2}})
    g.evaluate('localStorage.clear()');g.reload();g.wait_for_selector('li h2');ok('cleared',S().startswith('0 of 3'))
    g.set_input_files('#file',D+'/b.json');g.wait_for_timeout(300);ok('restore exact',S()==want,S())
    open(D+'/x.json','w').write('{"app":"other","mine":{}}');g.set_input_files('#file',D+'/x.json');g.wait_for_timeout(200);ok('foreign backup rejected',S()==want)
    g.click('#priv');ok('privacy page',g.locator('#dlg').is_visible());g.screenshot(path=D+'/priv.png');g.click('#dX')
    c.set_offline(False);srv=http.server.ThreadingHTTPServer(('127.0.0.1',P),functools.partial(H,directory=D));threading.Thread(target=srv.serve_forever,daemon=True).start()
    cat('broken');g.reload();g.wait_for_timeout(500);g.reload();g.wait_for_selector('li h2');ok('broken update keeps saved catalog',S()==want,S())
    cat(CSV+'Newmon,CCC,4,Cosmos,Tin,1,2,50%,Dec 2026\r\n');g.reload();g.wait_for_timeout(600);g.reload();g.wait_for_selector('li h2');ok('background update appears next open','of 4' in S(),S())
    ok('other sites blocked',g.evaluate("fetch('https://example.com').then(()=>false,()=>true)"))
    ok('no sideways scroll',g.evaluate('document.documentElement.scrollWidth')<=390);g.screenshot(path=D+'/app.png')
    got=g.evaluate('''()=>[['WHT',1,'x'],['ZZZ',1,'x'],['PAL',10,'x'],['PAL',9,'b'],['PAL',9,'a'],['PPS',3,'Prize Pack'],['SVI',5,'x'],['SVP',20,'x'],['SVP',3,'x']].map(([set,n,v])=>({set,num:''+n,v,cat:'',name:'n'})).sort(S.binder).map(c=>c.set+c.num+c.v).join(' ')''')
    ok('binder order',got=='SVP3x SVP20x PPS3Prize Pack SVI5x PAL9a PAL9b PAL10x WHT1x ZZZ1x',got)
    # the widest count must fit in the narrowest tile, and the grid must fill wider screens
    g.evaluate("mine[cards[0].id]={raw:9999,psa:9999};render()")
    for w,n in((320,1),(390,1),(768,3),(1280,4)):
        g.set_viewport_size({'width':w,'height':844})
        r=g.evaluate('''()=>{const l=[...document.querySelectorAll('#list li')],y=l[0].offsetTop;return{cols:l.filter(e=>e.offsetTop===y).length,fits:document.documentElement.scrollWidth<=innerWidth&&l.every(e=>e.scrollWidth<=e.clientWidth),tap:[...document.querySelectorAll('.st button')].every(b=>b.offsetWidth>=44&&b.offsetHeight>=44)}}''')
        ok(f'grid at {w}px',r=={'cols':n,'fits':True,'tap':True},r)
    own={'/','/index.html','/sw.js','/catalog.csv','/catalog.csv?fresh=1','/images.csv'}
    ok('only own files requested',set(log)<=own and all(u.startswith((U,'blob:','data:')) or 'example.com' in u for u in reqs),(set(log),set(reqs)))
    errs=[e for e in errs if 'example.com' not in e];ok('no page errors',not errs,errs);b.close()
print('shots',D);raise SystemExit(bool(bad))
