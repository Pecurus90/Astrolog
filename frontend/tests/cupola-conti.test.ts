/**
 * Le costellazioni stanno dove stanno davvero, da nord e da sud (Marco, 28/12/2026): il cielo della
 * cupola contro Skyfield, il verso di cio' che si vede a schermo in ogni vista, le mosse della vista.
 */
import { describe, expect, it } from "vitest"

import {
  altAzDi,
  bordoA,
  contrario,
  daAltAz,
  direzione,
  dopo,
  gira,
  giroFra,
  notteDa,
  postoDi,
  svolta,
} from "../src/cupola/conti"
import {
  type Camera,
  giriDi,
  ingrandita,
  inquadrato,
  lungoIlTratto,
  nelMondo,
  occhioDi,
  partenza,
  proiezione,
  trascinata,
  versoLaVista,
  vistaDi,
  volo,
  voltata,
} from "../src/cupola/vista"
import { CARTA, istante, notte, NOTTI } from "./cupola-banco"

const LUOGHI = ["nord", "sud"] as const
const Q = { largo: 1300, alto: 700, sposta: 0 }

/** Dove cade a schermo un posto del cielo. */
function aSchermo(dove: "nord" | "sud", c: Camera, ra: number, dec: number) {
  const giri = giriDi(c, notte(dove), istante(dove))
  const p = proiezione(occhioDi(c, Q), Q)(nelMondo(giri, ra, dec))
  if (!p) throw new Error("dietro l'occhio")
  return p
}

describe("il cielo contro Skyfield", () => {
  it.each(LUOGHI)(
    "da %s le stelle e la Luna stanno dove dice Skyfield, a meta' fra due campioni",
    (dove) => {
      const n = notte(dove)
      const { stelle, luna } = NOTTI[dove]
      for (const s of Object.values(stelle)) {
        const p = n.altAz(s.ra, s.dec, istante(dove))
        expect(p.alt).toBeCloseTo(s.alt, 1)
        expect(Math.abs(svolta(p.az, s.az)) * Math.cos((s.alt * Math.PI) / 180)).toBeLessThan(0.02)
      }
      const l = n.corpo("moon", istante(dove))
      const p = l && n.altAz(l.ra, l.dec, istante(dove))
      expect(p?.alt).toBeCloseTo(luna.alt, 1)
      expect(p?.az).toBeCloseTo(luna.az, 1)
    },
  )

  it("Asiago e' a nord, Santiago a sud: il polo che si vede sta in alto sulla Sfera", () => {
    expect([notte("nord").sud, notte("sud").sud]).toEqual([false, true])
    expect(gira(notte("nord").fermo, [0, 0, 1])[1]).toBeCloseTo(1)
    expect(gira(notte("sud").fermo, [0, 0, -1])[1]).toBeCloseTo(1)
  })
})

