const CACHE='as-mobile-044-audio-diagnostics';
const ASSETS=['./','./index.html','./atmosphere.css','./app.js','./library-package.js','./fragmentation-package.js','./fonts/Jost.ttf','./manifest.json','./icon.svg','./apple-touch-icon-v2.png'];
self.addEventListener('install',e=>e.waitUntil((async()=>{
    const cache=await caches.open(CACHE);
    await cache.addAll(ASSETS.map(path=>new Request(path,{cache:'reload'})));
    await self.skipWaiting();
})()));
self.addEventListener('fetch',e=>{
    if(e.request.method==='GET'&&new URL(e.request.url).origin===location.origin)
        e.respondWith(caches.open(CACHE).then(cache=>cache.match(e.request)).then(r=>r||fetch(e.request)));
});
self.addEventListener('activate',e=>e.waitUntil((async()=>{
    const keys=await caches.keys();
    await Promise.all(keys.filter(k=>k.startsWith('as-mobile-')&&k!==CACHE).map(k=>caches.delete(k)));
    await self.clients.claim();
})()));
