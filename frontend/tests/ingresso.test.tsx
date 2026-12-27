// @vitest-environment jsdom
/**
 * La pagina di chi non e' ancora entrato (passo 44.8.2, ADR 0058): nome e password, il telefono
 * abbinato, la pagina chiusa, e cosa succede quando un dispositivo viene scollegato.
 */
import { QueryClientProvider } from "@tanstack/react-query"
import { fireEvent, render, screen, waitFor } from "@testing-library/react"
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest"

import { nuoviDati } from "../src/dati"
import { CASA, SPINA, STANOTTE, impostazioni, pulisci, rispondi, scritture } from "./banco"

const LOGIN = "/api/v1/login"
const FUORI = { entered: false, language: "it", theme_accent: "ambra" }
const APP = {
  ...STANOTTE, ...CASA, ...SPINA,
  "/api/v1/settings": { stato: 200, corpo: impostazioni(true) },
  "/api/v1/review": { stato: 200, corpo: { to_confirm: 0 } },
} // prettier-ignore

/** Cosa dice la pagina di se': la porta, e se un telefono puo' abbinarsi. */
function pagina(porta: string | null, telefono = false) {
  const segni = { "astrolog-door": porta, "astrolog-phone": telefono ? "1" : null }
  for (const [nome, valore] of Object.entries(segni)) {
    if (valore === null) continue
    const meta = document.createElement("meta")
    meta.name = nome
    meta.content = valore
    document.head.append(meta)
  }
}

/** Un indirizzo del browser con le sue mosse, senza navigare. */
function indirizzo(protocol: string, hostname: string) {
  const reload = vi.fn()
  vi.stubGlobal("location", { ...window.location, protocol, hostname, reload })
  return reload
}

beforeEach(() => window.history.pushState({}, "", "/"))
afterEach(() => {
  pulisci()
  localStorage.clear()
  sessionStorage.clear()
  for (const m of document.head.querySelectorAll("meta")) m.remove()
  vi.unstubAllGlobals()
  vi.useRealTimers()
})

async function ingresso() {
  vi.resetModules()
  const { Ingresso } = await import("../src/Ingresso")
  return render(
    <QueryClientProvider client={nuoviDati({ retry: false })}>
      <Ingresso />
    </QueryClientProvider>,
  )
}

async function scritto(password = "una frase lunga") {
  fireEvent.change(await screen.findByLabelText("Nome utente"), { target: { value: "Marco" } })
  fireEvent.change(screen.getByLabelText("Password"), { target: { value: password } })
  return screen.getByRole("button", { name: "Entra" }) as HTMLButtonElement
}

