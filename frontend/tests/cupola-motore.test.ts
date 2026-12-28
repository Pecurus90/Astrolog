// @vitest-environment jsdom
/**
 * Il motore della cupola con un disegnatore finto: quando disegna, come cammina la vista, cosa fanno
 * la mano e la rotella. E la scena di three.js: ogni cosa al suo posto, niente che resti acceso.
 */
import {
  type Camera as Camera3,
  Color,
  LineSegments,
  Mesh,
  Points,
  type Scene,
  Vector3,
} from "three"
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest"

import type { Vista } from "../src/api/cupola"
import { daAltAz, direzione } from "../src/cupola/conti"
import { creaMotore, type Stato, versoLaLista } from "../src/cupola/motore"
import {
  coloreDellaStella,
  creaScena,
  filoDelBordo,
  muro,
  sferaDelCielo,
} from "../src/cupola/scena"
import type { Segno } from "../src/cupola/segni"
import {
  type Camera,
  type Inquadrato,
  occhioDi,
  partenza,
  proiezione,
  sguardoDi,
} from "../src/cupola/vista"
import { CARTA, dati, NIENTE, oggetto, TUTTO } from "./cupola-banco"

const Q = { largo: 1300, alto: 700, sposta: 0 }
const M42 = { key: "m-42", nome: "M 42", ra: 83.82, dec: -5.39, misura: 90 }
const ACRUX = { key: "acrux", nome: "Acrux", ra: 186.65, dec: -63.1, misura: null }
const stato = (altro: Partial<Stato> = {}): Stato => ({
  ...dati("nord"),
  bassa: null,
  alta: null,
  ...altro,
})

let ora = 0
let giri: FrameRequestCallback[] = []
/** Passa `ms`: i giri del disegno chiesti fin qui, e quelli che chiedono loro. */
function passa(ms: number) {
  for (let t = 0; t < ms; t += 50) {
    ora += 50
    const adesso = giri
    giri = []
    for (const g of adesso) g(ora)
    vi.advanceTimersByTime(50)
  }
}

beforeEach(() => {
  vi.useFakeTimers()
  ora = 0
  giri = []
  vi.stubGlobal("requestAnimationFrame", (g: FrameRequestCallback) => giri.push(g))
  vi.stubGlobal("cancelAnimationFrame", () => (giri = []))
})
afterEach(() => {
  vi.useRealTimers()
  vi.unstubAllGlobals()
})

function banco(vista: Vista = "dome", s: Stato = stato()) {
  const tela = document.createElement("canvas")
  const detto = {
    segni: [] as readonly Segno[],
    viste: [] as Vista[],
    cieli: [] as Inquadrato[],
    scelti: [] as (string | null)[],
  }
  const disegnatore = { setSize: vi.fn(), render: vi.fn(), dispose: vi.fn() }
  const m = creaMotore({
    tela,
    carta: CARTA,
    vista,
    tinta: () => "#336699",
    onSegni: (x) => (detto.segni = x),
    onVista: (v) => detto.viste.push(v),
    onCielo: (c) => detto.cieli.push(c),
    onScelto: (k) => detto.scelti.push(k),
    disegnatore: () => disegnatore,
  })
  m.misura(Q)
  m.dai(s)
  passa(100)
  return { m, tela, detto, disegnatore }
}

const punta = (tela: HTMLElement, tipo: string, x: number, y: number, pointerId = 1) =>
  tela.dispatchEvent(
    Object.assign(new MouseEvent(tipo, { clientX: x, clientY: y, bubbles: true }), { pointerId }),
  )
const scelto = (segni: readonly Segno[]) => segni.find((s) => s.tipo === "scelto")

