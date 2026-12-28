// @vitest-environment jsdom
/**
 * Cosa c'e' qui (carta.md): gli oggetti del catalogo sopra la foto. Dove vanno ellissi e sigle, cosa
 * si chiede al backend a ogni vista e filtro, il tocco che apre la scheda o l'elenco, «Inquadra questo».
 */
import { fireEvent, screen, waitFor, within } from "@testing-library/react"
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest"

import type { OggettoSotto, OggettoSulCielo } from "../src/api/cielo"
import { campoVisivo, type Domanda, scalaDelCampo } from "../src/cielo/messaggi"
import { disegnati, siglaSotto } from "../src/PlannerInquadraSegni"
import { type Voce, chiamate, pulisci, scritture } from "./banco"
import {
  apri,
  arriva,
  chieste,
  cielo,
  DSS2,
  pronti,
  risponde,
  schermo,
  segni,
  ultima,
} from "./banco-cielo"
import { CAMPO, oggetto } from "./banco-planner"

const unOggetto = (key: string, o: Partial<OggettoSulCielo> = {}): OggettoSulCielo => ({
  key,
  label: key.toUpperCase(),
  group: "ngc",
  ra_deg: 10,
  dec_deg: 41,
  size_major_arcmin: 60,
  size_minor_arcmin: 30,
  angle_deg: 0,
  good_tonight: true,
  mosaic: { cols: 1, rows: 1 },
  ...o,
})
/** North up, 100 px a degree. */
const segno = (x: number, y: number) => ({ x, y, nord: { x: 0, y: -100 } })
const CARTA = { cx: 400, cy: 300, k: 100 / 60 }
const BOX = { w: 800, h: 600 }
const NIENTE = { conPannelli: false, soloBuoni: false }

