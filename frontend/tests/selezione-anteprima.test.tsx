// @vitest-environment jsdom
/**
 * L'**anteprima del frame** nella Selezione (tavola v139, ADR 0051, passo 40.1 C5b): la foto che
 * l'API ha scritto, nella vista e nello stretch scelti, il frame dopo letto prima, lo schermo
 * intero coi suoi tasti, e il perche' quando la foto non c'e'.
 */
import { fireEvent, screen, waitFor, within } from "@testing-library/react"
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest"

import { chiamate, pulisci, scritture } from "./banco"
import { FRAMES, NOTTE, REGOLE, TESTA, apriSelezione, frame, selezione } from "./selezione-banco"

const PRONTA = { state: "ready", reason: null, same: "ready" }

/** I frame del banco, con l'anteprima data a tutti. */
function conAnteprima(preview: Record<string, unknown> = PRONTA) {
  const frames = FRAMES.map((f) => ({ ...f, preview }))
  return {
    "/api/v1/selection/frames": {
      stato: 200,
      corpo: { groups: [{ ...TESTA, rules: REGOLE }], frames },
    },
  }
}

beforeEach(() => {
  vi.stubGlobal(
    "URL",
    Object.assign(URL, { createObjectURL: () => "blob:foto", revokeObjectURL: () => undefined }),
  )
})
afterEach(pulisci)
afterEach(() => vi.unstubAllGlobals())

const riquadro = () => screen.findByRole("region", { name: "Il frame" })
const lette = (pezzo: string) => chiamate().filter((u) => u.includes(pezzo))
const foto = (dentro: HTMLElement) =>
  [...dentro.querySelectorAll<SVGElement>("svg.al-c-vista-frame__grafico")].filter(
    (c) => c.querySelector("image")?.getAttribute("href") === "blob:foto",
  )

