/**
 * La cornice di Aladin (ADR 0057) senza Aladin: un visore finto col piano stereografico semplificato
 * a gradi per pixel. Cosa fa a ogni domanda del Planner, cosa risponde, e come distingue una mappa
 * che arriva da una che tace.
 */
import type { Aladin } from "aladin-lite"
import { describe, expect, it, vi } from "vitest"

import { campoVisivo, type Risposta, scalaDelCampo } from "../src/cielo/messaggi"
import { visore } from "../src/cielo/visore"

const MAPPA = "/api/v1/sky/hips/dss2"
const TESSERA = `http://localhost${MAPPA}/Norder6/Dir0/Npix2710.jpg`
const VISTA = { ra: 10, dec: 40, fov: 5, logo: 66, oggetto: { ra: 11, dec: 41 } }

/** 100 px a degree, East left and North up, a box of 800 x 600. */
function banco(rete: (url: string) => Response | Promise<Response> = () => new Response("ok")) {
  const qui = { ra: 0, dec: 0, fov: 0 }
  // as Aladin 3.9.5: a map seen before takes back the options it had, when it is laid
  const cadute: ((() => void) | undefined)[] = []
  const opacita = { base: 1, velo: 1 }
  const strato = (quale: "base" | "velo") =>
    vi.fn((h: { setOpacity: (o: number) => void }) => {
      h.setOpacity = (o) => void (opacita[quale] = o)
      h.setOpacity(0.7)
    })
  const aladin = {
    setFoV: (f: number) => void (qui.fov = f),
    gotoRaDec: (ra: number, dec: number) => void Object.assign(qui, { ra, dec }),
    getRaDec: () => [qui.ra, qui.dec],
    getSize: () => [800, 600],
    world2pix: (ra: number, dec: number): [number, number] | null =>
      dec < -80 ? null : [400 - (ra - qui.ra) * 100, 300 - (dec - qui.dec) * 100],
    pix2world: (x: number, y: number): [number, number] | null =>
      x < 0 ? null : [qui.ra - (x - 400) / 100, qui.dec - (y - 300) / 100],
    setBaseImageLayer: strato("base"),
    setOverlayImageLayer: strato("velo"),
    removeImageLayer: vi.fn(),
  }
  const detto: Risposta[] = []
  const logo = vi.fn()
  const chiamate = vi.fn((u: RequestInfo | URL) => Promise.resolve(rete(String(u))))
  const v = visore({
    aladin: aladin as unknown as Aladin,
    mappa: ({ url, formato }, caduta) => {
      cadute.push(caduta)
      return { url: `${url} ${formato}`, setOpacity: () => {} }
    },
    fetch: chiamate as unknown as typeof fetch,
    di: (r) => void detto.push(r),
    logo,
  })
  return { v, qui, aladin, detto, logo, opacita, cadute }
}

const mappa = (b: ReturnType<typeof banco>, url = MAPPA) =>
  b.v.ricevi({ tipo: "mappa", url, formato: "jpeg" })
const nota504 = () => new Response("", { status: 504 })

describe("la vista", () => {
  it("va al centro col campo chiesto, alza il logo, dice dove sta l'oggetto", () => {
    const b = banco()
    b.v.ricevi({ tipo: "vista", ...VISTA })
    expect(b.qui).toEqual({ ra: 10, dec: 40, fov: 5 })
    expect(b.logo).toHaveBeenCalledWith(66)
    expect(b.detto).toEqual([
      { tipo: "centro", centro: { ra: 10, dec: 40 }, oggetto: { x: -100, y: -100 }, segni: {} },
    ])
  })

  it("un oggetto dall'altra parte del cielo non ha un posto", () => {
    const b = banco()
    b.v.ricevi({ tipo: "vista", ...VISTA, oggetto: { ra: 0, dec: -85 } })
    expect(b.detto[0]).toMatchObject({ oggetto: null })
  })

  it("quando la cornice cambia misura rifa' la vista di prima; senza vista, niente", () => {
    const b = banco()
    b.v.misura()
    expect(b.detto).toEqual([])
    b.v.ricevi({ tipo: "vista", ...VISTA })
    b.qui.fov = 9
    b.v.misura()
    expect(b.qui.fov).toBe(5)
  })
})

