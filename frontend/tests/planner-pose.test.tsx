// @vitest-environment jsdom
/**
 * Planner › Inquadratura, carta *Pose* e piede *Salva* (tavola v84 232-246, 916-993, 263-265):
 * cosa dice ogni riga coi frame, senza obiettivo, raggiunto, aggiunto a mano; cosa rimandano a
 * Crea i gesti; quando Salva e' spento e perche'; cosa scrive (POST o PATCH), il toast con
 * Annulla, «Prima di salvare» con le ore che non conterebbero piu', l'errore con Riprova.
 */
import { QueryClientProvider } from "@tanstack/react-query"
import { fireEvent, render, screen, waitFor } from "@testing-library/react"
import type { ReactNode } from "react"
import { MemoryRouter } from "react-router"
import { afterEach, describe, expect, it, vi } from "vitest"

import type { PlannerCreate } from "../src/api/planner"
import type { Salvataggio } from "../src/api/salvataggio"
import { nuoviDati } from "../src/dati"
import { oreEMinuti } from "../src/i18n"
import { CartaDellePose } from "../src/PlannerInquadraPose"
import { pulisci, rispondi, scritture } from "./banco"

afterEach(pulisci)

type Riga = PlannerCreate["filters"][number]

function riga(r: Partial<Riga> = {}): Riga {
  return {
    filter_name: "Ha",
    filter_key: "ha",
    passband: "HA",
    band: "narrow",
    goal_s: 7200,
    exposure_s: 300,
    binning: null,
    done_s: 0,
    provisional_s: 0,
    not_found_s: 0,
    to_shoot_s: 9000,
    frames_left: 30,
    done_pct: 0,
    reached: false,
    left_s: 7200,
    added_by_hand: false,
    start_binning: null,
    ...r,
  }
}

function proposta(p: Partial<PlannerCreate> = {}): PlannerCreate {
  return {
    schemes: [
      { scheme: "sho", offered: true },
      { scheme: "hoo", offered: true },
      { scheme: "lrgb", offered: false },
    ],
    scheme: "hoo",
    filters: [riga()],
    stars: false,
    star_filters: [],
    star_frames: null,
    stars_s: 0,
    goal_step_s: 1800,
    star_title: null,
    stars_missing: [],
    addable: [{ name: "SII", passband: "SII" }],
    others: [],
    panels: 1,
    total_s: 7200,
    done_s: 0,
    provisional_s: 0,
    not_found_s: 0,
    left_s: 7200,
    to_shoot_s: 9000,
    margin_pct: 25,
    not_found: [],
    nights: 2,
    best_month: 10,
    sky: "known",
    start: { hours_min: 600, broad_s: 120, narrow_s: 300 },
    name_default: "NGC 1499",
    priority: "medium",
    project_id: null,
    other_setups: [],
    can_save: true,
    reason: null,
    ...p,
  }
}

function pose(p: PlannerCreate) {
  const onRighe = vi.fn()
  const onSchema = vi.fn()
  const onPriorita = vi.fn()
  const onStelle = vi.fn()
  render(
    <CartaDellePose
      proposta={p}
      prova={false}
      sito="Casa"
      setup="Rifrattore"
      priorita={p.priority}
      onSchema={onSchema}
      onRighe={onRighe}
      onPriorita={onPriorita}
      onStelle={onStelle}
    />,
  )
  return {
    carta: screen.getByRole("region", { name: "Pose" }),
    onRighe,
    onSchema,
    onPriorita,
    onStelle,
  }
}

