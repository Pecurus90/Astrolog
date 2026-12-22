// @vitest-environment jsdom
/**
 * L'Attrezzatura per i piani di N.I.N.A. (passo 44.4.2.4): la carta «Mancano {n} dati al piano» coi
 * suoi link, i filtri posto per posto della ruota, «Senza ruota», e cosa manca sul pezzo.
 */
import { fireEvent, screen, waitFor, within } from "@testing-library/react"
import { afterEach, describe, expect, it } from "vitest"

import {
  FILTRO,
  OTTICA,
  SETUP,
  apriAttrezzatura,
  attrezzatura,
  carta,
  parte,
  vedi,
} from "./attrezzatura-banco"
import { pulisci, scritture } from "./banco"

afterEach(pulisci)

const CAMERA = {
  ...OTTICA,
  id: 5,
  kind: "camera",
  name: "ASI2600MM",
  plan_missing: ["camera_type", "cooled"],
}
const RUOTA = { ...OTTICA, id: 7, kind: "filter_wheel", name: "ZWO EFW", plan_missing: ["slots"] }
const LUM = { ...FILTRO, id: 4, name: "Lum", passband: "L", bands: [] }

type Manca = (typeof SETUP)["plan_missing"][number]
const manca = (what: string, where: string, altro: Partial<Manca> = {}): Manca => ({
  what,
  where,
  piece_id: null,
  position: null,
  ...altro,
})
type Posto = (typeof SETUP)["places"][number]
const posto = (position: number, altro: Partial<Posto> = {}): Posto => ({
  position,
  nina_name: null,
  nina_was: null,
  filter_id: null,
  confirmed: true,
  ...altro,
})

/** La pagina col setup di prova cambiato cosi'. */
async function apri(setup: Partial<typeof SETUP>, porte: Record<string, unknown> = {}) {
  attrezzatura(
    {
      instruments: [OTTICA, CAMERA, RUOTA],
      filters: [FILTRO, LUM],
      rigs: [{ ...SETUP, plan_missing: [], ...setup }],
    },
    porte,
  )
  await apriAttrezzatura()
}

const mancanti = () => screen.findByRole("region", { name: /al piano$/i })
const filtri = () => screen.findByRole("region", { name: /^filtri$/i })
const righe = (dove: HTMLElement, cosa: string) =>
  [...dove.querySelectorAll(`[${cosa}]`)].map((x) => x.textContent)

describe("cosa manca al piano", () => {
  it("una riga per posto dove si scrive, coi dati di quella riga", async () => {
    await apri({
      plan_missing: [
        manca("camera_type", "piece", { piece_id: 5 }),
        manca("cooled", "piece", { piece_id: 5 }),
        manca("camera", "rig"),
        manca("filter_wheel", "rig"),
        manca("place", "rig", { position: 3 }),
        manca("focus_min", "night"),
        manca("temperature", "night"),
      ],
    })
    const c = await mancanti()
    expect(within(c).getByRole("heading").textContent).toContain("Mancano 7 dati al piano")
    expect(righe(c, "data-manca")).toEqual([
      "ASI2600MM ↗ mono o a colori, raffreddata o no",
      "Da confermare ↗ camera",
      "Parti ↗ ruota portafiltri",
      "Filtri ↗ conferma il posto 3",
      "Piano della notte ↗ autofocus, temperatura della camera",
    ])
  })

  it("uno solo al singolare, e nessuno niente carta", async () => {
    await apri({ plan_missing: [manca("filter_wheel", "rig")] })
    expect((await mancanti()).textContent).toContain("Manca 1 dato al piano")
    pulisci()
    await apri({})
    await carta()
    expect(screen.queryByRole("region", { name: /al piano$/i })).toBeNull()
  })

  it("la riga della camera apre la camera, quella della ruota la sua parte", async () => {
    await apri({
      plan_missing: [manca("filter_wheel", "rig"), manca("camera_type", "piece", { piece_id: 5 })],
    })
    fireEvent.click(within(await mancanti()).getByRole("link", { name: /^parti/i }))
    expect(await screen.findByRole("combobox", { name: /^ruota portafiltri/i })).toBeDefined()
    fireEvent.click(within(await mancanti()).getByRole("link", { name: /^asi2600mm/i }))
    const elenco = await screen.findByRole("list", { name: "Camere" })
    expect(elenco.textContent).toContain("Al piano manca: mono o a colori, raffreddata o no")
  })

  it("la riga della notte porta alla carta del setup in Impostazioni", async () => {
    await apri({ plan_missing: [manca("focus_min", "night")] })
    fireEvent.click(within(await mancanti()).getByRole("link", { name: /^piano della notte/i }))
    await waitFor(() => expect(window.location.pathname).toBe("/impostazioni/nina"))
    expect(window.location.search).toBe("?setup=10")
  })

  it("i filtri si aprono dalla riga; senza il numero di posti si apre prima la ruota", async () => {
    await apri({
      wheel_slots: 1,
      places: [posto(1)],
      plan_missing: [manca("filters", "rig")],
    })
    fireEvent.click(within(await mancanti()).getByRole("link", { name: /^filtri/i }))
    expect(await screen.findByRole("combobox", { name: "Posto 1" })).toBeDefined()
    pulisci()
    await apri({
      plan_missing: [manca("slots", "piece", { piece_id: 7 }), manca("filters", "rig")],
    })
    fireEvent.click(within(await mancanti()).getByRole("link", { name: /^filtri/i }))
    expect((await vedi(/ruote portafiltri/i)).textContent).toContain(
      "Al piano manca: numero di posizioni",
    )
  })
})