describe("il disegno", () => {
  it("disegna quando qualcosa cambia, e poi riposa", () => {
    const { m, disegnatore } = banco()
    const n = disegnatore.render.mock.calls.length
    expect(n).toBeGreaterThan(0)
    passa(1000)
    expect(disegnatore.render.mock.calls.length).toBe(n)
    m.dai(stato({ mostra: TUTTO }))
    passa(100)
    expect(disegnatore.render.mock.calls.length).toBe(n + 1)
  })

  it("a cielo fermo dice cosa si vede, una volta", () => {
    const { detto } = banco()
    passa(500)
    expect(detto.cieli).toHaveLength(1)
    expect(detto.cieli[0]?.raggio).toBe(180)
  })

  it("chiudendo si ferma e rende tutto", () => {
    const { m, tela, detto, disegnatore } = banco()
    m.distruggi()
    expect(disegnatore.dispose).toHaveBeenCalledOnce()
    const n = disegnatore.render.mock.calls.length
    punta(tela, "pointerdown", 0, 0)
    punta(tela, "pointerup", 0, 0)
    passa(500)
    expect([disegnatore.render.mock.calls.length, detto.scelti]).toEqual([n, []])
  })
})

describe("le viste", () => {
  it("cammina fino alla vista chiesta, senza ridirla alla pagina", () => {
    const { m, detto } = banco()
    m.vista("inside")
    passa(1500)
    expect(detto.viste).toEqual([])
    expect(detto.segni.some((s) => s.tipo === "qui")).toBe(false)
  })

  it("cambiando vista resta davanti l'oggetto scelto", () => {
    const { m, detto } = banco("dome", stato({ scelto: M42 }))
    for (const v of ["sphere", "inside", "dome"] as const) {
      m.vista(v)
      passa(3000)
      const s = scelto(detto.segni)
      expect([v, Math.abs((s?.x ?? 0) - 650) < 160]).toEqual([v, true])
    }
  })

  it("avvicinandosi si entra e lo dice; allontanandosi si esce", () => {
    const { m, detto } = banco()
    m.zoom(0.5)
    passa(1500)
    m.zoom(3)
    passa(1500)
    expect(detto.viste).toEqual(["inside", "dome"])
  })

  it("il volo dura quanto dice, finisce sull'oggetto e dentro", () => {
    const { m, detto } = banco("dome", stato({ scelto: M42 }))
    const ms = m.vola(M42.ra, M42.dec, 4)
    expect(ms).toBe(3400)
    passa(ms + 200)
    expect(detto.viste).toEqual(["inside"])
    expect(scelto(detto.segni)).toMatchObject({ x: 650, y: 350 })
  })

  it("annullato, il volo riporta dove si guardava; trascinare non lo ferma", () => {
    const { m, tela, detto } = banco("dome", stato({ scelto: M42 }))
    const prima = detto.segni
    m.annulla()
    passa(1000)
    expect(detto.segni).toEqual(prima)
    m.vola(M42.ra, M42.dec, 4)
    passa(2000)
    punta(tela, "pointerdown", 100, 100)
    punta(tela, "pointermove", 200, 100)
    punta(tela, "pointerup", 200, 100)
    m.annulla()
    passa(1000)
    expect(detto.viste).toEqual([])
    expect(detto.segni).toEqual(prima)
  })

  it("Pianifica durante un cambio di vista: prima si arriva, poi si vola", () => {
    const { m, detto } = banco("sphere", stato({ scelto: M42 }))
    m.vista("dome")
    passa(400)
    const ms = m.vola(M42.ra, M42.dec, 4)
    expect(ms).toBeGreaterThan(3400)
    passa(ms + 500)
    expect(detto.viste).toEqual(["inside"])
    expect(scelto(detto.segni)).toMatchObject({ x: 650, y: 350 })
  })

  it("verso chi sta sotto l'orizzonte non si vola; sulla Sfera si'", () => {
    const { m } = banco()
    expect(m.vola(ACRUX.ra, ACRUX.dec, 4)).toBe(0)
    m.vista("sphere")
    passa(3000)
    expect(m.vola(ACRUX.ra, ACRUX.dec, 4)).toBeGreaterThan(0)
  })

  it("chi ha chiesto meno movimento arriva subito", () => {
    vi.stubGlobal("matchMedia", () => ({ matches: true }))
    const { m, detto } = banco("dome", stato({ scelto: M42 }))
    expect(m.vola(M42.ra, M42.dec, 4)).toBe(0)
    passa(300)
    expect(scelto(detto.segni)).toMatchObject({ x: 650, y: 350 })
  })
})