describe("dove vanno sul cielo", () => {
  it("l'ellisse alla scala del posto, l'asse maggiore girato da nord verso est (a sinistra)", () => {
    const [o] = disegnati(
      [unOggetto("a", { angle_deg: 30 })],
      { a: segno(50, -20) },
      CARTA,
      BOX,
      NIENTE,
    )
    expect(o).toMatchObject({ x: 450, y: 280, forma: { a: 50, b: 25, giro: -120 } })
    // the axis goes up and to the left
    const g = ((o?.forma?.giro ?? 0) * Math.PI) / 180
    expect(Math.cos(g)).toBeLessThan(0)
    expect(Math.sin(g)).toBeLessThan(0)
  })

  it.each([
    ["senza angolo", { angle_deg: null }],
    ["senza asse minore", { size_minor_arcmin: null }],
  ])("%s e' un cerchio", (_, o) => {
    const [d] = disegnati([unOggetto("a", o)], { a: segno(0, 0) }, CARTA, BOX, NIENTE)
    expect(d?.forma).toEqual({ a: 50, b: 50, giro: 0 })
  })

  it("senza dimensione, o piu' piccolo di un punto, e' un puntino", () => {
    const righe = [
      unOggetto("a", { size_major_arcmin: null }),
      unOggetto("b", { size_major_arcmin: 1 }),
    ]
    const d = disegnati(righe, { a: segno(0, 0), b: segno(200, 0) }, CARTA, BOX, NIENTE)
    expect(d.map((x) => x.forma)).toEqual([null, null])
  })

  it("dove due sigle si coprono resta quella che viene prima; la regione dell'altra resta", () => {
    const d = disegnati(
      [unOggetto("primo"), unOggetto("dopo")],
      { primo: segno(0, 0), dopo: segno(10, 5) },
      CARTA,
      BOX,
      NIENTE,
    )
    expect(d.map((x) => x.sigla?.testo)).toEqual(["PRIMO", undefined])
    expect(d).toHaveLength(2)
  })

  it("la sigla sta sopra la regione; se la regione esce in alto, in mezzo", () => {
    const righe = [unOggetto("a"), unOggetto("b", { size_major_arcmin: 900 })]
    const d = disegnati(righe, { a: segno(200, 0), b: segno(0, 0) }, CARTA, BOX, NIENTE)
    expect(d.map((x) => x.sigla?.y)).toEqual([245, 300])
  })

  it("fuori dalla carta niente; col centro fuori la regione che entra resta, senza sigla", () => {
    const righe = [unOggetto("fuori"), unOggetto("entra"), unOggetto("senza")]
    const d = disegnati(righe, { fuori: segno(480, 0), entra: segno(430, 0) }, CARTA, BOX, NIENTE)
    expect(d.map((x) => [x.key, x.sigla])).toEqual([["entra", null]])
  })

  it("sul righello e sul credito, in fondo, nessuna sigla", () => {
    const d = disegnati(
      [unOggetto("a"), unOggetto("b")],
      { a: segno(0, 200), b: segno(200, 208) },
      CARTA,
      BOX,
      NIENTE,
    )
    expect(d.map((x) => x.sigla?.testo)).toEqual(["A", undefined])
  })

  it("coi pannelli la sigla di un oggetto grande li dice; un non buono si attenua", () => {
    const righe = [
      unOggetto("a", { mosaic: { cols: 2, rows: 3 }, good_tonight: false }),
      unOggetto("b", { good_tonight: null }),
    ]
    const p = { a: segno(0, 0), b: segno(200, 0) }
    const d = disegnati(righe, p, CARTA, BOX, { conPannelli: true, soloBuoni: true })
    expect(d.map((x) => [x.sigla?.testo, x.tenue])).toEqual([
      ["A \u{00b7} 2 \u{00d7} 3", true],
      ["B", false],
    ])
    expect(disegnati(righe, p, CARTA, BOX, NIENTE).map((x) => x.tenue)).toEqual([false, false])
  })

  it("un tocco sulla sigla trova il suo oggetto, accanto nessuno", () => {
    const d = disegnati([unOggetto("abc")], { abc: segno(0, 0) }, CARTA, BOX, NIENTE)
    expect(siglaSotto(d, { x: 405, y: 240 })?.key).toBe("abc")
    expect(siglaSotto(d, { x: 440, y: 240 })).toBeNull()
    expect(siglaSotto(d, { x: 405, y: 270 })).toBeNull()
  })
})

const M110: OggettoSotto = {
  ...unOggetto("m-110", { label: "M 110", group: "messier", ra_deg: 10.1, dec_deg: 41.7 }),
  row: { ...oggetto().row, key: "m-110", name: "M 110", common_name: null, highest_at: null },
}
const NGC206: OggettoSotto = {
  ...unOggetto("ngc-206", { label: "NGC 206", size_major_arcmin: 4, mosaic: { cols: 2, rows: 1 } }),
  row: {
    ...oggetto().row,
    key: "ngc-206",
    name: "LBN 9",
    common_name: "Nube",
    size_arcmin: 4,
    highest_alt: 45,
    highest_at: "2026-10-15T23:10:00+02:00",
    shot: { frames: 40, integration_s: 7200, untimed: 0, productions: 1 },
  },
}
const VISTA = { state: "ready", archive_empty: false, objects: [M110, NGC206] }
const risposte = (
  vista: object = {},
  sotto: OggettoSotto[] = [M110, NGC206],
): Record<string, Voce> => ({
  "/api/v1/sky/objects/at": { stato: 200, corpo: { objects: sotto } },
  "/api/v1/sky/objects": { stato: 200, corpo: { ...VISTA, ...vista } },
})

