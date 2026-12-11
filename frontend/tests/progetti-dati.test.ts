/**
 * Le parole e gli ordini della pagina **Progetti** (`src/ProgettiDati.ts`): ogni ramo di una riga
 * dell'API diventa la frase esatta della tavola v82, e ogni ordine mette le righe dove le vuole.
 */
import { describe, expect, it } from "vitest"

import {
  COLORE_ANELLO,
  GRUPPI,
  type Riga,
  anelloDi,
  corsaDi,
  durataDi,
  fatteDi,
  nomeDi,
  ordina,
  ordinaStanotte,
  riempimento,
  sottoDi,
  statoDi,
  trova,
} from "../src/ProgettiDati"

const BASE = {
  id: 1,
  catalog_slug: "m-42",
  name: null,
  object_name: "M 42",
  common_name: "Great Orion Nebula",
  rig_id: 7,
  rig_title: "Rifrattore 80",
  group: "running",
  done_s: 18000,
  untimed: 0,
  goal_s: 28800,
  missing_s: 10800,
  over_s: 0,
  done_pct: 62,
  goal_reached: false,
  bar: [],
  last_night: "2026-11-20",
  next_night: { night_date: "2026-12-05", visible_s: 17100 },
  back_month: null,
  stalled: null,
  finished_at: null,
  origin: "planner",
  framing: null,
  tonight: null,
}
const r = (campi: Record<string, unknown> = {}) => ({ ...BASE, ...campi }) as unknown as Riga
const nomi = (righe: Riga[]) => righe.map((p) => p.object_name)

describe("le ore e le durate", () => {
  it("una durata in mesi si dice in anni e mesi", () => {
    expect(durataDi(0)).toBe("meno di un mese")
    expect(durataDi(1)).toBe("1 mese")
    expect(durataDi(5)).toBe("5 mesi")
    expect(durataDi(12)).toBe("1 anno")
    expect(durataDi(24)).toBe("2 anni")
    expect(durataDi(13)).toBe("1 anno e 1 mese")
    expect(durataDi(17)).toBe("1 anno e 5 mesi")
    expect(durataDi(29)).toBe("2 anni e 5 mesi")
  })
})

describe("la riga di stato", () => {
  it("nata dalla prima scansione senza obiettivo lo dice, con l'obiettivo no", () => {
    expect(statoDi(r({ origin: "first_reading", goal_s: null }))).toBe(
      "dalla prima scansione · obiettivo da scrivere",
    )
    expect(statoDi(r({ origin: "first_reading" }))).toBe("prossima: sab 5 · 4 h 45 visibili")
    expect(statoDi(r({ goal_s: null }))).toBe("prossima: sab 5 · 4 h 45 visibili")
  })

  it("in corso: obiettivo raggiunto, nessuna notte, o la prossima", () => {
    expect(statoDi(r({ goal_reached: true }))).toBe("obiettivo raggiunto")
    expect(statoDi(r({ next_night: null }))).toBe("nessuna notte buona entro un anno")
  })

  it("in attesa, fermo, finito", () => {
    expect(statoDi(r({ group: "waiting" }))).toBe("mai nei mesi buoni")
    expect(statoDi(r({ group: "waiting", back_month: 3 }))).toBe("torna buono a marzo")
    expect(statoDi(r({ group: "stalled" }))).toBe("fermo da meno di un mese")
    expect(
      statoDi(
        r({
          group: "stalled",
          stalled: {
            since: "2025-01-10",
            first_month: "2026-01",
            last_month: "2026-04",
            for_months: 2,
          },
        }),
      ),
    ).toBe("fermo da 2 mesi")
    expect(statoDi(r({ group: "finished", finished_at: "2026-02-12T20:00:00+00:00" }))).toBe(
      "finito il 12 febbraio 2026",
    )
  })

  it("la piccola riga a destra: senza obiettivo, oltre, di quante ore", () => {
    expect(sottoDi(r({ goal_s: null }))).toBe("senza obiettivo")
    expect(sottoDi(r({ over_s: 3600 }))).toBe("+ 1 h")
    expect(sottoDi(r())).toBe("di 8 h")
    // #141: frames without a duration are said, as the Archive says them
    expect(sottoDi(r({ untimed: 3 }))).toBe("di 8 h · 3 senza durata")
    expect(sottoDi(r({ goal_s: null, untimed: 1 }))).toBe("senza obiettivo · 1 senza durata")
  })

  it("frame tutti senza tempo: «senza durata», non «0 h · 1 senza durata» (#141)", () => {
    expect(fatteDi(0, 1)).toBe("senza durata")
    expect(fatteDi(0, 0)).toBe("0 h")
    expect(fatteDi(3600, 2)).toBe("1 h · 2 senza durata")
    // the count is already said where the hours are
    expect(sottoDi(r({ done_s: 0, untimed: 1 }))).toBe("di 8 h")
  })
})

