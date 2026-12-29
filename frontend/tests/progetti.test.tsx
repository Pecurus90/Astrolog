// @vitest-environment jsdom
/**
 * La pagina **Progetti** (tavola v82): i gruppi e le righe come li scrive l'API, la scheda dal suo
 * indirizzo, i gesti che chiedono prima (setup che fa perdere ore, doppione, Elimina).
 */
import { fireEvent, screen, waitFor, within } from "@testing-library/react"
import { afterEach, describe, expect, it } from "vitest"

import {
  SALUTE,
  SPINA,
  STANOTTE,
  disegna,
  impostazioni,
  pulisci,
  rispondi,
  scritture,
} from "./banco"

afterEach(pulisci)

const RIGA = {
  id: 1,
  catalog_slug: "m-42",
  name: null as string | null,
  object_name: "M 42",
  common_name: "Great Orion Nebula" as string | null,
  rig_id: 7,
  rig_title: "Rifrattore 80 · Mono 26",
  group: "running" as "running" | "waiting" | "stalled" | "finished",
  done_s: 18600,
  goal_s: 28800,
  missing_s: 10200,
  over_s: 0,
  done_pct: 65,
  goal_reached: false,
  bar: [
    {
      filter_key: "ha",
      filter_name: "Hα 7nm",
      passband: "HA",
      done_s: 12600,
      goal_s: 18000,
      done_pct: 70,
    },
  ],
  last_night: "2026-11-20",
  next_night: { night_date: "2026-12-05", visible_s: 17100 } as {
    night_date: string
    visible_s: number
  } | null,
  back_month: null as number | null,
  stalled: null as {
    since: string
    first_month: string
    last_month: string
    for_months: number
  } | null,
  finished_at: null as string | null,
  framing: null,
}
const ATTESA = {
  ...RIGA,
  id: 2,
  catalog_slug: "m-101",
  object_name: "M 101",
  common_name: null,
  group: "waiting" as const,
  next_night: null,
  back_month: 3,
}
const FERMO = {
  ...RIGA,
  id: 3,
  catalog_slug: "m-51",
  object_name: "M 51",
  common_name: null,
  group: "stalled" as const,
  next_night: null,
  stalled: { since: "2025-01-10", first_month: "2026-01", last_month: "2026-04", for_months: 17 },
}
const FINITO = {
  ...RIGA,
  id: 4,
  catalog_slug: "m-45",
  object_name: "M 45",
  common_name: null,
  group: "finished" as const,
  next_night: null,
  finished_at: "2026-02-12T20:00:00+00:00",
}
const ALTRO_SETUP = { ...RIGA, id: 5, rig_id: 8, rig_title: "Astrografo 51 · Colori 29" }

const scheda = (r: typeof RIGA) => ({
  ...r,
  filters: [
    {
      filter_key: "ha",
      filter_name: "Hα 7nm",
      passband: "HA",
      panel: 0,
      done_s: 12600,
      frames: 42,
      goal_s: 18000,
      exposure_s: 300,
    },
  ],
  panels: [],
  unplaced_frames: 0,
  nights: [
    {
      night_id: 11,
      night_date: "2026-11-20",
      site: "Casa",
      integration_s: 6000,
      frames: 20,
      shooting: "narrowband",
    },
  ],
  months: [],
  measures: null,
  plan: [],
  picture: null,
})

function progetti(
  righe: (typeof RIGA)[],
  porte: Parameters<typeof rispondi>[0] = {},
  casa: string | null = "Casa",
  offers = { asked: 0, later: false },
) {
  rispondi({
    ...porte,
    ...STANOTTE,
    ...Object.fromEntries(
      righe.map((r) => [`/api/v1/projects/${r.id}`, { stato: 200, corpo: scheda(r) }]),
    ),
    "/api/v1/solar-projects": { stato: 200, corpo: { projects: [] } },
    "/api/v1/projects": {
      stato: 200,
      corpo: { projects: righe, home_site: casa, offers },
    },
    "/api/v1/gear": {
      stato: 200,
      corpo: {
        instruments: [],
        rigs: [
          { id: 7, title: "Rifrattore 80 · Mono 26" },
          { id: 8, title: "Astrografo 51 · Colori 29" },
        ],
        filters: [],
      },
    },
    "/api/v1/settings": { stato: 200, corpo: impostazioni(true) },
    "/api/v1/review": { stato: 200, corpo: { to_confirm: 0 } },
    "/api/health": { stato: 200, corpo: SALUTE },
    ...SPINA,
  })
}

/** The rig select, once Gear's rigs are its options. */
async function scegliSetup(modulo: HTMLElement, id: string) {
  await within(modulo).findByRole("option", { name: /Astrografo 51/ })
  fireEvent.change(within(modulo).getByRole("combobox", { name: "Setup" }), {
    target: { value: id },
  })
}

async function apri(indirizzo = "/progetti") {
  window.history.pushState({}, "", indirizzo)
  await disegna()
}

