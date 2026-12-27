import type { GruppoDelCielo, OggettoSulCielo } from "./api/cielo"
import type { Scarto, Segno } from "./cielo/messaggi"
import { t } from "./i18n"
import type { Disposizione } from "./PlannerInquadraSchema"

// px of a dot, and the least half axis an ellipse is drawn with
const PUNTO = 3
// px of a letter of a label and of its line, for the room it takes
const LETTERA = 7.5
// px of a label's line
const RIGA = 15
// px between a shape and its label
const SOPRA = 5
// px at the sky's bottom without labels: the ruler, and the credit beside it or over it
const FONDO = { largo: 90, stretto: 150 }

/** Whether the sky's box has no room for the credit beside the ruler, and for one row of commands. */
export const eStretto = (box: { w: number }) => box.w < 960

/** An object as the page draws it, px of the sky's box. */
export interface Disegnato {
  key: string
  gruppo: GruppoDelCielo
  x: number
  y: number
  /** Half axes, `a` along `giro` degrees from the screen's right; null: a dot. */
  forma: { a: number; b: number; giro: number } | null
  /** Its label and the middle of its line; null: no room, or its centre is out. */
  sigla: { testo: string; x: number; y: number } | null
  /** Not good tonight: drawn faint when the page asks for the good ones. */
  tenue: boolean
}

// The ellipse on the screen: the scale at its place, North turned by its angle toward East.
function forma(o: OggettoSulCielo, s: Segno): Disegnato["forma"] {
  if (o.size_major_arcmin === null) return null
  const scala = Math.hypot(s.nord.x, s.nord.y) / 120
  const a = o.size_major_arcmin * scala
  if (a < PUNTO) return null
  const tonda = o.size_minor_arcmin === null || o.angle_deg === null
  const b = tonda ? a : Math.max(1, (o.size_minor_arcmin ?? 0) * scala)
  // East is on the left of North: toward East an angle goes against the screen's
  const nord = (Math.atan2(s.nord.y, s.nord.x) * 180) / Math.PI
  return { a, b, giro: tonda ? 0 : nord - (o.angle_deg ?? 0) }
}

// How far a shape goes above its centre.
function altezza(f: Disegnato["forma"]): number {
  if (!f) return PUNTO
  const g = (f.giro * Math.PI) / 180
  return Math.hypot(f.a * Math.sin(g), f.b * Math.cos(g))
}

/** What a label says: with "Adatti al mio setup", the panels a large object takes. */
function testo(o: OggettoSulCielo, conPannelli: boolean): string {
  const m = o.mosaic
  if (!conPannelli || !m || m.cols * m.rows === 1) return o.label
  return `${o.label} \u{00b7} ${t("planner.frame.mosaic.grid", { c: m.cols, r: m.rows })}`
}

// Half the px a label takes along its line.
const mezza = (parole: string) => (parole.length * LETTERA) / 2

// Whether a shape `r` px wide around x, y touches the box.
const entra = (x: number, y: number, r: number, box: { w: number; h: number }) =>
  x + r >= 0 && x - r <= box.w && y + r >= 0 && y - r <= box.h

/** The labels written so far: gives an object's place to its own, or null where there is none. */
function foglioDelleSigle(box: { w: number; h: number }) {
  const fondo = box.h - (eStretto(box) ? FONDO.stretto : FONDO.largo)
  const occupati: { x: number; y: number; m: number }[] = []
  return (parole: string, x: number, y: number, f: Disegnato["forma"]): Disegnato["sigla"] => {
    const m = mezza(parole)
    const sopra = y - altezza(f) - SOPRA
    // a shape taller than the box keeps its name on its centre
    const riga = sopra > RIGA ? sopra : y
    const dentro = entra(x, y, 0, box) && riga < fondo
    const coperta = occupati.some(
      (p) => Math.abs(p.x - x) <= p.m + m && Math.abs(p.y - riga) <= RIGA,
    )
    if (!dentro || coperta) return null
    occupati.push({ x, y: riga, m })
    return { testo: parole, x, y: riga }
  }
}

/**
 * Where every object goes on the sky's box, the first in front: a label that would cover one
 * before it is not written, its shape stays. Layout only: which objects, and their order, are the
 * route's.
 */
export function disegnati(
  oggetti: readonly OggettoSulCielo[],
  segni: Readonly<Record<string, Segno>>,
  d: Disposizione,
  box: { w: number; h: number },
  { conPannelli, soloBuoni }: { conPannelli: boolean; soloBuoni: boolean },
): Disegnato[] {
  const scrivi = foglioDelleSigle(box)
  return oggetti.flatMap((o) => {
    const s = segni[o.key]
    if (!s) return []
    const [x, y] = [d.cx + s.x, d.cy + s.y]
    const f = forma(o, s)
    if (!entra(x, y, f?.a ?? PUNTO, box)) return []
    const sigla = scrivi(testo(o, conPannelli), x, y, f)
    const tenue = soloBuoni && o.good_tonight === false
    return [{ key: o.key, gruppo: o.group, x, y, forma: f, sigla, tenue }]
  })
}

/** The object whose label is under a point of the box, or null. */
export function siglaSotto(tutti: readonly Disegnato[], p: Scarto): Disegnato | null {
  return (
    tutti.find(
      ({ sigla: s }) =>
        s !== null &&
        Math.abs(p.x - s.x) <= mezza(s.testo) &&
        p.y <= s.y + SOPRA &&
        p.y >= s.y - RIGA,
    ) ?? null
  )
}
