import { useMemo, useState } from "react"

import { useOggettiDelCielo, type VistaDelCielo } from "./api/cielo"
import { useCartaDelCielo, useCieloRipreso, useNotteDelCielo, useViaLattea } from "./api/cupola"
import type { ListRow } from "./api/planner"
import type { TonightOut as Stanotte } from "./api/tipi"
import { percorsoDi, useOra } from "./CupolaOra"
import { type AltAz, fra, type Giudizio, notteDa } from "./cupola/conti"
import type { Stato } from "./cupola/motore"
import { type Mostra, type Sulla, type Voce, VOCI } from "./cupola/segni"
import { CIELO_INTERO, type Inquadrato } from "./cupola/vista"
import { lettoDalBrowser, scrittoNelBrowser } from "./memoriaDelBrowser"
import {
  aScatti,
  GRUPPI,
  postoLibero,
  type Scelte,
  STRETTO,
  useScelte,
} from "./PlannerInquadraOggetti"
import { TETTO } from "./sito"

// Where the browser keeps what the dome shows.
const RICORDA = "astrolog.cupola.mostra"
// [T] Planner v139 `state.mostra`: everything but the grid
const SPENTE: readonly Voce[] = ["grid"]

// The switches turned over from the start, as the browser kept them.
function girate(): Voce[] {
  const scritte = (lettoDalBrowser(RICORDA) ?? "").split(",")
  return VOCI.filter((v) => scritte.includes(v))
}

/** "Mostra": what is lit on the sky, as this browser remembers it. */
function useMostra() {
  const [voci, setVoci] = useState(girate)
  const mostra = useMemo(
    () =>
      Object.fromEntries(VOCI.map((v) => [v, voci.includes(v) === SPENTE.includes(v)])) as Mostra,
    [voci],
  )
  return {
    mostra,
    gira: (v: Voce) => {
      const nuove = voci.includes(v) ? voci.filter((x) => x !== v) : [...voci, v]
      setVoci(nuove)
      scrittoNelBrowser(RICORDA, nuove.join(","))
    },
  }
}

// the dome before it says what it sees: whole, from outside
const TUTTO: Inquadrato = { ra: 0, dec: 0, raggio: CIELO_INTERO, gradiPerPx: 0.15 }

/** The objects to ask for a stretch of sky, by steps: moving a little asks nothing new. */
export function domandaDelCielo(
  { ra, dec, raggio, gradiPerPx }: Inquadrato,
  s: Pick<Scelte, "spenti" | "quanti">,
): VistaDelCielo {
  const intero = raggio >= CIELO_INTERO
  // half a view a step, and half a view more around
  const passo = aScatti(raggio) / 2
  const a = (x: number) => Math.round(x / passo) * passo
  const largo = intero ? Infinity : 2 * raggio
  return {
    ra_deg: intero ? 0 : Math.min(360, a(ra)),
    dec_deg: intero ? 0 : fra(a(dec), -TETTO.lat, TETTO.lat),
    radius_deg: intero ? CIELO_INTERO : aScatti(raggio) + passo,
    // the closest view has room for everyone
    spacing_deg: largo <= STRETTO ? 0 : aScatti(gradiPerPx * 100) * (postoLibero(s.quanti) / 100),
    group: GRUPPI.filter((g) => !s.spenti.includes(g)),
  }
}

/** A row of the Planner's lists as the dome draws it. */
const sulla = (r: ListRow): Sulla => ({
  key: r.key,
  nome: r.name,
  ra: r.ra_deg,
  dec: r.dec_deg,
  misura: r.size_arcmin,
})

// the numbers of the list go on its first rows ([T] Planner v139 `MAXR`), however long it is
const NUMERATI = 12
// the same empty list every time: a new one would turn the sky
const VUOTA: Sulla[] = []
// the same, of whatever is asked
const NESSUNO: never[] = []

// how to ask again what did not come, if it is wanted; else null
const rifai = (q: { isError: boolean; data: unknown; refetch: () => unknown }, serve: boolean) =>
  serve && q.isError && !q.data ? () => void q.refetch() : null

// what tonight's sky says of the site before it is here
const SENZA = { timezone: null, from_deg: null, to_deg: null }