describe("la pagina Progetti", () => {
  it("un progetto nato dalla prima scansione senza obiettivo lo dice nella riga", async () => {
    // [T] Progetti.dc.html 191, 201: «dalla prima scansione · obiettivo da scrivere», anello «—»
    const nato = { ...RIGA, origin: "first_reading", goal_s: null, done_pct: null }
    progetti([nato as unknown as typeof RIGA])
    await apri()
    expect(await screen.findByText("dalla prima scansione · obiettivo da scrivere")).toBeDefined()
    expect(screen.getAllByText("senza obiettivo").length).toBeGreaterThan(0)
  })

  it("la domanda della prima scansione sta in cima all'elenco, anche senza progetti", async () => {
    // [T] Progetti.dc.html 37, 305
    progetti([], {}, "Casa", { asked: 3, later: false })
    await apri()
    const c = within(await screen.findByRole("region", { name: "Prima scansione finita" }))
    expect(c.getByText(/^3 oggetti già ripresi\. Finito resta in Archivio/)).toBeDefined()
    expect(c.getByRole("button", { name: "Decido dopo" })).toBeDefined()
  })

  it("mette ogni progetto nel suo gruppo con la riga che l'API gli da'", async () => {
    progetti([RIGA, ATTESA, FERMO, FINITO])
    await apri()
    expect(await screen.findByText(/^IN CORSO · 1$/)).toBeDefined()
    expect(screen.getByText(/^prossima: .* · 4 h 45 visibili$/)).toBeDefined()
    expect(screen.getByText("torna buono a marzo")).toBeDefined()
    expect(screen.getByText("fermo da 1 anno e 5 mesi")).toBeDefined()
    expect(screen.getByText("finito il 12 febbraio 2026")).toBeDefined()
    // la percentuale e' quella dell'API, non un conto della pagina
    expect(screen.getAllByText("65%").length).toBeGreaterThan(0)
  })

  it("senza progetti dice che non ce ne sono e porta al Planner", async () => {
    progetti([])
    await disegna()
    window.history.pushState({}, "", "/progetti")
    fireEvent.popState(window)
    expect(await screen.findByText("Nessun progetto ancora.")).toBeDefined()
    expect(screen.getByRole("link", { name: "Apri il Planner" })).toBeDefined()
  })

  it("senza sito di casa lo dice in cima", async () => {
    progetti([RIGA], {}, null)
    await apri()
    expect(await screen.findByText("Nessun sito")).toBeDefined()
  })

  it("Modifica: un setup che fa perdere ore chiede prima, poi salva lo stesso", async () => {
    progetti([RIGA], {
      "PATCH /api/v1/projects/1": {
        stato: 409,
        corpo: { detail: { code: "hours_would_drop", lost_s: 9000 } },
      },
    })
    await apri("/progetti?p=1")
    fireEvent.click(await screen.findByRole("button", { name: "Altre azioni sul progetto" }))
    fireEvent.click(await screen.findByRole("menuitem", { name: "Modifica" }))
    const modulo = await screen.findByRole("form", { name: "Modifica il progetto" })
    await scegliSetup(modulo, "8")
    fireEvent.click(within(modulo).getByText("Salva"))
    expect(await within(modulo).findByText(/le 2 h 30 fatte non conterebbero più/)).toBeDefined()
    fireEvent.click(within(modulo).getByText("Salva lo stesso"))
    await waitFor(() => {
      const ultima = scritture()
        .filter((s) => s.metodo === "PATCH")
        .at(-1)
      expect(ultima?.corpo).toMatchObject({ rig_id: 8, confirm: true })
    })
  })

  it("Modifica: lo stesso oggetto con un setup che ha gia' il progetto non si salva", async () => {
    progetti([RIGA, ALTRO_SETUP])
    await apri("/progetti?p=1")
    fireEvent.click(await screen.findByRole("button", { name: "Altre azioni sul progetto" }))
    fireEvent.click(await screen.findByRole("menuitem", { name: "Modifica" }))
    const modulo = await screen.findByRole("form", { name: "Modifica il progetto" })
    await scegliSetup(modulo, "8")
    expect(
      await within(modulo).findByText(/M 42 ha già un progetto con questo setup/),
    ).toBeDefined()
    fireEvent.click(within(modulo).getByText("Salva"))
    expect(scritture().filter((s) => s.metodo === "PATCH")).toEqual([])
  })

  it("Elimina chiede conferma e poi elimina", async () => {
    progetti([RIGA], {
      "DELETE /api/v1/projects/1": { stato: 200, corpo: { project_id: 1, deleted: true } },
    })
    await apri("/progetti?p=1")
    fireEvent.click(await screen.findByRole("button", { name: "Altre azioni sul progetto" }))
    fireEvent.click(await screen.findByRole("menuitem", { name: "Elimina" }))
    const conferma = await screen.findByRole("alertdialog", { name: "Eliminare il progetto?" })
    expect(scritture().filter((s) => s.metodo === "DELETE")).toEqual([])
    fireEvent.click(within(conferma).getByText("Elimina"))
    await waitFor(() =>
      expect(scritture().some((s) => s.metodo === "DELETE" && s.url.endsWith("/projects/1"))).toBe(
        true,
      ),
    )
  })
})