/** The page with the photo there and the two objects drawn, M 110 to the right. */
async function conFoto(r = risposte(), altro: Parameters<typeof apri>[2] = {}) {
  segni["m-110"] = segno(200, 0)
  segni["ngc-206"] = segno(-200, 0)
  await apri(oggetto(), r, altro)
  risponde({ tipo: "pronta" })
  risponde({ tipo: "arrivata", url: DSS2 })
  arriva(10.68, 41.27)
  await waitFor(() =>
    expect((ultima("oggetti") as Extract<Domanda, { tipo: "oggetti" }>).posti.length).toBe(2),
  )
  arriva(10.68, 41.27)
}
/** A 36 x 24 mm sensor behind that focal length, its panel in arcmin as the backend writes it. */
function suPienoFormato(focale: number): Record<string, Voce> {
  const [x, y] = [18, 12].map((mm) => ((mm / focale) * 180 * 60) / Math.PI) as [number, number]
  const angoli = [
    [-x, y],
    [x, y],
    [x, -y],
    [-x, -y],
  ]
  const setups = CAMPO.setups.map((s) => ({ ...s, panels: [angoli] }))
  return {
    ...risposte(),
    "POST /api/v1/planner/object/m-31/frame": { stato: 200, corpo: { ...CAMPO, setups } },
  }
}
const larghezzaVista = () => (ultima("vista") as { fov: number }).fov
const chiesta = (rotta: string) =>
  chiamate()
    .map((u) => new URL(String(u), "http://x"))
    .filter((u) => u.pathname === `/api/v1/sky/${rotta}`)
    .at(-1)?.searchParams
const tocca = (x: number, y: number) => {
  cielo().setPointerCapture = vi.fn()
  fireEvent.pointerDown(cielo(), { button: 0, pointerId: 1, clientX: x, clientY: y })
  fireEvent.pointerUp(cielo(), { pointerId: 1, clientX: x, clientY: y })
}
const qui = () => screen.queryByRole("complementary", { name: "Cosa c'è qui" })
const legenda = () => {
  fireEvent.click(screen.getByRole("link", { name: /^Oggetti/ }))
  return within(screen.getByRole("region", { name: "Oggetti del catalogo" }))
}

beforeEach(pronti)
afterEach(pulisci)

