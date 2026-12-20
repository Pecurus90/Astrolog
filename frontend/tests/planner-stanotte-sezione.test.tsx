// @vitest-environment jsdom
/**
 * La sezione **Stanotte** del foglio sul telefono (tavola v84 399-410): sotto finestra e piu'
 * alto, la Luna per filtro e il meridiano, come arrivano dal backend.
 */
import { render, screen } from "@testing-library/react"
import { MemoryRouter } from "react-router"
import { afterEach, describe, expect, it } from "vitest"

import type { PlannerObject } from "../src/api/planner"
import type { TonightOut as Notte } from "../src/api/tipi"
import { SezioneStanotte } from "../src/PlannerInquadraStanotte"
import { pulisci } from "./banco"
import { STANOTTE_PIENA } from "./dashboard-banco"
import { OGGETTO, rigaDellaLista } from "./planner-pagina-banco"

afterEach(pulisci)

// the Dashboard's full night: only its Moon counts here
const NOTTE = STANOTTE_PIENA as unknown as Notte

/** A row's value: the span after its label. */
const valore = (etichetta: string) => screen.getByText(etichetta).nextElementSibling?.textContent

function sezione(o: Partial<PlannerObject> = {}) {
  render(
    <MemoryRouter>
      <SezioneStanotte oggetto={{ ...OGGETTO, ...o }} notte={NOTTE} adesso={null} telefono />
    </MemoryRouter>,
  )
}

describe("Stanotte nel foglio del telefono", () => {
  it("la Luna per filtro e il meridiano, con ora, altezza e verso", () => {
    sezione()
    expect(valore("Luna, per il filtro")).toBe("62% · a 95° · ✓ larga · ✓ OIII · ✕ stretta")
    expect(valore("Passa al meridiano")).toBe("01:10 · 72° verso sud")
  })

  it("la testa porta la data della notte, come il foglio v84 del telefono", () => {
    sezione()
    expect(screen.getByText(/30 settembre/)).toBeDefined()
  })

  it("senza distanza dalla Luna un trattino; senza transito 'non stanotte'", () => {
    sezione({ transit: null, row: rigaDellaLista({ moon_deg: null }) })
    expect(valore("Luna, per il filtro")).toBe("—")
    expect(valore("Passa al meridiano")).toBe("non stanotte")
  })

  it("col cielo in preparazione il meridiano e' un trattino", () => {
    sezione({ state: "pending" })
    expect(valore("Passa al meridiano")).toBe("—")
  })
})