describe("Ingresso", () => {
  it("nome e password, poi l'app intera", async () => {
    pagina("login")
    rispondi({
      ...APP,
      [`GET ${LOGIN}`]: { stato: 200, corpo: FUORI },
      [`POST ${LOGIN}`]: { stato: 200, corpo: { ...FUORI, entered: true } },
    })
    await ingresso()
    const nome = (await screen.findByLabelText("Nome utente")) as HTMLInputElement
    expect([nome.autocomplete, nome.getAttribute("autocapitalize")]).toEqual(["username", "none"])
    const entra = screen.getByRole("button", { name: "Entra" }) as HTMLButtonElement
    expect(entra.disabled).toBe(true)
    fireEvent.submit(entra.closest("form") as HTMLFormElement)
    expect(scritture()).toHaveLength(0)
    expect(screen.queryByText("Indirizzo non protetto (http)")).toBeNull() // jsdom: localhost
    expect(screen.queryByRole("button", { name: /con un codice/ })).toBeNull()
    fireEvent.click(await scritto())
    expect(await screen.findByRole("link", { name: "Dashboard" })).toBeDefined()
    expect(scritture().map((s) => s.corpo)).toEqual([
      { user: "Marco", password: "una frase lunga", stays: true },
    ])
    expect(document.querySelector('meta[name="astrolog-door"]')).toBeNull()
  })

  it("senza Resta collegato lo dice e lo manda; l'errore resta sotto la password", async () => {
    pagina("login")
    rispondi({
      [`GET ${LOGIN}`]: { stato: 200, corpo: FUORI },
      [`POST ${LOGIN}`]: { stato: 401, corpo: { detail: { code: "wrong_login" } } },
    })
    await ingresso()
    const entra = await scritto()
    expect(screen.getByText(/almeno una volta al mese/)).toBeDefined()
    fireEvent.click(screen.getByRole("switch", { name: "Resta collegato" }))
    expect(screen.getByText(/quando chiudi il browser/)).toBeDefined()
    fireEvent.click(entra)
    expect(await screen.findByText("Nome o password sbagliati.")).toBeDefined()
    expect(scritture()[0]?.corpo).toMatchObject({ stays: false })
    expect(screen.getByLabelText("Password").getAttribute("aria-invalid")).toBe("true")
  })

  it("un guasto non si scambia per una password sbagliata", async () => {
    pagina("login")
    rispondi({
      [`GET ${LOGIN}`]: { stato: 200, corpo: FUORI },
      [`POST ${LOGIN}`]: { stato: 500, corpo: {} },
    })
    await ingresso()
    fireEvent.click(await scritto())
    expect(await screen.findByText("AstroLog non risponde, riprova.")).toBeDefined()
  })

  it("su http avvisa e lascia entrare", async () => {
    pagina("login")
    indirizzo("http:", "nas.casa.it")
    rispondi({ [`GET ${LOGIN}`]: { stato: 200, corpo: FUORI } })
    await ingresso()
    expect(await screen.findByText("Indirizzo non protetto (http)")).toBeDefined()
    expect((await scritto()).disabled).toBe(false)
  })

  it("arrivato da un collegamento altrove, il cookie c'era: l'app si apre", async () => {
    pagina("login", true)
    rispondi({ ...APP, [`GET ${LOGIN}`]: { stato: 200, corpo: { ...FUORI, entered: true } } })
    await ingresso()
    expect(await screen.findByRole("link", { name: "Dashboard" })).toBeDefined()
    expect(document.querySelector('meta[name="astrolog-phone"]')).toBeNull()
  })

  it("un telefono abbinato tiene le sue pagine, e da li' chiede il resto", async () => {
    pagina("login", true)
    localStorage.setItem("astrolog-telefono", "chiave")
    rispondi({
      [`GET ${LOGIN}`]: { stato: 200, corpo: FUORI },
      "/api/v1/phones/home": { stato: 200, corpo: { language: "it", theme_accent: "ambra" } },
      "/api/v1/tower": {
        stato: 200,
        corpo: { night: null, tonight: false, now: "2026-12-27T10:00:00+01:00", shooting: 0,
                 offline_min: null, cards: [], diary: [] },
      },
    }) // prettier-ignore
    await ingresso()
    expect(await screen.findByRole("navigation", { name: "Pagine" })).toBeDefined()
    fireEvent.click(screen.getByRole("button", { name: "Apri tutto AstroLog" }))
    fireEvent.click(await screen.findByRole("button", { name: /con un codice/ }))
    expect(await screen.findByRole("navigation", { name: "Pagine" })).toBeDefined()
  })

  it("un telefono mai abbinato sceglie: la password, o il codice", async () => {
    pagina("login", true)
    rispondi({ [`GET ${LOGIN}`]: { stato: 200, corpo: FUORI } })
    await ingresso()
    fireEvent.click(await screen.findByRole("button", { name: /con un codice/ }))
    expect(await screen.findByLabelText("Codice")).toBeDefined()
    fireEvent.click(screen.getByRole("button", { name: "Apri tutto AstroLog" }))
    expect(await screen.findByLabelText("Nome utente")).toBeDefined()
  })

  it("senza una password impostata dice dove si imposta, e non chiede niente", async () => {
    pagina("closed")
    rispondi({})
    await ingresso()
    expect(await screen.findByText("AstroLog da qui è chiuso")).toBeDefined()
    expect(screen.queryByLabelText("Password")).toBeNull()
  })

  it("AstroLog spento: Riprova, non il modulo", async () => {
    pagina("login")
    rispondi({ [`GET ${LOGIN}`]: { stato: 500, corpo: {} } })
    await ingresso()
    expect(await screen.findByRole("button", { name: /Riprova/ })).toBeDefined()
    expect(screen.queryByLabelText("Password")).toBeNull()
  })
})

