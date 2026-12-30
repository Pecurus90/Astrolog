import { useState } from "react"

import { type SensorOut, useSensori, useSetupDellAttrezzatura } from "./api/planner"
import { type ProgettoSolareAperto, useProgettoSolare } from "./api/progettiSolari"
import {
  type CampoChiesto,
  type CampoDelCorpo,
  type Corpo,
  type DatiDelCorpo,
  type FiltroPlanetario,
  type LuceDelSole,
  type ZonaDelMosaico,
  useCampoDelCorpo,
  useCorpo,
  useMappeDeiCorpi,
  useSoleDiOggi,
} from "./api/solare"
import { giornoIso, giornoMeseAnno, numero, oraDelSito, t } from "./i18n"
import { giro, haCampo } from "./PlannerInquadraStato"
import { LARGHI, SGUARDO, type Sguardo, partenza, zoomSulCampo } from "./PlannerSolareDati"

/** [T] PlannerSolare2 `ovMeno`: the overlap moves by five, up to half a panel. */
export const SOVRAPPOSIZIONE = { parte: 20, passo: 5, massima: 50 }

// [T] the trial setup at the start: a C9.25 with a planetary camera, a small refractor for the Sun
const PROVA = {
  pianeti: { focale: "2350", apertura: "235", sensore: "imx585" },
  sole: { focale: "400", apertura: "80", sensore: "imx174" },
} as const

/** The trial setup as typed: kept only while the page is open. */
export interface ProvaSolare {
  focale: string
  apertura: string
  sensore: string | null
}

/** The mosaic as chosen. */
export interface Mosaico {
  acceso: boolean
  /** Drawing a zone instead of the whole body. */
  aZona: boolean
  /** As drawn here, or `salvata`: the opened project's, read where it is at the hour shown. */
  zona: ZonaDelMosaico | "salvata" | null
  sovrapposizione: number
}
// The mosaic a body starts with: off, the whole of it.
const MOSAICO: Mosaico = {
  acceso: false,
  aZona: false,
  zona: null,
  sovrapposizione: SOVRAPPOSIZIONE.parte,
}

// The setup of the question: one of Attrezzatura or the trial.
type Chi = Pick<CampoChiesto, "rig_id" | "trial">

/** The trial setup as the backend asks it; null while a number is missing. */
function provaChiesta(prova: ProvaSolare, sensore: SensorOut | null): Chi | null {
  const focale = Number(prova.focale)
  const apertura = Number(prova.apertura)
  if (!sensore || !(focale > 0)) return null
  return {
    rig_id: null,
    trial: {
      focal_mm: focale,
      factor: 1,
      pixel_um: sensore.pixel_um,
      width_px: sensore.width_px,
      height_px: sensore.height_px,
      aperture_mm: apertura > 0 ? apertura : null,
    },
  }
}

/** The rigs of Attrezzatura with a field, and the one in use: the asked one, else the first. */
export function useRigConCampo(scelto: number | null) {
  const gear = useSetupDellAttrezzatura()
  const rigs = (gear.data?.rigs ?? []).filter(haCampo)
  return { rigs, rig: rigs.find((r) => r.id === scelto) ?? rigs[0] ?? null, letto: gear.isSuccess }
}

/** The trial setup typed here, with our sensors made for this body first. */
function useProva(corpo: Corpo) {
  const [prova, setProva] = useState<ProvaSolare | null>(null)
  const sensori = useSensori(prova !== null, corpo === "sun" ? "solar" : "planetary")
  const gruppi = sensori.data?.groups ?? []
  const elenco = gruppi.flatMap((g) => g.sensors)
  const sensore = elenco.find((s) => s.id === prova?.sensore) ?? elenco[0] ?? null
  return {
    prova: prova && { ...prova, sensore: sensore?.id ?? null },
    chiesta: prova && provaChiesta(prova, sensore),
    gruppi,
    setProva,
    comincia: () => setProva((p) => p ?? PROVA[corpo === "sun" ? "sole" : "pianeti"]),
  }
}

