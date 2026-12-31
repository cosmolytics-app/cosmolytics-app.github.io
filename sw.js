// Saved copy first, then update in the background. Only touches caches named cosmolytics-*.
const C='cosmolytics-v2',CAT='catalog.csv',PIC='images.csv',KEEP='cosmolytics-images-v1',U=p=>new URL(p,self.registration.scope).href;
async function update(key){
  const r=await fetch(key,{cache:'no-cache'});
  if(!r.ok)return r;
  // Never replace a good saved catalog with a broken file.
  if(key===U(CAT)&&!/snapshot date/i.test((await r.clone().text()).split('\n')[0]))return r;
  if(key===U(PIC)&&!/image url/i.test((await r.clone().text()).split('\n')[0]))return r;
  await (await caches.open(C)).put(key,r.clone());return r}
self.addEventListener('install',e=>e.waitUntil(update(U('./')).then(r=>{if(!r.ok)throw Error('app')}).then(()=>Promise.all([CAT,PIC].map(f=>update(U(f)).catch(()=>{})))).then(()=>self.skipWaiting())));
self.addEventListener('activate',e=>e.waitUntil(caches.keys().then(k=>Promise.all(k.filter(x=>x.startsWith('cosmolytics-')&&x!==C&&x!==KEEP).map(x=>caches.delete(x)))).then(()=>self.clients.claim())));
self.addEventListener('fetch',e=>{const u=new URL(e.request.url);
  if(e.request.method!=='GET'||u.origin!==location.origin)return;
  const key=u.href===U('./')||u.pathname===new URL(U('index.html')).pathname||u.pathname===new URL(U('./')).pathname?U('./'):u.pathname===new URL(U(CAT)).pathname?U(CAT):u.pathname===new URL(U(PIC)).pathname?U(PIC):null;
  if(!key)return;
  const net=update(key);e.waitUntil(net.catch(()=>{}));
  const saved=caches.open(C).then(c=>c.match(key));
  e.respondWith(u.searchParams.has('fresh')?net.then(async r=>r.ok?r:(await saved)||r).catch(async()=>(await saved)||Response.error()):saved.then(r=>r||net).catch(()=>Response.error()))});
