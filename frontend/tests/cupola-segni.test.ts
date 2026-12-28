/**
 * Cosa si scrive sopra la cupola e dove: chi ha il posto, chi si nasconde dietro l'orizzonte e i
 * bordi del sito, il percorso della notte, cosa sceglie un tocco. E i colori delle ore.
 */
import { describe, expect, it } from "vitest"

import { calore, caloreCss, mappaDelCalore } from "../src/cupola/calore"
import { altAzDi } from "../src/cupola/conti"
import { type Dati, type Segno, segniDelCielo } from "../src/cupola/segni"
import {
  type Camera,
  lungoIlTratto,
  nelMondo,
  partenza,
  sguardoDi,
  volo,
  voltata,
} from "../src/cupola/vista"
import { percorsoDi } from "../src/CupolaOra"
import { dati, istante, NIENTE, notte, NOTTI, oggetto, ripreso, TUTTO } from "./cupola-banco"

const Q = { largo: 1300, alto: 700, sposta: 0 }
type Riga = Dati["numeri"][number]
const riga = (key: string, ra: number, dec: number, misura: number | null = null): Riga => ({
  key,
  nome: key.toUpperCase(),
  ra,
  dec,
  misura,
})
// high in the south-east from Asiago at the bench's hour, 21:45
const BETELGEUSE = riga("bet", 88.79, 7.41)
const M42 = riga("m-42", 83.82, -5.39, 90)

/** La camera voltata verso un posto, da una vista. */
function verso(d: Dati, r: Riga, vista: "dome" | "sphere" | "inside" = "dome"): Camera {
  const c = partenza(vista, false)
  const w = nelMondo(sguardoDi(c, d.notte, d.t, Q).giri, r.ra, r.dec)
  return lungoIlTratto(c, voltata(c, w), 1)
}
const scrivi = (d: Dati, c: Camera) => segniDelCielo(d, sguardoDi(c, d.notte, d.t, Q))
const di = <T extends Segno["tipo"]>(segni: readonly Segno[], tipo: T) =>
  segni.filter((s): s is Extract<Segno, { tipo: T }> => s.tipo === tipo)

describe("i numeri della lista", () => {
  it("il numero e la sigla; chi coprirebbe un altro resta un puntino, chi e' sotto non c'e'", () => {
    const acrux = riga("acrux", 186.65, -63.1)
    const vicino = riga("vicino", 88.9, 7.5)
    const numeri = [BETELGEUSE, vicino, acrux]
    const d = dati("nord", { numeri, mostra: { ...NIENTE, numbers: true } })
    const { segni } = scrivi(d, verso(d, BETELGEUSE))
    expect(di(segni, "numero").map((s) => [s.numero, s.sigla, s.scegli])).toEqual([
      [1, "BET", "bet"],
    ])
    expect(di(segni, "puntino").map((s) => s.scegli)).toEqual(["vicino"])
  })

  it("spenti non ci sono, e un tocco non li trova", () => {
    const d = dati("nord", { numeri: [BETELGEUSE] })
    const { segni, sotto } = scrivi(d, verso(d, BETELGEUSE))
    expect(segni.filter((s) => s.scegli)).toEqual([])
    expect(sotto(650, 300)).toBeNull()
  })

  it("la meta' aperta della cupola non li mostra, la Sfera si'", () => {
    const d = dati("nord", { numeri: [BETELGEUSE], mostra: { ...NIENTE, numbers: true } })
    const c = verso(d, BETELGEUSE)
    const girata = { ...c, daAz: c.daAz + 180 }
    expect(di(scrivi(d, girata).segni, "numero")).toEqual([])
    const palla = scrivi(d, verso(d, BETELGEUSE, "sphere")).segni
    expect(di(palla, "numero")[0]?.opacita).toBe(1)
    const dietro = verso(d, BETELGEUSE, "sphere")
    const lontano = scrivi(d, { ...dietro, daAz: dietro.daAz + 180 }).segni
    expect(di(lontano, "numero")[0]?.opacita).toBe(0.5)
  })
})

