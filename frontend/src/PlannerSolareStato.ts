import { useState } from "react"

import { type SensorOut, useSensori, useSetupDellAttrezzatura } from "./api/planner"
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
import { LARGHI, SGUARDO, type Sguardo, partenza } from "./PlannerSolareDati"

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
  zona: ZonaDelMosaico | null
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
function useRigConCampo(scelto: number | null) {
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

/** The hour looked at; null: the page follows the clock. Until one is chosen it starts where the
 *  body does, decided once: at dusk or dawn an open page must not jump. */
function useOra(corpo: Corpo) {
  const [scelta, setAt] = useState<string | null | undefined>(undefined)
  const [parte, setParte] = useState<{ corpo: Corpo; at: string | null } | null>(null)
  const decisa = parte?.corpo === corpo ? parte : null
  const aperta = scelta === undefined && !decisa
  const orologio = useCorpo(corpo, null, aperta).data
  if (aperta && orologio?.here) setParte({ corpo, at: partenza(corpo, orologio) })
  return { at: scelta === undefined ? (decisa?.at ?? null) : scelta, setAt }
}

/** What is chosen on the page of a body: hour, Barlow, filter, angle, mosaic, look. */
function useScelte(corpo: Corpo) {
  const { at, setAt } = useOra(corpo)
  const [fattore, setFattore] = useState(1)
  // a filter belongs to its body: another one starts without
  const [filtro, setFiltro] = useState<{ corpo: Corpo; f: FiltroPlanetario } | null>(null)
  const [rot, setRot] = useState(0)
  const [mosaico, setMosaico] = useState(MOSAICO)
  const [sguardo, setSguardo] = useState<Sguardo>(SGUARDO)
  return {
    at,
    setAt,
    fattore,
    setFattore,
    filtro: filtro?.corpo === corpo ? filtro.f : ("none" as const),
    setFiltro: (f: FiltroPlanetario) => setFiltro({ corpo, f }),
    rot,
    gira: (g: number) => setRot(giro(g)),
    mosaico,
    setMosaico,
    zona: mosaico.aZona ? mosaico.zona : null,
    conMosaico: LARGHI.has(corpo) && mosaico.acceso,
    sguardo,
    setSguardo,
    riparti: () => {
      setSguardo(SGUARDO)
      setMosaico(MOSAICO)
    },
  }
}

/** The body through the setup, as the choices ask it; null: not yet, or no setup. */
function useCampoScelto(
  corpo: Corpo,
  s: ReturnType<typeof useScelte>,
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
export function usePianoSolare(corpo: Corpo, setupIniziale: number | null) {
  const s = useScelte(corpo)
  // one choice for the Sun: the picture and the numbers follow the same filter
  const luce: LuceDelSole = s.filtro === "ha" ? "ha" : "white"
  const dati = useCorpo(corpo, s.at)
  const setup = useSetupSolare(corpo, setupIniziale)
  return {
    ...s,
    luce,
    dati,
    setup,
    /** The instant shown. */
    ora: s.at ?? dati.data?.at ?? null,
    campo: useCampoScelto(corpo, s, setup.chiesto, dati.data),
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
export function useCredito(corpo: Corpo, sole: PianoSolare["sole"]): string | null {
  const mappe = useMappeDeiCorpi().data
  if (corpo !== "sun") return mappe?.maps.find((m) => m.key === corpo)?.credit ?? null
  if (!sole.dati) return null
  const { at, credit } = sole.dati
  return t("solar.credit.sun", {
    chi: credit,
    quando: `${giornoMeseAnno(giornoIso(at), true)}, ${oraDelSito(at)} UTC`,
  })
}
