// @vitest-environment jsdom
/**
 * La **Ricerca**, scheda Invii (tavola `Ricerca` del 24/12, contratto `ricerca-registro.md`, passo 44.6.1.5):
 * gli enti e il loro ultimo controllo, gli invii confermati anche in parte, i file segnati a mano.
 */
import { fireEvent, screen, waitFor, within } from "@testing-library/react"
import { afterEach, describe, expect, it } from "vitest"

import type { Invii, Invio } from "../src/api/registro"
import { type Voce, disegna, pulisci, scritture, violazioni } from "./banco"
import { PIANO, rispondiPiano } from "./piano-banco"

afterEach(pulisci)

const REGISTRO = "/api/v1/research/register"
const INVII = `GET ${REGISTRO}/sent`
const MISURE = `GET ${REGISTRO}/sent/measures`
const CONTROLLO = `POST ${REGISTRO}/check`

const MPC: Invio = {
  key: "2026-12-09T09:14:22.001_0000Qb12",
  agency: "mpc",
  at: "2026-12-09T09:14:22.001Z",
  file: null,
  by_hand: false,
  objects: ["2026 XA912", "(3202)", "(1)", "(2)", "(3)"],
  count: 4,
  confirmed: 3,
  rejected: 1,
  published_in: ["MPEC 2026-Y914", "MPS 1"],
  outcome: "partial",
}
const FILE: Invio = {
  ...MPC,
  key: "7",
  agency: "aavso",
  file: "ss-cyg.txt",
  objects: ["SS CYG"],
  confirmed: 0,
  rejected: 0,
  published_in: [],
  outcome: "provisional",
}
const SEGNATO: Invio = {
  ...FILE,
  key: "8",
  file: "ar-lac.txt",
  by_hand: true,
  outcome: "confirmed",
}
const LETTI: Invii = {
  codes: ["X99", "Y88"],
  checks: [
    { agency: "mpc", attempted_at: "2026-12-20T07:12:00Z", status: "ok" },
    { agency: "jpl", attempted_at: "2026-12-20T07:12:00Z", status: "limited" },
  ],
  sendings: [FILE, SEGNATO, MPC],
  unsent: { count: 4, objects: ["AL0012"] },
}

async function apri(
  porte: Record<string, Voce> = {},
  stazioni: unknown[] = [{ code: "X99", site: "Casa", measures: 3 }],
) {
  window.history.pushState({}, "", "/ricerca?scheda=invii")
  const { [INVII]: suoi, ...altre } = porte
  rispondiPiano(PIANO, {
    [MISURE]: { stato: 200, corpo: [] },
    ...altre,
    // the bench takes the first address that fits: the shortest goes last
    [INVII]: suoi ?? { stato: 200, corpo: LETTI },
    [`GET ${REGISTRO}/objects`]: { stato: 200, corpo: { objects: [], stations: stazioni } },
  })
  return disegna()
}
const righe = (tabella: HTMLElement) =>
  [...tabella.querySelectorAll("tbody tr")].map((r) =>
    [...(r as HTMLTableRowElement).cells].map((c) => c.textContent),
  )

