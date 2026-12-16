/* Cartera · modo sin conexión (service worker).
   - La página (index.html) y lo pequeño (manifiesto, iconos): primero la red; sin red, la última copia guardada.
     Así nunca te quedas atrapado en una versión vieja: con cobertura siempre llega la nueva.
   - lib/ y fonts/ llevan la versión en el nombre del archivo: primero la copia guardada (no cambian nunca).
   - logos/: la copia guardada al momento y, por detrás, se pide otra vez por si ha cambiado.
   - version.txt, la hoja (Google) y todo lo de otros sitios: no se toca, va siempre a la red.
   El nombre de la caché lleva la versión (sw.js?vNNN): al publicar una versión nueva se instala de nuevo y borra las cachés viejas. */
const VERSION = new URL(self.location.href).search.slice(1) || "sin-version";
const CACHE = "cartera-" + VERSION;

self.addEventListener("install", e => {
	e.waitUntil(caches.open(CACHE).then(c => c.add("./").catch(() => {})).then(() => self.skipWaiting()));
});

self.addEventListener("activate", e => {
	e.waitUntil(
		caches
			.keys()
			.then(ks => Promise.all(ks.filter(k => k.startsWith("cartera-") && k !== CACHE).map(k => caches.delete(k))))
			.then(() => self.clients.claim())
	);
});

const guarda = (req, res) => {
	if (res && res.ok && res.type === "basic") {
		const copia = res.clone();
		caches.open(CACHE).then(c => c.put(req, copia)).catch(() => {});
	}
	return res;
};

self.addEventListener("fetch", e => {
	const req = e.request;
	if (req.method !== "GET") return;
	const u = new URL(req.url);
	if (u.origin !== self.location.origin) return;
	const ruta = u.pathname.slice(new URL(self.registration.scope).pathname.length);
	if (ruta === "version.txt" || ruta === "sw.js" || ruta.startsWith("hermano/")) return; // tuyo: la app de tu hermano va aparte
	if (req.mode === "navigate" || ruta === "" || ruta === "index.html") {
		// la página: red primero; sin red, la guardada (sea cual sea la dirección con la que se abrió)
		e.respondWith(
			fetch(req)
				.then(res => {
					if (res && res.ok) {
						const copia = res.clone();
						caches.open(CACHE).then(c => c.put("./", copia)).catch(() => {});
					}
					return res;
				})
				.catch(() => caches.match("./", { cacheName: CACHE }).then(r => r || Response.error()))
		);
		return;
	}
	if (/^(lib|fonts)\//.test(ruta)) {
		e.respondWith(caches.match(req, { cacheName: CACHE }).then(r => r || fetch(req).then(res => guarda(req, res))));
		return;
	}
	if (/^logos\//.test(ruta)) {
		e.respondWith(
			caches.match(req, { cacheName: CACHE }).then(r => {
				const red = fetch(req)
					.then(res => guarda(req, res))
					.catch(() => r || Response.error());
				return r || red;
			})
		);
		return;
	}
	e.respondWith(
		fetch(req)
			.then(res => guarda(req, res))
			.catch(() => caches.match(req, { cacheName: CACHE }).then(r => r || Response.error()))
	);
});
