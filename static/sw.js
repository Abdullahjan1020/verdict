const CACHE_NAME = "verdict-static-v2";
// Bump the version whenever static files change.
const CORE_FILES = [
  "/offline",
  "/static/css/app.css",
  "/static/js/api.js",
  "/static/js/pwa.js",
  "/static/icons/icon-192.png",
  "/static/icons/icon-512.png",
];

self.addEventListener("install", function (event) {
  event.waitUntil(
    caches
      .open(CACHE_NAME)
      .then(function (cache) {
        return cache.addAll(CORE_FILES);
      })
      .then(function () {
        return self.skipWaiting();
      })
  );
});

self.addEventListener("activate", function (event) {
  event.waitUntil(
    caches.keys().then(function (cacheNames) {
      return Promise.all(
        cacheNames.map(function (cacheName) {
          if (cacheName !== CACHE_NAME) {
            return caches.delete(cacheName);
          }
          return Promise.resolve();
        })
      );
    }).then(function () {
      return self.clients.claim();
    })
  );
});

self.addEventListener("fetch", function (event) {
  const request = event.request;
  if (request.method !== "GET") {
    return;
  }

  const url = new URL(request.url);
  if (url.origin !== self.location.origin) {
    return;
  }
  if (url.pathname.startsWith("/api/")) {
    return;
  }

  if (request.mode === "navigate") {
    event.respondWith(
      fetch(request).catch(function () {
        return caches.match("/offline");
      })
    );
    return;
  }

  if (url.pathname.startsWith("/static/")) {
    event.respondWith(
      caches.open(CACHE_NAME).then(function (cache) {
        return fetch(request).then(function (networkResponse) {
            if (networkResponse.ok) {
              return cache.put(request, networkResponse.clone()).then(function () {
                return networkResponse;
              });
            }
            return networkResponse;
          }).catch(function (networkError) {
            return cache.match(request).then(function (cachedResponse) {
              if (cachedResponse) {
                return cachedResponse;
              }
              throw networkError;
            });
          });
      })
    );
  }
});
