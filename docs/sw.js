// Cache only public static game assets, never authenticated /game or /ws.
const CACHE='block-letters-v4.3',paths=['./','./index.html','./Block-Letters-Words.txt','./bot-vocabulary.txt','./manifest.webmanifest','./icon.svg','./credits.html'];
const urls=new Set(paths.map(p=>new URL(p,self.registration.scope).href));
self.addEventListener('install',e=>e.waitUntil(caches.open(CACHE).then(c=>c.addAll(paths.map(p=>new URL(p,self.registration.scope).href))).then(()=>self.skipWaiting())));
self.addEventListener('activate',e=>e.waitUntil(caches.keys().then(keys=>Promise.all(keys.filter(k=>k.startsWith('block-letters-v')&&k!==CACHE).map(k=>caches.delete(k)))).then(()=>self.clients.claim())));
self.addEventListener('fetch',e=>{const u=new URL(e.request.url);if(e.request.method!=='GET'||!urls.has(u.origin+u.pathname))return;e.respondWith(fetch(e.request).then(async r=>{if(r.ok&&r.type!=='opaque'){const c=await caches.open(CACHE);await c.put(u.origin+u.pathname,r.clone())}return r}).catch(async()=>{const c=await caches.open(CACHE);return (await c.match(u.origin+u.pathname))||Response.error()}))});
