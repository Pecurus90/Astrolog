// @vitest-environment jsdom
/**
 * Impostazioni, **Notifiche** (passo 44.7.1.2, notifiche.md par. 3): questo browser che si iscrive,
 * si spegne o dice perche' non puo'; i dispositivi; la prova, con l'esito di ognuno.
 */
import { fireEvent, screen, waitFor, within } from "@testing-library/react"
import { afterEach, describe, expect, it, vi } from "vitest"

import {
  SALUTE,
  SPINA,
  STANOTTE,
  apriImpostazioni,
  disegna,
  impostazioni,
  pulisci,
  rispondi,
  scritture,
  violazioni,
} from "./banco"

afterEach(() => {
  pulisci()
  vi.unstubAllGlobals()
  Reflect.deleteProperty(navigator, "serviceWorker")
})

const VIA = "/api/v1/notifications"
const MIO = "https://fcm.googleapis.com/fcm/send/il-mio-indirizzo-finto"
const CHIAVE = "BA-_" // tre byte: 4, 15, 191
const chrome = { id: 1, browser: "Chrome", system: "Windows", added_at: "2026-12-01T10:00:00.000Z",
  endpoint_end: MIO.slice(-16) } // prettier-ignore
const iphone = { id: 2, browser: "Safari", system: "iPhone", added_at: "2026-12-20T10:00:00.000Z",
  endpoint_end: "un-altro-del-tut" } // prettier-ignore
const ignoto = { ...iphone, id: 3, browser: null, system: null, endpoint_end: "nessuno-lo-sa-qu" }

type Browser = {
  permesso?: NotificationPermission
  risponde?: NotificationPermission
  iscritto?: string | null
  sicuro?: boolean
  service?: boolean
  rotto?: boolean
}

/** Un browser finto: permesso, iscrizione, service worker. */
function browser(b: Browser = {}) {
  let iscritto = b.iscritto ?? null
  const fatta = (endpoint: string) => ({
    endpoint,
    unsubscribe: vi.fn(async () => {
      iscritto = null
      return true
    }),
    toJSON: () => ({ endpoint, keys: { p256dh: "P", auth: "A" } }),
  })
  const subscribe = vi.fn(async (_: PushSubscriptionOptionsInit) => {
    if (b.rotto) throw new Error("push service error")
    iscritto = MIO
    return fatta(MIO)
  })
  const pushManager = {
    subscribe,
    getSubscription: async () => (iscritto ? fatta(iscritto) : null),
  }
  const register = vi.fn(async (_: string) => ({ pushManager }))
  const notification = {
    permission: b.permesso ?? "default",
    requestPermission: async () => (notification.permission = b.risponde ?? "granted"),
  }
  vi.stubGlobal("isSecureContext", b.sicuro ?? true)
  vi.stubGlobal("Notification", notification)
  if (b.service !== false) {
    vi.stubGlobal("PushManager", class {})
    Object.defineProperty(navigator, "serviceWorker", {
      configurable: true,
      value: {
        register,
        ready: Promise.resolve({ pushManager }),
        getRegistration: async () => ({ pushManager }),
      },
    })
  }
  return { subscribe, register, iscritto: () => iscritto }
}

async function sezione(devices: object[], altre: Parameters<typeof rispondi>[0] = {}) {
  const corpo = { public_key: CHIAVE, devices }
  rispondi({
    ...STANOTTE,
    ...altre,
    ...Object.fromEntries(
      [`POST ${VIA}/devices`, `DELETE ${VIA}/devices/1`, `DELETE ${VIA}/devices/2`, VIA]
        .filter((k) => !(k in altre))
        .map((k) => [k, { stato: 200, corpo }]),
    ),
    "/api/v1/settings/phones": { stato: 200, corpo: { pairs: true, proxy_port: 8766, phones: [] } },
    "/api/v1/settings": { stato: 200, corpo: impostazioni(true) },
    "/api/v1/review": { stato: 200, corpo: { to_confirm: 0 } },
    "/api/health": { stato: 200, corpo: SALUTE },
    ...SPINA,
  })
  await disegna()
  await apriImpostazioni()
  fireEvent.click(await screen.findByRole("tab", { name: "Notifiche" }))
}

const carta = async (name: string) => within(await screen.findByRole("region", { name }))
const scritte = () => scritture().map((s) => [s.metodo, new URL(s.url).pathname, s.corpo])

