// @vitest-environment jsdom
/**
 * AstroLog su un telefono abbinato (passo 44.7.1.4, ADR 0056): il codice, le due pagine, la chiave
 * che non vale piu'; e sul computer la carta *Telefoni* che da' il codice.
 */
import { QueryClientProvider } from "@tanstack/react-query"
import { fireEvent, render, screen, waitFor, within } from "@testing-library/react"
import { MemoryRouter } from "react-router"
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest"

import { nuoviDati } from "../src/dati"
import { pulisci, rispondi, scritture } from "./banco"

const CASA = "/api/v1/phones/home"
const VUOTA = {
  night: null, tonight: false, now: "2026-12-27T10:00:00+01:00", shooting: 0, offline_min: null,
  cards: [], diary: [],
} // prettier-ignore

/** La pagina servita dalla porta https dice di essere su un telefono. */
function daTelefono() {
  const meta = document.createElement("meta")
  meta.name = "astrolog-phone"
  meta.content = "1"
  document.head.append(meta)
}

beforeEach(() => window.history.pushState({}, "", "/"))
afterEach(() => {
  pulisci()
  localStorage.clear()
  document.head.querySelector('meta[name="astrolog-phone"]')?.remove()
  vi.unstubAllGlobals()
})

const conIDati = (cosa: React.ReactElement) =>
  render(<QueryClientProvider client={nuoviDati({ retry: false })}>{cosa}</QueryClientProvider>)

/** L'app del telefono coi moduli nuovi, come `disegna`: il client nasce col `fetch` del banco. */
async function telefono() {
  vi.resetModules()
  const { AppAbbinata } = await import("../src/AppAbbinata")
  return conIDati(<AppAbbinata />)
}

/** La carta del computer, dentro un router. */
async function carta() {
  vi.resetModules()
  const { CartaTelefoni } = await import("../src/ImpostazioniTelefoni")
  return conIDati(
    <MemoryRouter>
      <CartaTelefoni />
    </MemoryRouter>,
  )
}

// Where the phone keeps its key.
const RICORDA = "astrolog-telefono"

describe("AstroLog sul telefono", () => {
  it("senza chiave chiede il codice, poi apre la Torre con la sua", async () => {
    daTelefono()
    rispondi({
      "POST /api/v1/phones/pair": { stato: 200, corpo: { key: "chiave-del-telefono" } },
      [CASA]: { stato: 200, corpo: { language: "it", theme_accent: "ambra" } },
      "/api/v1/tower": { stato: 200, corpo: VUOTA },
    })
    const mandate: (string | null)[] = []
    const banco = globalThis.fetch
    vi.stubGlobal("fetch", (r: Request) => {
      if (r.url.endsWith("/tower")) mandate.push(r.headers.get("X-AstroLog-Token"))
      return banco(r)
    })
    await telefono()
    const campo = await screen.findByLabelText("Codice")
    expect(screen.getByText(/premi Abbina un telefono/)).toBeDefined()
    const abbina = screen.getByRole("button", { name: "Abbina" })
    expect(abbina.getAttribute("aria-disabled")).toBe("true")
    fireEvent.submit(campo.closest("form") as HTMLFormElement)
    expect(scritture()).toHaveLength(0)
    fireEvent.change(campo, { target: { value: "123456" } })
    fireEvent.click(abbina)
    expect(await screen.findByRole("navigation", { name: "Pagine" })).toBeDefined()
    expect(scritture().map((s) => s.corpo)).toEqual([{ code: "123456" }])
    await waitFor(() => expect(mandate).toEqual(["chiave-del-telefono"]))
    expect(localStorage.getItem(RICORDA)).toBe("chiave-del-telefono")
  })

  it("il codice sbagliato si dice, e il campo resta", async () => {
    daTelefono()
    rispondi({
      "POST /api/v1/phones/pair": { stato: 403, corpo: { detail: { code: "wrong_code" } } },
    })
    await telefono()
    const campo = await screen.findByLabelText("Codice")
    fireEvent.change(campo, { target: { value: "000000" } })
    fireEvent.submit(campo.closest("form") as HTMLFormElement)
    expect(await screen.findByText(/Codice sbagliato o scaduto/)).toBeDefined()
    expect(localStorage.getItem(RICORDA)).toBeNull()
  })

  it("una chiave spenta lo dice e richiede il codice; AstroLog spento no", async () => {
    daTelefono()
    localStorage.setItem(RICORDA, "vecchia")
    rispondi({ [CASA]: { stato: 401, corpo: { detail: { code: "token_required" } } } })
    await telefono()
    expect(await screen.findByText("Questo telefono non è più abbinato.")).toBeDefined()
    expect(screen.getByLabelText("Codice")).toBeDefined()
    pulisci()
    localStorage.setItem(RICORDA, "buona")
    rispondi({ [CASA]: { stato: 500, corpo: {} } })
    await telefono()
    expect(await screen.findByRole("button", { name: /Riprova/ })).toBeDefined()
    expect(screen.queryByLabelText("Codice")).toBeNull()
  })

  it("nella scheda di un iPhone prima la schermata Home", async () => {
    daTelefono()
    vi.stubGlobal("isSecureContext", true)
    vi.spyOn(navigator, "userAgent", "get").mockReturnValue("iPhone")
    rispondi({})
    await telefono()
    expect(await screen.findByText(/Aggiungi alla schermata Home/)).toBeDefined()
    expect(screen.queryByLabelText("Codice")).toBeNull()
  })

  it("le notifiche del telefono, senza interruttori ne' altri telefoni; e la lingua dell'app", async () => {
    daTelefono()
    localStorage.setItem(RICORDA, "buona")
    window.history.pushState({}, "", "/impostazioni/notifiche")
    rispondi({
      [CASA]: { stato: 200, corpo: { language: "en", theme_accent: "corallo" } },
      "/api/v1/notifications": { stato: 200, corpo: { public_key: "BA", devices: [] } },
      "/api/v1/tower": { stato: 200, corpo: VUOTA },
    })
    const { container } = await telefono()
    expect(await screen.findByRole("region", { name: "This device" })).toBeDefined()
    expect(screen.queryByRole("region", { name: "Phones" })).toBeNull()
    expect(screen.queryByRole("region", { name: "What it tells you" })).toBeNull()
    expect(container.querySelector('[data-accento="corallo"]')).not.toBeNull()
    fireEvent.click(screen.getByRole("link", { name: "Control tower" }))
    await waitFor(() => expect(window.location.pathname).toBe("/"))
  })

  it("sul computer non c'e' nessuna chiave di telefono", async () => {
    const { chiaveDelTelefono, suTelefono } = await import("../src/abbinamento")
    localStorage.setItem(RICORDA, "dimenticata")
    expect(suTelefono()).toBe(false)
    expect(chiaveDelTelefono()).toBeNull()
  })
})

