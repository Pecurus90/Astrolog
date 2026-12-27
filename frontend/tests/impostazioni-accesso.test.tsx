// @vitest-environment jsdom
/**
 * Impostazioni, *Accesso* (passo 44.8.2, ADR 0058): nome e password da un altro dispositivo, la
 * password attuale dove serve, i dispositivi collegati, e cosa cambia sul NAS.
 */
import { QueryClientProvider } from "@tanstack/react-query"
import { fireEvent, render, screen, waitFor, within } from "@testing-library/react"
import { MemoryRouter } from "react-router"
import { afterEach, describe, expect, it, vi } from "vitest"

import { nuoviDati } from "../src/dati"
import { pulisci, rispondi, scritture } from "./banco"

afterEach(() => {
  pulisci()
  vi.unstubAllGlobals()
})

const ROTTA = "/api/v1/settings/access"
const SPENTO = {
  on: false, user: "", asks_current: false, everywhere: false, plugin_needs_key: false,
  closed: false, devices: [],
} // prettier-ignore
const ACCESO = { ...SPENTO, on: true, user: "Marco" }
const DISPOSITIVI = [
  { id: 2, browser: "Firefox", system: "Windows", entered_at: "2026-12-27T10:00:00.000Z",
    used_at: new Date().toISOString(), is_this: true },
  { id: 1, browser: "Safari", system: "iPhone", entered_at: "2026-12-20T10:00:00.000Z",
    used_at: new Date(Date.now() - 5 * 60_000).toISOString(), is_this: false },
] // prettier-ignore

async function carta(corpo: object, altre: Parameters<typeof rispondi>[0] = {}) {
  rispondi({ ...altre, ...(altre[ROTTA] ? {} : { [`GET ${ROTTA}`]: { stato: 200, corpo } }) })
  vi.resetModules()
  const { Accesso } = await import("../src/ImpostazioniAccesso")
  render(
    <QueryClientProvider client={nuoviDati({ retry: false })}>
      <MemoryRouter>
        <Accesso />
      </MemoryRouter>
    </QueryClientProvider>,
  )
}

const zona = async (nome: string) => within(await screen.findByRole("region", { name: nome }))
const scrivi = (etichetta: string, valore: string) =>
  fireEvent.change(screen.getByLabelText(etichetta), { target: { value: valore } })
const scritte = () => scritture().map((s) => [s.metodo, new URL(s.url).pathname, s.corpo])
const bottone = (nome: string) => screen.getByRole("button", { name: nome }) as HTMLButtonElement