describe("Un dispositivo scollegato", () => {
  const RIFIUTO = (code: string) => ({
    "/api/v1/settings": { stato: 401, corpo: { detail: { code } } },
  })

  it("ricarica la pagina, che torna con la porta; mai due volte in un minuto", async () => {
    vi.useFakeTimers({ toFake: ["Date"], now: new Date("2026-12-27T10:00:00Z") })
    const reload = indirizzo("https:", "nas.casa.it")
    rispondi(RIFIUTO("login_required"))
    vi.resetModules()
    const { api } = await import("../src/api/client")
    const { error } = await api.GET("/api/v1/settings")
    expect(error).toEqual({ detail: { code: "login_required" } }) // la risposta resta leggibile
    await api.GET("/api/v1/settings")
    expect(reload).toHaveBeenCalledTimes(1)
    vi.setSystemTime(new Date("2026-12-27T10:01:00Z"))
    await api.GET("/api/v1/settings")
    expect(reload).toHaveBeenCalledTimes(2)
  })

  it("una chiave sbagliata non ricarica niente", async () => {
    const reload = indirizzo("https:", "nas.casa.it")
    rispondi(RIFIUTO("token_required"))
    vi.resetModules()
    const { api } = await import("../src/api/client")
    await api.GET("/api/v1/settings")
    expect(reload).not.toHaveBeenCalled()
  })
})

describe("La porta", () => {
  it.each([
    [null, null],
    ["login", "login"],
    ["closed", "closed"],
    ["altro", null],
  ])("segno %s: %s", async (segno, attesa) => {
    pagina(segno)
    const { porta } = await import("../src/porta")
    expect(porta()).toBe(attesa)
  })

  it.each([
    ["https:", "nas.casa.it", true],
    ["http:", "localhost", true],
    ["http:", "127.0.0.1", true],
    ["http:", "192.168.1.10", false],
  ])("%s//%s protetta: %s", async (protocollo, nome, attesa) => {
    indirizzo(protocollo, nome)
    const { protetta } = await import("../src/porta")
    expect(protetta()).toBe(attesa)
  })

  it("rientrato, il browser ripete dove riceve le notifiche; chi non le ha, niente", async () => {
    rispondi({ "POST /api/v1/notifications/devices": { stato: 200, corpo: {} } })
    vi.resetModules()
    const { ripetiIscrizione } = await import("../src/notificheDelBrowser")
    await ripetiIscrizione()
    expect(scritture()).toHaveLength(0)
    const chiavi = { endpoint: "https://push", keys: { p256dh: "P", auth: "A" } }
    const pushManager = { getSubscription: async () => ({ toJSON: () => chiavi }) }
    vi.stubGlobal("isSecureContext", true)
    vi.stubGlobal("PushManager", class {})
    vi.stubGlobal("Notification", { permission: "granted" })
    vi.stubGlobal("navigator", {
      userAgent: "Chrome",
      maxTouchPoints: 0,
      serviceWorker: { getRegistration: async () => ({ pushManager }) },
    })
    await ripetiIscrizione()
    await waitFor(() =>
      expect(scritture().map((s) => s.corpo)).toEqual([
        { endpoint: "https://push", p256dh: "P", auth: "A" },
      ]),
    )
  })
})
