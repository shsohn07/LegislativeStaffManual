/* 보좌진 A to Z: 새 내용을 먼저 받고, 인터넷이 없으면 저장해 둔 화면을 보여 준다 */
const C='atoz-v2';
self.addEventListener('install',e=>{self.skipWaiting()});
self.addEventListener('activate',e=>{e.waitUntil(self.clients.claim())});
self.addEventListener('fetch',e=>{
  const r=e.request;
  if(r.method!=='GET'||new URL(r.url).origin!==self.location.origin)return;
  /* 화면 본문(index.html)은 브라우저 저장본을 거치지 않고 항상 새로 받는다: 고친 내용이 바로 보이게 */
  const doc=r.mode==='navigate'||r.destination==='document';
  e.respondWith((doc?fetch(r.url,{cache:'no-store',credentials:'same-origin'}):fetch(r)).then(res=>{
    if(res&&res.ok){const c=res.clone();caches.open(C).then(x=>x.put(r,c))}
    return res;
  }).catch(()=>caches.match(r,{ignoreSearch:true}).then(m=>m||caches.match('./'))));
});