describe("Impostazioni, Accesso", () => {
  it("sul computer dove gira si imposta senza la password attuale", async () => {
    await carta(SPENTO, { [`PUT ${ROTTA}`]: { stato: 200, corpo: ACCESO } })
    expect(await screen.findByText(/Su questo computer non te li chiede mai/)).toBeDefined()
    expect(screen.queryByRole("region", { name: "Dispositivi collegati" })).toBeNull()
    fireEvent.click(bottone("Imposta nome e password"))
    expect(screen.queryByLabelText("Password attuale")).toBeNull()
    expect(bottone("Salva").disabled).toBe(true)
    scrivi("Nome utente", "Marco")
    scrivi("Password", "una frase lunga")
    expect(screen.getByText(/Almeno 15 caratteri/)).toBeDefined()
    fireEvent.click(bottone("Salva"))
    expect(await screen.findByText("Attivo")).toBeDefined()
    expect(scritte()).toEqual([
      ["PUT", ROTTA, { user: "Marco", password: "una frase lunga", current: "" }],
    ])
    expect(screen.queryByLabelText("Password")).toBeNull()
    expect(screen.getByText("Nessuno è ancora entrato.")).toBeDefined()
    expect(screen.queryByRole("button", { name: /Scollega/ })).toBeNull()
  })

  it("la password si mostra a richiesta, e il gestore del browser la riconosce", async () => {
    await carta({ ...ACCESO, asks_current: true })
    fireEvent.click(await screen.findByRole("button", { name: "Cambia nome o password" }))
    const nuova = screen.getByLabelText("Password nuova") as HTMLInputElement
    const attuale = screen.getByLabelText("Password attuale") as HTMLInputElement
    const nome = screen.getByLabelText("Nome utente") as HTMLInputElement
    expect([nome.autocomplete, attuale.autocomplete, nuova.autocomplete]).toEqual([
      "username", "current-password", "new-password",
    ]) // prettier-ignore
    expect([nome.value, attuale.type, nuova.type]).toEqual(["Marco", "password", "password"])
    fireEvent.click(screen.getAllByRole("button", { name: "Mostra" })[1]!)
    expect([attuale.type, nuova.type]).toEqual(["password", "text"])
    fireEvent.click(bottone("Nascondi"))
    expect(nuova.type).toBe("password")
    scrivi("Password nuova", "x")
    expect(bottone("Salva").disabled).toBe(true) // manca l'attuale
    expect(screen.getByText("Gli altri dispositivi dovranno rientrare.")).toBeDefined()
    fireEvent.click(bottone("Annulla"))
    expect(screen.queryByLabelText("Password nuova")).toBeNull()
  })

  it.each([
    [422, { code: "password_short" }, "Troppo corta: servono almeno 15 caratteri."],
    [422, { code: "password_long" }, "Troppo lunga: al massimo 128 caratteri."],
    [422, { code: "password_common" }, "Troppo facile da indovinare: scegline un’altra."],
    [403, { code: "wrong_password" }, "La password attuale è sbagliata."],
    [403, { code: "login_closed" }, /da qui non si entra più/],
    [429, { code: "too_many_tries", wait_s: 61 }, "Troppi tentativi. Riprova tra 2 minuti."],
    [429, { code: "too_many_tries", wait_s: 30 }, "Troppi tentativi. Riprova tra un minuto."],
    [429, { code: "busy" }, /riprova tra qualche secondo/],
    [500, { code: "altro" }, /Impostazione non salvata/],
  ])("%s %o si dice, e cio' che e' scritto resta", async (stato, detail, detto) => {
    await carta(SPENTO, { [`PUT ${ROTTA}`]: { stato, corpo: { detail } } })
    fireEvent.click(await screen.findByRole("button", { name: "Imposta nome e password" }))
    scrivi("Nome utente", "Marco")
    scrivi("Password", "abc")
    fireEvent.click(bottone("Salva"))
    expect(await screen.findByText(detto)).toBeDefined()
    expect((screen.getByLabelText("Password") as HTMLInputElement).value).toBe("abc")
  })

  it("sul NAS dice cosa vuole N.I.N.A., e di chiudere la porta prima di toglierla", async () => {
    const nas = { ...ACCESO, everywhere: true, plugin_needs_key: true, asks_current: true }
    await carta(nas, {
      [`POST ${ROTTA}/off`]: { stato: 200, corpo: { ...SPENTO, everywhere: true } },
    })
    expect(await screen.findByText("Ora N.I.N.A. vuole la sua chiave")).toBeDefined()
    expect(screen.getByRole("link", { name: "Apri" }).getAttribute("href")).toBe(
      "/impostazioni/nina",
    )
    expect(screen.getByText(/si chiede anche in casa/)).toBeDefined()
    fireEvent.click(bottone("Togli nome e password"))
    expect(screen.getByText(/prima chiudi la sua porta sul router/)).toBeDefined()
    expect(bottone("Togli la password").disabled).toBe(true)
    scrivi("Password attuale", "abc")
    fireEvent.click(bottone("Togli la password"))
    expect(await screen.findByText(/Impostali prima di aprire la porta/)).toBeDefined()
    expect(scritte()).toEqual([["POST", `${ROTTA}/off`, { current: "abc" }]])
  })

  it("sul PC toglierla non chiede la password attuale, e un errore si dice", async () => {
    await carta(ACCESO, { [`POST ${ROTTA}/off`]: { stato: 500, corpo: {} } })
    expect(await screen.findByText("Attivo")).toBeDefined()
    expect(screen.queryByText("Ora N.I.N.A. vuole la sua chiave")).toBeNull()
    expect(screen.queryByText("Troppi tentativi sbagliati")).toBeNull()
    fireEvent.click(bottone("Togli nome e password"))
    expect(screen.queryByLabelText("Password attuale")).toBeNull()
    fireEvent.click(bottone("Togli la password"))
    expect(await screen.findByText(/Impostazione non salvata/)).toBeDefined()
    fireEvent.click(bottone("Annulla"))
    fireEvent.click(bottone("Togli nome e password"))
    expect(screen.queryByText(/Impostazione non salvata/)).toBeNull()
  })

  it("chiuso dai tentativi: dice come si riapre", async () => {
    await carta({ ...ACCESO, closed: true })
    expect(await screen.findByText(/cambia la password per riaprire/)).toBeDefined()
  })

  it("elenca i dispositivi, ne scollega uno o tutti gli altri; da questo si esce", async () => {
    const vai = vi.fn()
    vi.stubGlobal("location", { ...window.location, assign: vai })
    const solo = { ...ACCESO, devices: DISPOSITIVI.slice(0, 1) }
    await carta(
      { ...ACCESO, devices: DISPOSITIVI },
      {
        [`DELETE ${ROTTA}/devices/1`]: { stato: 404, corpo: {} },
        [`POST ${ROTTA}/devices/clear`]: { stato: 200, corpo: solo },
        "POST /api/v1/logout": { stato: 200, corpo: {} },
      },
    )
    const c = await zona("Dispositivi collegati")
    expect(c.getByText("Safari su iPhone")).toBeDefined()
    expect(c.getByText("usato 5 minuti fa")).toBeDefined()
    expect(c.getByText(/entrato il 20 dic/)).toBeDefined()
    expect(c.getByText("Questo dispositivo")).toBeDefined()
    fireEvent.click(c.getByRole("button", { name: "Scollega Safari su iPhone" }))
    expect(await c.findByText(/Impostazione non salvata/)).toBeDefined()
    fireEvent.click(c.getByRole("button", { name: "Scollega gli altri" }))
    await waitFor(() => expect(c.queryByText("Safari su iPhone")).toBeNull())
    expect(c.queryByRole("button", { name: /Scollega/ })).toBeNull()
    fireEvent.click(c.getByRole("button", { name: "Esci" }))
    await waitFor(() => expect(vai).toHaveBeenCalledWith("/"))
  })

  it("sul NAS chi la imposta e' dentro, e ridice dove riceve le notifiche", async () => {
    const dopo = { ...ACCESO, everywhere: true, devices: DISPOSITIVI.slice(0, 1) }
    await carta({ ...SPENTO, everywhere: true }, { [`PUT ${ROTTA}`]: { stato: 200, corpo: dopo } })
    const notifiche = await import("../src/notificheDelBrowser")
    const ridice = vi.spyOn(notifiche, "ripetiIscrizione").mockRejectedValue(new Error("spento"))
    fireEvent.click(await screen.findByRole("button", { name: "Imposta nome e password" }))
    scrivi("Nome utente", "Marco")
    scrivi("Password", "una frase lunga")
    fireEvent.click(bottone("Salva"))
    expect(await screen.findByText("Questo dispositivo")).toBeDefined() // anche se non riesce
    expect(ridice).toHaveBeenCalledTimes(1)
  })

  it("dal computer dove gira si scollegano tutti", async () => {
    await carta({ ...ACCESO, devices: DISPOSITIVI.slice(1) })
    expect(await screen.findByRole("button", { name: "Scollega tutti" })).toBeDefined()
  })

  it("se non si legge: l'avviso con Riprova", async () => {
    await carta(SPENTO, { [ROTTA]: { stato: 500, corpo: {} } })
    expect(await screen.findByText("Accesso non disponibile")).toBeDefined()
    expect(bottone("Riprova")).toBeDefined()
  })
})
