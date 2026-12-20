// @vitest-environment jsdom
/**
 * **Modifica** di un progetto (tavola v82, `ed` 280-289): nome, setup, un obiettivo per filtro a
 * passi di mezz'ora, e la richiesta che parte col suo corpo; le risposte 409 del backend
 * (doppione, ore che si perdono) e l'errore.
 */
import { fireEvent, screen, waitFor, within } from "@testing-library/react"
import { afterEach, describe, expect, it } from "vitest"

import { type Voce, chiamate, pulisci, scritture } from "./banco"
import { type Campi, apri, progetti, riga, scheda } from "./progetti-banco"

afterEach(pulisci)

const URL = "http://localhost:3000/api/v1/projects/1"

/** The edit form of `r`, opened from the card's menu. */
async function modifica(
  r: Campi = riga(),
  { altri = [], campi = {}, patch }: { altri?: Campi[]; campi?: Campi; patch?: Voce } = {},
) {
  progetti([r, ...altri], {
    schede: { 1: scheda(r, campi) },
    porte: patch ? { "PATCH /api/v1/projects/1": patch } : {},
  })
  await apri("/progetti?p=1")
  fireEvent.click(await screen.findByRole("button", { name: "Altre azioni sul progetto" }))
  fireEvent.click(await screen.findByRole("menuitem", { name: "Modifica" }))
  const modulo = await screen.findByRole("form", { name: "Modifica il progetto" })
  await within(modulo).findByRole("option", { name: "Astrografo 51 · Colori 29" })
  return modulo
}

const salva = (modulo: HTMLElement) =>
  fireEvent.click(within(modulo).getByText(/^(Salva|Salva lo stesso|Riprova)$/))
const patch = () => scritture().filter((s) => s.metodo === "PATCH")
const obiettivi = (modulo: HTMLElement) =>
  [...modulo.querySelectorAll(".al-prog__riga-17")].map((r) => [
    r.querySelector(".al-prog__colonna-9 b")?.textContent,
    r.querySelector(".al-prog__colonna-9 .al-testo--tenue")?.textContent,
    r.querySelector(".al-contatore__valore")?.textContent,
  ])
/** The swatch of the filter in row `i` (board 58: `--legenda-colore`). */
const tinta = (modulo: HTMLElement, i = 0) =>
  (modulo.querySelectorAll(".al-legenda__pallino")[i] as HTMLElement).style.getPropertyValue(
    "--legenda-colore",
  )