describe("la lista e il cielo", () => {
  it("una lista nuova fa girare la cupola dove sono i suoi primi", () => {
    const numeri = [{ ...M42, key: "polare", ra: 37.95, dec: 89.26 }]
    const { detto } = banco("dome", stato({ numeri, mostra: { ...NIENTE, numbers: true } }))
    passa(1500)
    // north is behind who starts: the dome has turned
    expect(detto.segni.find((s) => s.tipo === "numero")?.scegli).toBe("polare")
  })

  it("resta ferma se la meta' si vede gia', se nessuno e' alto, da dentro", () => {
    const c = partenza("dome", false)
    expect(versoLaLista(c, stato({ numeri: [M42] }))).toBeNull()
    expect(versoLaLista(c, stato({ numeri: [ACRUX] }))).toBeNull()
    expect(versoLaLista(c, stato())).toBeNull()
    const polare = { ...M42, ra: 37.95, dec: 89.26 }
    expect(versoLaLista(c, stato({ numeri: [polare] }))).not.toBeNull()
    expect(versoLaLista({ ...c, dentro: 1 }, stato({ numeri: [polare] }))).toBeNull()
    // on the sphere the first of the list, wherever it is
    expect(versoLaLista({ ...c, sfera: 1 }, stato({ numeri: [ACRUX, M42] }))?.[1]).toBeCloseTo(
      direzione(ACRUX.ra, ACRUX.dec)[2],
    )
    expect(versoLaLista({ ...c, sfera: 1 }, stato())).toBeNull()
  })
})

describe("la mano", () => {
  it("un tocco sceglie, trascinare no e gira il cielo", () => {
    const { tela, detto } = banco(
      "dome",
      stato({ scelto: M42, numeri: [M42], mostra: { ...NIENTE, numbers: true } }),
    )
    const prima = scelto(detto.segni)
    punta(tela, "pointerdown", prima?.x ?? 0, prima?.y ?? 0)
    punta(tela, "pointerup", prima?.x ?? 0, prima?.y ?? 0)
    expect(detto.scelti).toEqual(["m-42"])
    punta(tela, "pointerdown", 100, 100)
    expect(tela.dataset["presa"]).toBe("trascina")
    punta(tela, "pointermove", 160, 100)
    punta(tela, "pointerup", 160, 100)
    expect(tela.dataset["presa"]).toBe("libera")
    passa(100)
    expect(detto.scelti).toHaveLength(1)
    expect(scelto(detto.segni)?.x).not.toBe(prima?.x)
  })

  it("muovere senza premere non fa niente; un tocco interrotto non sceglie", () => {
    const { tela, detto, disegnatore } = banco()
    const n = disegnatore.render.mock.calls.length
    punta(tela, "pointermove", 300, 300)
    punta(tela, "pointerup", 300, 300)
    punta(tela, "pointerdown", 300, 300)
    punta(tela, "pointercancel", 300, 300)
    passa(100)
    expect([detto.scelti, disegnatore.render.mock.calls.length]).toEqual([[], n])
  })

  it("trascinare durante un cambio di vista non lo lascia a meta'", () => {
    const cambi = [["dome", "sphere"], ["sphere", "inside"], ["inside", "dome"]] as const // prettier-ignore
    for (const [da, a] of cambi) {
      const arriva = (trascina: boolean) => {
        const { m, tela, detto } = banco(da, stato({ mostra: TUTTO }))
        m.vista(a)
        passa(600)
        if (trascina) {
          punta(tela, "pointerdown", 100, 100)
          punta(tela, "pointermove", 110, 100)
          punta(tela, "pointerup", 110, 100)
        }
        passa(3000)
        const fine = detto.segni
        // once there the hand turns the sky again
        punta(tela, "pointerdown", 100, 100)
        punta(tela, "pointermove", 160, 100)
        punta(tela, "pointerup", 160, 100)
        passa(100)
        expect(detto.segni).not.toEqual(fine)
        return { viste: detto.viste, segni: JSON.stringify(fine) }
      }
      const intero = arriva(false)
      expect(intero.viste).toEqual([])
      expect(arriva(true)).toEqual(intero)
    }
  })

  it("due dita e la rotella avvicinano", () => {
    const { tela, detto } = banco()
    punta(tela, "pointerdown", 100, 100, 1)
    punta(tela, "pointerdown", 200, 100, 2)
    punta(tela, "pointermove", 210, 100, 2)
    punta(tela, "pointermove", 400, 100, 2)
    punta(tela, "pointerup", 400, 100, 2)
    punta(tela, "pointerup", 100, 100, 1)
    passa(1500)
    expect(detto.viste).toEqual(["inside"])
    const e = new WheelEvent("wheel", { deltaY: 40, deltaMode: 1, cancelable: true })
    tela.dispatchEvent(e)
    passa(1500)
    expect(e.defaultPrevented).toBe(true)
    expect(detto.viste).toEqual(["inside", "dome"])
    expect(detto.scelti).toEqual([])
  })
})