describe("Impostazioni, Notifiche", () => {
  it("Attiva: chiede il permesso, si iscrive con la chiave di AstroLog, lo dice ad AstroLog", async () => {
    const b = browser()
    await sezione([])
    const c = await carta("Questo dispositivo")
    expect(c.getByText("Qui le notifiche sono spente.")).toBeDefined()
    expect(c.getByText(/finché è spento non arriva niente/)).toBeDefined()
    expect(
      (await carta("Dispositivi")).getByText("Nessun dispositivo riceve notifiche."),
    ).toBeDefined()
    expect(screen.queryByRole("button", { name: "Manda una prova" })).toBeNull()
    fireEvent.click(c.getByRole("button", { name: "Attiva le notifiche" }))
    await waitFor(() =>
      expect(scritte()).toEqual([
        ["POST", `${VIA}/devices`, { endpoint: MIO, p256dh: "P", auth: "A" }],
      ]),
    )
    expect(b.register).toHaveBeenCalledWith("/sw.js")
    const chiesto = b.subscribe.mock.calls[0]?.[0]
    expect(chiesto?.userVisibleOnly).toBe(true)
    expect([...(chiesto?.applicationServerKey as Uint8Array)]).toEqual([4, 15, 191])
  })

  it("chi dice di no al permesso non si iscrive, e la carta dice dove riattivarle", async () => {
    const b = browser({ risponde: "denied" })
    await sezione([])
    const c = await carta("Questo dispositivo")
    fireEvent.click(c.getByRole("button", { name: "Attiva le notifiche" }))
    expect(await c.findByText(/le blocca per AstroLog/)).toBeDefined()
    expect(c.queryByRole("button")).toBeNull()
    expect(b.subscribe).not.toHaveBeenCalled()
    expect(scritte()).toEqual([])
  })

  it.each([
    [{ sicuro: false }, "", 0, /serve un indirizzo https/],
    [{ service: false }, "iPhone", 5, /schermata Home/],
    // iPadOS si dice un Mac: lo tradisce lo schermo che si tocca
    [{ service: false }, "Macintosh", 5, /schermata Home/],
    [{ service: false }, "Macintosh", 0, /non riceve notifiche\.$/],
  ])("dove non si puo' lo dice, senza pulsante: %o %s %i", async (b, agente, dita, frase) => {
    vi.spyOn(navigator, "userAgent", "get").mockReturnValue(agente)
    Object.defineProperty(navigator, "maxTouchPoints", { configurable: true, value: dita })
    browser(b)
    await sezione([])
    const c = await carta("Questo dispositivo")
    expect(c.getByText(frase)).toBeDefined()
    expect(c.queryByRole("button")).toBeNull()
  })

  it("il browser che non ce la fa, e il servizio che AstroLog non conosce", async () => {
    browser({ rotto: true })
    await sezione([])
    const c = await carta("Questo dispositivo")
    fireEvent.click(c.getByRole("button", { name: "Attiva le notifiche" }))
    expect(await c.findByText(/non è riuscito ad attivarle/)).toBeDefined()
    pulisci()
    browser()
    await sezione([], { [`POST ${VIA}/devices`]: { stato: 422, corpo: {} } })
    const d = await carta("Questo dispositivo")
    fireEvent.click(d.getByRole("button", { name: "Attiva le notifiche" }))
    expect(await d.findByText(/non conosce il servizio di notifiche/)).toBeDefined()
  })

  it("si riconosce nell'elenco, e Spegni toglie la riga e l'iscrizione", async () => {
    const b = browser({ permesso: "granted", iscritto: MIO })
    await sezione([chrome, iphone, ignoto])
    const c = await carta("Questo dispositivo")
    expect(c.getByText(/arrivano qui, anche ad app chiusa/)).toBeDefined()
    const d = await carta("Dispositivi")
    expect(d.getByText("Chrome su Windows")).toBeDefined()
    expect(d.getAllByText("Questo dispositivo")).toHaveLength(1)
    expect(d.getAllByText("dal 20 dic 2026")).toHaveLength(2)
    expect(d.getByText("Browser non riconosciuto")).toBeDefined()
    expect(await violazioni(document.body)).toEqual([])
    fireEvent.click(c.getByRole("button", { name: "Spegni su questo dispositivo" }))
    await waitFor(() => expect(b.iscritto()).toBeNull())
    expect(scritte()).toEqual([["DELETE", `${VIA}/devices/1`, null]])
  })

  it("Togli un altro dispositivo non tocca questo; se non riesce lo dice", async () => {
    const b = browser({ permesso: "granted", iscritto: MIO })
    await sezione([chrome, iphone], { [`DELETE ${VIA}/devices/2`]: { stato: 500, corpo: {} } })
    const d = await carta("Dispositivi")
    fireEvent.click(d.getByRole("button", { name: "Togli Safari su iPhone" }))
    expect(await d.findByText(/Impostazione non salvata/)).toBeDefined()
    expect(b.iscritto()).toBe(MIO)
  })

  it("un'iscrizione che AstroLog non ha piu' conta come spenta", async () => {
    browser({
      permesso: "granted",
      iscritto: "https://fcm.googleapis.com/fcm/send/di-prima-del-db",
    })
    await sezione([chrome])
    expect((await carta("Questo dispositivo")).getByText(/sono spente/)).toBeDefined()
  })

  it("Manda una prova: l'esito di ognuno, chi non c'e' piu', e dove guardare", async () => {
    browser({ permesso: "granted", iscritto: MIO })
    const tried = [
      { id: 1, outcome: "sent" },
      { id: 2, outcome: "refused" },
      { id: 3, outcome: "unreachable" },
      { id: 9, outcome: "gone" },
    ]
    await sezione([chrome, iphone, ignoto], {
      [`POST ${VIA}/test`]: { stato: 200, corpo: { tried } },
    })
    const d = await carta("Dispositivi")
    fireEvent.click(d.getByRole("button", { name: "Manda una prova" }))
    expect(await d.findByText("prova mandata")).toBeDefined()
    expect(d.getByText(/prova rifiutata/)).toBeDefined()
    expect(d.getByText(/servizio non raggiunto/)).toBeDefined()
    expect(d.getByText(/Un dispositivo non riceveva più/)).toBeDefined()
    expect(d.getByText(/Mandata ma non la vedi\?/)).toBeDefined()
  })

  it("l'interruttore di N.I.N.A. e' acceso, dice cosa manda e si spegne", async () => {
    browser()
    await sezione([], { "PATCH /api/v1/settings": { stato: 200, corpo: impostazioni(true) } })
    const c = await carta("Cosa ti dice")
    expect(c.getByText(/Sequenza avviata, finita o mai partita/)).toBeDefined()
    const nina = c.getByRole("switch", { name: "La sessione in corso" })
    expect(nina.getAttribute("aria-checked")).toBe("true")
    fireEvent.click(nina)
    await waitFor(() =>
      expect(scritte()).toEqual([["PATCH", "/api/v1/settings", { values: { notify_nina: 0 } }]]),
    )
  })

  it("ogni avviso dell'app ha il suo interruttore, nella sua sezione", async () => {
    browser()
    await sezione([], { "PATCH /api/v1/settings": { stato: 200, corpo: impostazioni(true) } })
    const c = await carta("Cosa ti dice")
    const di = (nome: string) =>
      within(c.getByRole("region", { name: nome }))
        .getAllByRole("switch")
        .map((x) => x.textContent)
    expect(di("Archivio")).toEqual(["Scansione finita", "Scansione fallita", "Frame mai trovati"])
    expect(di("Meteo")).toEqual(["Stanotte è buona"])
    expect(di("Progetti")).toEqual(["Obiettivo raggiunto", "Mesi buoni"])
    expect(di("Ricerca")).toEqual([
      "Transiti e minimi",
      "NEO nuovo",
      "Cometa nuova",
      "Supernova nuova",
      "Campagna AAVSO nuova",
      "Oggetti che segui",
      "Esito delle misure",
      "Circolari MPEC",
    ])
    expect(di("Sistema")).toEqual(["Backup fallito", "Chiave rifiutata", "Disco quasi pieno"])
    fireEvent.click(c.getByRole("switch", { name: "Mesi buoni" }))
    await waitFor(() =>
      expect(scritte()).toEqual([["PATCH", "/api/v1/settings", { values: { notify_season: 0 } }]]),
    )
  })

  it("una prova che non parte, e la sezione che non si legge", async () => {
    browser({ permesso: "granted", iscritto: MIO })
    await sezione([chrome], { [`POST ${VIA}/test`]: { stato: 500, corpo: {} } })
    const d = await carta("Dispositivi")
    fireEvent.click(d.getByRole("button", { name: "Manda una prova" }))
    expect(await d.findByText(/Prova non mandata/)).toBeDefined()
    pulisci()
    await sezione([], { [VIA]: { stato: 500, corpo: {} } })
    expect(await screen.findByText("Notifiche non disponibili")).toBeDefined()
  })
})
