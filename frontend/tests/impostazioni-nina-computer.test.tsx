// @vitest-environment jsdom
/**
 * Impostazioni, N.I.N.A., la carta *Computer col plugin* (tavola v99 `SezioneServizi`, ADR 0055):
 * indirizzo, un computer per riga, la chiave intera una volta sola, Nuova chiave e Spegni che
 * chiedono prima; il NAS, dove la chiave non serve.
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
} from "./banco"

afterEach(pulisci)

const ROTTA = "/api/v1/settings/nina/computers"
const base = { off_at: null, setup: null, site: null, heard_at: null }
const CARTA = {
  needs_key: true,
  addresses: [
    { url: "http://192.168.1.20:8765", network: "home" },
    { url: "http://100.70.1.2:8765", network: "tailscale" },
  ],
  computers: [
    { ...base, id: 1, name: "Osservatorio", key_end: "a3f9", setup: "FRA400", site: "Cima Ekar",
      heard_at: new Date(Date.now() - 14 * 60_000).toISOString() },
    { ...base, id: 2, name: "Terrazzo", key_end: "7c2e" },
    { ...base, id: 3, name: "Vecchio", key_end: "9d40", off_at: "2026-11-02T20:00:00.000Z" },
  ],
} // prettier-ignore
const NUOVA = { name: "Portatile", key: "una-chiave-finta-xyzw" }

async function carta(corpo: object = CARTA, altre: Parameters<typeof rispondi>[0] = {}) {
  rispondi({
    ...STANOTTE,
    ...altre,
    [`POST ${ROTTA}/1/key`]: { stato: 200, corpo: { ...NUOVA, name: "Osservatorio" } },
    [`PATCH ${ROTTA}/1`]: { stato: 200, corpo },
    [`PATCH ${ROTTA}/3`]: { stato: 200, corpo },
    ...(altre[`POST ${ROTTA}`] ? {} : { [`POST ${ROTTA}`]: { stato: 200, corpo: NUOVA } }),
    ...(altre[ROTTA] ? {} : { [ROTTA]: { stato: 200, corpo } }),
    "/api/v1/settings/nina/cameras": { stato: 200, corpo: { cameras: [] } },
    "/api/v1/settings/setup/night": { stato: 200, corpo: { setups: [], limits: {}, auto: {} } },
    "/api/v1/settings": { stato: 200, corpo: impostazioni(true) },
    "/api/v1/review": { stato: 200, corpo: { to_confirm: 0 } },
    "/api/health": { stato: 200, corpo: SALUTE },
    ...SPINA,
  })
  await disegna()
  await apriImpostazioni()
  fireEvent.click(await screen.findByRole("tab", { name: "N.I.N.A." }))
  return within(await screen.findByRole("region", { name: "Computer col plugin" }))
}

const scritte = () => scritture().map((s) => [s.metodo, new URL(s.url).pathname, s.corpo])

describe("Impostazioni, Computer col plugin", () => {
  it("dice l'indirizzo e, di ogni computer, quando si e' sentito e cosa usa", async () => {
    const c = await carta()
    expect(await c.findByText("http://192.168.1.20:8765")).toBeDefined()
    expect(c.getByText("Indirizzo, Tailscale")).toBeDefined()
    expect(c.getByText("sentito 14 minuti fa")).toBeDefined()
    expect(c.getByText(/FRA400 · Cima Ekar · chiave/)).toBeDefined()
    expect(c.getByText("…a3f9")).toBeDefined()
    expect(c.getByText("mai sentito: aspetta la chiave nel plugin")).toBeDefined()
    expect(c.getByText(/spento il 2 nov/)).toBeDefined()
    expect(c.getByText(/non vale più/)).toBeDefined()
    expect(c.getByText(/consenti le reti private/)).toBeDefined()
    expect(c.getByText(/su un indirizzo Internet usa https/)).toBeDefined()
  })

  it("Aggiungi un computer: il nome, poi la chiave intera una volta sola", async () => {
    vi.stubGlobal("navigator", { ...navigator, clipboard: { writeText: vi.fn() } })
    const c = await carta()
    fireEvent.click(await c.findByRole("button", { name: "Aggiungi un computer" }))
    const crea = c.getByRole("button", { name: "Crea la chiave" }) as HTMLButtonElement
    expect(crea.disabled).toBe(true)
    fireEvent.change(c.getByLabelText("Nome del computer"), { target: { value: " Portatile " } })
    fireEvent.click(crea)
    expect(await c.findByText("una-chiave-finta-xyzw")).toBeDefined()
    expect(scritte()).toContainEqual(["POST", ROTTA, { name: "Portatile" }])
    expect(c.getByText(/qui resta solo «…xyzw»/)).toBeDefined()
    expect(c.getByRole("button", { name: "Copia la chiave di Portatile" })).toBeDefined()
    fireEvent.click(c.getByRole("button", { name: "Fatto, l’ho copiata" }))
    expect(c.queryByText("una-chiave-finta-xyzw")).toBeNull()
  })

  it("un nome gia' preso si dice, e il nome scritto resta", async () => {
    const c = await carta(CARTA, { [`POST ${ROTTA}`]: { stato: 409, corpo: {} } })
    fireEvent.click(await c.findByRole("button", { name: "Aggiungi un computer" }))
    const nome = c.getByLabelText("Nome del computer") as HTMLInputElement
    fireEvent.change(nome, { target: { value: "Osservatorio" } })
    fireEvent.click(c.getByRole("button", { name: "Crea la chiave" }))
    expect(await c.findByText("C’è già un computer con questo nome.")).toBeDefined()
    expect(nome.value).toBe("Osservatorio")
    fireEvent.click(c.getByRole("button", { name: "Annulla" }))
    expect(c.queryByLabelText("Nome del computer")).toBeNull()
    expect(c.queryByText("C’è già un computer con questo nome.")).toBeNull()
  })

  it("Nuova chiave e Spegni chiedono prima; Riaccendi no", async () => {
    const c = await carta()
    fireEvent.click(await c.findByRole("button", { name: "Nuova chiave per Osservatorio" }))
    expect(c.getByText("Nuova chiave per Osservatorio: la vecchia smette di valere.")).toBeDefined()
    expect(scritte()).toHaveLength(0)
    fireEvent.click(c.getByRole("button", { name: "Annulla" }))
    fireEvent.click(c.getByRole("button", { name: "Nuova chiave per Osservatorio" }))
    fireEvent.click(c.getByRole("button", { name: "Crea la nuova chiave" }))
    expect(await c.findByText("Chiave di Osservatorio")).toBeDefined()
    fireEvent.click(c.getByRole("button", { name: "Spegni Osservatorio" }))
    fireEvent.click(c.getByRole("button", { name: "Spegni" }))
    await waitFor(() => expect(scritte()).toContainEqual(["PATCH", `${ROTTA}/1`, { on: false }]))
    fireEvent.click(c.getByRole("button", { name: "Riaccendi Vecchio" }))
    await waitFor(() => expect(scritte()).toContainEqual(["PATCH", `${ROTTA}/3`, { on: true }]))
  })

  it("sul NAS: l'indirizzo della pagina, e la chiave che non serve", async () => {
    const c = await carta({ needs_key: false, addresses: [], computers: [] })
    expect(await c.findByText(window.location.origin)).toBeDefined()
    expect(c.getByText(/Qui la chiave non serve/)).toBeDefined()
    expect(c.queryByText(/indirizzo Internet/)).toBeNull() // senza chiave, da Internet mai
  })

  it("se non si legge: l'avviso con Riprova", async () => {
    const c = await carta(CARTA, { [ROTTA]: { stato: 500, corpo: {} } })
    expect(await c.findByText("Computer col plugin non disponibili")).toBeDefined()
    expect(c.getByRole("button", { name: "Riprova" })).toBeDefined()
  })
})
