// Service worker — caches everything for full offline use
const CACHE_NAME = 'thailand-2027-v15';
// './' rather than 'index.html': Cloudflare redirects /index.html to /,
// and Safari refuses to render a redirected response served by a SW.
const ASSETS = [
  './',
  'manifest.json',
  'icon-192.png',
  'icon-512.png',
  'icon-maskable-512.png',
  'apple-touch-icon.png'
];

// Rebuild a redirected response as a plain one so it is safe to cache and
// to hand back for navigations.
function clean(response) {
  if (!response || !response.redirected) return Promise.resolve(response);
  return response.blob().then(function(body) {
    return new Response(body, {
      status: response.status,
      statusText: response.statusText,
      headers: response.headers
    });
  });
}

// Install: cache all assets
self.addEventListener('install', function(event) {
  event.waitUntil(
    caches.open(CACHE_NAME).then(function(cache) {
      return Promise.all(ASSETS.map(function(url) {
        return fetch(url, { cache: 'reload' }).then(clean).then(function(response) {
          if (!response.ok) throw new Error('Failed to cache ' + url);
          return cache.put(url, response);
        });
      }));
    }).then(function() {
      return self.skipWaiting();
    })
  );
});

// Activate: clean old caches
self.addEventListener('activate', function(event) {
  event.waitUntil(
    caches.keys().then(function(keys) {
      return Promise.all(
        keys.filter(function(k) { return k !== CACHE_NAME; })
            .map(function(k) { return caches.delete(k); })
      );
    }).then(function() {
      return self.clients.claim();
    })
  );
});

// Fetch: cache-first, fall back to network
self.addEventListener('fetch', function(event) {
  // Never cache the shared-data API — always hit the network so edits
  // made on other devices show up.
  if (new URL(event.request.url).pathname.startsWith('/api/')) {
    event.respondWith(fetch(event.request));
    return;
  }

  event.respondWith(
    caches.match(event.request).then(function(cached) {
      if (cached) return clean(cached);
      return fetch(event.request).then(clean).then(function(response) {
        // Cache new same-origin GET responses
        if (event.request.method === 'GET' && response && response.status === 200 &&
            new URL(event.request.url).origin === self.location.origin) {
          var clone = response.clone();
          caches.open(CACHE_NAME).then(function(cache) { cache.put(event.request, clone); });
        }
        return response;
      }).catch(function() {
        // Offline fallback: serve index for navigations
        if (event.request.mode === 'navigate') {
          return caches.match('./');
        }
      });
    })
  );
});
