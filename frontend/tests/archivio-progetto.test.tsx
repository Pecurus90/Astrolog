// @vitest-environment jsdom
/**
 * I progetti finiti nell'Archivio (tavola v83): la pillola sulla carta e nell'elenco, la riga in
 * fondo a ogni setup della finestra. Chi non e' in corso e' finito (Marco 8/12): il Finito della
 * prima scansione ha l'etichetta col mese e nessun progetto da aprire.
 */
import { cleanup, render, screen } from "@testing-library/react"
import { MemoryRouter } from "react-router"
import { afterEach, describe, expect, it } from "vitest"

import type { components } from "../src/api/schema"
import { PillolaFinito, ProgettoDelSetup } from "../src/ArchivioProgetto"

const CHIUSO = { on: "2026-02-12", month_only: false, project_id: 7, finished: 1, productions: 1 }
const PRIMA = { on: "2025-06-20", month_only: true, project_id: null, finished: 1, productions: 1 }

const SETUP: components["schemas"]["ObjectRig"] = {
  id: 3,
  name: "FRA400",
  title: "FRA400",
  optics: "FRA400",
  camera: "ASI2600MM",
  focal_mm: 400,
  scale_arcsec_px: null,
  width_deg: null,
  height_deg: null,
  parts: [],
  frames: 186,
  integration_s: 33480,
  untimed: 0,
  finished: null,
}

const dentro = (nodo: React.ReactNode) => render(<MemoryRouter>{nodo}</MemoryRouter>)

afterEach(cleanup)

describe("la pillola del progetto finito", () => {
  it("dice la data corta e porta al progetto in Progetti", () => {
    dentro(<PillolaFinito fine={CHIUSO} nome="M 45" formato="desktop" />)
    const via = screen.getByRole("link", { name: "Progetto finito: apri M 45 in Progetti" })
    expect(via.getAttribute("href")).toBe("/progetti?p=7")
    expect(via.textContent).toContain("12 feb 2026")
  })

  it("con piu' produzioni dice quante sono finite", () => {
    dentro(<PillolaFinito fine={{ ...CHIUSO, productions: 5 }} nome="M 33" formato="desktop" />)
    expect(screen.getByRole("link").textContent).toContain("1 di 5 produzioni")
  })

  it("il Finito della prima scansione dice il mese e non e' un link", () => {
    dentro(<PillolaFinito fine={PRIMA} nome="M 13" formato="telefono" />)
    expect(screen.queryByRole("link")).toBeNull()
    expect(screen.getByText("giugno 2025")).toBeTruthy()
  })
})

describe("la riga del setup nella finestra", () => {
  const riga = (setup: typeof SETUP, pianificabile = true) =>
    dentro(
      <ProgettoDelSetup
        setup={setup}
        nome="NGC 1499"
        nomeSetup="FRA400"
        slug="ngc-1499"
        pianificabile={pianificabile}
      />,
    )

  it("senza progetto apre il Planner su oggetto e setup", () => {
    riga(SETUP)
    const via = screen.getByRole("link", {
      name: "NGC 1499 con FRA400 è un progetto in corso: apri il Planner",
    })
    expect(via.getAttribute("href")).toBe("/planner?sel=ngc-1499&piano=ngc-1499&setup=3")
  })

  it("un oggetto che non puo' essere un progetto non ha il gesto", () => {
    const { container } = riga(SETUP, false)
    expect(container.textContent).toBe("")
  })

  it("finito dice il giorno per esteso e apre Progetti", () => {
    riga({ ...SETUP, finished: { on: "2026-02-12", month_only: false, project_id: 7 } })
    expect(screen.getByText(/Progetto finito il 12 febbraio 2026/)).toBeTruthy()
    expect(screen.getByRole("link").getAttribute("href")).toBe("/progetti?p=7")
  })

  it("finito alla prima scansione: il mese, senza Apri in Progetti", () => {
    riga({ ...SETUP, finished: { on: "2025-06-20", month_only: true, project_id: null } })
    expect(screen.getByText(/dalla prima scansione, giugno 2025/)).toBeTruthy()
    expect(screen.queryByRole("link")).toBeNull()
  })
})
