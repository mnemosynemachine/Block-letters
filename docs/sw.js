// Public assets only; never cache authenticated /game or /ws.
const CACHE='block-letters-v4.6.4',paths=['./','./index.html','./Block-Letters-Words.txt','./bot-vocabulary.txt','./manifest.webmanifest','./icon.svg','./brand-symbol.svg','./credits.html','./material-marble.svg','./material-black-marble.svg','./material-wood.svg','./material-felt.svg','./lab-boards.js'];
const urls=new Set(paths.map(p=>new URL(p,self.registration.scope).href));
const fresh=new Set(['./','./index.html','./manifest.webmanifest','./icon.svg','./brand-symbol.svg','./credits.html','./lab-boards.js'].map(p=>new URL(p,self.registration.scope).href));
self.addEventListener('install',e=>e.waitUntil(caches.open(CACHE).then(c=>c.addAll(paths.map(p=>new Request(new URL(p,self.registration.scope),{cache:'reload'})))).then(()=>self.skipWaiting())));
self.addEventListener('activate',e=>e.waitUntil(caches.keys().then(keys=>Promise.all(keys.filter(k=>k.startsWith('block-letters-v')&&k!==CACHE).map(k=>caches.delete(k)))).then(()=>self.clients.claim())));
self.addEventListener('fetch',e=>{
 const u=new URL(e.request.url),key=u.origin+u.pathname;
 if(e.request.method!=='GET'||!urls.has(key))return;
 e.respondWith((fresh.has(key)?fetch(e.request,{cache:'reload'}):fetch(e.request)).then(async r=>{
  if(r.ok&&r.type!=='opaque'){try{const c=await caches.open(CACHE);await c.put(key,r.clone())}catch{}}
  return r
 }).catch(async()=>{const c=await caches.open(CACHE);return (await c.match(key))||Response.error()}))
});