describe("la Ricerca, Invii", () => {
  it("gli enti, e cosa ne e' stato di ogni invio", async () => {
    const { container } = await apri()
    await screen.findByText("Controlla ora")
    const [enti, invii] = screen.getAllByRole("table") as [HTMLElement, HTMLElement]
    const [mpc, jpl, aavso] = righe(enti)
    expect(mpc?.slice(0, 2)).toEqual(["Minor Planet Center, asteroidi e comete", "X99, Y88"])
    expect(mpc?.[2]).toMatch(/^20 dic 2026, \d\d:12$/)
    expect([mpc?.[3], jpl?.[3], aavso?.[3]]).toEqual([
      "✓ letto",
      "! non risponde",
      "si segna a mano",
    ])
    expect(righe(invii)).toEqual([
      ["ss-cyg.txt", "AAVSO", "SS CYG", "0 di 4", "—", "! provvisoria", "Segna pubblicata"],
      ["ar-lac.txt", "AAVSO", "SS CYG", "0 di 4", "—", "✓ confermata", "Togli il segno"],
      [
        "9 dic 2026",
        "Minor Planet Center",
        "2026 XA912, (3202), (1) e altri 2",
        "3 di 4",
        "MPEC 2026-Y914, MPS 1",
        "✓ confermata in parte",
        "",
      ],
    ])
    expect(screen.getByText("4 misure non risultano inviate: AL0012.")).toBeDefined()
    expect(await violazioni(container)).toEqual([])
  })

  it("un invio si apre misura per misura, con le parole dell'ente se non e' confermata", async () => {
    const misura = {
      id: 1,
      object_id: 1,
      name: "2026 XA912",
      station: "X99",
      at_utc: "2026-12-09T02:12:01.000Z",
      state: "confirmed",
      published_in: "MPEC 2026-Y914",
      said: "published",
    }
    const doppia = { ...misura, id: 2, state: "rejected", said: "was flagged as a near-duplicate." }
    await apri({ [MISURE]: { stato: 200, corpo: [misura, doppia] } })
    fireEvent.click(await screen.findByRole("link", { name: "9 dic 2026" }))
    const f = within(await screen.findByRole("dialog", { name: "Invio del 9 dic 2026" }))
    expect(await f.findByText("was flagged as a near-duplicate.")).toBeDefined()
    expect(f.queryByText("published")).toBeNull()
    expect(f.getAllByText("9 dic 2026, 02:12:01")).toHaveLength(2)
    expect(f.getByText(MPC.key)).toBeDefined()
    fireEvent.keyDown(document, { key: "Escape" })
    await waitFor(() => expect(screen.queryByRole("dialog")).toBeNull())
  })

  it("un file dell'AAVSO si segna e si toglie", async () => {
    await apri({
      [`PUT ${REGISTRO}/files/7/published`]: { stato: 200, corpo: null },
      [`PUT ${REGISTRO}/files/8/published`]: { stato: 500, corpo: {} },
    })
    fireEvent.click(await screen.findByRole("button", { name: "Segna pubblicata: ss-cyg.txt" }))
    await waitFor(() => expect(scritture().map((s) => s.corpo)).toEqual([{ published: true }]))
    fireEvent.click(screen.getByRole("button", { name: "Togli il segno: ar-lac.txt" }))
    expect(await screen.findByText("Segno non salvato: riprova.")).toBeDefined()
    expect(scritture().map((s) => s.corpo)).toEqual([{ published: true }, { published: false }])
  })

  it("controlla ora chiede all'MPC; se non riesce lo dice", async () => {
    await apri({ [CONTROLLO]: { stato: 500, corpo: {} } })
    fireEvent.click(await screen.findByRole("button", { name: "Controlla ora" }))
    expect(await screen.findByText("Controllo non riuscito: riprova.")).toBeDefined()
    expect(scritture()).toHaveLength(1)
  })

  it("senza codici dice dove si scrivono, e mai chiesto non e' non inviato", async () => {
    const mai = LETTI.checks.map((c) => ({ ...c, attempted_at: null, status: null }))
    await apri({
      [INVII]: {
        stato: 200,
        corpo: { codes: [], checks: mai, sendings: [], unsent: { count: 0, objects: [] } },
      },
    })
    const dove = await screen.findByRole("link", { name: /^Scrivi il codice della stazione/ })
    expect(dove.getAttribute("href")).toBe("/impostazioni/siti")
    expect(screen.queryByRole("button", { name: "Controlla ora" })).toBeNull()
    expect(screen.getAllByText("non ancora chiesto")).toHaveLength(2)
    expect(screen.getByText("Nessun invio risulta.")).toBeDefined()
    expect(screen.queryByText(/non risultano inviate/)).toBeNull()
  })

  it("tutte inviate, un invio senza data, e il registro vuoto", async () => {
    const senza = { ...MPC, at: null, objects: ["(1)"] }
    await apri({
      [INVII]: {
        stato: 200,
        corpo: { ...LETTI, sendings: [senza], unsent: { count: 0, objects: [] } },
      },
    })
    expect(await screen.findByRole("link", { name: "—" })).toBeDefined()
    expect(screen.queryByText(/risulta/)).toBeNull()
    pulisci()
    await apri({}, [])
    expect(await screen.findByText("Nessun invio, ancora.")).toBeDefined()
  })
})