describe("cosa nasconde il cielo", () => {
  const numeri = [BETELGEUSE]
  const mostra = { ...NIENTE, numbers: true }

  it("da dentro i bordi del sito, come gli alberi; l'oggetto scelto si vede lo stesso", () => {
    const alto = notte("nord", { from_deg: Array.from({ length: 360 }, () => 60) })
    const d = dati("nord", { notte: alto, numeri, mostra })
    const dentro = verso(d, BETELGEUSE, "inside")
    expect(di(scrivi(d, dentro).segni, "numero")).toEqual([])
    // from outside the edges are not a wall
    expect(di(scrivi(d, verso(d, BETELGEUSE)).segni, "numero")).toHaveLength(1)
    const scelto = scrivi({ ...d, scelto: BETELGEUSE }, dentro).segni
    expect(di(scelto, "scelto")).toHaveLength(1)
  })

  it("l'anello dello scelto e' largo come l'oggetto, mai meno di 18 px", () => {
    const d = dati("nord", { scelto: BETELGEUSE })
    expect(di(scrivi(d, verso(d, BETELGEUSE)).segni, "scelto")[0]?.raggio).toBe(18)
    const grande = { ...d, scelto: { ...M42, misura: 600 } }
    const c = { ...verso(grande, M42, "inside"), campo: 40 }
    // 5 degrees of radius over 40 on 700 px, a quarter more
    expect(di(scrivi(grande, c).segni, "scelto")[0]?.raggio).toBeCloseTo(104, -1)
  })
})

describe("il percorso della notte", () => {
  const n = notte("nord")
  const ORA = 3_600_000
  const arco = { da: istante("nord") - 5 * ORA, a: istante("nord") + 7 * ORA }

  it("passa dove l'oggetto passa, con le ore del sito", () => {
    const passi = percorsoDi(BETELGEUSE, n, arco, "Europe/Rome")
    const alle = passi.find((p) => p.t === istante("nord"))
    expect(alle?.alt).toBeCloseTo(NOTTI.nord.stelle["Betelgeuse"]?.alt ?? 0, 0)
    expect(passi.filter((p) => p.ora).map((p) => p.ora)).toEqual([
      "18", "19", "20", "21", "22", "23", "00", "01", "02", "03", "04", "05",
    ]) // prettier-ignore
    // a zone off by half an hour has its own whole hours
    const india = percorsoDi(BETELGEUSE, n, arco, "Asia/Kolkata").filter((p) => p.ora)
    expect(new Date(india[0]?.t ?? 0).getUTCMinutes()).toBe(30)
  })

  it("intero nel cielo libero, tratteggiato dietro i bordi, sottile davanti; le ore non si coprono", () => {
    const bordo = notte("nord", {
      from_deg: Array.from({ length: 360 }, (_, a) => (a < 120 ? 40 : 0)),
    })
    const percorso = percorsoDi(BETELGEUSE, bordo, arco, "Europe/Rome")
    const d = dati("nord", { notte: bordo, scelto: BETELGEUSE, percorso })
    const { segni } = scrivi(d, verso(d, BETELGEUSE))
    const p = di(segni, "percorso")[0]
    for (const q of ["libero", "coperto", "davanti"] as const)
      expect([q, (p?.tratti[q] ?? "").startsWith("M")]).toEqual([q, true])
    expect(p?.tratti.libero).not.toMatch(/NaN/)
    const ore = di(segni, "nome").filter((s) => s.di === "ora")
    expect(ore.length).toBeGreaterThan(3)
    expect(p?.ore.length).toBeGreaterThanOrEqual(ore.length)
    expect(new Set(ore.map((o) => o.chiave)).size).toBe(ore.length)
  })

  it("sotto l'orizzonte la linea si spezza; sulla Sfera gira intera", () => {
    const percorso = percorsoDi(BETELGEUSE, n, { da: n.da, a: n.a }, "Europe/Rome")
    const d = dati("nord", { scelto: BETELGEUSE, percorso })
    const pezzi = (c: Camera) =>
      Object.values(di(scrivi(d, c).segni, "percorso")[0]?.tratti ?? {})
        .join("")
        .split("M").length
    expect(pezzi(verso(d, BETELGEUSE, "sphere"))).toBeGreaterThan(pezzi(verso(d, BETELGEUSE)) * 1.5)
  })

  it("senza oggetto non c'e'", () => {
    const d = dati("nord")
    expect(di(scrivi(d, partenza("dome", false)).segni, "percorso")).toEqual([])
  })
})

