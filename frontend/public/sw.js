/**
 * The service worker: shows what AstroLog sends with the app closed, and opens its page on a tap.
 * No cache and no fetch: the pages come from AstroLog alone. The words arrive already written.
 */

// A new version takes over at once: there is no old page to keep in step.
self.addEventListener("install", () => self.skipWaiting())
self.addEventListener("activate", (e) => e.waitUntil(self.clients.claim()))

/** What arrived; unreadable: the name alone, since a push that shows nothing loses the permission. */
function letto(dati) {
  try {
    return dati.json()
  } catch {
    return { title: "AstroLog" }
  }
}

self.addEventListener("push", (e) => {
  const { title, body, tag, path } = letto(e.data)
  e.waitUntil(
    self.registration.showNotification(title, {
      body,
      tag,
      renotify: Boolean(tag),
      icon: "/icona-192.png",
      data: { path: path ?? "/" },
    }),
  )
})

/** The window already open goes to the page; none, or one that cannot be moved: a new one. */
async function apri(indirizzo) {
  const [finestra] = await self.clients.matchAll({ type: "window" })
  if (finestra) {
    try {
      await finestra.focus()
      return await finestra.navigate(indirizzo)
    } catch {
      // closed meanwhile, or not ours to move
    }
  }
  return self.clients.openWindow(indirizzo)
}

self.addEventListener("notificationclick", (e) => {
  e.notification.close()
  e.waitUntil(apri(new URL(e.notification.data.path, self.location.origin).href))
})
