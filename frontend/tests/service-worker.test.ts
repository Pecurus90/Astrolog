/**
 * Il service worker (`public/sw.js`, passo 44.7.1.2): cosa mostra di cio' che arriva, e dove porta
 * un tocco. Gira com'e' servito, in un ambiente finto.
 */
import { readFileSync } from "node:fs"
import { runInNewContext } from "node:vm"
import { beforeEach, describe, expect, it, vi } from "vitest"

const SORGENTE = readFileSync(new URL("../public/sw.js", import.meta.url), "utf-8")

type Evento = { waitUntil: (p: Promise<unknown>) => void; [altro: string]: unknown }
let ascolta: Record<string, (e: Evento) => void>
let finestre: { focus: () => Promise<void>; navigate: (u: string) => Promise<void> }[]
const showNotification = vi.fn(async () => {})
const openWindow = vi.fn(async () => {})

beforeEach(() => {
  ascolta = {}
  finestre = []
  showNotification.mockClear()
  openWindow.mockClear()
  const self = {
    addEventListener: (nome: string, f: (e: Evento) => void) => (ascolta[nome] = f),
    skipWaiting: vi.fn(),
    registration: { showNotification },
    clients: { claim: vi.fn(async () => {}), matchAll: async () => finestre, openWindow },
    location: { origin: "http://localhost:8765" },
  }
  runInNewContext(SORGENTE, { self, URL, Boolean })
})

/** Manda un evento e aspetta cio' che il service worker ha chiesto di aspettare. */
async function manda(nome: string, dentro: object) {
  let attesa: Promise<unknown> = Promise.resolve()
  ascolta[nome]?.({ ...dentro, waitUntil: (p) => (attesa = p) })
  await attesa
}

const tocco = (path: string) => {
  const close = vi.fn()
  return { close, dentro: { notification: { close, data: { path } } } }
}

describe("service worker", () => {
  it("mostra titolo e testo com'erano scritti, e tiene la pagina da aprire", async () => {
    const data = {
      json: () => ({ title: "Sequenza finita", body: "42 frame", tag: "a", path: "/torre" }),
    }
    await manda("push", { data })
    expect(showNotification).toHaveBeenCalledWith("Sequenza finita", {
      body: "42 frame",
      tag: "a",
      renotify: true,
      icon: "/icona-192.png",
      data: { path: "/torre" },
    })
  })

  it("qualcosa si mostra sempre, o il telefono toglie il permesso", async () => {
    await manda("push", { data: null })
    expect(showNotification).toHaveBeenCalledWith(
      "AstroLog",
      expect.objectContaining({ renotify: false, data: { path: "/" } }),
    )
  })

  it("un tocco porta alla pagina la finestra gia' aperta", async () => {
    const finestra = { focus: vi.fn(async () => {}), navigate: vi.fn(async () => {}) }
    finestre = [finestra]
    const { close, dentro } = tocco("/torre")
    await manda("notificationclick", dentro)
    expect(close).toHaveBeenCalled()
    expect(finestra.navigate).toHaveBeenCalledWith("http://localhost:8765/torre")
    expect(openWindow).not.toHaveBeenCalled()
  })

  it("senza finestra, o se non si lascia portare, ne apre una", async () => {
    await manda("notificationclick", tocco("/torre").dentro)
    finestre = [{ focus: async () => {}, navigate: () => Promise.reject(new Error("no")) }]
    await manda("notificationclick", tocco("/meteo").dentro)
    expect(openWindow.mock.calls).toEqual([
      ["http://localhost:8765/torre"],
      ["http://localhost:8765/meteo"],
    ])
  })
})