describe("la foto del frame", () => {
  it("parte intera con lo stretch uguale per tutti, e legge prima il frame dopo", async () => {
    selezione(conAnteprima())
    await apriSelezione()
    const r = await riquadro()
    const img = within(r).getByRole("img", { name: "Anteprima di M97_L_4.fits" })
    await waitFor(() => expect(foto(img)).toHaveLength(1))
    expect(lette("/frames/4/preview/same").length).toBeGreaterThan(0)
    await waitFor(() => expect(lette("/frames/5/preview/same").length).toBeGreaterThan(0))
    expect(within(r).getByRole("radio", { name: "Stretch uguale per tutti" })).toBeDefined()
    expect(within(r).getByText(/come il Blink/)).toBeDefined()
    expect(within(r).queryByText(/anteprima del frame arriva dopo/)).toBeNull()
  })

  it("a ogni nuova lettura dei frame la foto si richiede: il backend risponde 304 se e' quella", async () => {
    selezione(conAnteprima())
    await apriSelezione()
    const r = await riquadro()
    const img = within(r).getByRole("img", { name: "Anteprima di M97_L_4.fits" })
    await waitFor(() => expect(foto(img)).toHaveLength(1))
    const prima = lette("/frames/4/preview/same").length
    const elenco = () => chiamate().filter((u) => /\/selection\/frames(\?|$)/.test(u)).length
    const letture = elenco()
    fireEvent.click(within(r).getByRole("radio", { name: "Tieni comunque" }))
    await waitFor(() => expect(elenco()).toBeGreaterThan(letture))
    await waitFor(() => expect(lette("/frames/4/preview/same").length).toBeGreaterThan(prima))
  })

  it("angoli e centro passano allo stretch per frame; lo stretch uguale torna all'intero", async () => {
    selezione(conAnteprima())
    await apriSelezione()
    const r = await riquadro()
    fireEvent.click(within(r).getByRole("radio", { name: "Angoli e bordi, 3 \u00d7 3" }))
    const img = within(r).getByRole("img", { name: /Anteprima di/ })
    await waitFor(() => expect(foto(img)).toHaveLength(9))
    expect(lette("/frames/4/preview/tiles").length).toBeGreaterThan(0)
    const per = within(r).getByRole("radio", { name: "Per frame" })
    expect(per.getAttribute("aria-checked")).toBe("true")
    expect(within(r).getByText(/il fondo sembra sempre uguale/)).toBeDefined()
    fireEvent.click(within(r).getByRole("radio", { name: "Centro ingrandito" }))
    await waitFor(() => expect(foto(img)).toHaveLength(1))
    expect(foto(img)[0]?.getAttribute("viewBox")).toBe(`1 ${2 / 3} 1 ${2 / 3}`)
    fireEvent.click(within(r).getByRole("radio", { name: "Stretch uguale per tutti" }))
    const intero = within(r).getByRole("radio", { name: "Intero" })
    expect(intero.getAttribute("aria-checked")).toBe("true")
  })

  it("cambiando vista le celle non tagliano la foto di prima mentre arriva quella nuova", async () => {
    selezione(conAnteprima())
    await apriSelezione()
    const r = await riquadro()
    const img = within(r).getByRole("img", { name: /Anteprima di/ })
    await waitFor(() => expect(foto(img)).toHaveLength(1))
    fireEvent.click(within(r).getByRole("radio", { name: "Angoli e bordi, 3 \u00d7 3" }))
    expect(foto(img)).toHaveLength(0)
    await waitFor(() => expect(foto(img)).toHaveLength(9))
  })

  it("lo stretch uguale non ancora scritto lascia il riquadro vuoto con la nota", async () => {
    selezione(conAnteprima({ state: "ready", reason: null, same: "later" }))
    await apriSelezione()
    const r = await riquadro()
    expect(within(r).getByText(/stretch uguale per tutti arriva a fine giro/)).toBeDefined()
    expect(lette("/preview/same")).toHaveLength(0)
    fireEvent.click(within(r).getByRole("radio", { name: "Per frame" }))
    const img = within(r).getByRole("img", { name: /Anteprima di/ })
    await waitFor(() => expect(foto(img)).toHaveLength(1))
    expect(lette("/frames/4/preview/own").length).toBeGreaterThan(0)
  })

  it("un frame senza anteprima dice perche', e niente stretch", async () => {
    selezione(conAnteprima({ state: "none", reason: "fz", same: "none" }))
    await apriSelezione()
    const r = await riquadro()
    expect(
      within(r).getByText(
        "Questo frame non ha anteprima: file compresso (.fz). Si scarta e si tiene lo stesso.",
      ),
    ).toBeDefined()
    expect(within(r).queryByRole("radio", { name: "Per frame" })).toBeNull()
    expect(lette("/preview/")).toHaveLength(0)
  })

  it("la riga dice pronta ma la rotta non la da': il riquadro dice che arriva dopo", async () => {
    // a key with its method wins over the frames list, which the address also contains
    selezione({
      "GET /preview/": { stato: 404, corpo: { detail: { code: "no_preview" } } },
      ...conAnteprima(),
    })
    await apriSelezione()
    const r = await riquadro()
    expect(await within(r).findByText(/anteprima del frame arriva dopo/)).toBeDefined()
    expect(within(r).queryByRole("img", { name: /Anteprima di/ })).toBeNull()
  })

  it("scorrere col dito di piu' di 50 px passa al frame dopo", async () => {
    selezione(conAnteprima())
    await apriSelezione()
    const r = await riquadro()
    const quadro = r.querySelector(".al-sel__blocco-9") as HTMLElement
    fireEvent.touchStart(quadro, { touches: [{ clientX: 200 }] })
    fireEvent.touchEnd(quadro, { changedTouches: [{ clientX: 170 }] })
    expect(within(r).getByText("M97_L_4.fits")).toBeDefined()
    fireEvent.touchStart(quadro, { touches: [{ clientX: 200 }] })
    fireEvent.touchEnd(quadro, { changedTouches: [{ clientX: 100 }] })
    expect(await within(r).findByText("M97_L_5.fits")).toBeDefined()
  })
})