/** The dome's sky from the backend: the fixed one, tonight's, my shots, the Milky Way. */
function useCieli(accesa: boolean, ore: boolean) {
  const carta = useCartaDelCielo(accesa)
  const dati = useNotteDelCielo(accesa)
  const riprese = useCieloRipreso(accesa && ore)
  const notte = useMemo(() => notteDa(dati.data), [dati.data])
  const { timezone, from_deg, to_deg } = dati.data ?? SENZA
  const manca = [carta, dati].filter((x) => x.isError && !x.data)
  return {
    carta: carta.data ?? null,
    notte,
    zona: timezone ?? "UTC",
    bassa: from_deg,
    alta: to_deg,
    riprese: ore ? (riprese.data ?? NESSUNO) : null,
    viaLattea: useViaLattea(accesa),
    /** The fixed sky or tonight's did not come: how to ask again; else null. */
    riprova: manca.length > 0 ? () => manca.forEach((x) => void x.refetch()) : null,
    /** My hours did not come, and how to ask them again; else null. */
    senzaOre: rifai(riprese, ore),
  }
}

/**
 * Everything the dome needs (carta.md, "La cupola"), from the rows and the object the page has. The
 * hour is asked here once: the sky, the bar, the list and the card all say the same one.
 */
export function useCupola({
  accesa,
  stanotte,
  righe,
  scelto,
  ore,
  minima,
}: {
  /** The dome is on the page: nothing is asked for it elsewhere. */
  accesa: boolean
  stanotte: Stanotte | undefined
  righe: readonly ListRow[] | undefined
  scelto: ListRow | null
  /** The sky is coloured by my hours. */
  ore: boolean
  minima: number
}) {
  const cieli = useCieli(accesa, ore)
  const { carta, notte, zona, bassa, alta, riprese } = cieli
  const { mostra, gira } = useMostra()
  const { scelte, cambia } = useScelte()
  const [visto, setVisto] = useState(TUTTO)
  const oggetti = useOggettiDelCielo(accesa ? domandaDelCielo(visto, scelte) : null)

  const ora = useOra(stanotte, notte)
  const { t, da, a } = ora ?? { t: 0, da: 0, a: 0 }

  const qui = useMemo(() => (scelto ? sulla(scelto) : null), [scelto])
  const numeri = useMemo(() => righe?.slice(0, NUMERATI).map(sulla) ?? VUOTA, [righe])
  const percorso = useMemo(
    () => (qui && notte && a > da ? percorsoDi(qui, notte, { da, a }, zona) : NESSUNO),
    [qui, notte, da, a, zona],
  )
  const inVista = oggetti.data?.objects ?? NESSUNO
  const stato = useMemo<Stato | null>(
    () =>
      notte && carta && t > 0
        ? {
            notte,
            carta,
            t,
            oggetti: inVista,
            riprese,
            numeri,
            scelto: qui,
            percorso,
            mostra,
            minima,
            bassa,
            alta,
          }
        : null,
    [notte, carta, t, inVista, riprese, numeri, qui, percorso, mostra, minima, bassa, alta],
  )

  /** Where a row stands at the hour shown, and how; null without tonight's sky. */
  const adesso = (r: Pick<ListRow, "ra_deg" | "dec_deg">): Adesso | null => {
    if (!notte || !ora) return null
    const p = notte.altAz(r.ra_deg, r.dec_deg, ora.t)
    return { ...p, t: ora.t, zona, giudizio: notte.giudizio(p, minima) }
  }
  return {
    stato,
    notte,
    zona,
    ora,
    viaLattea: cieli.viaLattea,
    riprova: cieli.riprova,
    senzaOre: cieli.senzaOre,
    /** The catalogue's objects did not come: as over. */
    senzaOggetti: rifai(oggetti, true),
    adesso,
    mostra,
    gira,
    scelte,
    cambia,
    /** What the camera sees now: its objects are asked. */
    guarda: (c: Inquadrato) =>
      setVisto((prima) => (JSON.stringify(prima) === JSON.stringify(c) ? prima : c)),
    /** The most and the least hours on the sky, for the legend; null: none. */
    estremi: riprese && estremi(riprese.map((r) => r.integration_s)),
  }
}

/** The dome as the page holds it. */
export type DatiDellaCupola = ReturnType<typeof useCupola>

/** Degrees in view at the end of a flight, by the object's size ([T] cupola.js `vola`). */
export const campoDelVolo = (arcmin: number | null): number =>
  fra(((arcmin ?? 0) / 60) * 2.6, 0.45, 9)

/** Where an object stands at the hour the dome shows. */
export type Adesso = AltAz & { t: number; zona: string; giudizio: Giudizio }

// zero hours is an object whose frames do not say their time: it is no end of the scale
function estremi(secondi: number[]): { min: number; max: number } | null {
  const noti = secondi.filter((s) => s > 0)
  return noti.length > 0 ? { min: Math.min(...noti), max: Math.max(...noti) } : null
}