describe("Impostazioni, Telefoni", () => {
  const VIA = "/api/v1/settings/phones"
  const iphone = { id: 1, browser: "Safari", system: "iPhone", added_at: "2026-12-20T10:00:00.000Z",
    heard_at: new Date(Date.now() - 5 * 60_000).toISOString() } // prettier-ignore
  const muto = { ...iphone, id: 2, browser: null, system: "Android", heard_at: null }

  it("il codice a schermo, i telefoni, e Togli", async () => {
    const corpo = { pairs: true, proxy_port: 8766, phones: [iphone, muto] }
    rispondi({
      [`POST ${VIA}/code`]: {
        stato: 200,
        corpo: { code: "042137", expires_at: "2026-12-27T21:10:00.000Z" },
      },
      [`DELETE ${VIA}/2`]: { stato: 200, corpo },
      [VIA]: { stato: 200, corpo },
    })
    await carta()
    const c = within(await screen.findByRole("region", { name: "Telefoni" }))
    expect(c.getByText("Safari su iPhone")).toBeDefined()
    expect(c.getByText("tailscale serve --bg 8766")).toBeDefined()
    expect(c.getByText("sentito 5 minuti fa")).toBeDefined()
    expect(c.getByText("non si è ancora fatto sentire")).toBeDefined()
    fireEvent.click(c.getByRole("button", { name: "Abbina un telefono" }))
    expect(await c.findByText("042137")).toBeDefined()
    expect(c.getByText(/Vale una volta sola/)).toBeDefined()
    expect(c.getByRole("button", { name: "Un altro codice" })).toBeDefined()
    fireEvent.click(c.getByRole("button", { name: "Togli il telefono Android" }))
    await waitFor(() => expect(scritture().at(-1)?.metodo).toBe("DELETE"))
  })

  it("sul NAS niente codice; se non si legge o non si salva lo dice", async () => {
    rispondi({ [VIA]: { stato: 200, corpo: { pairs: false, proxy_port: null, phones: [] } } })
    await carta()
    expect(await screen.findByText(/apre tutta l’app/)).toBeDefined()
    expect(screen.queryByRole("button")).toBeNull()
    pulisci()
    rispondi({ [VIA]: { stato: 500, corpo: {} } })
    await carta()
    expect(await screen.findByText("Telefoni non disponibili")).toBeDefined()
    pulisci()
    rispondi({
      [`POST ${VIA}/code`]: { stato: 500, corpo: {} },
      [`DELETE ${VIA}/1`]: { stato: 500, corpo: {} },
      [VIA]: { stato: 200, corpo: { pairs: true, proxy_port: null, phones: [iphone] } },
    })
    await carta()
    fireEvent.click(await screen.findByRole("button", { name: "Abbina un telefono" }))
    expect(await screen.findByText(/Impostazione non salvata/)).toBeDefined()
  })

  it("il nome di un browser, o cio' che se ne sa", async () => {
    const { nomeDelBrowser } = await import("../src/ImpostazioniTelefoni")
    expect(nomeDelBrowser({ browser: "Chrome", system: null })).toBe("Chrome")
    expect(nomeDelBrowser({ browser: null, system: null })).toBe("Browser non riconosciuto")
  })
})
