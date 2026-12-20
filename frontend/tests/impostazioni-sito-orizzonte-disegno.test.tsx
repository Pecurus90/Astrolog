// @vitest-environment jsdom
/**
 * Impostazioni › Siti, **il disegno dell'orizzonte** (tavola v82, 79-90 e 680-700): visto
 * dall'alto, il bordo a 0°, il centro allo zenit, nord in alto ed est a destra. Si guardano le
 * misure che finiscono a schermo (cerchi, tacche, lettere, sagoma, tratto spesso, puntatore), la
 * lettura con frecce e puntatore, la legenda, e i gesti della riga *Orizzonte*.
 */
import { fireEvent, screen, waitFor, within } from "@testing-library/react"
import { afterEach, describe, expect, it, vi } from "vitest"

import type { SiteOut as Sito } from "../src/api/tipi"
import {
  SALUTE,
  SITO_DI_CASA,
  SPINA,
  STANOTTE,
  type Voce,
  disegna,
  impostazioni,
  pulisci,
  rispondi,
  scritture,
  vai,
} from "./banco"

const LARGO = window.innerWidth
afterEach(() => {
  pulisci()
  window.innerWidth = LARGO
})

/** A horizon of `profilo` (one height per degree), imported some day. */
const con = (profilo: number[], giorno: string | null = null): Sito => ({
  ...SITO_DI_CASA,
  horizon: {
    file: "Cima Ekar.hrz",
    points: 7,
    imported_at: "2026-10-19T20:00:00+00:00",
    imported_day: giorno as "today" | "yesterday" | null,
    profile_deg: profilo,
  },
})
// a 45 deg wall to the east, 10 elsewhere
const MURO = Array.from({ length: 360 }, (_, az) => (az >= 60 && az <= 120 ? 45 : 10))

/** The settings with the Planner's minimum height written (`null`: not a number). */
function preferenze(minimo: number | null) {
  const p = impostazioni(true)
  return { ...p, values: { ...p.values, planner_alt_deg: minimo } }
}

async function apri(
  sito: Sito,
  {
    minimo = 30 as number | null,
    piu = {} as Record<string, Voce>,
    mandate = null as Request[] | null,
  } = {},
) {
  rispondi({
    ...STANOTTE,
    ...piu,
    "/api/v1/settings": { stato: 200, corpo: preferenze(minimo) },
    "/api/v1/review": { stato: 200, corpo: { to_confirm: 0 } },
    "/api/health": { stato: 200, corpo: SALUTE },
    "/api/v1/sites": {
      stato: 200,
      corpo: { items: [sito], total: 1, limit: 100, offset: 0, sqm_range: { min: 7, max: 23 } },
    },
    ...SPINA,
  })
  if (mandate) {
    // a copy of every request, before the app's client catches the fetch
    const vero = globalThis.fetch
    vi.stubGlobal("fetch", (r: Request) => {
      if (typeof r !== "string") mandate.push(r.clone())
      return vero(r)
    })
  }
  await disegna()
  vai("/impostazioni/siti")
  return screen.findByRole("region", { name: "L'orizzonte a 360°" })
}

const disegno = (carta: HTMLElement) => within(carta).getByRole("slider")
const num = (el: Element, a: string) => Number(el.getAttribute(a))