describe("il verso delle figure", () => {
  // the cross product of two sides of a figure: its sign turns over in a mirror
  const verso = (a: { x: number; y: number }, b: typeof a, c: typeof a) =>
    Math.sign((b.x - a.x) * (c.y - a.y) - (b.y - a.y) * (c.x - a.x))
  const ORIONE = { bet: [88.79, 7.41], rig: [78.63, -8.2], sai: [86.94, -9.67] } as const
  // north up and east left, as in every star chart: Betelgeuse top left, Saiph under it, Rigel
  // right of Saiph. Anticlockwise, from any place on Earth; on a screen, y down, it is negative
  const giroDiOrione = (dove: "nord" | "sud", c: Camera) => {
    const [b, s, r] = [ORIONE.bet, ORIONE.sai, ORIONE.rig].map(([ra, dec]) =>
      aSchermo(dove, c, ra, dec),
    )
    return verso(b!, s!, r!)
  }
  it.each(LUOGHI)("Orione da %s non e' allo specchio, da dentro e nella Cupola", (dove) => {
    const { az, alt } = notte(dove).altAz(83.8, -1, istante(dove))
    const base = partenza("dome", dove === "sud")
    const dentro = { ...base, dentro: 1, az, alt, campo: 60 }
    const fuori = { ...base, ...voltata(base, daAltAz({ alt, az })).a }
    expect([dentro, fuori].map((c) => giroDiOrione(dove, c))).toEqual([-1, -1])
  })

  it.each(LUOGHI)("sulla Sfera, da %s, e' come su un globo celeste", (dove) => {
    const base = partenza("sphere", dove === "sud")
    const w = nelMondo(giriDi(base, notte(dove), istante(dove)), 83.8, -1)
    const vicino = { ...base, ...voltata(base, w).a }
    // the near side is seen from outside; through the glass, the far one as from the ground
    expect(giroDiOrione(dove, vicino)).toBe(1)
    expect(giroDiOrione(dove, { ...vicino, daAz: vicino.daAz + 180 })).toBe(-1)
  })

  it("da nord Betelgeuse sta sopra Rigel, da sud sotto", () => {
    for (const dove of LUOGHI) {
      const { az, alt } = notte(dove).altAz(83.8, -1, istante(dove))
      const c = { ...partenza("inside", dove === "sud"), az, alt, campo: 60 }
      const sopra = aSchermo(dove, c, ...ORIONE.bet).y < aSchermo(dove, c, ...ORIONE.rig).y
      expect(sopra).toBe(dove === "nord")
    }
  })

  it("si parte guardando dove passano i pianeti: a sud da nord, a nord da sud", () => {
    for (const dove of LUOGHI) {
      const c = partenza("dome", dove === "sud")
      const occhio = occhioDi(c, Q)
      const p = proiezione(occhio, Q)
      const [est, ovest] = [p([1, 0, 0]), p([-1, 0, 0])]
      expect(est!.x < ovest!.x).toBe(dove === "nord")
      // the open half is the one behind who looks
      expect(Math.sign(occhio.davanti[2])).toBe(dove === "nord" ? -1 : 1)
    }
  })

  it("la carta porta le figure dell'IAU con le loro stelle: l'Orsa, Orione, la Croce del Sud", () => {
    const vertici = (sigla: string) =>
      new Set(
        CARTA.constellations
          .find((f) => f.code === sigla)
          ?.lines.flat()
          .map(String),
      )
    const stella = (nome: string) => {
      const i = CARTA.stars.names.find((s) => s.name === nome)?.star ?? -1
      return String([CARTA.stars.ra_deg[i], CARTA.stars.dec_deg[i]])
    }
    const di = {
      UMa: ["Dubhe", "Merak", "Phecda", "Megrez", "Alioth", "Mizar", "Alkaid"],
      Ori: ["Betelgeuse", "Rigel", "Bellatrix", "Saiph", "Alnitak", "Alnilam", "Mintaka"],
      Cru: ["Acrux", "Mimosa", "Gacrux", "Imai"],
    }
    for (const [sigla, nomi] of Object.entries(di))
      for (const nome of nomi)
        expect([nome, vertici(sigla).has(stella(nome))]).toEqual([nome, true])
  })
})

