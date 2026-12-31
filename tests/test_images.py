"""Card images. Run: python tests/test_images.py   (made-up cards, and a fake image host: nothing is downloaded from TCGdex)"""
import re,http.server,threading,functools,shutil,tempfile,os,base64
from playwright.sync_api import sync_playwright
SRC=os.path.dirname(os.path.dirname(os.path.abspath(__file__)));D=tempfile.mkdtemp()
for f in('index.html','sw.js'):shutil.copy(os.path.join(SRC,f),D)
def put(n,t):open(D+'/'+n,'w',newline='',encoding='utf-8').write(t)
put('catalog.csv','Card,Set,Number,Category,Variant,PSA 10,Total PSA,Gem rate,Snapshot date\n'+''.join(f'Mon{i},AAA,{i},Cosmos,Tin,1,{i+1},,Unknown\n' for i in range(1,31)))
H0='https://assets.tcgdex.net/';urls=[f'{H0}t/{i}.webp' for i in range(1,29)]
put('images.csv','Set,Number,Variant,Image URL\n'+''.join(f'AAA,{i+1},Tin,{u}\n' for i,u in enumerate(urls))+'AAA,29,Tin,https://evil.example/x.webp\n')
PNG=base64.b64decode('iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVR42mNk+M9QDwADhgGAWjR9awAAAABJRU5ErkJggg==')
class H(http.server.SimpleHTTPRequestHandler):
    def log_message(s,*a):pass
srv=http.server.ThreadingHTTPServer(('127.0.0.1',0),functools.partial(H,directory=D));threading.Thread(target=srv.serve_forever,daemon=True).start()
bad=0
def ok(n,c,x=''):
    global bad;bad+=not c;print('PASS' if c else 'FAIL',n,'' if c else x)
with sync_playwright() as p:
    b=p.chromium.launch();c=b.new_context(viewport={'width':390,'height':844});g=c.new_page();U=f'http://127.0.0.1:{srv.server_port}/';hits=[];errs=[];down=[False]
    def host(r):
        hits.append(r.request.url)
        r.abort() if down[0] else r.fulfill(body=PNG,content_type='image/png',headers={'Access-Control-Allow-Origin':'*'})
    c.route(lambda u:not u.startswith((U,'blob:','data:')),host);g.on('pageerror',lambda e:errs.append(str(e)))
    shown=lambda:g.evaluate("[...document.querySelectorAll('img.pic')].filter(i=>i.complete&&i.naturalWidth).length")
    said=lambda pg,rx:pg.locator('#imgMsg',has_text=re.compile(rx)).wait_for()  # wait_for_function is blocked by the app's CSP
    done=lambda:said(g,'^Images from|unavailable')
    g.goto(U);g.wait_for_selector('li h2');g.evaluate('navigator.serviceWorker.ready.then(()=>true)');g.wait_for_timeout(300)
    ok('no hide option without images',g.locator('#hideBox').is_hidden())
    ok('images off by default, image host not contacted',not hits and g.locator('.pic').count()==0,hits)
    g.fill('#q','mon7');g.locator('[data-k=raw][data-d="1"]').first.click();g.fill('#q','');g.select_option('#mine','own')
    down[0]=True;g.check('#pics');done();ok('image host down: cards still work',g.locator('li h2').count()==1 and 'could not be loaded' in g.inner_text('#imgMsg'),g.inner_text('#imgMsg'))
    down[0]=False;hits.clear();g.reload();g.wait_for_selector('li h2');g.select_option('#mine','own');done();g.wait_for_timeout(200)
    ok('same full download whatever the filter or counts',sorted(hits)==sorted(urls),hits)
    ok('no count in any image request',not any('mon' in u.lower() or '?' in u for u in hits))
    ok('image shown',shown()==1,shown());g.select_option('#mine','');g.wait_for_timeout(200)
    ok('placeholder when no image, other hosts ignored',shown()==28 and g.locator('div.pic').count()==2,(shown(),g.locator('div.pic').count()))
    for w in(320,390,768,1280):
        g.set_viewport_size({'width':w,'height':844});ok(f'fits at {w}px',g.evaluate("document.documentElement.scrollWidth<=innerWidth&&[...document.querySelectorAll('#list li')].every(e=>e.scrollWidth<=e.clientWidth)"))
    g.check('#hide');vis=lambda s:g.locator(s).first.is_visible()
    for w,n in((320,2),(390,3),(1280,7)):
        g.set_viewport_size({'width':w,'height':844});r=g.evaluate('''()=>{const l=[...document.querySelectorAll('#list li')];return[l.filter(e=>e.offsetTop===l[0].offsetTop).length,document.documentElement.scrollWidth<=innerWidth&&l.every(e=>e.scrollWidth<=e.clientWidth)]}''')
        ok(f'data hidden at {w}px',r==[n,True] and vis('img.pic') and vis('li h2') and not(vis('dl') or vis('.mine') or vis('.chk')),r)
    hits.clear();g.evaluate("navigator.serviceWorker.getRegistration().then(r=>r.update())")
    c.set_offline(True);g.reload();g.wait_for_selector('li h2');done();g.wait_for_timeout(200);ok('images work offline without new requests',shown()==28 and not hits,(shown(),len(hits)))
    ok('hide choice survives reload',not vis('dl') and g.is_checked('#hide'))
    c.set_offline(False);g.uncheck('#pics');g.wait_for_timeout(200)
    ok('data returns when images are off',vis('dl') and vis('.mine') and g.locator('#hideBox').is_hidden())
    ok('turning off deletes saved images',g.locator('.pic').count()==0 and not g.evaluate("caches.has('cosmolytics-images-v1')"))
    g.reload();g.wait_for_selector('li h2');g.wait_for_timeout(300);ok('stays off, counts kept',not hits and g.inner_text('#sum').startswith('1 of 30'),g.inner_text('#sum'))
    put('images.csv','<html>oops</html>');c2=b.new_context();h=c2.new_page();h.goto(U);h.wait_for_selector('li h2');h.check('#pics');said(h,'unavailable');ok('broken images.csv never blocks the app',h.locator('li h2').count()==30)
    ok('no page errors',not errs,errs);b.close()
raise SystemExit(bool(bad))