describe("le misure del disegno", () => {
  it("il cielo, il cerchio dei 60°, lo zenit, le tacche ogni 30° e i punti cardinali", async () => {
    const carta = await apri(con(MURO))
    const svg = disegno(carta)
    expect(svg.getAttribute("viewBox")).toBe("0 0 400 400")
    const cerchi = [...svg.querySelectorAll("circle")]
    expect(cerchi[0]?.getAttribute("r")).toBe("170")
    expect(cerchi[0]?.getAttribute("cx")).toBe("200")
    expect(num(cerchi[1] as Element, "r")).toBeCloseTo(56.667, 2)
    expect(cerchi[1]?.getAttribute("stroke-dasharray")).toBe("2 4")
    expect(cerchi[2]?.getAttribute("r")).toBe("2")
    const tacche = [...svg.querySelectorAll("line")].slice(0, 12)
    const punti = (l: Element) => ["x1", "y1", "x2", "y2"].map((a) => num(l, a))
    const [n, trenta, , est] = tacche.map(punti)
    expect(n?.[0]).toBeCloseTo(200, 3)
    expect(n?.[1]).toBeCloseTo(30, 3)
    expect(n?.[2]).toBeCloseTo(200, 3)
    expect(n?.[3]).toBeCloseTo(24, 3)
    expect(trenta?.[0]).toBeCloseTo(285, 3)
    expect(trenta?.[1]).toBeCloseTo(52.776, 2)
    expect(trenta?.[2]).toBeCloseTo(288, 3)
    expect(trenta?.[3]).toBeCloseTo(47.579, 2)
    expect(est?.[0]).toBeCloseTo(370, 3)
    expect(est?.[1]).toBeCloseTo(200, 3)
    expect(est?.[2]).toBeCloseTo(376, 3)
    expect(tacche).toHaveLength(12)
    const lettere = [...svg.querySelectorAll("text")].filter((x) => /^[NESO]$/.test(x.textContent))
    expect(lettere.map((x) => [x.textContent, num(x, "x"), num(x, "y")])).toEqual([
      ["N", expect.closeTo(200, 3), expect.closeTo(16.5, 3)],
      ["E", expect.closeTo(388, 3), expect.closeTo(204.5, 3)],
      ["S", expect.closeTo(200, 3), expect.closeTo(392.5, 3)],
      ["O", expect.closeTo(12, 3), expect.closeTo(204.5, 3)],
    ])
  })

  it("la sagoma: il cielo intero col buco della linea degli ostacoli, a ogni grado", async () => {
    const carta = await apri(con(MURO))
    const sagoma = disegno(carta).querySelector(".al-imp__orizzonte-sagoma") as SVGPathElement
    const d = sagoma.getAttribute("d") ?? ""
    expect(
      d.startsWith("M200 30 A170 170 0 1 1 200 370 A170 170 0 1 1 200 30 Z M200.0 48.9 L"),
    ).toBe(true)
    expect(d).toContain(" L285.0 200.0 ")
    expect(d.endsWith(" Z")).toBe(true)
    expect(d.split(" L")).toHaveLength(361)
    expect(sagoma.getAttribute("fill-rule")).toBe("evenodd")
  })

  it("l'altezza minima tratteggiata, e il tratto spesso dove la sagoma la supera", async () => {
    // over 30 from 350 to 5 (across north) and from 90 to 92; exactly 30 at 200 does not count
    const profilo = Array.from({ length: 360 }, (_, az) =>
      az >= 350 || az <= 5 ? 40 : az >= 90 && az <= 92 ? 45 : az === 200 ? 30 : 10,
    )
    const carta = await apri(con(profilo))
    const svg = disegno(carta)
    const minimo = [...svg.querySelectorAll("circle")].find(
      (c) => c.getAttribute("stroke-dasharray") === "6 4",
    ) as Element
    expect(num(minimo, "r")).toBeCloseTo(113.333, 2)
    const spesso = [...svg.querySelectorAll("path")].find(
      (p) => p.getAttribute("stroke-width") === "3.5",
    ) as Element
    const d = spesso.getAttribute("d") ?? ""
    // north first (0-5), then east (90-92), then 350 to 360 again at north
    expect(d.match(/M/g)).toHaveLength(3)
    expect(d.match(/[ML]/g)).toHaveLength(6 + 3 + 11)
    expect(d.startsWith("M200.0 105.6 L")).toBe(true)
    expect(d).toContain("M285.0 200.0 L")
    expect(d.endsWith("L200.0 105.6 ")).toBe(true)
  })

  it("le etichette dei gradi: il minimo e i 60°, uno solo se sono vicini", async () => {
    const etichette = (svg: HTMLElement) =>
      [...svg.querySelectorAll("text")]
        .filter((x) => x.textContent.endsWith("°"))
        .map((x) => [x.textContent, num(x, "x"), num(x, "y")])
    let carta = await apri(con(MURO))
    expect(etichette(disegno(carta))).toEqual([
      ["30°", 205, expect.closeTo(82.667, 2)],
      ["60°", 205, expect.closeTo(139.333, 2)],
    ])
    pulisci()
    carta = await apri(con(MURO), { minimo: 52 })
    expect(etichette(disegno(carta)).map((e) => e[0])).toEqual(["52°"])
    pulisci()
    carta = await apri(con(MURO), { minimo: 68 })
    expect(etichette(disegno(carta)).map((e) => e[0])).toEqual(["68°"])
    pulisci()
    carta = await apri(con(MURO), { minimo: null })
    expect(etichette(disegno(carta)).map((e) => e[0])).toEqual(["60°"])
  })

  it("senza minimo: niente cerchio tratteggiato, niente tratto spesso, e la lettura non lo nomina", async () => {
    const carta = await apri(con(MURO), { minimo: null })
    const svg = disegno(carta)
    expect(svg.querySelector('circle[stroke-dasharray="6 4"]')).toBeNull()
    expect(svg.querySelector('path[stroke-width="3.5"]')).toBeNull()
    fireEvent.keyDown(svg, { key: "ArrowRight", shiftKey: true })
    fireEvent.keyDown(svg, { key: "ArrowRight", shiftKey: true })
    fireEvent.keyDown(svg, { key: "ArrowRight", shiftKey: true })
    expect(svg.getAttribute("aria-valuetext")).toBe("Sud-est 135°: ostacolo fino a 10°")
    // the pointer sits on the shape's own height
    const punta = [...svg.querySelectorAll("circle")].at(-1) as Element
    expect(num(punta, "r")).toBe(6)
    expect(num(punta, "cx")).toBeCloseTo(200 + 151.111 * Math.SQRT1_2, 2)
    expect(
      [...carta.querySelectorAll(".al-imp__riga-8")].map((v) => [
        v.querySelector("i")?.getAttribute("data-linea") ?? "sagoma",
        v.textContent,
      ]),
    ).toEqual([
      ["sagoma", "sagoma degli ostacoli"],
      ["spessa", "tratto spesso = la sagoma supera la linea: conta la sagoma"],
    ])
  })

  it("senza orizzonte: niente sagoma, la legenda solo del minimo, il puntatore sul minimo", async () => {
    const carta = await apri(SITO_DI_CASA)
    const svg = disegno(carta)
    expect(svg.querySelector(".al-imp__orizzonte-sagoma")).toBeNull()
    expect(svg.querySelector('path[stroke-width="3.5"]')).toBeNull()
    expect([...carta.querySelectorAll(".al-imp__riga-8")].map((v) => v.textContent)).toEqual([
      "altezza minima, deep sky: 30° · dal Planner",
    ])
    const punta = [...svg.querySelectorAll("circle")].at(-1) as Element
    expect(num(punta, "cx")).toBeCloseTo(313.333, 2)
    expect(num(punta, "cy")).toBeCloseTo(200, 3)
  })
})

