import { type CSSProperties, type KeyboardEvent, useEffect, useRef, useState } from "react"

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
import type { components } from "./api/schema"
import { Avviso, type SegnoAvviso } from "./componenti/Avviso"
import { Scheletro } from "./componenti/Scheletro"
import { cieloOre, gradi, nomeDelMese, numero, oreEMinuti, t } from "./i18n"
import { campoScritto, misuraAngolare, puntoDiAdesso } from "./PlannerDati"
import type { Salvataggio } from "./api/salvataggio"
import { CartaDeiMesi, CartaDelProgetto, stagioneDi } from "./PlannerInquadraColonna"
import {
  CartaDellePose,
  type Priorita,
  type RigaChiesta,
  type Schema,
  SCHEMI,
} from "./PlannerInquadraPose"
import { CartaDelSalva } from "./PlannerInquadraSalva"
import { PlannerInquadraSchema, disponi, passoDellaGriglia } from "./PlannerInquadraSchema"
import { CartaDelloSchema, GIRO, RigaDellaRotazione } from "./PlannerInquadraComandi"
import {
  type Prova,
  type RigaSetup,
  SceltaDelMosaico,
  SceltaDelSetup,
  SetupVirtuale,
  frameDelSetup,
  notaDelSeeing,
} from "./PlannerInquadraSetup"
import { PlannerInquadraStanotte, VETRO } from "./PlannerInquadraStanotte"

type Notte = components["schemas"]["TonightOut"]
type Rig = components["schemas"]["RigOnPage"]
type Cambi = { rot?: number; cols?: number; rows?: number; ov?: number }

// [C N.I.N.A. Framing Assistant: overlapPercentage = 0.2], FrameIn's default
const SOVRAPPOSIZIONE = 20
// [T] Planner v84 539: zoom bounds of the plane, here around the fitted scale
const ZOOM = { min: 0.25, max: 8, passo: 1.25 }

const giro = (r: number) => ((Math.round(r) % GIRO) + GIRO) % GIRO
// the field the backend writes from focal and sensor, not the one measured on solved frames
const haCampo = (r: Rig) => r.numbers?.field.width != null && r.numbers.field.height != null

/**
 * **Planner > Inquadratura** (tavola v84 143-249), desktop: the object in the field of a setup
 * without the sky map (planner.md, "Schema senza carta"). The shapes, fits, sampling, months and
 * names come from `/planner/object/{key}` and its `frame` and `create`.
 */
