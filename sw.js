// App service worker: makes the app installable on mobile and lets pages
// and the latest text open without a connection. Always checks the network first
// (episodes change every day) and uses cached content only if the network fails.
// MP3 files are not cached: each weighs about 10 MB.
const CACHE = "ldc-v3";  // changing the number forces phones to download everything again

self.addEventListener("install", evento => {
  evento.waitUntil(caches.open(CACHE).then(c => c.addAll(["./", "escuchar.html", "episodios.json"])));
  self.skipWaiting();
});

self.addEventListener("activate", evento => {
  evento.waitUntil(caches.keys().then(claves =>
    Promise.all(claves.filter(c => c !== CACHE).map(c => caches.delete(c)))));
  self.clients.claim();
});

self.addEventListener("fetch", evento => {
  const url = new URL(evento.request.url);
  if (evento.request.method !== "GET" || url.origin !== location.origin || url.pathname.endsWith(".mp3")) return;
  evento.respondWith(
    fetch(evento.request).then(respuesta => {
      if (respuesta.ok) {
        const copia = respuesta.clone();
        caches.open(CACHE).then(c => c.put(evento.request, copia));
      }
      return respuesta;
    }).catch(() => caches.match(evento.request, { ignoreSearch: url.pathname.endsWith("escuchar.html") }))
  );
});