describe("leggere una direzione", () => {
  it("il puntatore segue l'altezza o il minimo, e la linea parte dal bordo", async () => {
    const carta = await apri(con(MURO))
    const svg = disegno(carta)
    const punta = () => [...svg.querySelectorAll("circle")].at(-1) as Element
    const raggio = [...svg.querySelectorAll("line")].at(-1) as Element
    expect(svg.getAttribute("aria-valuenow")).toBe("90")
    expect(num(punta(), "cx")).toBeCloseTo(285, 3)
    expect(num(punta(), "cy")).toBeCloseTo(200, 3)
    expect(num(raggio, "x1")).toBeCloseTo(370, 3)
    expect(num(raggio, "y1")).toBeCloseTo(200, 3)
    expect(raggio.getAttribute("x2")).toBe("200")
    // south: the shape is under the minimum, the pointer sits on the minimum
    for (let i = 0; i < 6; i++) fireEvent.keyDown(svg, { key: "ArrowRight", shiftKey: true })
    expect(svg.getAttribute("aria-valuetext")).toBe(
      "Sud 180°: ostacolo fino a 10° · conta l'altezza minima",
    )
    expect(num(punta(), "cx")).toBeCloseTo(200, 3)
    expect(num(punta(), "cy")).toBeCloseTo(313.333, 2)
  })

  it("le frecce vanno di un grado, avanti e indietro, e girano oltre il nord", async () => {
    const carta = await apri(con(MURO))
    const svg = disegno(carta)
    const az = () => svg.getAttribute("aria-valuenow")
    expect(fireEvent.keyDown(svg, { key: "ArrowUp" })).toBe(false)
    expect(az()).toBe("91")
    expect(fireEvent.keyDown(svg, { key: "ArrowDown" })).toBe(false)
    fireEvent.keyDown(svg, { key: "ArrowLeft" })
    expect(az()).toBe("89")
    // a key that is not an arrow does nothing, and the page keeps it
    expect(fireEvent.keyDown(svg, { key: "a" })).toBe(true)
    expect(az()).toBe("89")
    for (let i = 0; i < 6; i++) fireEvent.keyDown(svg, { key: "ArrowLeft", shiftKey: true })
    expect(az()).toBe("359")
    expect(svg.getAttribute("aria-valuetext")).toBe(
      "Nord 359°: ostacolo fino a 10° · conta l'altezza minima",
    )
    fireEvent.keyDown(svg, { key: "ArrowRight" })
    expect(az()).toBe("0")
  })

  it("il puntatore sceglie la direzione dal centro del disegno", async () => {
    const carta = await apri(con(MURO))
    const svg = disegno(carta)
    svg.getBoundingClientRect = () =>
      ({
        left: 100,
        top: 100,
        width: 200,
        height: 200,
        right: 300,
        bottom: 300,
        x: 100,
        y: 100,
      }) as DOMRect
    fireEvent.pointerMove(svg, { clientX: 200, clientY: 100 })
    expect(svg.getAttribute("aria-valuenow")).toBe("0")
    fireEvent.pointerMove(svg, { clientX: 100, clientY: 200 })
    expect(svg.getAttribute("aria-valuenow")).toBe("270")
    expect(svg.getAttribute("aria-valuetext")).toBe(
      "Ovest 270°: ostacolo fino a 10° · conta l'altezza minima",
    )
    fireEvent.pointerDown(svg, { clientX: 200, clientY: 300 })
    expect(svg.getAttribute("aria-valuenow")).toBe("180")
    fireEvent.pointerMove(svg, { clientX: 300, clientY: 100 })
    expect(svg.getAttribute("aria-valuenow")).toBe("45")
    expect(svg.getAttribute("aria-valuetext")).toBe(
      "Nord-est 45°: ostacolo fino a 10° · conta l'altezza minima",
    )
  })

  it("il disegno si raggiunge col tasto, e il contorno del fuoco viene dal foglio", async () => {
    const carta = await apri(con(MURO))
    const svg = disegno(carta)
    expect(svg.getAttribute("tabindex")).toBe("0")
    expect(svg.getAttribute("class")).toBe("al-imp__orizzonte")
    expect(svg.getAttribute("style")).toBeNull()
    expect(svg.parentElement?.className).toBe("al-imp__orizzonte-disegno")
  })
})

