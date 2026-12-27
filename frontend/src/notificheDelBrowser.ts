/**
 * Le notifiche viste dal browser: se puo' riceverle, e come ci si iscrive (Push API, W3C). Cosa
 * mandare e a chi lo sa AstroLog (`/api/v1/notifications`).
 */

import { api } from "./api/client"
import type { components } from "./api/schema"

/** Why this browser cannot receive them, or that it can. */
export type Possibilita =
  /** Reached without https and not from its own PC: the browser hides the service worker. */
  | "insicuro"
  /** An iPhone or iPad in a tab: only the app on the Home screen receives (WebKit, iOS 16.4). */
  | "da-aggiungere"
  | "assente"
  | "negato"
  | "si"

/** An iPhone or iPad; an iPad says it is a Mac, and no Mac has a screen to touch. */
function diApple(): boolean {
  const { userAgent, maxTouchPoints } = navigator
  return /iPhone|iPad/.test(userAgent) || (/Macintosh/.test(userAgent) && maxTouchPoints > 1)
}

/** What this browser can do now. */
export function possibilita(): Possibilita {
  if (!window.isSecureContext) return "insicuro"
  if (!("serviceWorker" in navigator && "PushManager" in window && "Notification" in window))
    return diApple() ? "da-aggiungere" : "assente"
  return Notification.permission === "denied" ? "negato" : "si"
}

/** The address its maker's service gave this browser; null: it never said yes, or took it back. */
export async function iscrizione(): Promise<PushSubscription | null> {
  if (possibilita() !== "si" || Notification.permission !== "granted") return null
  const registrato = await navigator.serviceWorker.getRegistration("/")
  return (await registrato?.pushManager.getSubscription()) ?? null
}

/** Base64url as bytes, the form every browser takes the key in. */
function inByte(testo: string): Uint8Array<ArrayBuffer> {
  const grezzo = atob(testo.replaceAll("-", "+").replaceAll("_", "/"))
  return Uint8Array.from(grezzo, (c) => c.charCodeAt(0))
}

/** What AstroLog needs to write to this browser. */
export type Iscrizione = components["schemas"]["DeviceIn"]

/** Asks the permission and subscribes; null: the user said no. Called from a tap: iOS asks only
 *  then. A subscription made with another key is dead, and is made again. */
export async function iscrivi(chiave: string): Promise<Iscrizione | null> {
  if ((await Notification.requestPermission()) !== "granted") return null
  await navigator.serviceWorker.register("/sw.js")
  const { pushManager } = await navigator.serviceWorker.ready
  await (await pushManager.getSubscription())?.unsubscribe()
  const fatta = await pushManager.subscribe({
    userVisibleOnly: true,
    applicationServerKey: inByte(chiave),
  })
  return inDati(fatta)
}

/** This browser, just in with the password, says again where it receives: taken off the list, it
 *  receives no more. Nothing for one that never said yes. */
export async function ripetiIscrizione(): Promise<void> {
  const gia = await iscrizione()
  if (gia) await api.POST("/api/v1/notifications/devices", { body: inDati(gia) })
}

/** A subscription as AstroLog takes it. */
function inDati(iscritta: PushSubscription): Iscrizione {
  const { endpoint, keys } = iscritta.toJSON()
  return { endpoint: endpoint ?? "", p256dh: keys?.["p256dh"] ?? "", auth: keys?.["auth"] ?? "" }
}