describe("lo schermo intero", () => {
  it("si apre, scorre con le frecce, S scarta, Esc torna alla pagina", async () => {
    selezione(conAnteprima())
    await apriSelezione()
    const r = await riquadro()
    fireEvent.click(within(r).getByRole("button", { name: "Schermo intero" }))
    const fs = await screen.findByRole("dialog", { name: "Il frame a schermo intero" })
    expect(within(fs).getByText(/S scarta/)).toBeDefined()
    fireEvent.keyDown(document, { key: "ArrowLeft" })
    expect(await within(fs).findByText("M97_L_3.fits")).toBeDefined()
    fireEvent.keyDown(document, { key: "s" })
    await waitFor(() =>
      expect(scritture().filter((s) => s.url.includes("/frames/3/choice"))[0]?.corpo).toEqual({
        choice: "discard",
      }),
    )
    fireEvent.click(within(fs).getByRole("button", { name: "Frame dopo" }))
    expect(await within(fs).findByText("M97_L_4.fits")).toBeDefined()
    fireEvent.keyDown(document, { key: "Escape" })
    await waitFor(() => expect(screen.queryByRole("dialog")).toBeNull())
  })

  it("un frame senza anteprima dice perche' anche a schermo intero, senza i tondi", async () => {
    selezione({
      "/api/v1/selection/frames": {
        stato: 200,
        corpo: {
          groups: [{ ...TESTA, rules: REGOLE }],
          frames: [
            frame(4, { preview: PRONTA }),
            frame(5, { preview: { state: "none", reason: "fz", same: "none" } }),
            frame(6, { preview: { state: "ready", reason: null, same: "later" } }),
          ],
        },
      },
    })
    await apriSelezione()
    const r = await riquadro()
    fireEvent.click(within(r).getByRole("button", { name: "Schermo intero" }))
    const fs = await screen.findByRole("dialog", { name: "Il frame a schermo intero" })
    fireEvent.keyDown(document, { key: "ArrowRight" })
    expect(await within(fs).findByText(/non ha anteprima: file compresso \(\.fz\)/)).toBeDefined()
    expect(within(fs).queryByRole("radio", { name: "Intero" })).toBeNull()
    fireEvent.keyDown(document, { key: "ArrowRight" })
    expect(await within(fs).findByText(/arriva a fine giro/)).toBeDefined()
  })

  it("la rotta che non da' la foto, a schermo intero, dice che arriva dopo", async () => {
    selezione({
      "GET /frames/5/preview/": { stato: 500, corpo: {} },
      ...conAnteprima(),
    })
    await apriSelezione()
    const r = await riquadro()
    fireEvent.click(within(r).getByRole("button", { name: "Schermo intero" }))
    const fs = await screen.findByRole("dialog", { name: "Il frame a schermo intero" })
    fireEvent.keyDown(document, { key: "ArrowRight" })
    expect(await within(fs).findByText(/anteprima del frame arriva dopo/)).toBeDefined()
    expect(within(fs).queryByRole("img", { name: /Anteprima di/ })).toBeNull()
  })

  it("sul telefono si guarda e basta: niente scarta e tieni", async () => {
    selezione({
      "/api/v1/selection/frames": {
        stato: 200,
        corpo: {
          groups: [{ ...TESTA, rules: REGOLE }],
          frames: [frame(4, { state: "discard", preview: PRONTA })],
        },
      },
    })
    await apriSelezione(`/selezione-dei-frame?formato=telefono&notte=${NOTTE}`)
    const r = await riquadro()
    fireEvent.click(within(r).getByRole("button", { name: "Schermo intero" }))
    const fs = await screen.findByRole("dialog", { name: "Il frame a schermo intero" })
    expect(within(fs).queryByRole("radio", { name: "Scarta" })).toBeNull()
    fireEvent.keyDown(document, { key: "s" })
    fireEvent.click(within(fs).getByRole("button", { name: "Torna alla pagina" }))
    await waitFor(() => expect(screen.queryByRole("dialog")).toBeNull())
    expect(scritture().filter((s) => s.url.includes("/choice"))).toHaveLength(0)
  })
})
