/* צעד צעד — עבודה לא מקוונת. מעלים את VERSION בכל עדכון של האפליקציה. */
const VERSION = 'tzaad-v4';
const SHELL = [
  './', 'index.html', 'manifest.webmanifest',
  'css/fonts.css', 'css/app.css',
  'js/data.js', 'js/logic.js', 'js/store.js', 'js/timer.js', 'js/ui.js',
  'js/views.js', 'js/sheets.js', 'js/player.js', 'js/pages.js', 'js/remind.js', 'js/app.js',
  'fonts/karantina-700-hebrew.woff2', 'fonts/karantina-700-latin.woff2',
  'fonts/ibm-plex-sans-hebrew-400-hebrew.woff2', 'fonts/ibm-plex-sans-hebrew-400-latin.woff2',
  'fonts/ibm-plex-sans-hebrew-500-hebrew.woff2', 'fonts/ibm-plex-sans-hebrew-500-latin.woff2',
  'fonts/ibm-plex-sans-hebrew-600-hebrew.woff2', 'fonts/ibm-plex-sans-hebrew-600-latin.woff2',
  'fonts/ibm-plex-sans-hebrew-700-hebrew.woff2', 'fonts/ibm-plex-sans-hebrew-700-latin.woff2',
  'icons/icon.svg', 'icons/icon-192.png', 'icons/icon-512.png', 'icons/icon-maskable.png', 'icons/apple-touch-icon.png'
];

self.addEventListener('install', (event) => {
  event.waitUntil(caches.open(VERSION).then((cache) => cache.addAll(SHELL)).then(() => self.skipWaiting()));
});

self.addEventListener('activate', (event) => {
  event.waitUntil(
    caches.keys()
      .then((keys) => Promise.all(keys.filter((k) => k !== VERSION).map((k) => caches.delete(k))))
      .then(() => self.clients.claim())
  );
});

/* קודם מהרשת (כדי לקבל עדכונים), ואם אין חיבור, מהעותק השמור */
self.addEventListener('fetch', (event) => {
  const req = event.request;
  if (req.method !== 'GET' || new URL(req.url).origin !== self.location.origin) return;
  event.respondWith(
    fetch(req)
      .then((res) => {
        if (res && res.ok) {
          const copy = res.clone();
          caches.open(VERSION).then((cache) => cache.put(req, copy));
        }
        return res;
      })
      .catch(() => caches.match(req, { ignoreSearch: true }).then((hit) => hit || caches.match('index.html')))
  );
});

/* לחיצה על תזכורת: חוזרים לאפליקציה הפתוחה, או פותחים אותה, במסך המתאים */
self.addEventListener('notificationclick', (event) => {
  const tab = (event.notification.data && event.notification.data.tab) || 'today';
  event.notification.close();
  event.waitUntil(
    self.clients.matchAll({ type: 'window', includeUncontrolled: true }).then((list) => {
      const open = list.find((c) => new URL(c.url).origin === self.location.origin);
      if (open) { open.postMessage({ type: 'tz-remind', tab: tab }); return open.focus(); }
      return self.clients.openWindow('./#' + tab);
    })
  );
});