describe("la scena", () => {
  const tinta = (t: string) => (t.startsWith("--oggetti-") ? "#ff5ad1" : "#336699")
  const scena = () => creaScena(CARTA, tinta, 1)
  type Cosa = Mesh | LineSegments | Points
  const cose = (s: Scene): Cosa[] => {
    const tutte: Cosa[] = []
    s.traverse((x) => {
      if (x instanceof Mesh || x instanceof LineSegments || x instanceof Points) tutte.push(x)
    })
    return tutte
  }
  const guarda = (c: Camera) => sguardoDi(c, stato().notte, stato().t, Q)

  it("three.js mette le cose dove le scrive la pagina", () => {
    const s = scena()
    for (const vista of ["dome", "sphere", "inside"] as const) {
      const c = partenza(vista, false)
      s.aggiorna(guarda(c), TUTTO, false)
      s.camera.updateMatrixWorld()
      const w = daAltAz({ alt: 35, az: 180 })
      const v = new Vector3(...w).project(s.camera as Camera3)
      expect([((v.x + 1) / 2) * Q.largo, ((1 - v.y) / 2) * Q.alto]).toEqual([
        expect.closeTo(proietta(c, w).x, 1),
        expect.closeTo(proietta(c, w).y, 1),
      ])
    }
  })

  it("il cielo si taglia all'orizzonte sulla cupola, sulla Sfera no; la meta' davanti si apre", () => {
    const s = scena()
    const uniformi = () => {
      const p = cose(s.scena).find((x) => x instanceof Points)
      const u = (p?.material as unknown as { uniforms: Record<string, { value: number }> }).uniforms
      return [u["uTaglio"]?.value, u["uAperta"]?.value]
    }
    s.aggiorna(guarda(partenza("dome", false)), TUTTO, false)
    expect(uniformi()).toEqual([1, 1])
    s.aggiorna(guarda(partenza("sphere", false)), TUTTO, false)
    expect(uniformi()).toEqual([0, 0])
    s.aggiorna(guarda(partenza("inside", false)), TUTTO, false)
    expect(uniformi()).toEqual([1, 0])
  })

  it("cio' che si spegne si spegne; le ore attenuano il resto", () => {
    const s = scena()
    const forza = () =>
      cose(s.scena).flatMap((x) => {
        const u = (x.material as unknown as { uniforms?: Record<string, { value: number }> })
          .uniforms
        return u?.["uOp"] ? [u["uOp"].value] : []
      })
    const c = partenza("dome", false)
    s.aggiorna(guarda(c), NIENTE, false)
    const spente = forza().filter((x) => x > 0).length
    s.aggiorna(guarda(c), TUTTO, false)
    expect(forza().filter((x) => x > 0).length).toBeGreaterThan(spente + 2)
    s.conCalore(new Uint8Array(4 * 2) as Uint8Array<ArrayBuffer>, { largo: 2, alto: 1 })
    s.aggiorna(guarda(c), TUTTO, true)
    expect(forza()).toContain(0.82)
    expect(forza()).toContain(0.24)
  })

  it("gli oggetti hanno il colore del loro gruppo, come lo scrive il foglio", () => {
    const s = scena()
    s.conOggetti([oggetto("a", 0, 0, 30), oggetto("b", 90, 0)])
    const p = cose(s.scena).find((x) => x.geometry.getAttribute("aLato"))
    const g = p?.geometry
    expect([...(g?.getAttribute("aLato").array ?? [])]).toEqual([30, 0])
    const [r, v, b] = [...(g?.getAttribute("aCol").array ?? [])]
    expect(`#${new Color().setRGB(r ?? 0, v ?? 0, b ?? 0, "srgb").getHexString()}`).toBe("#ff5ad1")
  })

  it("i bordi del sito: il muro si apre dove il cielo e' libero", () => {
    const basso = (az: number) => (az < 90 ? 20 : 0)
    const alto = (az: number) => (az < 90 ? 60 : null)
    expect(filoDelBordo(alto)).toHaveLength(1)
    expect(filoDelBordo(basso)).toHaveLength(1)
    expect(filoDelBordo(() => null)).toEqual([])
    const m = muro(alto, () => 89.9)
    // sixty steps of a degree and a half, two triangles between each two
    expect(m.getAttribute("position").count).toBe(120)
    expect(m.getIndex()?.count).toBe(59 * 6)
    expect(
      muro(
        () => null,
        () => 0,
      ).getAttribute("position").count,
    ).toBe(0)
    const s = scena()
    s.conBordi(
      Array.from({ length: 360 }, () => 25),
      null,
      40,
    )
    const quote = cose(s.scena).flatMap((x) => {
      const y = x.geometry.getAttribute("position")
      return y ? [Math.max(...Array.from({ length: y.count }, (_, i) => y.getY(i)))] : []
    })
    expect(quote.some((q) => Math.abs(q - 0.994 * Math.sin((25 * Math.PI) / 180)) < 1e-4)).toBe(
      true,
    )
    expect(quote.some((q) => Math.abs(q - 0.998 * Math.sin((40 * Math.PI) / 180)) < 1e-4)).toBe(
      true,
    )
  })

  it("la sfera dipinta corre come l'immagine: ascensione retta da sinistra, sud in basso", () => {
    const g = sferaDelCielo(1, 4, 2)
    const p = g.getAttribute("position")
    const uv = g.getAttribute("uv")
    // the vertex a quarter of the way along the middle row: 6 h, on the equator
    expect([uv.getX(6), uv.getY(6)]).toEqual([0.25, 0.5])
    expect([p.getX(6), p.getY(6), p.getZ(6)].map((x) => Math.round(x * 1e6) / 1e6)).toEqual([
      0, 1, 0,
    ])
    expect(p.getZ(0)).toBeCloseTo(-1)
  })

  it("le stelle: azzurre, bianche, arancio; una non misurata e' bianca", () => {
    const [blu, sole, rossa, ignota] = [-0.3, 0.65, 1.8, null].map(coloreDellaStella)
    expect(blu?.[2]).toBeGreaterThan(blu?.[0] ?? 1)
    expect(rossa?.[0]).toBeGreaterThan((rossa?.[2] ?? 1) * 1.5)
    expect(Math.min(...(sole ?? [0]))).toBeGreaterThan(0.8)
    expect(Math.min(...(ignota ?? [0]))).toBeGreaterThan(0.9)
  })
})

/** Dove la pagina scrive un posto: il conto di `vista`, non quello di three.js. */
function proietta(c: Camera, w: readonly [number, number, number]) {
  const p = proiezione(occhioDi(c, Q), Q)(w)
  if (!p) throw new Error("dietro l'occhio")
  return p
}