describe("la notte", () => {
  it("non ancora scritta, o senza sito, non c'e'", () => {
    expect(notteDa(undefined)).toBeNull()
    expect(notteDa({ ...NOTTI.nord.notte, times: [], turns: [] })).toBeNull()
  })

  it("prima e dopo la notte resta ai suoi capi", () => {
    const n = notte("nord")
    expect(n.giro(n.da - 1e7)).toEqual(n.giro(n.da))
    expect(n.giro(n.a + 1e7)[3]).toBeCloseTo(n.giro(n.a)[3])
  })

  it("un corpo che passa le 24 ore non torna indietro; uno che non c'e' tace", () => {
    const corpi = [{ key: "moon" as const, ra_deg: [359, 1], dec_deg: [0, 2] }]
    const { times, turns } = NOTTI.nord.notte
    const n = notte("nord", { times: times.slice(0, 2), turns: turns.slice(0, 2), bodies: corpi })
    const meta = n.corpo("moon", (n.da + n.a) / 2)
    expect(svolta(0, meta?.ra ?? 90)).toBeCloseTo(0)
    expect(meta?.dec).toBeCloseTo(1)
    expect(n.corpo("mars", n.da)).toBeNull()
  })

  it("il giudizio: sotto, dietro i bordi del sito, basso, alto", () => {
    const n = notte("nord", {
      from_deg: Array.from({ length: 360 }, () => 20),
      to_deg: Array.from({ length: 360 }, (_, az) => (az < 180 ? 60 : null)),
    })
    const di = (alt: number, az = 90) => n.giudizio({ alt, az }, 30)
    expect([di(-1), di(10), di(25), di(45), di(70), di(70, 270)]).toEqual([
      "sotto", "coperto", "basso", "alto", "coperto", "alto",
    ]) // prettier-ignore
    expect(notte("nord").giudizio({ alt: 5, az: 0 }, 30)).toBe("basso")
  })

  it("il bordo fra due gradi sta in mezzo; col cielo libero non c'e'", () => {
    const bordo = Array.from({ length: 360 }, (_, i) => (i === 10 ? null : i))
    expect(bordoA(bordo, 20.5)).toBe(20.5)
    expect(bordoA(bordo, 359.5)).toBe(179.5)
    expect(bordoA(bordo, 9.5)).toBeNull()
    expect(bordoA(null, 3)).toBeNull()
    expect(bordoA([], 3)).toBeNull()
  })
})

describe("le formule", () => {
  it("un posto va e torna", () => {
    const p = postoDi(direzione(300, -40))
    expect([p.ra, p.dec]).toEqual([expect.closeTo(300), expect.closeTo(-40)])
    const a = altAzDi(daAltAz({ alt: 35, az: 250 }))
    expect([a.alt, a.az]).toEqual([expect.closeTo(35), expect.closeTo(250)])
  })

  it("un giro e il suo contrario si annullano; fra due uguali resta quello", () => {
    const q = notte("nord").giro(istante("nord"))
    const v = gira(dopo(contrario(q), q), [1, 2, 3])
    expect(v.map((x) => Math.round(x * 1e6) / 1e6)).toEqual([1, 2, 3])
    expect(giroFra(q, q, 0.3)[0]).toBeCloseTo(q[0])
    // q and -q are the same turn: no long way round
    const meno = q.map((x) => -x) as unknown as typeof q
    expect(Math.abs(giroFra(q, meno, 0.5)[3])).toBeCloseTo(Math.abs(q[3]))
  })
})