describe("i nomi del cielo", () => {
  it("tutto acceso: Luna e pianeti, direzioni, figure, eclittica, stelle, oggetti, altezza minima", () => {
    const d = dati("nord", { mostra: TUTTO, oggetti: [oggetto("m-42", 83.82, -5.39, 90)] })
    const { segni } = scrivi(d, verso(d, BETELGEUSE))
    expect(di(segni, "corpo").map((s) => s.corpo)).toContain("uranus")
    expect(di(segni, "cardinale").map((s) => s.verso)).toEqual(expect.arrayContaining(["s", "e"]))
    expect(di(segni, "costellazione").map((s) => s.sigla)).toContain("Ori")
    const eclittica = { ...d, mostra: { ...NIENTE, ecliptic: true } }
    expect(di(scrivi(eclittica, verso(d, BETELGEUSE)).segni, "eclittica").length).toBeGreaterThan(0)
    const nomi = di(segni, "nome")
    expect(nomi.filter((s) => s.di === "stella").map((s) => s.testo)).toContain("Rigel")
    expect(nomi.find((s) => s.di === "oggetto")).toMatchObject({ testo: "M-42", scegli: "m-42" })
    expect(nomi.filter((s) => s.di === "minima").map((s) => s.testo)).toContain("30°")
    expect(di(segni, "qui")).toHaveLength(1)
  })

  it("spento tutto restano le direzioni e il sito", () => {
    const { segni } = scrivi(dati("nord"), partenza("dome", false))
    expect(new Set(segni.map((s) => s.tipo))).toEqual(new Set(["cardinale", "qui"]))
  })

  it("da fuori solo le stelle piu' luminose; da dentro di piu', e tutte da vicino", () => {
    const d = dati("nord", { mostra: { ...NIENTE, names: true } })
    const quante = (c: Camera) => di(scrivi(d, c).segni, "nome").length
    const dentro = verso(d, BETELGEUSE, "inside")
    const fuori = di(scrivi(d, verso(d, BETELGEUSE)).segni, "nome").map((s) => s.testo)
    expect(fuori).not.toContain("Saiph")
    expect(quante({ ...dentro, campo: 50 })).toBeGreaterThan(5)
    // Meissa, magnitude 3.4: named only from closer
    const nomi = (campo: number) =>
      di(scrivi(d, { ...dentro, campo }).segni, "nome").map((s) => s.testo)
    expect(nomi(70)).not.toContain("Meissa")
    expect(nomi(25)).toContain("Meissa")
  })

  it("due nomi non si coprono mai", () => {
    const d = dati("nord", { mostra: { ...NIENTE, constellations: true } })
    const figure = di(scrivi(d, verso(d, BETELGEUSE, "inside")).segni, "costellazione")
    for (const a of figure)
      for (const b of figure)
        if (a !== b) expect(Math.abs(a.x - b.x) > 20 || Math.abs(a.y - b.y) >= 13).toBe(true)
  })

  it("sulla Sfera non c'e' l'altezza minima ne' il sito", () => {
    const d = dati("nord", { mostra: TUTTO })
    const { segni } = scrivi(d, partenza("sphere", false))
    expect(di(segni, "nome").filter((s) => s.di === "minima")).toEqual([])
    expect(di(segni, "qui")).toEqual([])
  })
})

