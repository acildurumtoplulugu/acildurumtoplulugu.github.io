// Acil Durum Topluluğu - internetsiz kullanım için önbellek
const C='adt-v10';
const FILES=['./','index.html','iller.json','logo.svg','favicon.svg','manifest.webmanifest','icon-192.png','icon-512.png','apple-touch-icon.png','en.html','ar.html','kitapcik.pdf','boyama.svg','faults.json','vendor/leaflet/leaflet.js','vendor/leaflet/leaflet.css'];
self.addEventListener('install',e=>{e.waitUntil(caches.open(C).then(c=>c.addAll(FILES)).then(()=>self.skipWaiting()))});
self.addEventListener('activate',e=>{e.waitUntil(caches.keys().then(k=>Promise.all(k.filter(n=>n!==C).map(n=>caches.delete(n)))).then(()=>self.clients.claim()))});
self.addEventListener('fetch',e=>{
  const r=e.request;if(r.method!=='GET')return;
  const u=new URL(r.url);
  if(u.origin===location.origin){
    // önce ağ, olmazsa önbellek: güncel içerik + internetsiz çalışma
    e.respondWith(fetch(r).then(res=>{const cp=res.clone();caches.open(C).then(c=>c.put(r,cp));return res}).catch(()=>caches.match(r,{ignoreSearch:true}).then(m=>m||caches.match('index.html'))));
  }else if(u.hostname==='fonts.googleapis.com'||u.hostname==='fonts.gstatic.com'){
    e.respondWith(caches.match(r).then(m=>m||fetch(r).then(res=>{const cp=res.clone();caches.open(C).then(c=>c.put(r,cp));return res})));
  }
});