describe("il modulo", () => {
  it("il nome, il setup e l'obiettivo di ogni filtro come sono adesso", async () => {
    const modulo = await modifica()
    expect(modulo.querySelector(":scope > b")?.textContent).toBe("Modifica")
    expect(modulo.querySelector(":scope > .al-testo--nota")?.textContent).toBe(
      "le ore fatte restano; oggetto e inquadratura si cambiano con «Reinquadra»; un progetto per setup",
    )
    expect(
      [...modulo.querySelectorAll(".al-colonna.al-spazio-2 > .al-testo--piccolo")].map(
        (x) => x.textContent,
      ),
    ).toEqual(["Nome", "Setup", "Obiettivo per filtro"])
    expect((within(modulo).getByRole("textbox") as HTMLInputElement).value).toBe("M 42")
    const setup = within(modulo).getByRole("combobox", { name: "Setup" }) as HTMLSelectElement
    expect(setup.value).toBe("7")
    expect([...setup.options].map((o) => [o.value, o.textContent])).toEqual([
      ["7", "Rifrattore 80 · Mono 26"],
      ["8", "Astrografo 51 · Colori 29"],
    ])
    expect(setup.className).toBe("al-tendina al-tendina--tondo al-prog__setup")
    expect(obiettivi(modulo)).toEqual([["Hα 7nm", "3 h 30 fatte", "5 h"]])
    expect(tinta(modulo)).toBe("var(--filtro-0)")
    const meno = within(modulo).getByRole("button", { name: "Hα 7nm, 30 minuti in meno" })
    const piu = within(modulo).getByRole("button", { name: "Hα 7nm, 30 minuti in più" })
    expect(meno.textContent).toBe("−")
    expect(piu.textContent).toBe("+")
    expect(meno.className).toBe("al-bottone al-bottone--tenue al-bottone--icona")
    expect(within(modulo).getByText("Salva").getAttribute("aria-disabled")).toBeNull()
  })

  it("il nome dato e i filtri senza obiettivo: si parte da zero, l'obiettivo lo scrive l'utente", async () => {
    const modulo = await modifica(
      riga({
        name: "Spada",
        bar: [
          {
            filter_key: "l",
            filter_name: "L",
            passband: "L",
            done_s: 5400,
            goal_s: null,
            done_pct: null,
          },
          {
            filter_key: "",
            filter_name: null,
            passband: null,
            done_s: 0,
            goal_s: null,
            done_pct: null,
          },
        ],
      }),
    )
    expect((within(modulo).getByRole("textbox") as HTMLInputElement).value).toBe("Spada")
    expect(obiettivi(modulo)).toEqual([
      ["L", "1 h 30 fatte", "0 h"],
      ["nessun filtro", "niente ancora", "0 h"],
    ])
    expect(tinta(modulo, 1)).toBe("transparent")
    fireEvent.click(within(modulo).getByRole("button", { name: "L, 30 minuti in meno" }))
    expect(obiettivi(modulo)[0]?.[2]).toBe("0 h")
    fireEvent.click(within(modulo).getByRole("button", { name: "L, 30 minuti in più" }))
    expect(obiettivi(modulo)[0]?.[2]).toBe("30 min")
    salva(modulo)
    await waitFor(() => expect(patch()).toHaveLength(1))
    expect((patch()[0]?.corpo as { goals: unknown[] }).goals).toEqual([
      { filter: "L", panel: 0, goal_s: 1800, exposure_s: null },
      { filter: null, panel: 0, goal_s: null, exposure_s: null },
    ])
  })

  it("i passi sono di mezz'ora e non scendono sotto la mezz'ora", async () => {
    const modulo = await modifica(
      riga({
        bar: [
          {
            filter_key: "l",
            filter_name: "L",
            passband: "L",
            done_s: 0,
            goal_s: 3600,
            done_pct: 0,
          },
        ],
      }),
    )
    const piu = within(modulo).getByRole("button", { name: "L, 30 minuti in più" })
    const meno = within(modulo).getByRole("button", { name: "L, 30 minuti in meno" })
    fireEvent.click(piu)
    expect(obiettivi(modulo)[0]?.[2]).toBe("1 h 30")
    fireEvent.click(meno)
    fireEvent.click(meno)
    expect(obiettivi(modulo)[0]?.[2]).toBe("30 min")
    fireEvent.click(meno)
    expect(obiettivi(modulo)[0]?.[2]).toBe("30 min")
    fireEvent.click(piu)
    salva(modulo)
    await waitFor(() => expect(patch()).toHaveLength(1))
    expect((patch()[0]?.corpo as { goals: unknown[] }).goals).toEqual([
      { filter: "L", panel: 0, goal_s: 3600, exposure_s: null },
    ])
  })
})

