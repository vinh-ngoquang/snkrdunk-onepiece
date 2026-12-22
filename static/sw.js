// Web app "Kho Báu": luôn lấy bản mới nhất khi có mạng, mất mạng thì dùng bản đã lưu lần trước.
const CACHE = 'khobau-v4';
const CORE = ['./', 'index.html', 'manifest.webmanifest', 'kb-192.png'];

self.addEventListener('install', e => {
  e.waitUntil(caches.open(CACHE).then(c => c.addAll(CORE)).then(() => self.skipWaiting()));
});

self.addEventListener('activate', e => {
  e.waitUntil(caches.keys()
    .then(ks => Promise.all(ks.filter(k => k !== CACHE).map(k => caches.delete(k))))
    .then(() => self.clients.claim()));
});

self.addEventListener('fetch', e => {
  const req = e.request;
  if (req.method !== 'GET') return;
  const url = new URL(req.url);
  const same = url.origin === self.location.origin;
  const font = url.hostname === 'fonts.googleapis.com' || url.hostname === 'fonts.gstatic.com';
  if (!same && !font) return;               // ảnh thẻ, bộ đếm lượt xem...: để trình duyệt tự xử lý
  if (same && url.pathname.endsWith('.csv')) return;  // file CSV lớn: không lưu
  e.respondWith(
    fetch(req).then(res => {
      if (res.ok || res.type === 'opaque') {
        const copy = res.clone();
        // trang có ?bộ-lọc vẫn chỉ lưu một bản
        caches.open(CACHE).then(c => c.put(req.mode === 'navigate' ? 'index.html' : req, copy));
      }
      return res;
    }).catch(() => caches.match(req, {ignoreSearch: true})
      .then(r => r || (req.mode === 'navigate' ? caches.match('index.html') : undefined)))
  );
});