/** The setup in use: a rig of Attrezzatura, or the trial one. */
function useSetupSolare(corpo: Corpo, iniziale: number | null) {
  const [scelto, setScelto] = useState(iniziale)
  const { rigs, rig, letto } = useRigConCampo(scelto)
  const p = useProva(corpo)
  const vero: Chi | null = rig && { rig_id: rig.id, trial: null }
  const senza = p.prova
    ? "planner.trial.field.none"
    : letto
      ? "solar.setup.none.why"
      : "state.loading"
  const chiesto = p.prova ? p.chiesta : vero
  return {
    ...p,
    rigs,
    rig,
    chiesto,
    nome: p.prova ? t("planner.trial.title") : (rig?.title ?? t("solar.setup.none")),
    /** Why there are no numbers yet. */
    vuota: t(chiesto ? "planner.setup.loading" : senza),
    usa: (id: number) => {
      p.setProva(null)
      setScelto(id)
    },
  }
}

/** The saved project a page opens on, and the hour it starts from: its zone is where it is then. */
export interface Avvio {
  progetto: ProgettoSolareAperto
  at: string | null
}

/** Where a body's page starts, decided once: at dusk or dawn an open page must not jump. */
function usePartenza(corpo: Corpo, serve: boolean, gia: Avvio | null = null) {
  const [parte, setParte] = useState(gia && { corpo, at: gia.at })
  const decisa = parte?.corpo === corpo ? parte : null
  const aperta = serve && !decisa
  const orologio = useCorpo(corpo, null, aperta)
  if (aperta && orologio.data) setParte({ corpo, at: partenza(corpo, orologio.data) })
  return { parte: decisa, orologio }
}

/** Reads the saved project the address asks, its zone at the hour the page starts from. `rifai`:
 *  it did not come. A project that is gone, or of another body, starts nothing. */
export function useAvvio(corpo: Corpo, id: number | null) {
  const { parte, orologio } = usePartenza(corpo, id !== null)
  const at = parte?.at ?? null
  const aperto = useProgettoSolare(parte && id, at)
  if (id === null) return { legge: false, rifai: null, avvio: null }
  const letta = parte ? aperto : orologio
  const progetto = aperto.data?.body === corpo ? aperto.data : null
  return {
    legge: aperto.isPending,
    // only a first reading that failed: a later one keeps the page and its choices
    rifai: letta.isLoadingError ? () => void letta.refetch() : null,
    avvio: progetto && { progetto, at },
  }
}

/** The hour looked at; null: the page follows the clock. Until one is chosen, where it starts. */
function useOra(corpo: Corpo, avvio: Avvio | null) {
  const [scelta, setAt] = useState<string | null | undefined>(undefined)
  const { parte } = usePartenza(corpo, scelta === undefined, avvio)
  return { at: scelta === undefined ? (parte?.at ?? null) : scelta, setAt }
}

/** The choices a page starts with: a saved project's, or none made. */
function primeScelte(p: ProgettoSolareAperto | undefined): {
  fattore: number
  filtro: FiltroPlanetario
  rot: number
  mosaico: Mosaico
} {
  if (!p) return { fattore: 1, filtro: "none", rot: 0, mosaico: MOSAICO }
  const mosaico = p.mosaic && {
    acceso: true,
    aZona: p.zone !== null,
    zona: p.zone && ("salvata" as const),
    sovrapposizione: p.mosaic.overlap_pct,
  }
  return {
    fattore: p.factor,
    filtro: p.filter,
    rot: p.rotation_deg,
    mosaico: mosaico ?? MOSAICO,
  }
}

/** What is chosen on the page of a body: hour, Barlow, filter, angle, mosaic, look. It starts from
 *  the saved project the page opened on. */
function useScelte(corpo: Corpo, avvio: Avvio | null) {
  const [prime] = useState(() => primeScelte(avvio?.progetto))
  const { at, setAt } = useOra(corpo, avvio)
  const [fattore, setFattore] = useState(prime.fattore)
  // a filter belongs to its body: another one starts without
  const [filtro, setFiltro] = useState({ corpo, f: prime.filtro })
  const [rot, setRot] = useState(prime.rot)
  const [mosaico, setMosaico] = useState(prime.mosaico)
  const [sguardo, setSguardo] = useState<Sguardo>(SGUARDO)
  return {
    at,
    setAt,
    fattore,
    setFattore,
    filtro: filtro.corpo === corpo ? filtro.f : ("none" as const),
    setFiltro: (f: FiltroPlanetario) => setFiltro({ corpo, f }),
    rot,
    gira: (g: number) => setRot(giro(g)),
    mosaico,
    setMosaico,
    conMosaico: LARGHI.has(corpo) && mosaico.acceso,
    sguardo,
    setSguardo,
    riparti: () => {
      setSguardo(SGUARDO)
      setMosaico(MOSAICO)
    },
  }
}

