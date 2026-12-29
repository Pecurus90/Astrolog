import { type KeyboardEvent, type WheelEvent, useEffect, useRef, useState } from "react"

import {
  type ErroreCampo,
  type FrameIn,
  type PlannerObject,
  type TrialIn,
  useCampiDeiSetup,
  useCampoPlanner,
  useCreaPlanner,
  useSensori,
  useSetupDellAttrezzatura,
} from "./api/planner"
import type { FilterRowIn as RigaChiesta, RigOnPage as Rig } from "./api/tipi"
import { type Salvataggio, obiettivoDi } from "./api/salvataggio"
import type { SegnoAvviso } from "./componenti/Avviso"
import { type Posto, scalaDelCampo } from "./cielo/messaggi"
import { cieloSecondi, gradi, nomeDelMese, numero, oreEMinuti, t, maiuscola } from "./i18n"
import { campoScritto, misuraAngolare, puntoDiAdesso } from "./PlannerDati"
import { useCielo } from "./PlannerInquadraCielo"
import { GIRO } from "./PlannerInquadraComandi"
import { LARGO, STRETTO } from "./PlannerInquadraOggetti"
import { type Priorita, type Schema, SCHEMI } from "./PlannerInquadraPose"
import { type Foglio, disponi } from "./PlannerInquadraSchema"
import { type Prova, type RigaSetup, frameDelSetup } from "./PlannerInquadraSetup"

// The framing moved by hand: centre, rotation, mosaic grid, overlap; unset keeps the saved framing's.
type Cambi = { centro?: Posto; rot?: number; cols?: number; rows?: number; ov?: number }
// Which popover is open: Setup, the trial setup, the mosaic, the sky's objects, or none.
export type Pop = null | "setup" | "trial" | "mos" | "oggetti"

// a trial setup nobody wrote yet
const PROVA_VUOTA: Prova = { focale: "", fattore: 1, sensore: null, camera: "mono" }

// [T] Planner v84 539: zoom bounds of the plane, here around the fitted scale
const ZOOM = { min: 0.25, max: 8, passo: 1.25 }

// [T] Planner v139 `spostato`: under 0.005 degrees two centres are the same
const FERMO = 0.005
// [T] Planner v139 `A.tasto`: an arrow moves the sky by 4% of the box's short side, 20% with Shift
const PASSO_FRECCIA = { lento: 0.04, lungo: 0.2 }
// Which way each arrow moves the sky, x and y on the screen: opposite to the field.
const FRECCE: Record<string, readonly [number, number]> = {
  ArrowLeft: [1, 0],
  ArrowRight: [-1, 0],
  ArrowUp: [0, 1],
  ArrowDown: [0, -1],
}

// whether two centres differ on the sky: RA counts less toward the poles, and wraps at 360
const lontani = (a: Posto, b: Posto) => {
  const ra = Math.abs(((a.ra - b.ra + 540) % 360) - 180) * Math.cos((a.dec * Math.PI) / 180)
  return ra >= FERMO || Math.abs(a.dec - b.dec) >= FERMO
}
// a framing rotation rounded to whole degrees and wrapped into one half turn
export const giro = (r: number) => ((Math.round(r) % GIRO) + GIRO) % GIRO
// the field the backend writes from focal and sensor, not the one measured on solved frames
export const haCampo = (r: Rig) => r.numbers?.field.width != null && r.numbers.field.height != null

/**
 * State and names of Planner > Inquadratura, shared by the desktop page and the phone sheet:
 * shapes, fits, months and Crea come from `/planner/object/{key}`, its `frame` and `create`.
 */