describe("cosa manda Salva", () => {
  it("niente cambiato: nome nullo, nessun setup, gli obiettivi con la posa del filtro", async () => {
    const modulo = await modifica()
    const prima = chiamate().filter((u) => u.endsWith("/api/v1/projects")).length
    salva(modulo)
    await waitFor(() =>
      expect(patch()).toEqual([
        {
          url: URL,
          metodo: "PATCH",
          corpo: {
            name: null,
            goals: [{ filter: "Hα 7nm", panel: 0, goal_s: 18000, exposure_s: 300 }],
            confirm: false,
          },
        },
      ]),
    )
    // saved: the form closes and the list is read again
    await waitFor(() => expect(screen.queryByRole("form")).toBeNull())
    expect(chiamate().filter((u) => u.endsWith("/api/v1/projects")).length).toBeGreaterThan(prima)
  })

  it("Stelle come la tavola: acceso dalle righe delle stelle, e va nel corpo solo se si sposta", async () => {
    const stella = {
      role: "stars",
      panel: 0,
      filter_key: "r",
      filter_name: "R",
      passband: "R",
      goal_s: 600,
      exposure_s: 30,
      gain: null,
      offset: null,
      binning: null,
    }
    let modulo = await modifica(riga(), { campi: { plan: [stella] } })
    const interruttore = within(modulo).getByRole("switch")
    expect(interruttore.getAttribute("aria-checked")).toBe("true")
    expect(interruttore.textContent).toBe("StelleRGB corte nel crepuscolo, fuori dalle ore")
    fireEvent.click(interruttore)
    expect(interruttore.getAttribute("aria-checked")).toBe("false")
    salva(modulo)
    await waitFor(() => expect(patch()[0]?.corpo).toMatchObject({ stars_on: false }))
    pulisci()
    modulo = await modifica()
    expect(within(modulo).getByRole("switch").getAttribute("aria-checked")).toBe("false")
    fireEvent.click(within(modulo).getByRole("switch"))
    salva(modulo)
    await waitFor(() => expect(patch()[0]?.corpo).toMatchObject({ stars_on: true }))
  })

  it("un nome nuovo va pulito; lo stesso dell'oggetto o vuoto torna nullo", async () => {
    const modulo = await modifica()
    const nome = within(modulo).getByRole("textbox")
    fireEvent.change(nome, { target: { value: "  Spada  " } })
    salva(modulo)
    await waitFor(() => expect(patch()).toHaveLength(1))
    expect((patch()[0]?.corpo as { name: unknown }).name).toBe("Spada")
    pulisci()
    const m2 = await modifica(riga({ name: "Spada" }))
    fireEvent.change(within(m2).getByRole("textbox"), { target: { value: " M 42 " } })
    salva(m2)
    await waitFor(() => expect(patch()).toHaveLength(1))
    expect((patch()[0]?.corpo as { name: unknown }).name).toBeNull()
    pulisci()
    const m3 = await modifica(riga({ name: "Spada" }))
    fireEvent.change(within(m3).getByRole("textbox"), { target: { value: "   " } })
    salva(m3)
    await waitFor(() => expect(patch()).toHaveLength(1))
    expect((patch()[0]?.corpo as { name: unknown }).name).toBeNull()
  })

  it("i filtri senza nome restano fuori, tranne il senza filtro; i pannelli con un obiettivo o una posa", async () => {
    const r = riga({
      bar: [
        {
          filter_key: "ha",
          filter_name: "Hα 7nm",
          passband: "HA",
          done_s: 12600,
          goal_s: 18000,
          done_pct: 70,
        },
        {
          filter_key: "x",
          filter_name: null,
          passband: null,
          done_s: 600,
          goal_s: 3600,
          done_pct: 16,
        },
        {
          filter_key: "",
          filter_name: null,
          passband: null,
          done_s: 600,
          goal_s: 3600,
          done_pct: 16,
        },
      ],
    })
    const modulo = await modifica(r, {
      campi: {
        filters: [
          {
            filter_key: "ha",
            filter_name: "Hα 7nm",
            passband: "HA",
            panel: 1,
            done_s: 0,
            frames: 0,
            goal_s: 9000,
            exposure_s: null,
          },
          {
            filter_key: "ha",
            filter_name: "Hα 7nm",
            passband: "HA",
            panel: 0,
            done_s: 0,
            frames: 0,
            goal_s: 18000,
            exposure_s: 300,
          },
          {
            filter_key: "ha",
            filter_name: "Hα 7nm",
            passband: "HA",
            panel: 2,
            done_s: 0,
            frames: 0,
            goal_s: null,
            exposure_s: 120,
          },
          {
            filter_key: "ha",
            filter_name: "Hα 7nm",
            passband: "HA",
            panel: 3,
            done_s: 0,
            frames: 0,
            goal_s: null,
            exposure_s: null,
          },
          {
            filter_key: "",
            filter_name: null,
            passband: null,
            panel: 0,
            done_s: 600,
            frames: 2,
            goal_s: 3600,
            exposure_s: 60,
          },
        ],
      },
    })
    salva(modulo)
    await waitFor(() => expect(patch()).toHaveLength(1))
    expect((patch()[0]?.corpo as { goals: unknown[] }).goals).toEqual([
      { filter: "Hα 7nm", panel: 0, goal_s: 18000, exposure_s: 300 },
      { filter: null, panel: 0, goal_s: 3600, exposure_s: 60 },
      { filter: "Hα 7nm", panel: 1, goal_s: 9000, exposure_s: null },
      { filter: "Hα 7nm", panel: 2, goal_s: null, exposure_s: 120 },
    ])
  })

  it("un setup nuovo va nel corpo; tornare al suo no", async () => {
    const modulo = await modifica()
    const setup = within(modulo).getByRole("combobox", { name: "Setup" })
    fireEvent.change(setup, { target: { value: "8" } })
    fireEvent.change(setup, { target: { value: "7" } })
    salva(modulo)
    await waitFor(() => expect(patch()).toHaveLength(1))
    expect(patch()[0]?.corpo).not.toHaveProperty("rig_id")
    pulisci()
    const m2 = await modifica()
    fireEvent.change(within(m2).getByRole("combobox", { name: "Setup" }), {
      target: { value: "8" },
    })
    salva(m2)
    await waitFor(() => expect(patch()).toHaveLength(1))
    expect(patch()[0]?.corpo).toMatchObject({ rig_id: 8, confirm: false })
  })

  it("mentre salva il bottone e' spento", async () => {
    const modulo = await modifica(riga(), {
      patch: { stato: 200, corpo: {}, attesa: new Promise(() => undefined) },
    })
    salva(modulo)
    await waitFor(() =>
      expect(within(modulo).getByText("Salva").getAttribute("aria-disabled")).toBe("true"),
    )
    salva(modulo)
    await new Promise((r) => setTimeout(r, 20))
    expect(patch()).toHaveLength(1)
  })
})