describe("la vista", () => {
  const fuori = partenza("dome", false)

  it("ogni vista ci arriva, e ci resta", () => {
    for (const v of ["dome", "sphere", "inside"] as const) {
      expect(vistaDi(partenza(v, false))).toBe(v)
      for (const da of ["dome", "sphere", "inside"] as const) {
        const c = partenza(da, false)
        expect(vistaDi({ ...c, ...versoLaVista(c, v) })).toBe(v)
      }
    }
  })

  it("entrando si guarda dalla parte che si vedeva, uscendo pure", () => {
    const dentro = { ...fuori, daAz: 90, ...versoLaVista({ ...fuori, daAz: 90 }, "inside") }
    expect(dentro.az).toBe(270)
    expect({ ...dentro, ...versoLaVista(dentro, "dome") }.daAz).toBe(90)
  })

  it("trascinando il cielo segue la mano", () => {
    const c = { ...fuori, daAz: 0 }
    expect(trascinata(c, 100, 0, 700).daAz).toBeCloseTo(332)
    expect(trascinata(c, 0, 1000, 700).daAlt).toBe(48)
    expect(trascinata({ ...c, sfera: 1 }, 0, 1000, 700).daAlt).toBe(88)
    const dentro = { ...c, dentro: 1, az: 180, alt: 30, campo: 70 }
    const t = trascinata(dentro, 100, -500, 700)
    expect([t.az, t.alt]).toEqual([expect.closeTo(169), -8])
    expect(trascinata({ ...dentro, sfera: 1 }, 0, -5000, 700).alt).toBe(-89)
  })

  it("avvicinandosi si entra, allontanandosi si esce", () => {
    expect(ingrandita({ ...fuori, lontano: 1.75 }, 0.9)).toBe("inside")
    expect(ingrandita(fuori, 1.1)).toMatchObject({ lontano: expect.closeTo(2.97) })
    expect(ingrandita(fuori, 100)).toMatchObject({ lontano: 6 })
    const dentro = { ...fuori, dentro: 1, campo: 95 }
    expect(ingrandita(dentro, 1.1)).toBe("dome")
    expect(ingrandita({ ...dentro, sfera: 1 }, 1.1)).toBe("sphere")
    expect(ingrandita(dentro, 0.001)).toMatchObject({ campo: 0.25 })
  })

  it("l'oggetto scelto finisce davanti: in fondo alla cupola, sul lato vicino della sfera", () => {
    const w = daAltAz({ alt: 40, az: 100 })
    const cupola = { ...fuori, ...voltata(fuori, w).a }
    expect(aperto(cupola, w)).toBeLessThan(0)
    const palla = { ...fuori, sfera: 1 }
    expect({ ...palla, ...voltata(palla, w).a }.daAz).toBeCloseTo(100)
    const dentro = { ...fuori, dentro: 1 }
    expect(voltata(dentro, w).a).toEqual({ az: expect.closeTo(100), alt: expect.closeTo(40) })
  })

  // over 0: on the half of the dome left open
  const aperto = (c: Camera, w: readonly [number, number, number]) => {
    const { davanti } = occhioDi(c, Q)
    return davanti[0] * w[0] + davanti[2] * w[2]
  }

  it.each(["dome", "inside", "sphere"] as const)(
    "il volo dalla vista %s finisce sull'oggetto, col suo campo",
    (v) => {
      const w = daAltAz({ alt: 40, az: 100 })
      const c = partenza(v, false)
      const arrivo = volo(c, w, 3).reduce((q, t) => lungoIlTratto(q, t, 1), c)
      expect(vistaDi(arrivo)).toBe("inside")
      expect(arrivo.campo).toBeCloseTo(3)
      const p = proiezione(occhioDi(arrivo, Q), Q)(w)
      expect([p?.x, p?.y]).toEqual([expect.closeTo(650, 0), expect.closeTo(350, 0)])
    },
  )

  it("il cammino prende la via corta, parte da dove si e' e arriva dove deve", () => {
    const c = { ...fuori, daAz: 350 }
    const t = { a: { daAz: 10, lontano: 5 }, ms: 1000 }
    expect(lungoIlTratto(c, t, 0)).toEqual(c)
    expect(svolta(0, lungoIlTratto(c, t, 0.5).daAz)).toBeCloseTo(0)
    expect(lungoIlTratto(c, t, 1)).toMatchObject({ daAz: 10, lontano: expect.closeTo(5) })
    // the flight brakes: past the middle at half time
    expect(lungoIlTratto(c, { ...t, frena: true }, 0.5).daAz).toBeCloseTo(7.5)
  })

  it("dice quale pezzo di cielo si vede: tutto da fuori, uno solo da vicino", () => {
    const n = notte("nord")
    const giri = giriDi(fuori, n, istante("nord"))
    expect(inquadrato(fuori, giri, Q).raggio).toBe(180)
    const { alt, az } = n.altAz(83.8, -5.4, istante("nord"))
    const vicino = inquadrato({ ...fuori, dentro: 1, alt, az, campo: 7 }, giri, Q)
    expect(vicino).toEqual({
      ra: expect.closeTo(83.8, 1),
      dec: expect.closeTo(-5.4, 1),
      gradiPerPx: 0.01,
      raggio: expect.closeTo(7.38, 1),
    })
  })

  it("la lista a destra sposta il disegno, non lo taglia; un cielo stretto si allontana", () => {
    const p = proiezione(occhioDi(fuori, Q), { ...Q, sposta: 200 })([0, 0.3, 0])
    expect(p?.x).toBeCloseTo(450)
    const larga = Math.hypot(...occhioDi(fuori, Q).posto)
    expect(Math.hypot(...occhioDi(fuori, { ...Q, largo: 400 }).posto)).toBeGreaterThan(larga * 1.2)
  })
})