describe("Pose", () => {
  it("dai frame senza obiettivo: ore fatte, − spento, + parte da zero (#141)", () => {
    const fatte = 19800 // 5 h 30
    const { carta, onRighe } = pose(
      proposta({
        filters: [
          riga({ goal_s: null, done_s: fatte, done_pct: null, left_s: null, frames_left: null }),
        ],
        total_s: null,
        done_s: fatte,
        left_s: 0,
      }),
    )
    expect(carta.textContent).toContain(`${oreEMinuti(fatte)} fatte \u{00b7} senza obiettivo`)
    expect(carta.textContent).toContain("Dai tuoi frame con Rifrattore")
    expect(carta.textContent).toContain(
      `obiettivo da scrivere \u{00b7} gi\u{00e0} fatte ${oreEMinuti(fatte)}`,
    )
    const meno = screen.getByRole("button", { name: "Senza obiettivo: niente da togliere" })
    expect(meno.getAttribute("aria-disabled")).toBe("true")
    fireEvent.click(meno)
    expect(onRighe).not.toHaveBeenCalled()
    fireEvent.click(screen.getByRole("button", { name: /Scrivi l'obiettivo di Ha/ }))
    // the goal starts at zero, the user writes it (#141, starting goal)
    expect(onRighe).toHaveBeenCalledWith([expect.objectContaining({ filter: "Ha", goal_s: 1800 })])
  })

  it("raggiunto su un mosaico: la parola, la barretta piena, i pannelli nel totale", () => {
    const { carta } = pose(
      proposta({
        filters: [riga({ done_s: 14400, done_pct: 100, reached: true, left_s: 0, frames_left: 0 })],
        panels: 2,
        total_s: 14400,
        done_s: 14400,
        left_s: 0,
      }),
    )
    expect(carta.textContent).toContain("\u{2713} obiettivo raggiunto")
    expect(carta.textContent).toContain("2 pannelli")
    const barra = carta.querySelector("span[aria-hidden='true'] > i") as HTMLElement
    expect(barra.style.getPropertyValue("--plan-width")).toBe("100%")
  })

  it("mancano le ore della riga, coi frame su piu' pannelli", () => {
    const { carta } = pose(
      proposta({
        filters: [
          riga({ done_s: 3600, left_s: 10800, to_shoot_s: 13500, frames_left: 45, done_pct: 25 }),
        ],
        panels: 2,
        total_s: 14400,
        done_s: 3600,
        left_s: 10800,
        to_shoot_s: 13500,
      }),
    )
    expect(carta.textContent).toContain(
      "1 h fatte \u{00b7} mancano 3 h \u{00b7} se ne riprendono 3 h 45, 45 frame su 2 pannelli",
    )
    expect(carta.textContent).toContain(
      "3 h 45da riprendere \u{00b7} obiettivo 4 h, gi\u{00e0} fatte 1 h \u{00b7} +25% \u{00b7} 2 pannelli",
    )
    expect(carta.querySelector("[role='note']")).toBeNull()
  })

  it("un progetto nuovo: le ore col margine, e il totale dice quanto", () => {
    const { carta } = pose(proposta({ filters: [riga(), riga({ added_by_hand: true })] }))
    expect(carta.textContent).toContain("2 h 30 col margine, 30 frame")
    expect(carta.textContent).toContain("aggiunto a mano \u{00b7} 2 h 30 col margine, 30 frame")
    expect(carta.textContent).toContain("2 h 30da riprendere \u{00b7} obiettivo 2 h + 25%")
  })

  it("le provvisorie e le non trovate accanto alle fatte, mai sommate", () => {
    const { carta } = pose(
      proposta({
        filters: [
          riga({ done_s: 3600, provisional_s: 1800, not_found_s: 4800, left_s: 3600 }),
          riga({
            filter_key: "oiii",
            filter_name: "OIII",
            provisional_s: 9000,
            to_shoot_s: 0,
            frames_left: 0,
          }),
        ],
        done_s: 3600,
        provisional_s: 10800,
        not_found_s: 4800,
        not_found: [
          { night_date: "2026-12-08", filters: [{ filter_name: "Ha", passband: "HA" }] },
          { night_date: null, filters: [{ filter_name: null, passband: null }] },
        ],
      }),
    )
    expect(carta.textContent).toContain(
      "1 h fatte \u{00b7} 30 min provvisori, da confermare \u{00b7} 1 h 20 non trovate dalla scansione \u{00b7} mancano 1 h \u{00b7} se ne riprendono",
    )
    expect(carta.textContent).toContain(
      "0 h fatte \u{00b7} 2 h 30 provvisorie, da confermare \u{00b7} mancano 2 h \u{00b7} bastano le provvisorie",
    )
    expect(carta.textContent).toContain(
      "gi\u{00e0} fatte 1 h, 3 h provvisorie da confermare \u{00b7} +25%",
    )
    expect(carta.querySelector("[role='note']")?.textContent).toBe(
      "! 1 h 20 non trovate dalla scansione (Ha, notte dell'8 dicembre; nessun filtro): il plugin ha annunciato i frame, ma i file sono spostati o scartati. Non contano e si riprendono; se i file tornano, la prossima scansione li conferma.",
    )
  })

  it("mezz'ora senza frame: × la toglie; + aggiunge mezz'ora", () => {
    const { onRighe } = pose(
      proposta({
        filters: [
          riga({ goal_s: 1800 }),
          riga({ filter_name: "OIII", filter_key: "oiii", passband: "OIII" }),
        ],
      }),
    )
    const togli = screen.getByRole("button", { name: "Togli Ha" })
    expect(togli.textContent).toBe("\u{00d7}")
    fireEvent.click(togli)
    expect(onRighe).toHaveBeenLastCalledWith([expect.objectContaining({ filter: "OIII" })])
    fireEvent.click(screen.getByRole("button", { name: "Mezz'ora in pi\u{00f9} di OIII" }))
    expect(onRighe).toHaveBeenLastCalledWith([
      expect.objectContaining({ filter: "Ha", goal_s: 1800 }),
      expect.objectContaining({ filter: "OIII", goal_s: 9000 }),
    ])
  })

  it("schemi offerti, filtro aggiunto a un'ora, priorita'", () => {
    const { onRighe, onSchema, onPriorita } = pose(proposta())
    expect(screen.queryByRole("radio", { name: "LRGB" })).toBeNull()
    fireEvent.click(screen.getByRole("radio", { name: "SHO" }))
    expect(onSchema).toHaveBeenCalledWith("sho")
    fireEvent.click(screen.getByRole("button", { name: "+ Aggiungi un filtro" }))
    fireEvent.click(screen.getByRole("button", { name: "SII" }))
    expect(onRighe).toHaveBeenLastCalledWith([
      expect.objectContaining({ filter: "Ha" }),
      { filter: "SII", goal_s: 3600, exposure_s: null },
    ])
    fireEvent.click(screen.getByRole("radio", { name: "Alta" }))
    expect(onPriorita).toHaveBeenCalledWith("high")
  })

  it("setup fatto a mano senza filtri: «Tutti i filtri» chiuso offre quelli di Attrezzatura (#164)", () => {
    const { onRighe } = pose(
      proposta({
        filters: [],
        addable: [],
        others: [{ name: "Ha 7nm", passband: "HA" }],
        total_s: null,
        can_save: false,
        reason: "no_hours",
      }),
    )
    fireEvent.click(screen.getByRole("button", { name: "+ Aggiungi un filtro" }))
    expect(screen.queryByRole("button", { name: "Ha 7nm" })).toBeNull()
    const tutti = screen.getByRole("button", { name: "Tutti i filtri" })
    expect(tutti.getAttribute("aria-expanded")).toBe("false")
    fireEvent.click(tutti)
    // closing Aggiungi closes it too: it opens again closed
    fireEvent.click(screen.getByRole("button", { name: "Chiudi" }))
    fireEvent.click(screen.getByRole("button", { name: "+ Aggiungi un filtro" }))
    expect(screen.queryByRole("button", { name: "Ha 7nm" })).toBeNull()
    fireEvent.click(screen.getByRole("button", { name: "Tutti i filtri" }))
    fireEvent.click(screen.getByRole("button", { name: "Ha 7nm" }))
    expect(onRighe).toHaveBeenLastCalledWith([{ filter: "Ha 7nm", goal_s: 3600, exposure_s: null }])
  })

  it("senza ore fatte niente barretta; un filtro senza frame ne' obiettivo: «senza obiettivo», − spento", () => {
    const { carta } = pose(
      proposta({
        filters: [
          riga(),
          riga({
            filter_name: "L",
            filter_key: "l",
            passband: "L",
            goal_s: null,
            done_pct: null,
            left_s: null,
            frames_left: null,
          }),
        ],
      }),
    )
    expect(carta.querySelector("span[aria-hidden='true'] > i")).toBeNull()
    const meno = screen.getAllByRole("button", { name: "Senza obiettivo: niente da togliere" })
    expect(meno.map((b) => b.getAttribute("aria-disabled"))).toEqual(["true"])
    expect(carta.textContent).toContain("senza obiettivo")
    expect(carta.textContent).not.toMatch(/(^|\D)0 frame/)
  })

  it("la posa si scrive e va a Crea all'uscita dal campo", () => {
    const { onRighe } = pose(proposta())
    const posa = screen.getByLabelText("Posa di Ha in secondi")
    fireEvent.change(posa, { target: { value: "600" } })
    expect(onRighe).not.toHaveBeenCalled()
    fireEvent.blur(posa)
    expect(onRighe).toHaveBeenCalledWith([expect.objectContaining({ exposure_s: 600 })])
  })

  it("il binning parte da Impostazioni e cambia per il progetto; gain e offset non ci sono (v100)", () => {
    const { carta, onRighe } = pose(proposta({ filters: [riga({ binning: 1, start_binning: 1 })] }))
    expect(carta.textContent).toContain("da Impostazioni \u{203a} N.I.N.A.")
    fireEvent.change(screen.getByLabelText("Binning di Ha"), { target: { value: "2" } })
    expect(onRighe).toHaveBeenLastCalledWith([expect.objectContaining({ binning: 2 })])
    expect(carta.textContent).not.toMatch(/gain|offset/i)
  })

  it("un binning scritto torna al trattino, il profilo di N.I.N.A.", () => {
    const { onRighe } = pose(proposta({ filters: [riga({ binning: 2 })] }))
    fireEvent.change(screen.getByLabelText("Binning di Ha"), { target: { value: "" } })
    expect(onRighe).toHaveBeenLastCalledWith([expect.objectContaining({ binning: null })])
  })

  it("una riga diversa dalla partenza dice «cambiato per questo progetto»", () => {
    const { carta } = pose(proposta({ filters: [riga({ binning: 2, start_binning: 1 })] }))
    expect(carta.textContent).toContain("cambiato per questo progetto")
    expect(carta.textContent).not.toContain("da Impostazioni \u{203a} N.I.N.A.")
  })

  it("Frame per le stelle: l'interruttore chiede a Crea, la riga va a passi di cinque", () => {
    const { onStelle } = pose(proposta())
    const interruttore = screen.getByRole("switch", { name: "Stelle" })
    expect(interruttore.getAttribute("aria-checked")).toBe("false")
    fireEvent.click(interruttore)
    expect(onStelle).toHaveBeenCalledWith(true, null)
  })

  it("stelle mono: i nomi da Crea, in parti uguali, binning in sola lettura", () => {
    const stella = (n: string) =>
      riga({ filter_name: n, filter_key: n.toLowerCase(), passband: n, band: "broad",
             goal_s: 600, exposure_s: 30, binning: 1 }) // prettier-ignore
    const { carta, onStelle } = pose(
      proposta({
        stars: true,
        star_filters: ["R", "G", "B"].map(stella),
        star_frames: 20,
        stars_s: 1800,
        star_title: "Baader R, G, B",
      }),
    )
    expect(carta.textContent).toContain("Stelle \u{00b7} Baader R, G, B")
    expect(carta.textContent).toContain("in parti uguali: 20 frame per filtro, 30 min")
    expect(carta.textContent).toContain("20 \u{00d7} 3")
    expect(screen.getByText("binning 1 \u{00d7} 1")).toBeDefined()
    fireEvent.click(screen.getByRole("button", { name: "Cinque frame in pi\u{00f9}" }))
    expect(onStelle).toHaveBeenLastCalledWith(
      true,
      ["R", "G", "B"].map((f) => expect.objectContaining({ filter: f, frames: 25, goal_s: null })),
    )
    const posa = screen.getByLabelText("Posa dei frame per le stelle, in secondi")
    fireEvent.change(posa, { target: { value: "60" } })
    fireEvent.blur(posa)
    expect(onStelle).toHaveBeenLastCalledWith(
      true,
      ["R", "G", "B"].map(() => expect.objectContaining({ frames: 20, exposure_s: 60 })),
    )
  })

  it("stelle con un filtro: meno si ferma a cinque frame", () => {
    const una = riga({ filter_name: "L-Pro", filter_key: "l-pro", passband: "UV_IR_CUT",
                       band: "broad", goal_s: 150, exposure_s: 30 }) // prettier-ignore
    const { carta, onStelle } = pose(
      proposta({
        stars: true,
        star_filters: [una],
        star_frames: 5,
        stars_s: 150,
        star_title: "L-Pro",
      }),
    )
    expect(carta.textContent).toContain("Stelle \u{00b7} L-Pro")
    expect(carta.textContent).toContain("5 frame, ")
    const meno = screen.getByRole("button", { name: "Cinque frame in meno" })
    expect(meno.getAttribute("aria-disabled")).toBe("true")
    fireEvent.click(meno)
    expect(onStelle).not.toHaveBeenCalled()
  })

  it("stelle senza filtro e mono senza R, G e B (v93.2)", () => {
    const senza = riga({ filter_name: null, filter_key: "", passband: "NONE", band: "broad",
                         goal_s: 600, exposure_s: 30 }) // prettier-ignore
    const { carta } = pose(
      proposta({ stars: true, star_filters: [senza], star_frames: 20, stars_s: 600 }),
    )
    expect(carta.textContent).toContain("Stelle \u{00b7} senza filtro")
    pulisci()
    const mancano = pose(proposta({ stars: true, stars_missing: ["R", "G", "B"] }))
    expect(mancano.carta.textContent).toContain("Stelle \u{00b7} mancano R, G, B")
    expect(mancano.carta.textContent).toContain("In Attrezzatura questo setup non ha R, G e B")
    expect(screen.queryByRole("button", { name: "Cinque frame in pi\u{00f9}" })).toBeNull()
    pulisci()
    const gb = pose(proposta({ stars: true, stars_missing: ["G", "B"] })) // #136
    expect(gb.carta.textContent).toContain("Stelle \u{00b7} mancano G, B")
    expect(gb.carta.textContent).toContain("questo setup non ha G e B:")
  })
})

const NUOVO: Salvataggio = {
  nuovo: {
    catalog_slug: "ngc-1499",
    name: null,
    rig_id: 3,
    goals: [],
    stars: [],
    priority: "medium",
  },
}
const AGGIORNA: Salvataggio = { id: 7, conferma: false, cambi: { goals: [], priority: "high" } }
const DETTAGLIO = {
  id: 7,
  name: null,
  framing: null,
  plan: [],
  priority: "medium",
  finished_at: null,
}

async function salva(p: PlannerCreate, s: Salvataggio | null, cambi: string[] = []) {
  vi.resetModules()
  const { CartaDelSalva } = await import("../src/PlannerInquadraSalva")
  const dati = nuoviDati({ retry: false })
  const involucro = ({ children }: { children: ReactNode }) => (
    <QueryClientProvider client={dati}>
      <MemoryRouter>{children}</MemoryRouter>
    </QueryClientProvider>
  )
  const carta = (pp: PlannerCreate, ss: Salvataggio | null) => (
    <CartaDelSalva
      proposta={pp}
      avviso={null}
      inCorso={null}
      riassunto="NGC 1499"
      stagione="good"
      mese=""
      salvataggio={ss}
      cambi={cambi}
    />
  )
  const { rerender } = render(carta(p, s), { wrapper: involucro })
  // Crea after the save: the same plan, now this setup's project
  return (pp: PlannerCreate, ss: Salvataggio | null) => rerender(carta(pp, ss))
}

/** The toast: announced (`aria-live`), not an Avviso. */
function toast(): HTMLElement {
  const t = document.querySelector<HTMLElement>("[data-toast]")
  if (!t || t.getAttribute("aria-live") !== "polite") throw new Error("nessun toast")
  return t
}
const trovaToast = () => waitFor(toast)

describe("Salva", () => {
  it("spento col perche': setup virtuale, senza ore, senza obiettivo", async () => {
    for (const [reason, l, aria] of [
      ["trial", "Non si salva", "Setup virtuale: non si salva"],
      ["no_hours", "Salva il progetto", "Servono le ore di almeno un filtro"],
      ["no_goal", "Salva il progetto", "Scrivi l'obiettivo di almeno un filtro"],
    ] as const) {
      await salva(proposta({ can_save: false, reason }), null)
      const b = screen.getByRole("button", { name: aria })
      expect(b.textContent).toBe(l)
      expect(b.getAttribute("aria-disabled")).toBe("true")
      pulisci()
    }
  })

  it("nuovo: POST, toast con lo stato della stagione, poi «✓ Salvato»; Annulla lo toglie", async () => {
    rispondi({
      "POST /api/v1/projects": { stato: 201, corpo: { id: 11 } },
      "DELETE /api/v1/projects/11": { stato: 200, corpo: { deleted: true } },
    })
    const crea = await salva(proposta(), NUOVO)
    fireEvent.click(screen.getByRole("button", { name: "Salva il progetto" }))
    const primo = await trovaToast()
    expect(primo.textContent).toContain(
      "\u{2713} Salvato in Progetti \u{00b7} si pu\u{00f2} iniziare",
    )
    const { name, goals, stars, priority } = NUOVO.nuovo
    crea(proposta({ project_id: 11 }), {
      id: 11,
      conferma: false,
      cambi: {
        name: name ?? null,
        goals: goals ?? [],
        stars: stars ?? [],
        priority: priority ?? "medium",
      },
    })
    expect(toast().textContent).toContain("\u{2713} Salvato in Progetti")
    // the button's icon is the check: the words do not repeat it (#137)
    expect(screen.getByRole("button", { name: "Salvato: apri Progetti" }).textContent).toBe(
      "Salvato",
    )
    expect(scritture().find((x) => x.metodo === "POST")?.corpo).toEqual(NUOVO.nuovo)
    fireEvent.click(screen.getByRole("button", { name: "Annulla" }))
    await waitFor(() => expect(scritture().some((x) => x.metodo === "DELETE")).toBe(true))
    crea(proposta(), NUOVO)
    await waitFor(() => screen.getByRole("button", { name: "Salva il progetto" }))
  })

  it("Crea rilegge le righe in un altro ordine: resta «✓ Salvato» col toast (collaudo 8/12)", async () => {
    rispondi({ "POST /api/v1/projects": { stato: 201, corpo: { id: 12 } } })
    const l = { filter: "L", panel: 0, goal_s: 7200, exposure_s: 120 }
    const g = { filter: "G", panel: 0, goal_s: 1800, exposure_s: 120 }
    const nuovo = { ...NUOVO.nuovo, goals: [l, g] }
    const crea = await salva(proposta(), { nuovo })
    fireEvent.click(screen.getByRole("button", { name: "Salva il progetto" }))
    await trovaToast()
    crea(proposta({ project_id: 12 }), {
      id: 12,
      conferma: false,
      cambi: { name: null, goals: [g, l], stars: [], priority: "medium" },
    })
    expect(toast().textContent).toContain("\u{2713} Salvato in Progetti")
    expect(screen.getByRole("button", { name: "Salvato: apri Progetti" })).toBeDefined()
  })

  it("Annulla non riuscito: il progetto resta salvato e Riprova rifa' l'Annulla", async () => {
    rispondi({
      "POST /api/v1/projects": { stato: 201, corpo: { id: 11 } },
      "DELETE /api/v1/projects/11": { stato: 500, corpo: {} },
    })
    await salva(proposta(), NUOVO)
    fireEvent.click(screen.getByRole("button", { name: "Salva il progetto" }))
    await trovaToast()
    fireEvent.click(screen.getByRole("button", { name: "Annulla" }))
    await waitFor(() => expect(toast().textContent).toContain("AstroLog non risponde, riprova"))
    expect(toast().textContent).not.toContain("Progetto non salvato")
    fireEvent.click(screen.getByRole("button", { name: "Riprova" }))
    await waitFor(() => expect(scritture().filter((x) => x.metodo === "DELETE").length).toBe(2))
    expect(scritture().filter((x) => x.metodo === "POST").length).toBe(1)
  })

  it("Annulla di un progetto finito riaperto dall'obiettivo: torna finito", async () => {
    rispondi({
      "GET /api/v1/projects/7": {
        stato: 200,
        corpo: { ...DETTAGLIO, finished_at: "2026-12-01T20:00:00.000Z" },
      },
      "PATCH /api/v1/projects/7": { stato: 200, corpo: { id: 7 } },
    })
    await salva(proposta({ project_id: 7 }), AGGIORNA)
    fireEvent.click(screen.getByRole("button", { name: "Aggiorna il progetto" }))
    await trovaToast()
    fireEvent.click(screen.getByRole("button", { name: "Annulla" }))
    await waitFor(() =>
      expect(
        scritture()
          .filter((x) => x.metodo === "PATCH")
          .at(-1)?.corpo,
      ).toMatchObject({
        finished: true,
        priority: "medium",
        confirm: true,
      }),
    )
  })

  it("dopo un Annulla non riuscito, un salvataggio nuovo dice «Salvato» e Annulla non lo disfa", async () => {
    rispondi({
      "POST /api/v1/projects": { stato: 201, corpo: { id: 11 } },
      "DELETE /api/v1/projects/11": { stato: 500, corpo: {} },
      "GET /api/v1/projects/11": { stato: 200, corpo: { ...DETTAGLIO, id: 11 } },
      "PATCH /api/v1/projects/11": { stato: 200, corpo: { id: 11 } },
    })
    const ancora = await salva(proposta(), NUOVO)
    fireEvent.click(screen.getByRole("button", { name: "Salva il progetto" }))
    await trovaToast()
    fireEvent.click(screen.getByRole("button", { name: "Annulla" }))
    await waitFor(() => expect(toast().textContent).toContain("AstroLog non risponde, riprova"))
    // the priority changes: Crea now answers with project 11, Salva updates it
    ancora(proposta({ project_id: 11 }), {
      id: 11,
      conferma: false,
      cambi: { goals: [], priority: "high" },
    })
    fireEvent.click(screen.getByRole("button", { name: "Aggiorna il progetto" }))
    await waitFor(() => expect(toast().textContent).toContain("\u{2713} Aggiornato in Progetti"))
    expect(screen.queryByRole("button", { name: "Riprova" })).toBeNull()
  })

  it("in corso: «Aggiorna il progetto»; ore che cadrebbero: «Prima di salvare», poi confirm", async () => {
    rispondi({
      "GET /api/v1/projects/7": { stato: 200, corpo: DETTAGLIO },
      "PATCH /api/v1/projects/7": {
        stato: 409,
        corpo: { detail: { code: "hours_would_drop", lost_s: 33000 } },
      },
    })
    await salva(proposta({ project_id: 7 }), AGGIORNA, [
      "la rotazione (0\u{00b0} \u{2192} 20\u{00b0})",
    ])
    fireEvent.click(screen.getByRole("button", { name: "Aggiorna il progetto" }))
    const dialogo = await screen.findByRole("dialog", { name: "Prima di salvare" })
    expect(dialogo.textContent).toContain(
      `Hai cambiato la rotazione (0\u{00b0} \u{2192} 20\u{00b0}): ${oreEMinuti(33000)} fatte non conterebbero pi\u{00f9}.`,
    )
    fireEvent.click(screen.getByRole("button", { name: "Salva lo stesso" }))
    await waitFor(() =>
      expect(
        scritture()
          .filter((x) => x.metodo === "PATCH")
          .at(-1)?.corpo,
      ).toMatchObject({ confirm: true, priority: "high" }),
    )
  })

  it("AstroLog non risponde: il toast lo dice e Riprova rimanda", async () => {
    rispondi({ "POST /api/v1/projects": { stato: 500, corpo: {} } })
    await salva(proposta(), NUOVO)
    fireEvent.click(screen.getByRole("button", { name: "Salva il progetto" }))
    const errore = await trovaToast()
    expect(errore.textContent).toContain("! Progetto non salvato: AstroLog non risponde, riprova.")
    fireEvent.click(screen.getByRole("button", { name: "Riprova" }))
    await waitFor(() => expect(scritture().filter((x) => x.metodo === "POST").length).toBe(2))
  })
})