describe("i filtri del setup", () => {
  it("ogni posto col nome di N.I.N.A., il filtro, vuoto o da confermare", async () => {
    await apri({
      wheel_slots: 4,
      places: [
        posto(1, { nina_name: "L", filter_id: 4 }),
        posto(2, { nina_name: "H", nina_was: "Ha", filter_id: 3, confirmed: false }),
        posto(3, { nina_name: "Boh", confirmed: false }),
        posto(4, { nina_name: "None" }),
      ],
    })
    const f = await filtri()
    expect(f.textContent).toContain("Posto · N.I.N.A.")
    expect(righe(f, "data-posto")).toEqual([
      "1LLum",
      "2Hprima «Ha»Ha? da confermare",
      "3Boh? da confermare",
      "4Nonevuoto",
    ])
  })

  it("Salva manda tutti i posti, anche quelli non toccati", async () => {
    await apri(
      {
        wheel_slots: 3,
        places: [
          posto(1, { nina_name: "L", filter_id: 4 }),
          posto(2, { nina_name: "H", confirmed: false }),
          posto(3, { filter_id: 3 }),
        ],
      },
      {
        "PUT /api/v1/gear/rigs/10/filters": {
          stato: 200,
          corpo: { id: 10, requeued: 0, run_started: false },
        },
      },
    )
    fireEvent.click(within(await filtri()).getByRole("button", { name: /^modifica i filtri/i }))
    // an unknown name is chosen before saving: Salva off, never confirmed as empty by itself
    const due = screen.getByRole<HTMLSelectElement>("combobox", {
      name: "Posto 2 · H · da confermare",
    })
    expect(due.selectedOptions[0]?.textContent).toBe("Da confermare")
    fireEvent.click(screen.getByRole("button", { name: /salva/i }))
    expect(scritture()).toHaveLength(0)
    fireEvent.change(due, { target: { value: "3" } })
    fireEvent.change(screen.getByRole("combobox", { name: "Posto 3" }), { target: { value: "" } })
    fireEvent.click(screen.getByRole("button", { name: /salva/i }))
    await waitFor(() => expect(scritture()).toHaveLength(1))
    expect(scritture()[0]?.corpo).toEqual({ filter_ids: [4, 3, null] })
    await waitFor(() => expect(screen.queryByRole("combobox", { name: /^posto/i })).toBeNull())
  })

  it("senza ruota i filtri si scelgono da un elenco, senza posti", async () => {
    await apri(
      { no_wheel: true, places: [posto(1, { filter_id: 4 })] },
      {
        "PUT /api/v1/gear/rigs/10/filters": {
          stato: 200,
          corpo: { id: 10, requeued: 0, run_started: false },
        },
      },
    )
    const f = await filtri()
    expect(f.textContent).not.toContain("Posto")
    expect(righe(f, "data-posto")).toEqual(["Lum"])
    expect((await parte("filter_wheel")).textContent).toContain("Senza ruota")
    fireEvent.click(within(f).getByRole("button", { name: /^modifica i filtri/i }))
    fireEvent.click(within(f).getByText("Lum"))
    fireEvent.click(within(f).getByText("Ha"))
    fireEvent.click(screen.getByRole("button", { name: /salva/i }))
    await waitFor(() => expect(scritture()[0]?.corpo).toEqual({ filter_ids: [3] }))
  })

  it("senza ruota e senza filtri la carta dice vuoto; coi filtri dei file il modulo parte da quelli", async () => {
    await apri({ no_wheel: true })
    expect((await filtri()).textContent).toContain("vuoto")
    pulisci()
    const daiFile = { kind: "filter", id: 4, name: "Lum", frames: 9, chosen: false, passband: "L" }
    await apri(
      { no_wheel: true, parts: [daiFile] },
      {
        "PUT /api/v1/gear/rigs/10/filters": {
          stato: 422,
          corpo: { detail: { code: "places_do_not_fit" } },
        },
      },
    )
    fireEvent.click(within(await filtri()).getByRole("button", { name: /^modifica i filtri/i }))
    fireEvent.click(screen.getByRole("button", { name: /salva/i }))
    await waitFor(() => expect(scritture()[0]?.corpo).toEqual({ filter_ids: [4] }))
    expect(await screen.findByText("Un filtro sta oltre i posti della ruota.")).toBeDefined()
  })

  it("«Senza ruota» sta nella scelta della ruota, anche senza ruote fra gli strumenti", async () => {
    attrezzatura(
      {},
      {
        "PUT /api/v1/gear/rigs/10/parts/filter_wheel": {
          stato: 200,
          corpo: { id: 10, requeued: 0, run_started: false },
        },
      },
    )
    await apriAttrezzatura()
    fireEvent.click(
      within(await parte("filter_wheel")).getByRole("button", { name: /^seleziona/i }),
    )
    fireEvent.change(screen.getByRole("combobox", { name: /^ruota portafiltri/i }), {
      target: { value: "-1" },
    })
    fireEvent.click(screen.getByRole("button", { name: /salva/i }))
    await waitFor(() => expect(scritture()[0]?.corpo).toEqual({ piece_id: null, none: true }))
  })
})
