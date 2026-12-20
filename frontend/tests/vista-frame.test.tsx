// @vitest-environment jsdom
/**
 * La **vista del frame** (tavola v139 `VistaFrame`): la foto intera in un 3:2, il centro e i nove
 * ritagli del foglio 3 x 3 (ADR 0051), i tondi dell'ingrandimento e lo schermo intero.
 */
import { cleanup, fireEvent, render, screen } from "@testing-library/react"
import { afterEach, describe, expect, it, vi } from "vitest"

import { type Ingrandimento, VistaFrame } from "../src/componenti/VistaFrame"
import { t } from "../src/i18n"

afterEach(cleanup)

const FOTO = { src: "blob:foto", w: 300, h: 200 }

function disegna(zoom: Ingrandimento, foto: typeof FOTO | null = FOTO) {
  const setZoom = vi.fn()
  const schermo = vi.fn()
  const { container } = render(
    <VistaFrame
      foto={foto}
      zoom={zoom}
      setZoom={setZoom}
      schermo={schermo}
      nome="L_001.fits"
      schermoL="Schermo intero"
    />,
  )
  const scatole = [...container.querySelectorAll("svg.al-c-vista-frame__grafico")].map((s) =>
    s.getAttribute("viewBox"),
  )
  return { container, setZoom, schermo, scatole }
}

describe("le celle", () => {
  it("intero: una cella con la foto intera, tenuta dentro", () => {
    const { container, scatole } = disegna("intero")
    expect(scatole).toEqual(["0 0 300 200"])
    const svg = container.querySelector("svg.al-c-vista-frame__grafico")
    expect(svg?.getAttribute("preserveAspectRatio")).toBe("xMidYMid meet")
    expect(svg?.querySelector("image")?.getAttribute("href")).toBe("blob:foto")
  })

  it("centro: la cella di mezzo del foglio", () => {
    expect(disegna("centro").scatole).toEqual(["100 66.66666666666667 100 66.66666666666667"])
  })

  it("angoli: le nove celle, la riga in alto per prima", () => {
    const { container, scatole } = disegna("angoli")
    const terzo = 200 / 3
    expect(scatole).toEqual(
      [0, 1, 2].flatMap((r) => [0, 1, 2].map((c) => `${c * 100} ${r * terzo} 100 ${terzo}`)),
    )
    expect(container.querySelector(".al-sel__centro-4--angoli")).toBeTruthy()
  })

  it("senza foto il 3:2 resta, vuoto", () => {
    const { container, scatole } = disegna("intero", null)
    expect(scatole).toEqual(["0 0 3 2"])
    expect(container.querySelector("image")).toBeNull()
  })
})

describe("i tondi", () => {
  it("l'ingrandimento e' una scelta a tre, e lo schermo intero si apre", () => {
    const { setZoom, schermo } = disegna("centro")
    const gruppo = screen.getByRole("radiogroup", { name: t("selection.frame.zoom") })
    const voci = [...gruppo.querySelectorAll("[role=radio]")]
    expect(voci.map((v) => v.getAttribute("aria-checked"))).toEqual(["false", "true", "false"])
    fireEvent.click(voci[2] as HTMLElement)
    expect(setZoom).toHaveBeenCalledWith("angoli")
    fireEvent.click(screen.getByRole("button", { name: "Schermo intero" }))
    expect(schermo).toHaveBeenCalled()
  })
})