describe("la carta, sul desktop e sul telefono", () => {
  it("sul desktop: titolo, sottotitolo, legenda e il suggerimento delle frecce", async () => {
    const carta = await apri(con(MURO))
    expect(carta.style.getPropertyValue("--carta-pad")).toBe("24px 28px")
    expect(carta.querySelector(".al-testo--titolo.al-testo--di-fila")?.textContent).toBe(
      "L'orizzonte a 360°",
    )
    expect(carta.querySelector(".al-testo--piccolo.al-testo--tenue")?.textContent).toBe(
      "visto dall'alto · N in alto, E a destra",
    )
    expect(carta.querySelector(".al-testo--grande[aria-live]")?.textContent).toBe(
      "Est 90°: ostacolo fino a 45°",
    )
    expect(carta.querySelector(".al-imp__griglia-5 .al-testo--nota")?.textContent).toBe(
      "Passa sul disegno, o usa le frecce, per leggere ogni direzione.",
    )
    // [T] v139 534: the shape's swatch in its fill, the minimum dashed, the line over it thick
    const segni = [...carta.querySelectorAll<HTMLElement>(".al-imp__riga-8 i")]
    expect(segni.map((i) => [i.className, i.getAttribute("data-linea")])).toEqual([
      ["al-imp__blocco-6 al-imp__blocco-23", null],
      ["al-imp__blocco-6 al-imp__blocco-23", "minima"],
      ["al-imp__blocco-6 al-imp__blocco-23", "spessa"],
    ])
    expect(segni[0]?.style.getPropertyValue("--imp-background")).toBe(
      "color-mix(in srgb, var(--tenue) 42%, transparent)",
    )
  })

  it("sul telefono: la carta stretta e il suggerimento del tocco", async () => {
    window.innerWidth = 500
    const carta = await apri(con(MURO))
    expect(carta.style.getPropertyValue("--carta-pad")).toBe("20px 12px")
    expect(carta.querySelector(".al-testo--titolo")?.textContent).toBe("L'orizzonte a 360°")
    expect(carta.querySelector("[aria-live]")?.textContent).toBe("Est 90°: ostacolo fino a 45°")
    expect(carta.querySelector(":scope > .al-testo--nota:last-child")?.textContent).toBe(
      "Tocca il disegno per leggere ogni direzione.",
    )
    expect(carta.querySelectorAll(".al-imp__riga-8")).toHaveLength(3)
    expect(carta.querySelector(".al-testo--piccolo.al-testo--tenue")).toBeNull()
  })
})