describe("il cielo si sposta sotto il campo", () => {
  it("trascinato a destra e in basso, il centro va a est e a nord", () => {
    const b = banco()
    b.v.ricevi({ tipo: "vista", ...VISTA })
    b.v.ricevi({ tipo: "sposta", dx: 50, dy: 20 })
    expect(b.qui.ra).toBeCloseTo(10.5)
    expect(b.qui.dec).toBeCloseTo(40.2)
    expect(b.detto).toHaveLength(2)
    expect(b.detto[1]).toEqual({
      tipo: "centro",
      centro: { ra: b.qui.ra, dec: b.qui.dec },
      oggetto: { x: expect.closeTo(-50), y: expect.closeTo(-80) },
      segni: {},
    })
  })

  it("uno zoom mentre si trascina tiene il centro raggiunto; un centro nuovo lo cambia", () => {
    const b = banco()
    b.v.ricevi({ tipo: "vista", ...VISTA })
    b.v.ricevi({ tipo: "sposta", dx: 50, dy: 20 })
    b.v.ricevi({ tipo: "vista", ...VISTA, fov: 3 })
    expect(b.qui.fov).toBe(3)
    expect(b.qui.ra).toBeCloseTo(10.5)
    expect(b.qui.dec).toBeCloseTo(40.2)
    expect(b.detto).toHaveLength(3)
    expect(b.detto[2]).toEqual(b.detto[1])
    b.v.ricevi({ tipo: "vista", ...VISTA, ra: 12 })
    expect(b.qui).toEqual({ ra: 12, dec: 40, fov: 5 })
    b.v.ricevi({ tipo: "vista", ...VISTA, ra: 12, dec: 42 })
    expect(b.qui).toEqual({ ra: 12, dec: 42, fov: 5 })
  })

  it("fuori dal cielo disegnato resta dov'e', e risponde lo stesso", () => {
    const b = banco()
    b.v.ricevi({ tipo: "vista", ...VISTA })
    b.v.ricevi({ tipo: "sposta", dx: 900, dy: 0 })
    expect(b.qui.ra).toBe(10)
    expect(b.detto).toHaveLength(2)
    expect(b.detto[1]).toEqual(b.detto[0])
  })
})

describe("gli oggetti del catalogo", () => {
  const OGGETTI = [
    { key: "a", ra: 11, dec: 41 },
    { key: "polo", ra: 10, dec: 89.95 },
    { key: "dietro", ra: 0, dec: -85 },
  ]

  it("dice dove stanno e da che parte e' il nord, a ogni domanda dopo; quelli dietro no", () => {
    const b = banco()
    b.v.ricevi({ tipo: "vista", ...VISTA })
    b.v.ricevi({ tipo: "oggetti", posti: OGGETTI })
    const segni = (b.detto[1] as Extract<Risposta, { tipo: "centro" }>).segni
    expect(Object.keys(segni)).toEqual(["a", "polo"])
    expect(segni["a"]).toMatchObject({ x: -100, y: -100 })
    // 100 px a degree, toward the top
    expect(segni["a"]?.nord.x).toBeCloseTo(0)
    expect(segni["a"]?.nord.y).toBeCloseTo(-100)
    b.v.ricevi({ tipo: "sposta", dx: 50, dy: 0 })
    expect(b.detto[2]).toMatchObject({ segni: { a: { x: expect.closeTo(-50) as number } } })
  })

  it("al polo il passo va a sud e si gira: mai una declinazione oltre 90", () => {
    const b = banco()
    const chieste = vi.spyOn(b.aladin, "world2pix")
    b.v.ricevi({ tipo: "vista", ...VISTA })
    b.v.ricevi({ tipo: "oggetti", posti: OGGETTI })
    expect(Math.max(...chieste.mock.calls.map(([, dec]) => dec))).toBeLessThanOrEqual(90)
    const segni = (b.detto[1] as Extract<Risposta, { tipo: "centro" }>).segni
    expect(segni["polo"]?.nord.y).toBeCloseTo(-100)
  })

  it("un tocco dice il posto del cielo; fuori dal cielo, nessuno", () => {
    const b = banco()
    b.v.ricevi({ tipo: "vista", ...VISTA })
    b.v.ricevi({ tipo: "tocco", x: -100, y: -50 })
    b.v.ricevi({ tipo: "tocco", x: -900, y: 0 })
    expect(b.detto.slice(1)).toEqual([
      { tipo: "punto", posto: { ra: 11, dec: 40.5 } },
      { tipo: "punto", posto: null },
    ])
  })
})