export function useInquadra({
  oggetto,
  setupIniziale,
  provaIniziale = null,
  sito,
  onTorna,
  foglio = null,
}: {
  oggetto: PlannerObject
  setupIniziale: number | null
  /** The trial setup the object before was framed with; null: none. */
  provaIniziale?: Prova | null
  sito: string
  onTorna: () => void
  /** The phone's sheet, where the field sits; null on the desktop. */
  foglio?: Foglio | null
}) {
  const key = oggetto.row.key
  const gear = useSetupDellAttrezzatura()
  const rigs = gear.data?.rigs ?? []
  const [rigScelto, setRigScelto] = useState<number | null>(setupIniziale)
  const [prova, setProva] = useState(provaIniziale !== null)
  const [dati, setDati] = useState<Prova>(provaIniziale ?? PROVA_VUOTA)
  const [confronto, setConfronto] = useState<number | null>(null)
  const [cambi, setCambi] = useState<Cambi>({})
  const [inqOk, setInqOk] = useState(false)
  const [pop, setPop] = useState<Pop>(null)
  const [zoom, setZoom] = useState(1)
  const [nome, setNome] = useState<string | null>(null)
  // Crea's rows as the gestures left them; null: Crea's proposal (a new setup or scheme)
  const [righeCrea, setRigheCrea] = useState<RigaChiesta[] | null>(null)
  // "Frame per le stelle" as the gestures left it; null: the project's, or off
  const [stelleCrea, setStelleCrea] = useState<{
    on: boolean
    righe: RigaChiesta[] | null
  } | null>(null)
  const [schema, setSchema] = useState<Schema | null>(null)
  const [priorita, setPriorita] = useState<Priorita | null>(null)
  const [box, setBox] = useState({ w: 0, h: 0 })
  const tela = useRef<HTMLDivElement>(null)

  useEffect(() => {
    const el = tela.current
    if (!el) return
    const o = new ResizeObserver(([e]) => {
      if (e) setBox({ w: e.contentRect.width, h: e.contentRect.height })
    })
    o.observe(el)
    return () => o.disconnect()
  }, [])

  const partenza =
    oggetto.projects[0]?.rig_id ?? oggetto.found[0]?.rig_id ?? rigs.find(haCampo)?.id ?? null
  const rig = rigScelto ?? partenza
  const titolo = (id: number | null) => rigs.find((r) => r.id === id)?.title ?? ""
  const progetto = oggetto.projects.find((p) => p.rig_id === rig) ?? null
  const trovato = oggetto.found.find((f) => f.rig_id === rig) ?? null
  const base = prova ? null : (progetto?.framing ?? trovato?.framing ?? null)
  const rot = cambi.rot ?? base?.rotation_deg ?? 0
  const cols = cambi.cols ?? base?.cols ?? 1
  const rows = cambi.rows ?? base?.rows ?? 1
  const ov = cambi.ov ?? base?.overlap_pct ?? oggetto.overlap_start_pct
  const centro = {
    ra_deg: cambi.centro?.ra ?? base?.ra_deg ?? null,
    dec_deg: cambi.centro?.dec ?? base?.dec_deg ?? null,
  }
  const comune = {
    ...centro,
    rotation_deg: rot,
    overlap_pct: ov,
    altitude_deg: oggetto.altitude_deg,
  }

  const sensori = useSensori(prova || pop === "trial")
  const gruppi = sensori.data?.groups ?? []
  const idSensore = dati.sensore ?? gruppi[0]?.sensors[0]?.id ?? null
  const sensore = gruppi.flatMap((g) => g.sensors).find((s) => s.id === idSensore) ?? null
  const focale = Number(dati.focale)
  const trial: TrialIn | null =
    sensore && focale > 0
      ? {
          focal_mm: focale,
          factor: dati.fattore,
          pixel_um: sensore.pixel_um,
          width_px: sensore.width_px,
          height_px: sensore.height_px,
          aperture_mm: null,
        }
      : null

  const domanda: FrameIn = {
    ...comune,
    rigs: prova || rig === null ? [] : [rig],
    trial: prova ? trial : null,
    cols,
    rows,
  }
  const campo = useCampoPlanner(key, domanda, prova ? trial !== null : rig !== null)
  const s0 = campo.data?.setups[0] ?? null
  const paragone = useCampoPlanner(
    key,
    { ...comune, rigs: confronto === null ? [] : [confronto], cols: 1, rows: 1 },
    confronto !== null && !prova,
  )
  const conCampo = rigs.filter(haCampo)
  const campi = useCampiDeiSetup(
    key,
    conCampo.map((r) => ({ ...comune, rigs: [r.id], cols: 1, rows: 1 })),
    pop === "setup",
  )
  const anteprima = useCampoPlanner(
    key,
    { ...comune, rigs: [], trial, cols: 1, rows: 1 },
    pop === "trial" && trial !== null,
  )
  const crea = useCreaPlanner(
    key,
    {
      ...(prova ? { trial, camera: dati.camera } : { rig_id: rig, camera: "mono" }),
      scheme: schema,
      filters: righeCrea,
      stars: stelleCrea?.on ?? null,
      star_filters: stelleCrea?.righe ?? null,
      cols,
      rows,
    },
    prova ? trial !== null : rig !== null,
  )
  const nuovoPiano = () => {
    setRigheCrea(null)
    setStelleCrea(null)
    setSchema(null)
    setPriorita(null)
  }

  const nomeSetup = prova ? t("planner.trial.title") : titolo(rig)
  const vaiSetup = (id: number) => {
    setRigScelto(id)
    setProva(false)
    setCambi({})
    setInqOk(false)
    setPop(null)
    nuovoPiano()
    if (confronto === id) setConfronto(null)
  }
  const ruota = (r: number) => setCambi({ ...cambi, rot: giro(r) })

  // ---- the column
  const conFrame = [
    ...oggetto.projects
      .filter((p) => p.done_s > 0 && p.rig_id !== null)
      .map((p) => ({ id: p.rig_id ?? 0, nome: p.rig_title ?? "", s: p.done_s })),
    ...oggetto.found.map((f) => ({ id: f.rig_id, nome: f.rig_title ?? f.rig_key, s: f.done_s })),
  ]
  const due =
    !prova && conFrame.length > 1
      ? {
          l: t("planner.plan.two", {
            id: oggetto.row.name,
            n: numero(conFrame.length),
            elenco: conFrame
              .map((c) => t("planner.plan.two.item", { setup: c.nome, ore: oreEMinuti(c.s) }))
              .join(t("unit.and")),
            setup: nomeSetup,
          }),
          alt: conFrame
            .filter((c) => c.id !== rig)
            .map((c) => ({
              l: t("planner.plan.switch", { setup: c.nome }),
              on: () => vaiSetup(c.id),
            })),
        }
      : null
  const nomeScritto = nome ?? progetto?.name ?? crea.data?.name_default ?? oggetto.row.name

  // ---- the framing from the frames (44.3 c): confirmed or moved
  const B0 = !prova && !progetto ? (trovato?.framing ?? null) : null
  const centroMosso = (f: { ra_deg: number; dec_deg: number }) =>
    cambi.centro !== undefined && lontani(cambi.centro, { ra: f.ra_deg, dec: f.dec_deg })
  const mos = (c: number, r: number) =>
    t("planner.frame.mosaic.grid", { c: numero(c), r: numero(r) })
  let inq: {
    segno: SegnoAvviso
    l: string
    sub: string
    az: string | null
    on: () => void
  } | null = null
  if (B0 && trovato) {
    const mosT =
      B0.cols * B0.rows > 1 ? t("planner.framing.mosaic", { m: mos(B0.cols, B0.rows) }) : ""
    const mosso = [
      rot !== B0.rotation_deg
        ? t("planner.framing.moved.rotation", { a: gradi(B0.rotation_deg), b: gradi(rot) })
        : "",
      centroMosso(B0) ? t("planner.framing.moved.centre") : "",
      cols !== B0.cols || rows !== B0.rows || ov !== B0.overlap_pct
        ? t("planner.framing.moved.mosaic", { a: mos(B0.cols, B0.rows), b: mos(cols, rows) })
        : "",
    ].filter(Boolean)
    inq = mosso.length
      ? {
          segno: "!",
          l: t("planner.framing.moved"),
          sub: mosso.join(" \u{00b7} "),
          az: t("planner.framing.back"),
          on: () => {
            setCambi({})
            setInqOk(false)
          },
        }
      : {
          segno: inqOk ? "\u{2713}" : "?",
          l: t("planner.framing.title"),
          sub:
            (trovato.nights === null
              ? t("planner.framing.sub.noNights", { n: numero(trovato.frames), rot: gradi(rot) })
              : t("planner.framing.sub", {
                  n: numero(trovato.frames),
                  notti: numero(trovato.nights),
                  rot: gradi(rot),
                })) + mosT,
          az: inqOk ? null : t("planner.framing.ok"),
          on: () => setInqOk(true),
        }
  }

  // ---- the Setup popover's rows
  const righe: RigaSetup[] = rigs.map((r) => {
    const i = conCampo.findIndex((c) => c.id === r.id)
    const q = i >= 0 ? campi[i] : undefined
    const p = oggetto.projects.find((x) => x.rig_id === r.id)
    const f = oggetto.found.find((x) => x.rig_id === r.id)
    return {
      id: r.id,
      nome: r.title,
      campo: q?.data?.setups[0] ?? null,
      senzaCampo: i < 0 || q?.isError === true,
      progetto: p
        ? p.goal_s === null
          ? t("planner.setup.project.noGoal", { fatte: oreEMinuti(p.done_s) })
          : t("planner.setup.project", { fatte: oreEMinuti(p.done_s), ob: oreEMinuti(p.goal_s) })
        : null,
      frame: f ? frameDelSetup(f.done_s, f.frames) : null,
      sel: !prova && r.id === rig,
    }
  })
  const confronti = prova
    ? null
    : [
        { id: null as number | null, l: maiuscola(t("ui.word.noneM")) },
        ...conCampo.filter((r) => r.id !== rig).map((r) => ({ id: r.id, l: r.title })),
      ].map((x) => ({ l: x.l, sel: confronto === x.id, on: () => setConfronto(x.id) }))

  // ---- the canvas
  // the field alone sets the scale (tavola v139 `scalaFit`): the sky moved, the object may be far
  const punti = [...(s0?.panels.flat() ?? []), ...(paragone.data?.setups[0]?.panels.flat() ?? [])]
  // tavola v84 1083: with Mosaico open the phone's field goes above its card, the sheet closed
  const intero = disponi(box.w, box.h, punti, 1, foglio && pop === "mos" ? "mos" : foglio)
  // over the photo the view goes in degrees, from several constellations to the smallest objects
  const suFoto = foglio === null && box.w > 0
  const minimo = suFoto ? Math.min(1, scalaDelCampo(box.w, LARGO) / intero.k) : ZOOM.min
  const massimo = suFoto ? Math.max(ZOOM.max, scalaDelCampo(box.w, STRETTO) / intero.k) : ZOOM.max
  // also where it is used: a zoom kept from another setup may be past this one's bounds
  const neiLimiti = (z: number) => Math.min(massimo, Math.max(minimo, z))
  const d = { ...intero, k: intero.k * neiLimiti(zoom) }
  const adesso = puntoDiAdesso(oggetto.track)
  const senzaSito = oggetto.state === "no_site"
  const oraL = senzaSito ? t("state.noSite.word") : adesso ? gradi(adesso.altitude_deg) : "\u{2014}"
  const errore = campo.isError ? (campo.error.message as ErroreCampo) : null
  const nota: { segno: SegnoAvviso; l: string; riprova?: () => void } | null = gear.isError
    ? { segno: "!", l: t("state.unreachable"), riprova: () => void gear.refetch() }
    : rig === null && !prova && gear.isSuccess
      ? { segno: "?", l: t("planner.frame.noField") }
      : errore === "not_found"
        ? { segno: "?", l: t("object.gone") }
        : errore === "no_field"
          ? { segno: "?", l: t("planner.frame.noField") }
          : errore === "failed"
            ? { segno: "!", l: t("state.unreachable"), riprova: () => void campo.refetch() }
            : null
  const r = oggetto.row
  const maggiore = r.size_arcmin
  const minore = oggetto.size_minor_arcmin
  const oggettoL =
    maggiore === null
      ? t("planner.frame.schema.object.noSize", { id: r.name })
      : t("planner.frame.schema.object", {
          id: r.name,
          d:
            minore === null
              ? misuraAngolare(maggiore)
              : t("planner.frame.size", { l: misuraAngolare(maggiore), a: misuraAngolare(minore) }),
        })
  const s2 = paragone.data?.setups[0] ?? null
  const campoL = s0
    ? t("planner.frame.label", {
        setup: nomeSetup,
        campo: campoScritto(s0.total_width_deg, s0.total_height_deg),
      }) + (s2 && !prova ? t("planner.frame.schema.dashed", { setup: titolo(confronto) }) : "")
    : ""
  const ra = centro.ra_deg ?? r.ra_deg
  const dec = centro.dec_deg ?? r.dec_deg
  const sede = { ra: r.ra_deg, dec: r.dec_deg }
  const muoviCentro = (c: Posto) => setCambi((x) => ({ ...x, centro: c }))
  const cielo = useCielo({
    // the phone keeps the schema until its own pass (piano 44.3.2.11)
    attivo: foglio === null,
    centro: { ra, dec },
    oggetto: sede,
    campo: s0,
    d,
    box,
    onCentro: muoviCentro,
  })
  // Tavola 1126, 1132: the centre as N.I.N.A. and ASIAIR take it, the angle with its sense
  const punto = cieloSecondi(cielo.vivo?.ra ?? ra, cielo.vivo?.dec ?? dec)
  const centroL = t("planner.frame.centre", { ...punto, rot: gradi(rot) })
  const copiaL = t("planner.frame.copy.text", { ...punto, rot: gradi(rot) })

  // ---- Salva (tavola v84 966-993): POST a new project, PATCH this setup's
  const pc = crea.data
  const stagione = oggetto.season
  const meseDiRitorno = oggetto.back_month ? nomeDelMese(oggetto.back_month) : ""
  const prio = priorita ?? pc?.priority ?? "medium"
  const pannelli = pc?.panels ?? 1
  // A mosaic's goals go to every panel, equal (planner_create `_SAVED`); one field: panel 0
  type RigaCrea = NonNullable<typeof pc>["filters"][number]
  const numeri = pannelli > 1 ? Array.from({ length: pannelli }, (_, i) => i + 1) : [0]
  // A row without goal and without hours done says nothing: not written (#134)
  const perPannello = (rr: RigaCrea[]) =>
    rr
      .filter((x) => x.goal_s !== null || x.done_s > 0)
      .flatMap((x) => numeri.map((n) => obiettivoDi(x, n)))
  // Star frames are no goal of the project: the whole field
  const stelle = pc?.stars ? pc.star_filters.map((x) => obiettivoDi(x, 0)) : []
  const scritto = nomeScritto.trim()
  const nomeSalvato = scritto && scritto !== r.name ? scritto : null
  const spostato = Object.keys(cambi).length > 0
  const inquadratura = { ra_deg: ra, dec_deg: dec, rotation_deg: rot, cols, rows, overlap_pct: ov }
  const salvataggio: Salvataggio | null =
    !pc || !pc.can_save || prova || rig === null
      ? null
      : pc.project_id !== null
        ? {
            id: pc.project_id,
            conferma: false,
            cambi: {
              name: nomeSalvato,
              // a project counted by name keeps none until the framing is touched
              ...(spostato || progetto?.framing ? { framing: inquadratura } : {}),
              goals: perPannello(pc.filters),
              stars: stelle,
              priority: prio,
            },
          }
        : {
            nuovo: {
              catalog_slug: key,
              name: nomeSalvato,
              rig_id: rig,
              framing: inquadratura,
              goals: perPannello(pc.filters),
              stars: stelle,
              priority: prio,
            },
          }
  const fr0 = progetto?.framing ?? null
  const cambiSalva = fr0
    ? [
        rot !== fr0.rotation_deg
          ? t("planner.save.ask.rotation", { a: gradi(fr0.rotation_deg), b: gradi(rot) })
          : "",
        centroMosso(fr0) ? t("planner.save.ask.centre") : "",
        cols !== fr0.cols || rows !== fr0.rows
          ? t("planner.save.ask.mosaic", { a: mos(fr0.cols, fr0.rows), b: mos(cols, rows) })
          : "",
      ].filter(Boolean)
    : []
  const avvisoSalva =
    prova || !pc
      ? null
      : pc.project_id !== null
        ? t("planner.save.same", { id: r.name })
        : pc.other_setups.length
          ? t("planner.save.other", {
              id: r.name,
              altro: pc.other_setups.join(t("unit.and")),
              setup: nomeSetup,
            })
          : null
  const inCorso =
    progetto && !prova
      ? {
          id: progetto.id,
          pct: progetto.done_pct ?? 0,
          l:
            progetto.goal_s === null
              ? t("planner.save.running.noGoal", {
                  fatte: oreEMinuti(progetto.done_s),
                  setup: nomeSetup,
                })
              : t("planner.save.running", {
                  fatte: oreEMinuti(progetto.done_s),
                  ob: oreEMinuti(progetto.goal_s),
                  setup: nomeSetup,
                }),
        }
      : null
  const statoL = {
    no_site: t("planner.save.state.noSite"),
    pending: t("planner.season.pending"),
    good: t("planner.season.good"),
    never: t("planner.save.state.never", { sito }),
    waiting: t("planner.season.waiting", { mese: meseDiRitorno }),
  }[stagione]
  // Rows outside the scheme, or a scheme the setup lacks: their filters, not the scheme (#134)
  const conObiettivo = pc?.filters.filter((x) => x.goal_s !== null) ?? []
  const fuori =
    conObiettivo.some((x) => x.added_by_hand) ||
    !pc?.schemes.some((s) => s.scheme === pc.scheme && s.offered)
  const nomeDelleRighe = !pc
    ? ""
    : fuori && conObiettivo.length
      ? conObiettivo.map((x) => x.filter_name ?? t(SCHEMI.no_filter)).join(", ")
      : maiuscola(t(SCHEMI[pc.scheme]))
  const righeEOre = pc ? `${nomeDelleRighe} ${oreEMinuti(pc.total_s ?? 0)}` : ""
  const riassunto = pc
    ? (prova
        ? t("planner.save.summary.trial")
        : pc.reason === "no_goal"
          ? t("planner.save.summary.noGoal")
          : pc.reason === "no_hours"
            ? t("planner.save.summary.noHours")
            : "") +
      [
        r.name,
        prova && s0
          ? t("planner.frame.trial.short", { f: numero(Math.round(s0.focal_mm)) })
          : nomeSetup,
        gradi(rot),
        mos(cols, rows),
        righeEOre,
      ].join(" \u{00b7} ") +
      (prova ? "" : ` \u{00b7} ${statoL}`)
    : ""

  // tavola v84 990 `riassT`: the phone's line, without the object (its pill says it) and the season
  const inCorsoBreve =
    progetto && !prova
      ? progetto.goal_s === null
        ? t("planner.save.running.noGoal.short", { fatte: oreEMinuti(progetto.done_s) })
        : t("planner.save.running.short", {
            fatte: oreEMinuti(progetto.done_s),
            ob: oreEMinuti(progetto.goal_s),
          })
      : null
  const riassuntoBreve = pc
    ? (prova ? t("planner.save.summary.trial") : inCorsoBreve ? `${inCorsoBreve} \u{00b7} ` : "") +
      [
        prova && s0
          ? t("planner.frame.trial.short", { f: numero(Math.round(s0.focal_mm)) })
          : nomeSetup,
        mos(cols, rows),
        righeEOre,
      ].join(" \u{00b7} ")
    : ""

  const adatta = () => setZoom(1)
  const ingrandisci = (per: number) => setZoom((z) => neiLimiti(neiLimiti(z) * per))
  const tasto = (e: KeyboardEvent<HTMLDivElement>) => {
    const azione: Record<string, () => void> = {
      "[": () => ruota(rot - 1),
      "]": () => ruota(rot + 1),
      "+": () => ingrandisci(ZOOM.passo),
      "=": () => ingrandisci(ZOOM.passo),
      "-": () => ingrandisci(1 / ZOOM.passo),
      a: adatta,
      A: adatta,
      // a button inside the sky keeps its own Enter
      ...(e.target === e.currentTarget && { Enter: cielo.guardaAlCentro }),
    }
    const freccia = FRECCE[e.key]
    const passo = Math.min(box.w, box.h) * (e.shiftKey ? PASSO_FRECCIA.lungo : PASSO_FRECCIA.lento)
    const f = freccia ? () => cielo.spingi(freccia[0] * passo, freccia[1] * passo) : azione[e.key]
    if (f) {
      e.preventDefault()
      f()
    }
  }

  // Esc on document (tavola `_esc`): closes what is here, then the open popover, else back
  const { qui, chiudi } = cielo.oggetti
  const chiudiQui = () => {
    chiudi()
    if (qui?.tasti) tela.current?.focus()
  }
  const ultimo = useRef(chiudiQui)
  useEffect(() => {
    ultimo.current = chiudiQui
  })
  const quiAperto = qui !== null
  useEffect(() => {
    const esc = (e: globalThis.KeyboardEvent) => {
      if (e.key !== "Escape") return
      if (quiAperto) ultimo.current()
      else if (pop) setPop(null)
      else onTorna()
    }
    document.addEventListener("keydown", esc)
    return () => document.removeEventListener("keydown", esc)
  }, [quiAperto, pop, onTorna])

  // ---- the popovers' gestures
  const apriProva = () => {
    const f = rigs.find((x) => x.id === rig)?.focal_mm
    if (dati.focale === "" && f) setDati({ ...dati, focale: String(f) })
    setPop("trial")
  }
  const cambiaProva = (p: Prova) => {
    if (p.camera !== dati.camera) nuovoPiano()
    setDati(p)
  }
  const usaProva = trial
    ? () => {
        setProva(true)
        setPop(null)
        nuovoPiano()
      }
    : null
  const lasciaProva = () => {
    setProva(false)
    setPop(null)
    nuovoPiano()
  }
  const cambiaMosaico = (m: { cols: number; rows: number; ov: number }) =>
    setCambi({ ...cambi, cols: m.cols, rows: m.rows, ov: m.ov })
  const cambiaSchema = (s: Schema) => {
    setSchema(s)
    setRigheCrea(null)
  }

  return {
    r,
    tela,
    box,
    d,
    tasto,
    adatta,
    /** A wheel's turn over the sky (tavola v139: the wheel zooms). */
    rotella: (e: WheelEvent<HTMLDivElement>) => ingrandisci(1.0015 ** -e.deltaY),
    cielo,
    chiudiQui,
    /** What "Inquadra questo" keeps: the rig, or the trial setup. */
    setupInUso: { rig, prova: prova ? dati : null },
    /** "Rimetti al centro", when the field's centre is not on the object; else null. */
    ricentra: lontani({ ra, dec }, sede) ? () => muoviCentro(sede) : null,
    nota,
    campo,
    s0,
    s2: prova ? null : s2,
    prova,
    rot,
    ruota,
    cols,
    rows,
    ov,
    mos,
    nomeSetup,
    oraL,
    adesso,
    inq,
    pop,
    setPop,
    oggettoL,
    campoL,
    centroL,
    copiaL,
    righe,
    campi,
    confronti,
    vaiSetup,
    dati,
    idSensore,
    gruppi,
    sensori,
    anteprima,
    apriProva,
    cambiaProva,
    usaProva,
    lasciaProva,
    tornaA: rig !== null ? titolo(rig) : null,
    cambiaMosaico,
    nomeScritto,
    setNome,
    due,
    crea,
    pc,
    prio,
    cambiaSchema,
    setRigheCrea,
    cambiaStelle: (on: boolean, righe: RigaChiesta[] | null) => setStelleCrea({ on, righe }),
    setPriorita,
    avvisoSalva,
    inCorso,
    riassunto,
    riassuntoBreve,
    stagione,
    meseDiRitorno,
    salvataggio,
    cambiSalva,
  }
}

// Inquadratura's state and gestures, handed to the desktop page and the phone sheet alike.
export type Inquadra = ReturnType<typeof useInquadra>