describe("le mie riprese", () => {
  const riprese = [ripreso("m-42", 83.82, -5.39, 16), ripreso("m-35", 92.3, 24.3, 4)]

  it("un anello largo quanto le ore, e le ore sotto; il nome non si ripete", () => {
    const d = dati("nord", {
      riprese,
      oggetti: [oggetto("m-42", 83.82, -5.39, 90), oggetto("m-78", 86.7, 0.1)],
      mostra: { ...NIENTE, names: true },
    })
    const { segni } = scrivi(d, verso(d, M42))
    expect(di(segni, "anello").map((s) => [s.scegli, s.quota, s.misura])).toEqual([
      ["m-42", 1, 32],
      ["m-35", 0.25, 24],
    ])
    expect(di(segni, "ore").map((s) => s.riga.key)).toEqual(["m-42", "m-35"])
    const oggetti = di(segni, "nome").filter((s) => s.di === "oggetto")
    expect(oggetti.map((s) => s.scegli)).not.toContain("m-42")
  })

  it("i numeri lasciano la sigla alle ore", () => {
    const d = dati("nord", { riprese, numeri: [M42], mostra: { ...NIENTE, numbers: true } })
    expect(di(scrivi(d, verso(d, M42)).segni, "numero")[0]?.sigla).toBeNull()
  })

  it("il colore va dal viola al giallo chiaro", () => {
    expect(calore(0)).toEqual([58, 36, 128])
    expect(calore(0.3)).toEqual([140, 47, 132])
    expect(calore(0.9)).toEqual([255, 205, 134])
    expect(calore(5)).toEqual([255, 241, 194])
    expect(caloreCss(1)).toBe("rgb(255,241,194)")
  })

  it("la mappa e' accesa dove si e' ripreso e trasparente altrove, dal sud in alto", () => {
    const [largo, alto] = [72, 36]
    const m = mappaDelCalore([ripreso("a", 90, 30, 10), ripreso("muto", 200, 0, 0)], largo, alto)
    const alfa = (ra: number, dec: number) =>
      m[(Math.floor(((dec + 90) / 180) * alto) * largo + Math.floor((ra / 360) * largo)) * 4 + 3]
    expect(alfa(90, 30)).toBeGreaterThan(200)
    expect(alfa(90, -30)).toBe(0)
    expect(alfa(200, 0)).toBe(0)
    expect(mappaDelCalore([], 4, 2).every((x, i) => i % 4 < 3 || x === 0)).toBe(true)
  })
})

describe("il tocco", () => {
  const oggetti = [oggetto("grande", 83.82, -5.39, 600), oggetto("piccolo", 85, -2, 10)]
  const d = dati("nord", { oggetti })
  const c = { ...verso(d, M42, "inside"), campo: 30 }
  const { sotto } = scrivi(d, c)

  it("prende il piu' vicino, poi la regione che lo contiene, o niente", () => {
    expect(sotto(652, 352)).toBe("grande")
    // three degrees away: inside the region, far from its centre
    expect(sotto(580, 350)).toBe("grande")
    expect(sotto(1200, 40)).toBeNull()
  })

  it("il centro di uno piccolo vince sulla regione che lo copre", () => {
    const conNome = scrivi({ ...d, mostra: { ...NIENTE, names: true } }, c).segni
    const p = conNome.find((s) => s.scegli === "piccolo")
    expect(p && sotto(p.x, p.y)).toBe("piccolo")
  })

  it("trova anche i numeri e le mie riprese", () => {
    const con = { ...d, oggetti: [], numeri: [M42], mostra: { ...NIENTE, numbers: true } }
    expect(scrivi(con, c).sotto(650, 350)).toBe("m-42")
    const mie = { ...d, oggetti: [], riprese: [ripreso("m-42", 83.82, -5.39, 3)] }
    expect(scrivi(mie, c).sotto(650, 350)).toBe("m-42")
  })
})

it("il volo arriva sull'oggetto anche da sud, dove sta davvero", () => {
  const d = dati("sud", { scelto: M42 })
  const c = partenza("dome", true)
  const w = nelMondo(sguardoDi(c, d.notte, d.t, Q).giri, M42.ra, M42.dec)
  const arrivo = volo(c, w, 5).reduce((q, t) => lungoIlTratto(q, t, 1), c)
  const s = di(scrivi(d, arrivo).segni, "scelto")[0]
  expect([s?.x, s?.y]).toEqual([650, 350])
  const vero = d.notte.altAz(M42.ra, M42.dec, d.t)
  expect(altAzDi(w).alt).toBeCloseTo(vero.alt)
  expect(arrivo.az).toBeCloseTo(vero.az)
})