describe("la mappa", () => {
  it("prima la sua scheda, poi Aladin: arrivata alla prima tessera, detto una volta", async () => {
    const b = banco()
    mappa(b)
    await vi.waitFor(() =>
      expect(b.aladin.setBaseImageLayer).toHaveBeenCalledWith(
        expect.objectContaining({ url: `${MAPPA} jpeg` }),
      ),
    )
    expect(b.opacita.base).toBe(1)
    expect(b.detto).toEqual([])
    await b.v.chiede(`http://localhost${MAPPA}/Moc.fits`)
    expect(b.detto).toEqual([])
    await b.v.chiede(new Request(TESSERA))
    await b.v.chiede(TESSERA)
    expect(b.detto).toEqual([{ tipo: "arrivata", url: MAPPA }])
  })

  it("senza la scheda e' muta, e Aladin non la vede", async () => {
    const b = banco(nota504)
    mappa(b)
    await vi.waitFor(() => expect(b.detto).toEqual([{ tipo: "muta", url: MAPPA }]))
    expect(b.aladin.setBaseImageLayer).not.toHaveBeenCalled()
  })

  it("anche se la rete si rompe invece di rispondere", async () => {
    const b = banco(() => Promise.reject(new TypeError("rete")))
    mappa(b)
    await vi.waitFor(() => expect(b.detto).toEqual([{ tipo: "muta", url: MAPPA }]))
  })

  it.each([
    ["504", () => new Response("", { status: 504 }), "muta"],
    ["rotta", () => Promise.reject(new TypeError("rete")), "muta"],
    ["404: la' non c'e' cielo", () => new Response("", { status: 404 }), null],
  ])("una tessera che non arriva: %s", async (_, risposta, detto) => {
    const b = banco((u) => (u.includes("Norder") ? risposta() : new Response("ok")))
    mappa(b)
    await b.v.chiede(TESSERA).catch(() => null)
    expect(b.detto).toEqual(detto ? [{ tipo: detto, url: MAPPA }] : [])
  })

  it("cambiata prima della risposta, la vecchia non conta piu'", async () => {
    const b = banco((u) => (u.includes("dss2") ? nota504() : new Response("ok")))
    mappa(b)
    mappa(b, "/api/v1/sky/hips/ha")
    await vi.waitFor(() => expect(b.aladin.setBaseImageLayer).toHaveBeenCalledTimes(1))
    await b.v.chiede(TESSERA)
    expect(b.detto).toEqual([])
  })

  it("richiesta di nuovo ricomincia: la seconda volta puo' arrivare", async () => {
    let spento = true
    const b = banco(() => (spento ? nota504() : new Response("ok")))
    mappa(b)
    await vi.waitFor(() => expect(b.detto).toHaveLength(1))
    spento = false
    mappa(b)
    await b.v.chiede(TESSERA)
    expect(b.detto.map((d) => d.tipo)).toEqual(["muta", "arrivata"])
  })

  it("senza mappa nessuna richiesta parla", async () => {
    const b = banco()
    await b.v.chiede(TESSERA)
    expect(b.detto).toEqual([])
  })
})

describe("la mappa sopra, per la dissolvenza", () => {
  const SOPRA = { url: "/api/v1/sky/hips/dss2", formato: "jpeg" }
  const vela = (b: ReturnType<typeof banco>, url: string | null, quanto: number) =>
    b.v.ricevi({ tipo: "velo", mappa: url === null ? null : { ...SOPRA, url }, quanto })

  it("si posa una volta, poi cambia solo quanto copre; senza, se ne va", () => {
    const b = banco()
    vela(b, SOPRA.url, 0.25)
    expect(b.aladin.setOverlayImageLayer).toHaveBeenCalledExactlyOnceWith(
      expect.objectContaining({ url: `${SOPRA.url} jpeg` }),
      "velo",
    )
    expect(b.opacita.velo).toBe(0.25)
    vela(b, SOPRA.url, 0.5)
    expect(b.opacita.velo).toBe(0.5)
    expect(b.aladin.setOverlayImageLayer).toHaveBeenCalledTimes(1)
    expect(b.aladin.removeImageLayer).not.toHaveBeenCalled()
    vela(b, null, 0)
    expect(b.aladin.removeImageLayer).toHaveBeenCalledExactlyOnceWith("velo")
    // one still loading lands after it is taken off: unseen
    expect(b.opacita.velo).toBe(0)
    vela(b, null, 0)
    expect(b.aladin.removeImageLayer).toHaveBeenCalledTimes(1)
  })

  it("se non arriva si richiede al movimento dopo; una gia' tolta non tocca quella nuova", () => {
    const b = banco()
    vela(b, SOPRA.url, 0.5)
    b.cadute[0]?.()
    vela(b, SOPRA.url, 0.6)
    expect(b.aladin.setOverlayImageLayer).toHaveBeenCalledTimes(2)
    expect(b.opacita.velo).toBe(0.6)
    b.cadute[0]?.()
    vela(b, SOPRA.url, 0.7)
    expect(b.aladin.setOverlayImageLayer).toHaveBeenCalledTimes(2)
  })

  it("un'altra mappa prende il posto di quella che c'era", () => {
    const b = banco()
    vela(b, SOPRA.url, 0.5)
    vela(b, "/api/v1/sky/hips/ha", 0.5)
    expect(b.aladin.removeImageLayer).toHaveBeenCalledTimes(1)
    expect(b.aladin.setOverlayImageLayer).toHaveBeenLastCalledWith(
      expect.objectContaining({ url: "/api/v1/sky/hips/ha jpeg" }),
      "velo",
    )
  })
})

describe("la larghezza in gradi per una scala in px al primo", () => {
  it("stereografica: misurata su Aladin 3.9.5, 1000 px a 60 gradi sono 16,28 px al grado", () => {
    // Aladin al centro: 16,28 px al grado = 0,2713 px al primo (27/12/2026)
    expect(campoVisivo(1000, 16.284 / 60)).toBeCloseTo(60, 1)
    expect(campoVisivo(1000, 333.31 / 60)).toBeCloseTo(3, 2)
  })

  it.each([0.5, 3, 60, 90])("e al contrario: la scala di una vista di %s gradi", (gradi) => {
    expect(campoVisivo(1200, scalaDelCampo(1200, gradi))).toBeCloseTo(gradi, 6)
  })
})