describe("le risposte del backend", () => {
  it("un altro progetto con lo stesso oggetto e setup: l'avviso, e Salva spento", async () => {
    const modulo = await modifica(riga(), {
      patch: { stato: 409, corpo: { detail: { code: "project_exists" } } },
    })
    expect(within(modulo).queryByText(/ha già un progetto/)).toBeNull()
    fireEvent.change(within(modulo).getByRole("combobox", { name: "Setup" }), {
      target: { value: "8" },
    })
    salva(modulo)
    expect(
      await within(modulo).findByText(
        "M 42 ha già un progetto con questo setup: Astrografo 51 · Colori 29. Un progetto per setup.",
      ),
    ).toBeDefined()
    const bottone = within(modulo).getByText("Salva")
    expect(bottone.getAttribute("aria-disabled")).toBe("true")
    salva(modulo)
    await new Promise((r) => setTimeout(r, 20))
    expect(patch()).toHaveLength(1)
    // another rig clears the answer
    fireEvent.change(within(modulo).getByRole("combobox", { name: "Setup" }), {
      target: { value: "7" },
    })
    expect(within(modulo).queryByText(/ha già un progetto/)).toBeNull()
    expect(within(modulo).getByText("Salva").getAttribute("aria-disabled")).toBeNull()
  })

  it("il doppione si vede prima di salvare solo per lo stesso oggetto", async () => {
    const modulo = await modifica(riga(), {
      altri: [riga({ id: 2, catalog_slug: "m-1", object_name: "M 1", rig_id: 8 })],
    })
    fireEvent.change(within(modulo).getByRole("combobox", { name: "Setup" }), {
      target: { value: "8" },
    })
    expect(within(modulo).queryByText(/ha già un progetto/)).toBeNull()
    expect(within(modulo).getByText("Salva").getAttribute("aria-disabled")).toBeNull()
  })

  it("le ore che si perdono chiedono, e un altro setup toglie la domanda", async () => {
    const modulo = await modifica(riga(), {
      patch: { stato: 409, corpo: { detail: { code: "hours_would_drop", lost_s: 9000 } } },
    })
    const setup = within(modulo).getByRole("combobox", { name: "Setup" })
    fireEvent.change(setup, { target: { value: "8" } })
    salva(modulo)
    // board 60: the question is the common Avviso, a block with its title and its why
    const domanda = (await within(modulo).findByText("Prima di salvare")).closest(
      ".al-tessera",
    ) as HTMLElement
    expect(domanda.querySelector(".al-testo--tenue")?.textContent).toBe(
      "Con Astrografo 51 · Colori 29 le 2 h 30 fatte non conterebbero più: sono di un altro setup. I frame restano nell'archivio.",
    )
    expect(within(modulo).getByText("Salva lo stesso")).toBeDefined()
    fireEvent.change(setup, { target: { value: "7" } })
    expect(within(modulo).queryByText("Prima di salvare")).toBeNull()
    expect(within(modulo).getByText("Salva")).toBeDefined()
  })

  it("una 409 senza le ore chiede lo stesso, con zero ore", async () => {
    const modulo = await modifica(riga(), {
      patch: { stato: 409, corpo: { detail: { code: "hours_would_drop" } } },
    })
    fireEvent.change(within(modulo).getByRole("combobox", { name: "Setup" }), {
      target: { value: "8" },
    })
    salva(modulo)
    const domanda = (await within(modulo).findByText("Prima di salvare")).closest(
      ".al-tessera",
    ) as HTMLElement
    expect(domanda.querySelector(".al-testo--tenue")?.textContent).toMatch(
      /^Con Astrografo 51 · Colori 29 le 0 h fatte/,
    )
  })

  it("un errore lo dice e Salva diventa Riprova", async () => {
    const modulo = await modifica(riga(), { patch: { stato: 500, corpo: { detail: "no" } } })
    expect(
      within(modulo).queryByText("Modifica non salvata: AstroLog non risponde, riprova."),
    ).toBeNull()
    salva(modulo)
    expect(
      await within(modulo).findByText("Modifica non salvata: AstroLog non risponde, riprova."),
    ).toBeDefined()
    expect(within(modulo).getByText("Riprova").getAttribute("aria-disabled")).toBeNull()
    expect(screen.getByRole("form", { name: "Modifica il progetto" })).toBeDefined()
  })

  it("una 409 senza codice e' un errore", async () => {
    const modulo = await modifica(riga(), { patch: { stato: 409, corpo: { detail: {} } } })
    salva(modulo)
    expect(
      await within(modulo).findByText("Modifica non salvata: AstroLog non risponde, riprova."),
    ).toBeDefined()
  })
})