describe("la riga Orizzonte", () => {
  const riga = () => screen.findByRole("region", { name: "Il sito" })
  const sceltaFile = () => screen.getByLabelText("File dell'orizzonte del sito")
  const file = (nome: string) => new File(["0 10\n90 45\n"], nome, { type: "text/plain" })

  it("le parole e i colori dei gesti: Importa pieno, Sostituisci e Togli di contorno", async () => {
    await apri(SITO_DI_CASA)
    let carta = await riga()
    expect(carta.querySelector(".al-imp__griglia-4 > .al-testo--tenue")?.textContent).toBe(
      "Orizzonte",
    )
    const importa = within(carta).getByText("Importa file")
    expect(importa.className).toBe("al-bottone al-bottone--pieno")
    const input = sceltaFile() as HTMLInputElement
    expect(input.getAttribute("accept")).toBe(".hrz,.txt,text/plain")
    const clic = vi.spyOn(input, "click").mockImplementation(() => undefined)
    fireEvent.click(importa)
    expect(clic).toHaveBeenCalledTimes(1)
    pulisci()
    await apri(con(MURO, "yesterday"))
    carta = await riga()
    expect(within(carta).getByText("7 punti · importato ieri")).toBeDefined()
    for (const nome of ["Sostituisci", "Togli"]) {
      expect(within(carta).getByText(nome).className).toBe("al-bottone al-bottone--contorno")
    }
    const clic2 = vi
      .spyOn(sceltaFile() as HTMLInputElement, "click")
      .mockImplementation(() => undefined)
    fireEvent.click(within(carta).getByText("Sostituisci"))
    expect(clic2).toHaveBeenCalledTimes(1)
  })

  it("il file va come testo, col nome tagliato a 120 caratteri", async () => {
    const mandate: Request[] = []
    await apri(SITO_DI_CASA, {
      piu: { "PUT /api/v1/sites/1/horizon": { stato: 200, corpo: con(MURO) } },
      mandate,
    })
    const lungo = `${"a".repeat(130)}.hrz`
    fireEvent.change(sceltaFile(), { target: { files: [file(lungo)] } })
    await waitFor(() => expect(mandate.some((r) => r.method === "PUT")).toBe(true))
    const put = mandate.find((r) => r.method === "PUT") as Request
    expect(new URL(put.url).searchParams.get("name")).toBe("a".repeat(120))
    expect(put.headers.get("content-type")).toBe("text/plain")
    expect(await put.text()).toBe("0 10\n90 45\n")
  })

  it("nessun file scelto non manda niente", async () => {
    await apri(SITO_DI_CASA, {
      piu: { "PUT /api/v1/sites/1/horizon": { stato: 200, corpo: con(MURO) } },
    })
    fireEvent.change(sceltaFile(), { target: { files: [] } })
    await new Promise((r) => setTimeout(r, 20))
    expect(scritture()).toEqual([])
  })

  it("un file troppo grande non si legge: l'avviso prende il posto di Nessun orizzonte", async () => {
    await apri(SITO_DI_CASA, { piu: { "PUT /api/v1/sites/1/horizon": { stato: 413, corpo: {} } } })
    const carta = await riga()
    fireEvent.change(sceltaFile(), { target: { files: [file("Enorme.hrz")] } })
    const avviso = await within(carta).findByRole("alert")
    expect(avviso.textContent).toBe(
      "!Il file non si legge: servono almeno due righe azimut altezza.",
    )
    expect(avviso.className).toBe("al-imp__riga-7 al-tinta--incerto-testo al-fondo--incerto-fondo")
    expect(within(carta).queryByText("Nessun orizzonte: conta solo l'altezza minima.")).toBeNull()
  })

  it("Togli dopo un file illeggibile toglie anche l'avviso", async () => {
    await apri(con(MURO), {
      piu: {
        "PUT /api/v1/sites/1/horizon": {
          stato: 422,
          corpo: { detail: { code: "horizon_unreadable" } },
        },
        "DELETE /api/v1/sites/1/horizon": { stato: 200, corpo: SITO_DI_CASA },
      },
    })
    const carta = await riga()
    fireEvent.change(sceltaFile(), { target: { files: [file("Rotto.txt")] } })
    expect(await within(carta).findByRole("alert")).toBeDefined()
    fireEvent.click(within(carta).getByText("Togli"))
    await waitFor(() => expect(within(carta).queryByRole("alert")).toBeNull())
  })
})