export function PlannerInquadra({
  oggetto,
  setupIniziale,
  notte,
  sito,
  oreMese,
  onTorna,
}: {
  oggetto: PlannerObject
  /** The rig the entry asks (`?setup=`, Progetti, Archivio); null: the project's, the frames'. */
  setupIniziale: number | null
  notte: Notte | undefined
  sito: string
  oreMese: number
  onTorna: () => void
}) {
  const key = oggetto.row.key
  const gear = useSetupDellAttrezzatura()
  const rigs = gear.data?.rigs ?? []
  const [rigScelto, setRigScelto] = useState<number | null>(setupIniziale)
  const [prova, setProva] = useState(false)
  const [dati, setDati] = useState<Prova>({ focale: "", fattore: 1, sensore: null, camera: "mono" })
  const [confronto, setConfronto] = useState<number | null>(null)
  const [cambi, setCambi] = useState<Cambi>({})
  const [inqOk, setInqOk] = useState(false)
  const [pop, setPop] = useState<null | "setup" | "trial" | "mos">(null)
  const [snAperto, setSnAperto] = useState(false)
  const [zoom, setZoom] = useState(1)
  const [nome, setNome] = useState<string | null>(null)
  // Crea's rows as the gestures left them; null: Crea's proposal (a new setup or scheme)
  const [righeCrea, setRigheCrea] = useState<RigaChiesta[] | null>(null)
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
  const ov = cambi.ov ?? base?.overlap_pct ?? SOVRAPPOSIZIONE
  const centro = { ra_deg: base?.ra_deg ?? null, dec_deg: base?.dec_deg ?? null }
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
      cols,
      rows,
    },
    prova ? trial !== null : rig !== null,
  )
  const nuovoPiano = () => {
    setRigheCrea(null)
    setSchema(null)
    setPriorita(null)
  }

  const nomeSetup = prova ? t("planner.frame.trial") : titolo(rig)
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
              .join(t("planner.plan.two.and")),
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
  const mos = (c: number, r: number) =>
    t("planner.frame.mosaic.grid", { c: numero(c), r: numero(r) })
  let inq: { segno: string; l: string; sub: string; az: string | null; on: () => void } | null =
    null
  if (B0 && trovato) {
    const mosT =
      B0.cols * B0.rows > 1 ? t("planner.framing.mosaic", { m: mos(B0.cols, B0.rows) }) : ""
    const mosso = [
      rot !== B0.rotation_deg
        ? t("planner.framing.moved.rotation", { a: gradi(B0.rotation_deg), b: gradi(rot) })
        : "",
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
          segno: inqOk ? "\u{2713}" : "\u{25ce}",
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
      nome: r.title ?? "",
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
        { id: null as number | null, l: t("planner.setup.compare.none") },
        ...conCampo.filter((r) => r.id !== rig).map((r) => ({ id: r.id, l: r.title ?? "" })),
      ].map((x) => ({ l: x.l, sel: confronto === x.id, on: () => setConfronto(x.id) }))

  // ---- the canvas
  const punti = [
    ...(s0?.panels.flat() ?? []),
    ...(campo.data?.outline ?? []),
    ...(paragone.data?.setups[0]?.panels.flat() ?? []),
  ]
  const d = disponi(box.w, box.h, punti, zoom)
  const adesso = puntoDiAdesso(oggetto.track)
  const senzaSito = oggetto.state === "no_site"
  const oraL = senzaSito
    ? t("planner.season.noSite")
    : adesso
      ? gradi(adesso.altitude_deg)
      : "\u{2014}"
  const errore = campo.isError ? (campo.error.message as ErroreCampo) : null
  const nota: { segno: SegnoAvviso; l: string; riprova?: () => void } | null = gear.isError
    ? { segno: "!", l: t("planner.failed"), riprova: () => void gear.refetch() }
    : rig === null && !prova && gear.isSuccess
      ? { segno: "?", l: t("planner.frame.noField") }
      : errore === "not_found"
        ? { segno: "?", l: t("archive.gone") }
        : errore === "no_field"
          ? { segno: "?", l: t("planner.frame.noField") }
          : errore === "failed"
            ? { segno: "!", l: t("planner.failed"), riprova: () => void campo.refetch() }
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
    ? t("planner.frame.schema.field", {
        setup: nomeSetup,
        campo: campoScritto(s0.total_width_deg, s0.total_height_deg),
      }) + (s2 && !prova ? t("planner.frame.schema.dashed", { setup: titolo(confronto) }) : "")
    : ""
  const ra = centro.ra_deg ?? r.ra_deg
  const dec = centro.dec_deg ?? r.dec_deg

  // ---- Salva (tavola v84 966-993): POST a new project, PATCH this setup's
  const pc = crea.data
  const stagione = stagioneDi(oggetto)
  const meseDiRitorno = oggetto.back_month ? nomeDelMese(oggetto.back_month) : ""
  const prio = priorita ?? pc?.priority ?? "medium"
  const pannelli = pc?.panels ?? 1
  // A mosaic's goals go to every panel, equal (planner_create `_SAVED`); one field: panel 0
  type RigaCrea = NonNullable<typeof pc>["filters"][number]
  const obiettivo = (x: RigaCrea, panel: number) => ({
    filter: x.filter_name,
    panel,
    goal_s: x.goal_s,
    exposure_s: x.exposure_s,
    gain: x.gain,
    offset: x.offset,
    binning: x.binning,
  })
  const numeri = pannelli > 1 ? Array.from({ length: pannelli }, (_, i) => i + 1) : [0]
  const perPannello = (rr: RigaCrea[]) => rr.flatMap((x) => numeri.map((n) => obiettivo(x, n)))
  // Star frames are no goal of the project: the whole field
  const stelle = pc?.stars ? pc.star_filters.map((x) => obiettivo(x, 0)) : []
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
              altro: pc.other_setups.join(t("planner.plan.two.and")),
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
    noSite: t("planner.save.state.noSite"),
    good: t("planner.season.good"),
    never: t("planner.save.state.never", { sito }),
    waiting: t("planner.season.waiting", { mese: meseDiRitorno }),
  }[stagione]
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
        `${t(SCHEMI[pc.scheme])} ${oreEMinuti(pc.total_s ?? 0)}`,
      ].join(" \u{00b7} ") +
      (prova ? "" : ` \u{00b7} ${statoL}`)
    : ""

  const tasto = (e: KeyboardEvent<HTMLDivElement>) => {
    const azione: Record<string, () => void> = {
      "[": () => ruota(rot - 1),
      "]": () => ruota(rot + 1),
      "+": () => setZoom(Math.min(ZOOM.max, zoom * ZOOM.passo)),
      "=": () => setZoom(Math.min(ZOOM.max, zoom * ZOOM.passo)),
      "-": () => setZoom(Math.max(ZOOM.min, zoom / ZOOM.passo)),
      a: () => setZoom(1),
      A: () => setZoom(1),
    }
    const f = azione[e.key]
    if (f) {
      e.preventDefault()
      f()
    }
  }

  // Esc on document (tavola `_esc`): closes the open popover, else back to the sky
  useEffect(() => {
    const esc = (e: globalThis.KeyboardEvent) => {
      if (e.key !== "Escape") return
      if (pop) setPop(null)
      else onTorna()
    }
    document.addEventListener("keydown", esc)
    return () => document.removeEventListener("keydown", esc)
  }, [pop, onTorna])

  const fondoCielo: CSSProperties = {
    position: "absolute",
    left: 0,
    top: 0,
    bottom: 0,
    right: 436,
    borderRadius: "var(--raggio-carta)",
    overflow: "hidden",
    background: "var(--cielo)",
    color: "var(--cielo-testo)",
    isolation: "isolate",
    userSelect: "none",
  }

  return (
    <div
      style={{
        position: "absolute",
        inset: 0,
        zIndex: 3,
        background: "var(--telaio)",
        color: "var(--testo)",
        fontFamily: "var(--carattere)",
      }}
    >
      <div style={fondoCielo}>
        <div
          ref={tela}
          role="application"
          tabIndex={0}
          onKeyDown={tasto}
          aria-label={t("planner.frame.aria", { id: r.name })}
          style={{ position: "absolute", inset: 0, outlineOffset: -4 }}
        >
          {s0 && box.w > 0 && (
            <PlannerInquadraSchema
              contorno={campo.data?.outline ?? []}
              campo={s0}
              confronto={prova ? null : s2}
              d={d}
              larghezza={box.w}
              altezza={box.h}
              rotazione={rot}
              onRotazione={ruota}
              etichetta={t("planner.frame.label", {
                setup: nomeSetup,
                campo: campoScritto(s0.width_deg, s0.height_deg),
              })}
              centro={t("planner.frame.centre", { cielo: cieloOre(ra, dec) })}
            />
          )}
          {(nota || !s0) && (
            <div
              style={{
                position: "absolute",
                left: "50%",
                top: "45%",
                transform: "translate(-50%,-50%)",
                width: 360,
              }}
            >
              {nota ? (
                <Avviso
                  segno={nota.segno}
                  titolo={nota.l}
                  {...(nota.riprova && { azione: t("action.retry"), onAzione: nota.riprova })}
                />
              ) : (
                <Scheletro
                  testo={t("planner.frame.loading")}
                  griglia="minmax(0,1fr)"
                  carte={[{ h: "120px", blocchi: [{ h: "16px", w: "60%" }, { flex: "1" }] }]}
                />
              )}
            </div>
          )}
        </div>

        <div
          style={{
            position: "absolute",
            top: 16,
            left: 16,
            right: 16,
            display: "flex",
            alignItems: "flex-start",
            justifyContent: "space-between",
            gap: 8,
            flexWrap: "wrap",
            zIndex: 5,
            pointerEvents: "none",
          }}
        >
          <div
            style={{
              display: "flex",
              flexDirection: "column",
              alignItems: "flex-start",
              gap: 8,
              flex: "1 1 220px",
              minWidth: 0,
              pointerEvents: "auto",
            }}
          >
            <span style={{ display: "flex", gap: 8, alignItems: "center", maxWidth: "100%" }}>
              <button
                type="button"
                onClick={onTorna}
                className="al-bottone al-bottone--vetro al-bottone--piccolo"
                style={{ flex: "none" }}
                title={t("planner.frame.back.title")}
              >
                {t("planner.frame.back")}
              </button>
              <span
                style={{
                  ...VETRO,
                  display: "flex",
                  alignItems: "center",
                  gap: 10,
                  height: 40,
                  minWidth: 0,
                  overflow: "hidden",
                  padding: "0 16px",
                  boxSizing: "border-box",
                  borderRadius: 999,
                  color: "var(--bianco)",
                  fontSize: 14,
                }}
              >
                <b style={{ fontWeight: 600, whiteSpace: "nowrap", flex: "none" }}>{r.name}</b>
                {r.common_name && (
                  <span
                    style={{
                      minWidth: 0,
                      whiteSpace: "nowrap",
                      overflow: "hidden",
                      textOverflow: "ellipsis",
                      color: "var(--cielo-testo-2)",
                    }}
                  >
                    {r.common_name}
                  </span>
                )}
                <span style={{ whiteSpace: "nowrap", fontVariantNumeric: "tabular-nums" }}>
                  {oraL}
                </span>
              </span>
            </span>
            <span style={{ display: "flex", gap: 8, alignItems: "center", flexWrap: "wrap" }}>
              <button
                type="button"
                className="al-bottone al-bottone--vetro"
                onClick={() => setPop(pop === "setup" ? null : "setup")}
                aria-haspopup="listbox"
                aria-expanded={pop === "setup"}
                style={{
                  display: "flex",
                  alignItems: "center",
                  gap: 8,
                  boxShadow: prova
                    ? "inset 0 0 0 1.5px var(--cielo-accento)"
                    : "inset 0 0 0 1px rgba(255,255,255,.14)",
                }}
              >
                <span style={{ color: "var(--cielo-testo-2)" }}>{t("planner.frame.setup")}</span>
                <b style={{ fontWeight: 600, whiteSpace: "nowrap" }}>{nomeSetup}</b>
                {s0 && (
                  <span
                    style={{ color: "var(--cielo-testo-2)", fontVariantNumeric: "tabular-nums" }}
                  >
                    {campoScritto(s0.width_deg, s0.height_deg)}
                  </span>
                )}
                <span aria-hidden="true" style={{ fontSize: 9, color: "var(--cielo-testo-2)" }}>
                  {"\u{25be}"}
                </span>
              </button>
              {!snAperto && (
                <button
                  type="button"
                  onClick={() => setSnAperto(true)}
                  aria-expanded="false"
                  aria-label={t("planner.frame.tonight.open.aria")}
                  className="al-bottone al-bottone--vetro al-bottone--piccolo"
                  style={{ flex: "none" }}
                >
                  {t("planner.frame.tonight.open")}
                </button>
              )}
            </span>
            {inq && (
              <span
                role="note"
                style={{
                  ...VETRO,
                  display: "flex",
                  alignItems: "center",
                  gap: 10,
                  maxWidth: 480,
                  minHeight: 44,
                  padding: "4px 4px 4px 14px",
                  boxSizing: "border-box",
                  borderRadius: 22,
                  color: "var(--bianco)",
                  fontSize: 13,
                }}
              >
                <span
                  aria-hidden="true"
                  style={{ flex: "none", fontWeight: 700, color: "var(--cielo-accento)" }}
                >
                  {inq.segno}
                </span>
                <span
                  style={{
                    display: "flex",
                    flexDirection: "column",
                    minWidth: 0,
                    flex: 1,
                    lineHeight: 1.3,
                    padding: "4px 0",
                  }}
                >
                  <b style={{ fontWeight: 600 }}>{inq.l}</b>
                  <span style={{ fontSize: 12, color: "var(--cielo-testo-2)", textWrap: "pretty" }}>
                    {inq.sub}
                  </span>
                </span>
                {inq.az && (
                  <button
                    type="button"
                    onClick={inq.on}
                    className="al-bottone al-bottone--piccolo"
                    style={
                      inq.segno === "!"
                        ? {
                            flex: "none",
                            background: "rgba(255,255,255,.16)",
                            color: "var(--bianco)",
                          }
                        : {
                            flex: "none",
                            background: "var(--cielo-accento)",
                            color: "var(--cielo-accento-testo)",
                          }
                    }
                  >
                    {inq.az}
                  </button>
                )}
              </span>
            )}
          </div>
          <div
            style={{
              display: "flex",
              gap: 8,
              flex: "none",
              marginLeft: "auto",
              pointerEvents: "auto",
            }}
          >
            <button
              type="button"
              className="al-bottone al-bottone--vetro"
              onClick={() => setZoom(1)}
              aria-label={t("planner.frame.adapt.aria")}
              style={{ display: "flex", alignItems: "center", gap: 6 }}
            >
              <svg
                width="15"
                height="15"
                viewBox="0 0 24 24"
                fill="none"
                stroke="currentColor"
                strokeWidth="2"
                strokeLinecap="round"
                aria-hidden="true"
              >
                <path d="M4 9V4h5M20 9V4h-5M4 15v5h5M20 15v5h-5" />
              </svg>
              {t("planner.frame.adapt")}
            </button>
          </div>
        </div>

        {snAperto && (
          <PlannerInquadraStanotte
            oggetto={oggetto}
            notte={notte}
            adesso={adesso ? gradi(adesso.altitude_deg) : null}
            onChiudi={() => setSnAperto(false)}
          />
        )}

        <RigaDellaRotazione
          rot={rot}
          onRuota={ruota}
          mosaico={mos(cols, rows)}
          mosaicoAperto={pop === "mos"}
          onMosaico={() => setPop(pop === "mos" ? null : "mos")}
        />
        <CartaDelloSchema
          campo={s0}
          griglia={passoDellaGriglia(d)}
          oggetto={oggettoL}
          setup={campoL}
        />
        {pop === "setup" && (
          <SceltaDelSetup
            righe={righe}
            carico={campi.some((q) => q.isPending)}
            seeing={notaDelSeeing(campo.data, sito)}
            confronto={confronti}
            onSetup={vaiSetup}
            prova={prova}
            onProva={() => {
              const f = rigs.find((x) => x.id === rig)?.focal_mm
              if (dati.focale === "" && f) setDati({ ...dati, focale: String(f) })
              setPop("trial")
            }}
            onChiudi={() => setPop(null)}
          />
        )}
        {pop === "trial" && (
          <SetupVirtuale
            prova={{ ...dati, sensore: idSensore }}
            onProva={(d) => {
              if (d.camera !== dati.camera) nuovoPiano()
              setDati(d)
            }}
            gruppi={gruppi}
            sensoriCarico={sensori.isPending}
            campo={anteprima.data?.setups[0] ?? null}
            onUsa={
              trial
                ? () => {
                    setProva(true)
                    setPop(null)
                    nuovoPiano()
                  }
                : null
            }
            tornaA={rig !== null ? titolo(rig) : null}
            onTorna={() => {
              setProva(false)
              setPop(null)
              nuovoPiano()
            }}
            onChiudi={() => setPop(null)}
          />
        )}
        {pop === "mos" && (
          <SceltaDelMosaico
            cols={cols}
            rows={rows}
            sovrapposizione={ov}
            campo={s0}
            onMosaico={(m) => setCambi({ ...cambi, cols: m.cols, rows: m.rows, ov: m.ov })}
            onChiudi={() => setPop(null)}
          />
        )}
      </div>

      <aside
        aria-label={t("planner.plan.aria", { id: r.name })}
        style={{
          position: "absolute",
          top: 0,
          right: 0,
          bottom: 0,
          width: 424,
          display: "flex",
          flexDirection: "column",
          gap: 10,
          overflow: "auto",
        }}
      >
        <CartaDelProgetto nome={nomeScritto} onNome={setNome} due={due} />
        <CartaDeiMesi
          oggetto={oggetto}
          sito={sito}
          oreMese={oreMese}
          meseMigliore={crea.data?.best_month ?? null}
        />
        {pc ? (
          <CartaDellePose
            proposta={pc}
            prova={prova}
            sito={sito}
            setup={nomeSetup}
            priorita={prio}
            onSchema={(s) => {
              setSchema(s)
              setRigheCrea(null)
            }}
            onRighe={setRigheCrea}
            onPriorita={setPriorita}
          />
        ) : crea.isError ? (
          <Avviso
            segno="!"
            titolo={t("planner.failed")}
            azione={t("action.retry")}
            onAzione={() => void crea.refetch()}
          />
        ) : (
          <Scheletro
            testo={t("planner.crea.loading")}
            griglia="minmax(0,1fr)"
            carte={[{ h: "240px", blocchi: [{ h: "16px", w: "40%" }, { flex: "1" }] }]}
          />
        )}
        <CartaDelSalva
          proposta={pc}
          avviso={avvisoSalva}
          inCorso={inCorso}
          riassunto={riassunto}
          stagione={stagione}
          mese={meseDiRitorno}
          salvataggio={salvataggio}
          cambi={cambiSalva}
        />
      </aside>
    </div>
  )
}