describe("sopra la foto", () => {
  it("senza la foto niente: nessuna domanda, nessun bottone", async () => {
    await apri(oggetto(), risposte())
    risponde({ tipo: "pronta" })
    arriva(10.68, 41.27)
    expect(chiesta("objects")).toBeUndefined()
    expect(screen.queryByRole("link", { name: /^Oggetti/ })).toBeNull()
    tocca(400, 300)
    expect(ultima("tocco")).toBeUndefined()
  })

  it("chiede la vista col campo del setup, e disegna regioni e sigle col colore del gruppo", async () => {
    await conFoto()
    const q = chiesta("objects")
    expect(q?.get("ra_deg")).toBe("10.68")
    expect(q?.getAll("group")).toHaveLength(9)
    expect([q?.get("width_deg"), q?.get("height_deg")]).toEqual(["2.5", "1.7"])
    const [ngc, m] = [...cielo().querySelectorAll<SVGElement>("[data-oggetti] > g")]
    expect(m?.textContent).toBe("M 110")
    expect(m?.style.getPropertyValue("--oggetto-colore")).toBe("var(--oggetti-messier)")
    expect(ngc?.textContent).toBe("NGC 206")
  })

  it("allontanandosi fino a 90 gradi il posto di una sigla cresce; da vicino c'e' posto per tutti", async () => {
    await conFoto()
    fireEvent.wheel(cielo(), { deltaY: 3000 })
    await waitFor(() => expect(Number(chiesta("objects")?.get("spacing_deg"))).toBeGreaterThan(0))
    const prima = Number(chiesta("objects")?.get("spacing_deg"))
    fireEvent.wheel(cielo(), { deltaY: 9000 })
    expect((ultima("vista") as { fov: number }).fov).toBeCloseTo(90, 3)
    await waitFor(() =>
      expect(Number(chiesta("objects")?.get("spacing_deg"))).toBeGreaterThan(prima),
    )
    expect(Number(chiesta("objects")?.get("radius_deg"))).toBeLessThanOrEqual(90)
    fireEvent.wheel(cielo(), { deltaY: -19000 })
    expect((ultima("vista") as { fov: number }).fov).toBeLessThanOrEqual(0.5)
    await waitFor(() => expect(chiesta("objects")?.get("spacing_deg")).toBe("0"))
  })

  it.each([800, 1000, 1200, 1440])(
    "alla vista piu' stretta c'e' posto per tutti, larga %i px",
    async (width) => {
      Object.assign(schermo, { width, height: 800 })
      await conFoto(suPienoFormato(530))
      fireEvent.wheel(cielo(), { deltaY: -9000 })
      expect(larghezzaVista()).toBeCloseTo(0.5, 6)
      await waitFor(() => expect(chiesta("objects")?.get("spacing_deg")).toBe("0"))
    },
  )

  it.each([400, 200, 135])(
    "tutto indietro si vedono 90 gradi e si chiede fino agli angoli, a %i mm",
    async (focale) => {
      Object.assign(schermo, { width: 1400, height: 900 })
      await conFoto(suPienoFormato(focale))
      fireEvent.wheel(cielo(), { deltaY: 9000 })
      expect(larghezzaVista()).toBeCloseTo(90, 6)
      const angolo = campoVisivo(Math.hypot(1400, 900), scalaDelCampo(1400, 90)) / 2
      await waitFor(() =>
        expect(Number(chiesta("objects")?.get("radius_deg"))).toBeGreaterThanOrEqual(angolo - 1e-6),
      )
      // back in at the first notch
      fireEvent.wheel(cielo(), { deltaY: -400 })
      expect(larghezzaVista()).toBeLessThan(70)
    },
  )

  it.each([50, 24])(
    "a %i mm la vista intera supera i 90 gradi: resta, chiesta tutta",
    async (mm) => {
      Object.assign(schermo, { width: 1400, height: 900 })
      await conFoto(suPienoFormato(mm))
      const intera = larghezzaVista()
      expect(intera).toBeGreaterThan(90)
      fireEvent.wheel(cielo(), { deltaY: 9000 })
      expect(larghezzaVista()).toBe(intera)
      const angolo = campoVisivo(Math.hypot(1400, 900), scalaDelCampo(1400, intera)) / 2
      await waitFor(() =>
        expect(Number(chiesta("objects")?.get("radius_deg"))).toBeGreaterThanOrEqual(angolo - 1e-6),
      )
    },
  )
})