describe("l'anello", () => {
  it("il testo: un trattino, una spunta o la percentuale", () => {
    expect(anelloDi(r({ done_pct: null }))).toBe("—")
    expect(anelloDi(r({ goal_reached: true, done_pct: 100 }))).toBe("✓")
    expect(anelloDi(r())).toBe("62%")
  })

  it("il colore per gruppo e il riempimento fermo a cento", () => {
    expect(GRUPPI).toEqual(["running", "waiting", "stalled", "finished"])
    expect(COLORE_ANELLO).toEqual({
      running: "var(--anello)",
      waiting: "var(--tenue)",
      stalled: "var(--avviso)",
      finished: "var(--buono-testo)",
    })
    expect(riempimento(r())).toBe("conic-gradient(var(--anello) 0 62%, var(--traccia) 62% 100%)")
    expect(riempimento(r({ group: "stalled", done_pct: 140 }))).toBe(
      "conic-gradient(var(--avviso) 0 100%, var(--traccia) 100% 100%)",
    )
    expect(riempimento(r({ group: "waiting", done_pct: null }))).toBe(
      "conic-gradient(var(--tenue) 0 0%, var(--traccia) 0% 100%)",
    )
  })
})

describe("cerca e ordina", () => {
  it("cerca nel nome, nell'oggetto e nel nome comune, senza badare alle maiuscole", () => {
    expect(trova(r(), "")).toBe(true)
    expect(trova(r(), "   ")).toBe(true)
    expect(trova(r(), "  ORION ")).toBe(true)
    expect(trova(r({ name: "Spada" }), "m 42")).toBe(true)
    expect(trova(r({ name: "Spada" }), "spada")).toBe(true)
    expect(trova(r({ common_name: null }), "orion")).toBe(false)
    expect(trova(r(), "andromeda")).toBe(false)
  })

  it("il nome e' quello dato, o l'oggetto", () => {
    expect(nomeDi(r())).toBe("M 42")
    expect(nomeDi(r({ name: "Spada" }))).toBe("Spada")
  })

  it("per nome con i numeri in ordine, per ore che mancano, per data", () => {
    const a = r({ object_name: "M 42", missing_s: 100, last_night: "2026-10-01" })
    const b = r({ object_name: "M 9", missing_s: null, last_night: null })
    const c = r({ object_name: "M 101", missing_s: 5000, last_night: "2026-11-01" })
    const d = r({ object_name: "M 13", missing_s: 0, last_night: "2026-09-01" })
    expect(nomi(ordina([a, b, c, d], "nome"))).toEqual(["M 9", "M 13", "M 42", "M 101"])
    expect(nomi(ordina([a, b, c, d], "manca"))).toEqual(["M 101", "M 42", "M 13", "M 9"])
    expect(nomi(ordina([a, b, c, d], "data"))).toEqual(["M 101", "M 42", "M 13", "M 9"])
    expect(nomi(ordina([b, d, a, c], "data"))).toEqual(["M 101", "M 42", "M 13", "M 9"])
    // a copy: the input stays as it was
    const righe = [a, b]
    ordina(righe, "nome")
    expect(nomi(righe)).toEqual(["M 42", "M 9"])
  })

  it("la Dashboard: piu' ore fatte, o piu' posa stanotte e prima il transito", () => {
    const a = r({ object_name: "A", done_s: 100, tonight: { exposure_s: 3600, transit: "23:00" } })
    const b = r({ object_name: "B", done_s: 900, tonight: null })
    const c = r({ object_name: "C", done_s: 500, tonight: { exposure_s: 3600, transit: "21:00" } })
    const d = r({ object_name: "D", done_s: 50, tonight: { exposure_s: 7200, transit: "02:00" } })
    const e = r({ object_name: "E", done_s: 60, tonight: { exposure_s: 0, transit: null } })
    expect(nomi(ordinaStanotte([a, b, c, d, e], "ore"))).toEqual(["B", "C", "A", "E", "D"])
    expect(nomi(ordinaStanotte([a, b, c, d, e], "stanotte"))).toEqual(["D", "C", "A", "E", "B"])
    // tonight's exposure tied: the transit nobody knows goes last
    const f = r({ object_name: "F", done_s: 70, tonight: { exposure_s: 3600, transit: null } })
    expect(nomi(ordinaStanotte([b, e, f, a, d, c], "stanotte"))).toEqual([
      "D",
      "C",
      "A",
      "F",
      "E",
      "B",
    ])
  })
})

describe("la corsa del fermo", () => {
  const fermo = (da: string, a: string) =>
    r({ stalled: { since: "2025-01-10", first_month: da, last_month: a, for_months: 3 } })

  it("lo stesso anno una volta, due anni scritti tutti e due", () => {
    expect(corsaDi(r())).toBe("")
    expect(corsaDi(fermo("2026-01", "2026-04"))).toBe("gennaio–aprile 2026")
    expect(corsaDi(fermo("2025-12", "2026-03"))).toBe("dicembre 2025–marzo 2026")
  })
})
