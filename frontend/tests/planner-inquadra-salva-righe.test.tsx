// @vitest-environment jsdom
/**
 * Le righe di Crea che vanno nel progetto e il loro nome nel riassunto di Salva (#134): una riga
 * senza obiettivo ne' ore fatte non si scrive; righe fuori dallo schema si nominano coi filtri.
 */
import { QueryClientProvider } from "@tanstack/react-query"
import { renderHook, waitFor } from "@testing-library/react"
import type { ReactNode } from "react"
import { afterEach, describe, expect, it, vi } from "vitest"

import type { PlannerCreate } from "../src/api/planner"
import { nuoviDati } from "../src/dati"
import { pulisci, rispondi } from "./banco"
import { CAMPO, RIG, crea, oggetto, riga } from "./banco-planner"

afterEach(pulisci)

async function monta(risposta: PlannerCreate) {
  rispondi({
    "/api/v1/gear": { stato: 200, corpo: { rigs: [RIG] } },
    "POST /api/v1/planner/object/m-31/frame": { stato: 200, corpo: CAMPO },
    "POST /api/v1/planner/object/m-31/create": { stato: 200, corpo: risposta },
  })
  vi.resetModules()
  const { useInquadra } = await import("../src/PlannerInquadraStato")
  const i18n = await import("../src/i18n")
  const { SCHEMI } = await import("../src/PlannerInquadraPose")
  const client = nuoviDati({ retry: false })
  const wrapper = ({ children }: { children: ReactNode }) => (
    <QueryClientProvider client={client}>{children}</QueryClientProvider>
  )
  const h = renderHook(
    () =>
      useInquadra({
        oggetto: oggetto(),
        setupIniziale: null,
        sito: "Casa",
        onTorna: () => {},
        foglio: null,
      }),
    { wrapper },
  )
  return { h, ...i18n, SCHEMI }
}

const goal = (filter: string, goal_s: number | null) => ({
  filter,
  panel: 0,
  goal_s,
  exposure_s: 300,
  gain: null,
  offset: null,
  binning: null,
})

const VUOTA = riga({ filter_name: null, filter_key: "", goal_s: null, done_s: 0 })

describe("Salva, le righe del progetto (#134)", () => {
  it("una riga senza obiettivo ne' ore fatte non va nel progetto", async () => {
    const fatte = riga({ filter_name: "OSC", filter_key: "osc", goal_s: null, done_s: 3600 })
    const { h } = await monta(crea({ filters: [VUOTA, fatte, riga()] }))
    await waitFor(() => expect(h.result.current.salvataggio).not.toBeNull())
    expect(h.result.current.salvataggio).toMatchObject({
      nuovo: { goals: [goal("OSC", null), goal("Ha", 7200)] },
    })
  })

  it("righe fuori dallo schema: il riassunto nomina i filtri, non lo schema", async () => {
    const mano = (filter_name: string) =>
      riga({
        filter_name,
        filter_key: filter_name.toLowerCase(),
        goal_s: 3600,
        added_by_hand: true,
      })
    const righe = [VUOTA, mano("Lum"), mano("R"), mano("N")]
    const { h, t, oreEMinuti, SCHEMI } = await monta(
      crea({ scheme: "no_filter", filters: righe, total_s: 10800 }),
    )
    await waitFor(() => expect(h.result.current.pc).toBeDefined())
    const filtri = `Lum, R, N ${oreEMinuti(10800)}`
    expect(h.result.current.riassunto).toContain(` \u{00b7} ${filtri} \u{00b7} `)
    expect(h.result.current.riassuntoBreve.endsWith(` \u{00b7} ${filtri}`)).toBe(true)
    expect(h.result.current.riassunto).not.toContain(t(SCHEMI.no_filter))
  })

  it("uno schema che il setup non ha: il riassunto nomina il filtro del ripiego", async () => {
    const lum = riga({ filter_name: "Lum", filter_key: "lum", goal_s: 36000 })
    const { h, t, oreEMinuti, SCHEMI } = await monta(
      crea({
        scheme: "sho",
        schemes: [{ scheme: "sho", offered: false }],
        filters: [lum],
        total_s: 36000,
      }),
    )
    await waitFor(() => expect(h.result.current.pc).toBeDefined())
    expect(h.result.current.riassuntoBreve.endsWith(` \u{00b7} Lum ${oreEMinuti(36000)}`)).toBe(
      true,
    )
    expect(h.result.current.riassunto).not.toContain(t(SCHEMI.sho))
  })
})