describe("il tocco", () => {
  it("sulla sigla apre la sua scheda, senza chiedere il posto ad Aladin", async () => {
    await conFoto()
    const y = Number(cielo().querySelector("[data-oggetti] text")?.getAttribute("y"))
    tocca(200, y)
    await waitFor(() => expect(qui()).not.toBeNull())
    expect(ultima("tocco")).toBeUndefined()
    const s = within(qui() as HTMLElement)
    expect(s.getByText("NGC 206")).toBeDefined()
    expect(s.getByText("Nube")).toBeDefined()
    expect(s.getByText(/anche LBN 9/)).toBeDefined()
    expect(s.getByText(/45\u{00b0} alle 23:10/u)).toBeDefined()
    expect(s.getByText("6 h")).toBeDefined()
    expect(s.getByText("2 h")).toBeDefined()
    expect(s.getByText("mosaico 2 \u{00d7} 1")).toBeDefined()
  })

  it("altrove chiede il posto; piu' d'uno e' un elenco, dal piu' grande, e ognuno la sua scheda", async () => {
    await conFoto()
    tocca(400, 500)
    expect(ultima("tocco")).toMatchObject({ tipo: "tocco", x: 0 })
    risponde({ tipo: "punto", posto: { ra: 10.5, dec: 41 } })
    await waitFor(() => expect(qui()).not.toBeNull())
    expect(chiesta("objects/at")?.get("ra_deg")).toBe("10.5")
    const righe = within(qui() as HTMLElement).getAllByRole("button", { name: /M 110|NGC 206/ })
    expect(righe.map((b) => b.querySelector("b")?.textContent)).toEqual(["M 110", "NGC 206"])
    fireEvent.click(righe[0] as HTMLElement)
    expect(within(qui() as HTMLElement).getByText("mai ripreso")).toBeDefined()
    fireEvent.click(screen.getByRole("button", { name: "Tutti gli oggetti di questo punto" }))
    expect(within(qui() as HTMLElement).getByText("2 oggetti, dal più grande")).toBeDefined()
  })

  it("dopo un tocco il cielo si trascina ancora, e il centro finisce nel campo", async () => {
    await conFoto()
    tocca(400, 500)
    risponde({ tipo: "punto", posto: { ra: 10.5, dec: 41 } })
    expect(screen.queryByRole("note", { name: "Schema" })).toBeNull()
    fireEvent.keyDown(cielo(), { key: "ArrowLeft" })
    arriva(15, 40)
    await waitFor(() =>
      expect(
        scritture()
          .filter((x) => x.url.endsWith("/frame"))
          .at(-1)?.corpo,
      ).toMatchObject({ ra_deg: 15, dec_deg: 40 }),
    )
  })

  it("niente in quel punto: lo dice; fuori dal cielo non si apre", async () => {
    await conFoto(risposte({}, []))
    tocca(400, 500)
    risponde({ tipo: "punto", posto: null })
    expect(qui()).toBeNull()
    tocca(400, 500)
    risponde({ tipo: "punto", posto: { ra: 10.5, dec: 41 } })
    expect(await screen.findByText("Nessun oggetto del catalogo in questo punto.")).toBeDefined()
  })

  it("lo zoom a riquadro aperto non rifa' la domanda: la scheda resta", async () => {
    await conFoto(risposte({}, [NGC206]))
    tocca(400, 500)
    risponde({ tipo: "punto", posto: { ra: 10.5, dec: 41 } })
    await waitFor(() => expect(qui()).not.toBeNull())
    const domande = () => chiamate().filter((u) => String(u).includes("/sky/objects/at")).length
    const [prima, larga] = [domande(), larghezzaVista()]
    fireEvent.wheel(cielo(), { deltaY: -300 })
    expect(larghezzaVista()).toBeLessThan(larga)
    expect(within(qui() as HTMLElement).getByText("NGC 206")).toBeDefined()
    expect(domande()).toBe(prima)
  })

  it("un trascinamento non apre niente", async () => {
    await conFoto()
    cielo().setPointerCapture = vi.fn()
    fireEvent.pointerDown(cielo(), { button: 0, pointerId: 1, clientX: 400, clientY: 500 })
    fireEvent.pointerMove(cielo(), { pointerId: 1, clientX: 450, clientY: 500 })
    fireEvent.pointerUp(cielo(), { pointerId: 1, clientX: 450, clientY: 500 })
    expect(ultima("tocco")).toBeUndefined()
  })

  it("Invio guarda al centro e porta il fuoco; Esc chiude quello e basta, poi si torna", async () => {
    const onTorna = vi.fn()
    await conFoto(risposte(), { onTorna })
    fireEvent.keyDown(cielo(), { key: "Enter" })
    expect(ultima("tocco")).toEqual({ tipo: "tocco", x: 0, y: 0 })
    risponde({ tipo: "punto", posto: { ra: 10.68, dec: 41.27 } })
    await waitFor(() => expect(document.activeElement).toBe(qui()))
    fireEvent.keyDown(document, { key: "Escape" })
    expect(qui()).toBeNull()
    expect(onTorna).not.toHaveBeenCalled()
    expect(document.activeElement).toBe(cielo())
    fireEvent.keyDown(document, { key: "Escape" })
    expect(onTorna).toHaveBeenCalled()
  })

  it("Invio con una sigla sul centro apre la sua scheda, e il fuoco ci va lo stesso", async () => {
    // taller than the sky: its label is written on the centre
    const grande = { ...NGC206, size_major_arcmin: 900, size_minor_arcmin: 900 }
    await conFoto(risposte({ objects: [M110, grande] }, [grande]))
    segni["ngc-206"] = segno(0, 0)
    fireEvent.wheel(cielo(), { deltaY: -300 })
    arriva(10.68, 41.27)
    fireEvent.keyDown(cielo(), { key: "Enter" })
    expect(ultima("tocco")).toBeUndefined()
    await waitFor(() => expect(document.activeElement).toBe(qui()))
    expect(within(qui() as HTMLElement).getByText("NGC 206")).toBeDefined()
  })

  it.each([
    ["no_site", "nessun sito"],
    ["pending", "in preparazione"],
  ])("stanotte non si sa (%s): la scheda dice perche'", async (state, detto) => {
    const senza = { ...NGC206, row: { ...NGC206.row, highest_at: null, visible_min: null } }
    await conFoto(risposte({ state } as never, [senza]))
    tocca(400, 500)
    risponde({ tipo: "punto", posto: { ra: 10.5, dec: 41 } })
    await waitFor(() => expect(qui()).not.toBeNull())
    expect(within(qui() as HTMLElement).getAllByText(detto)).toHaveLength(2)
  })

  it("Invio su un pulsante del cielo resta del pulsante", async () => {
    await conFoto()
    const maniglia = screen.getByRole("button", { name: "Ruota il campo: trascina in tondo" })
    expect(fireEvent.keyDown(maniglia, { key: "Enter" })).toBe(true)
    expect(ultima("tocco")).toBeUndefined()
  })

  it("«Inquadra questo» porta l'oggetto e il setup in uso; quello inquadrato non lo ha", async () => {
    const onInquadra = vi.fn()
    await conFoto(risposte({}, [NGC206]), { onInquadra })
    tocca(400, 500)
    risponde({ tipo: "punto", posto: { ra: 10.5, dec: 41 } })
    fireEvent.click(await screen.findByRole("button", { name: "Inquadra questo" }))
    expect(onInquadra).toHaveBeenCalledWith("ngc-206", { rig: 3, prova: null })
  })

  it("dell'oggetto inquadrato non lo offre", async () => {
    await conFoto(risposte({}, [{ ...M110, key: "m-31" }]), { onInquadra: vi.fn() })
    tocca(400, 500)
    risponde({ tipo: "punto", posto: { ra: 10.5, dec: 41 } })
    await waitFor(() => expect(qui()).not.toBeNull())
    expect(screen.queryByRole("button", { name: "Inquadra questo" })).toBeNull()
  })
})

