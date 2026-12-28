/**
 * Il banco della cupola: due notti vere scritte dal backend (28/12/2026), da Asiago e da Santiago del
 * Cile, con dove Skyfield mette alcune stelle e la Luna a meta' fra due campioni; e la carta del
 * cielo che l'app porta con se'.
 */
import { readFileSync } from "node:fs"
import { resolve } from "node:path"

import type { OggettoSulCielo } from "../src/api/cielo"
import type { CartaDelCielo, NotteDelCielo, OggettoRipreso } from "../src/api/cupola"
import { type AltAz, type Notte, notteDa } from "../src/cupola/conti"
import { type Dati, type Mostra, VOCI } from "../src/cupola/segni"

type DaSkyfield = {
  istante: string
  stelle: Record<string, AltAz & { ra: number; dec: number }>
  luna: AltAz
  notte: NotteDelCielo
}

const letto = <T>(...dove: string[]): T =>
  JSON.parse(readFileSync(resolve(process.cwd(), ...dove), "utf-8")) as T

export const NOTTI = letto<Record<"nord" | "sud", DaSkyfield>>("tests/notti-della-cupola.json")
export const CARTA = letto<CartaDelCielo>("../backend/astrolog/catalog/sky/chart.json")

/** La notte di un sito, pronta; `altro` cambia cio' che ha scritto il backend. */
export function notte(dove: "nord" | "sud", altro: Partial<NotteDelCielo> = {}): Notte {
  const n = notteDa({ ...NOTTI[dove].notte, ...altro })
  if (!n) throw new Error("la notte del banco non si legge")
  return n
}

/** L'istante di Skyfield, ms. */
export const istante = (dove: "nord" | "sud") => Date.parse(NOTTI[dove].istante)

export const TUTTO = Object.fromEntries(VOCI.map((v) => [v, true])) as unknown as Mostra
export const NIENTE = Object.fromEntries(VOCI.map((v) => [v, false])) as unknown as Mostra

export const oggetto = (key: string, ra: number, dec: number, misura: number | null = null) =>
  ({
    key,
    label: key.toUpperCase(),
    group: "messier",
    ra_deg: ra,
    dec_deg: dec,
    size_major_arcmin: misura,
    size_minor_arcmin: null,
    angle_deg: null,
    good_tonight: null,
    mosaic: null,
  }) satisfies OggettoSulCielo

export const ripreso = (key: string, ra: number, dec: number, ore: number): OggettoRipreso => ({
  key,
  label: key.toUpperCase(),
  group: "messier",
  ra_deg: ra,
  dec_deg: dec,
  size_major_arcmin: 60,
  frames: 10,
  integration_s: ore * 3600,
  untimed: 0,
})

/** Un cielo da disegnare: niente acceso, niente sopra, finche' la prova non lo mette. */
export const dati = (dove: "nord" | "sud", altro: Partial<Dati> = {}): Dati => ({
  notte: notte(dove),
  carta: CARTA,
  t: istante(dove),
  oggetti: [],
  riprese: null,
  numeri: [],
  scelto: null,
  percorso: [],
  mostra: NIENTE,
  minima: 30,
  ...altro,
})

/** Le rotte della cupola per la pagina: la notte di Asiago portata al 30/9/2026, quella del banco del
 *  Planner; il cielo gira come a dicembre, e a una prova non importa. */
export const ROTTE_DEL_CIELO = {
  "/api/v1/sky/chart": { stato: 200, corpo: CARTA },
  "/api/v1/sky/milky-way": { stato: 200, corpo: null },
  "/api/v1/sky/night": { stato: 200, corpo: notteDel("2026-09-30") },
  "/api/v1/sky/shot": {
    stato: 200,
    corpo: { objects: [ripreso("m-31", 10.68, 41.27, 2), ripreso("m-45", 56.6, 24.1, 0)] },
  },
  "/api/v1/sky/objects": {
    stato: 200,
    corpo: { state: "ready", archive_empty: false, objects: [oggetto("m-42", 83.8, -5.4, 90)] },
  },
}

/** La notte che il giro del cielo non ha ancora scritto. */
export const NON_ANCORA: NotteDelCielo = {
  ...NOTTI.nord.notte,
  state: "pending",
  night: null,
  times: [],
  turns: [],
  bodies: [],
}

function notteDel(giorno: string): NotteDelCielo {
  const { notte: n } = NOTTI.nord
  const di = Date.parse(giorno) - Date.parse(n.night ?? "")
  const times = n.times.map((t) => new Date(Date.parse(t) + di).toISOString())
  return { ...n, night: giorno, times }
}