/** The zone on the disc at the hour shown. A saved one follows its place; `zonaLetta`: it is
 *  this hour's, not the one of the hour before. */
function useZona(scelta: Mosaico["zona"], progetto: Avvio["progetto"] | null, ora: string | null) {
  const sua = scelta === "salvata" ? progetto : null
  const { data, isPlaceholderData } = useProgettoSolare(sua && sua.id, ora)
  if (scelta !== "salvata") return { zona: scelta, zonaLetta: true }
  const da = data ?? sua
  return { zona: da && da.zone, zonaLetta: data !== undefined && !isPlaceholderData }
}

/** The body through the setup, as the choices ask it; null: not yet, or no setup. */
function useCampoScelto(
  corpo: Corpo,
  s: ReturnType<typeof useScelte> & { zona: ZonaDelMosaico | null },
  chi: Chi | null,
  dati: DatiDelCorpo | undefined,
) {
  const campo = useCampoDelCorpo(
    corpo,
    {
      at: s.at ?? dati?.at ?? null,
      ...(chi ?? { rig_id: null, trial: null }),
      factor: s.fattore,
      filter: s.filtro,
      rotation_deg: s.rot,
      mosaic: { zone: s.zona, overlap_pct: s.mosaico.sovrapposizione },
    },
    chi !== null && dati?.state === "ready",
  ).data
  // the frame of the body before is not this one's
  return campo?.body === corpo && chi ? campo : null
}

/** The body, the hour, the setup and what is asked of them; the answers of the backend. */
export function usePianoSolare(corpo: Corpo, setupIniziale: number | null, avvio: Avvio | null) {
  const s = useScelte(corpo, avvio)
  // one choice for the Sun: the picture and the numbers follow the same filter
  const luce: LuceDelSole = s.filtro === "ha" ? "ha" : "white"
  const dati = useCorpo(corpo, s.at)
  const setup = useSetupSolare(corpo, avvio?.progetto.rig_id ?? setupIniziale)
  const ora = s.at ?? dati.data?.at ?? null
  const z = useZona(s.mosaico.aZona ? s.mosaico.zona : null, avvio && avvio.progetto, ora)
  const campo = useCampoScelto(corpo, { ...s, zona: z.zona }, setup.chiesto, dati.data)
  return {
    ...s,
    ...z,
    luce,
    dati,
    setup,
    /** The instant shown. */
    ora,
    campo,
    /** Brings something of the disc under the sensor, near enough to see it. */
    inquadra: ({ name, place: [x, y] }: { name: string; place: readonly [number, number] }) => {
      // the panels take the sensor's place: they go, or nothing would be over it
      s.setMosaico({ ...s.mosaico, acceso: false })
      s.setSguardo({
        zoom: zoomSulCampo(corpo, dati.data?.face?.diameter_arcsec ?? 0, campo),
        pan: SGUARDO.pan,
        mira: { nome: name, x, y },
      })
    },
    sole: useSoleDiOggi(corpo === "sun" ? luce : null),
  }
}
/** What `usePianoSolare` gives to the page's parts. */
export type PianoSolare = ReturnType<typeof usePianoSolare>

/** "31 pannelli su 4 x 8", or that they are too many. */
export function contoDeiPannelli(campo: CampoDelCorpo | null): string {
  const g = campo?.mosaic
  if (!g) return t("ui.word.dash")
  const griglia = { c: numero(g.cols), r: numero(g.rows) }
  if (g.count === null) return t("solar.mosaic.many", griglia)
  return t(g.count === 1 ? "solar.mosaic.one" : "solar.mosaic.count", {
    n: numero(g.count),
    ...griglia,
  })
}

/** Who made the picture on the disc; for the Sun also when. Null: nothing to thank for. */
export function useCredito(corpo: Corpo, sole: ReturnType<typeof useSoleDiOggi>): string | null {
  const mappe = useMappeDeiCorpi().data
  if (corpo !== "sun") return mappe?.maps.find((m) => m.key === corpo)?.credit ?? null
  if (!sole.dati) return null
  const { at, credit } = sole.dati
  return t("solar.credit.sun", {
    chi: credit,
    quando: `${giornoMeseAnno(giornoIso(at), true)}, ${oraDelSito(at)} UTC`,
  })
}
