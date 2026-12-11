// Acil Durum Topluluğu - internetsiz kullanım için önbellek
const C='adt-v29', T='adt-tiles';
const FILES=['./','index.html','iller.json','logo.svg','favicon.svg','manifest.webmanifest','icon-192.png','icon-512.png','apple-touch-icon.png','en.html','ar.html','kitapcik.pdf','boyama.svg','faults.json','vendor/leaflet/leaflet.js','vendor/leaflet/leaflet.css','img/kanama.svg','img/kirik.svg','img/yanik.svg','img/kpr.svg','img/edc.svg','img/pusula.svg','img/buz.svg','img/trafik.svg','img/soba.svg','img/tsunami.svg','img/sondurucu-adimlar.svg','img/sondurucu-parcalar.svg','img/dugum/basit.svg','img/dugum/sekiz.svg','img/dugum/sekiz_ilmik.svg','img/dugum/izbarco.svg','img/dugum/kazik.svg','img/dugum/tamtur.svg','img/dugum/gergi.svg','img/dugum/camadan.svg','img/dugum/yoma.svg','img/dugum/prusik.svg','img/sebze/domates.svg','img/sebze/biber.svg','img/sebze/fasulye.svg','img/sebze/patates.svg','img/sebze/marul.svg','img/sebze/ispanak.svg','img/sebze/kabak.svg','img/sebze/sogan.svg','img/sebze/sarimsak.svg','img/sebze/otlar.svg','img/sebze/saksi.svg','img/sebze/kompost.svg','img/sebze/sulama.svg','img/sebze/tohum.svg','img/sebze/derinlik.svg','og-image.png'];
self.addEventListener('install',e=>{e.waitUntil(caches.open(C).then(c=>c.addAll(FILES)).then(()=>self.skipWaiting()))});
self.addEventListener('activate',e=>{e.waitUntil(caches.keys().then(k=>Promise.all(k.filter(n=>n!==C&&n!==T).map(n=>caches.delete(n)))).then(()=>self.clients.claim()))});
// Ağ yavaşsa (4 sn) önbellekten aç: zayıf bağlantıda da hızlı çalışsın
const timeout=(p,ms)=>new Promise((ok,no)=>{const t=setTimeout(no,ms);p.then(r=>{clearTimeout(t);ok(r)},e=>{clearTimeout(t);no(e)})});
async function trimTiles(){const c=await caches.open(T);const k=await c.keys();for(let i=0;i<k.length-400;i++)await c.delete(k[i])}
self.addEventListener('fetch',e=>{
  const r=e.request;if(r.method!=='GET')return;
  const u=new URL(r.url);
  if(u.origin===location.origin){
    // Sayfa ve kod dosyaları tarayıcı önbelleğini atlayarak her seferinde sunucudan istenir
    const nav=r.mode==='navigate'||/\/(index\.html)?$|\.(js|json|webmanifest)$/.test(u.pathname);
    const net=fetch(r,nav?{cache:'no-store'}:{}).then(res=>{if(res.ok){const cp=res.clone();caches.open(C).then(c=>c.put(r,cp))}return res});
    e.respondWith(timeout(net,nav?9000:4000).catch(()=>caches.match(r,{ignoreSearch:true}).then(m=>m||net.catch(()=>caches.match('index.html')))));
  }else if(u.hostname==='fonts.googleapis.com'||u.hostname==='fonts.gstatic.com'){
    e.respondWith(caches.match(r).then(m=>m||fetch(r).then(res=>{const cp=res.clone();caches.open(C).then(c=>c.put(r,cp));return res})));
  }else if(u.hostname==='tile.openstreetmap.org'){
    // Gezilen harita parçalarını sakla (en fazla 400): internetsiz de görünsün
    e.respondWith(caches.match(r).then(m=>m||fetch(r).then(res=>{const cp=res.clone();caches.open(T).then(c=>c.put(r,cp)).then(trimTiles);return res})));
  }
});