describe("la legenda e' il filtro", () => {
  it("un gruppo spento non si chiede piu', ne' sulla carta ne' al tocco, e il browser lo ricorda", async () => {
    await conFoto()
    fireEvent.click(legenda().getByRole("checkbox", { name: "NGC" }))
    await waitFor(() => expect(chiesta("objects")?.getAll("group")).not.toContain("ngc"))
    tocca(400, 500)
    risponde({ tipo: "punto", posto: { ra: 10.5, dec: 41 } })
    await waitFor(() => expect(chiesta("objects/at")?.getAll("group")).toHaveLength(8))
    expect(JSON.parse(localStorage.getItem("astrolog.cielo.oggetti") ?? "{}")).toMatchObject({
      spenti: ["ngc"],
    })
  })

  it("l'interruttore spegne tutto: niente sulla carta, un tocco non chiede", async () => {
    await conFoto()
    const l = legenda()
    fireEvent.click(l.getByRole("switch"))
    expect(cielo().querySelectorAll("[data-oggetti] > g")).toHaveLength(0)
    expect(l.queryByRole("checkbox", { name: "NGC" })).toBeNull()
    tocca(400, 500)
    expect(ultima("tocco")).toBeUndefined()
    fireEvent.click(l.getByRole("switch"))
    expect(cielo().querySelectorAll("[data-oggetti] > g")).toHaveLength(2)
  })

  it("«Quanti oggetti» stringe o allarga il posto di ognuno: il doppio, meta', e il browser lo ricorda", async () => {
    await conFoto()
    const posto = () => Number(chiesta("objects")?.get("spacing_deg"))
    fireEvent.wheel(cielo(), { deltaY: 9000 })
    await waitFor(() => expect(posto()).toBeCloseTo((90 * 150) / 800, 6))
    const partenza = posto()
    const cursore = legenda().getByRole<HTMLInputElement>("slider", { name: "Quanti oggetti" })
    expect([cursore.value, cursore.getAttribute("aria-valuetext")]).toEqual(["50", "50%"])
    // the number of objects goes as one over the square of their room
    fireEvent.change(cursore, { target: { value: "100" } })
    await waitFor(() => expect((partenza / posto()) ** 2).toBeCloseTo(2, 6))
    fireEvent.change(cursore, { target: { value: "10" } })
    await waitFor(() => expect((partenza / posto()) ** 2).toBeCloseTo(0.2, 6))
    expect(JSON.parse(localStorage.getItem("astrolog.cielo.oggetti") ?? "{}")).toMatchObject({
      quanti: 10,
    })
  })

  it("«Mai ripresi» e «Adatti al mio setup» vanno al backend, partono spenti", async () => {
    await conFoto()
    expect([chiesta("objects")?.get("never"), chiesta("objects")?.get("fits")]).toEqual([
      "false",
      "false",
    ])
    const l = legenda()
    fireEvent.click(l.getByRole("button", { name: "Mai ripresi" }))
    fireEvent.click(l.getByRole("button", { name: "Adatti al mio setup" }))
    await waitFor(() => expect(chiesta("objects")?.get("fits")).toBe("true"))
    expect(chiesta("objects")?.get("never")).toBe("true")
  })

  it("«Buoni stanotte» attenua gli altri, senza chiedere niente", async () => {
    await conFoto(risposte({ objects: [{ ...M110, good_tonight: false }, NGC206] }))
    const quante = chieste.length
    fireEvent.click(legenda().getByRole("button", { name: "Buoni stanotte" }))
    const opache = [...cielo().querySelectorAll<SVGElement>("[data-oggetti] > g")].map((g) =>
      g.style.getPropertyValue("--opacita"),
    )
    expect(opache).toEqual(["1", "0.3"])
    expect(chieste).toHaveLength(quante)
  })

  it("senza sito e con l'archivio vuoto i due filtri sono spenti, col perche'", async () => {
    await conFoto(risposte({ state: "no_site", archive_empty: true }))
    const l = legenda()
    for (const nome of ["Buoni stanotte", "Mai ripresi"])
      expect(l.getByRole("button", { name: nome }).getAttribute("aria-disabled")).toBe("true")
    expect(l.getByText(/serve un sito/)).toBeDefined()
    expect(l.getByText(/dopo la prima scansione/)).toBeDefined()
  })

  it("se gli oggetti non arrivano la carta lo dice, e Riprova li chiede ancora", async () => {
    await apri(oggetto(), { ...risposte(), "/api/v1/sky/objects": { stato: 500, corpo: {} } })
    risponde({ tipo: "pronta" })
    risponde({ tipo: "arrivata", url: DSS2 })
    expect(await screen.findByText("Oggetti del catalogo non disponibili")).toBeDefined()
    const domande = () => chiamate().filter((u) => String(u).includes("/sky/objects?")).length
    const prima = domande()
    fireEvent.click(screen.getByRole("button", { name: "Riprova" }))
    await waitFor(() => expect(domande()).toBeGreaterThan(prima))
  })

  it("una memoria rotta del browser riparte da tutto acceso", async () => {
    localStorage.setItem("astrolog.cielo.oggetti", "{rotto")
    await conFoto()
    expect(chiesta("objects")?.getAll("group")).toHaveLength(9)
  })
})
