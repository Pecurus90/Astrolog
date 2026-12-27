// @vitest-environment jsdom
/**
 * «Inquadra questo» (carta.md, Cosa c'e' qui): il Planner passa all'altro oggetto col setup in uso, vero
 * o di prova, e quello di prima resta finche' il nuovo non e' arrivato.
 */
import { act, waitFor } from "@testing-library/react"
import { afterEach, expect, it, vi } from "vitest"

import type { DaInquadrare } from "../src/PlannerInquadra"
import { pulisci } from "./banco"
import { oggetto } from "./banco-planner"
import { apriPlanner } from "./planner-pagina-banco"

const viste: DaInquadrare[] = []
const M110 = oggetto()
M110.row = { ...M110.row, key: "m-110", name: "M 110" }
const PROVA = { focale: "530", fattore: 1, sensore: "imx571", camera: "mono" as const }

afterEach(() => {
  vi.doUnmock("../src/PlannerInquadra")
  viste.length = 0
  pulisci()
})

async function apri(attesa?: Promise<unknown>) {
  vi.doMock("../src/PlannerInquadra", () => ({
    PlannerInquadra: (p: DaInquadrare) => {
      viste.push(p)
      return null
    },
  }))
  await apriPlanner("/planner?formato=desktop&sel=m-31&piano=m-31", {
    "/api/v1/planner/object/m-110": { stato: 200, corpo: M110, ...(attesa && { attesa }) },
  })
  await waitFor(() => expect(viste.at(-1)?.oggetto.row.key).toBe("m-31"))
}
const parametro = (k: string) => new URLSearchParams(window.location.search).get(k)

it("col setup vero va nell'indirizzo; quello di prima resta finche' il nuovo arriva", async () => {
  let arriva = (_: unknown) => {}
  await apri(new Promise((r) => (arriva = r)))
  act(() => viste.at(-1)?.onInquadra?.("m-110", { rig: 7, prova: null }))
  await waitFor(() => expect(parametro("piano")).toBe("m-110"))
  expect([parametro("sel"), parametro("setup")]).toEqual(["m-110", "7"])
  expect(viste.at(-1)?.oggetto.row.key).toBe("m-31")
  act(() => arriva(null))
  await waitFor(() => expect(viste.at(-1)?.oggetto.row.key).toBe("m-110"))
  expect(viste.at(-1)).toMatchObject({ setupIniziale: 7, provaIniziale: null })
})

it("il setup di prova lo segue; tornando al cielo si lascia", async () => {
  await apri()
  act(() => viste.at(-1)?.onInquadra?.("m-110", { rig: 3, prova: PROVA }))
  await waitFor(() => expect(viste.at(-1)?.oggetto.row.key).toBe("m-110"))
  expect(viste.at(-1)?.provaIniziale).toEqual(PROVA)
  act(() => viste.at(-1)?.onTorna())
  await waitFor(() => expect(parametro("piano")).toBeNull())
  expect(parametro("setup")).toBeNull()
})
