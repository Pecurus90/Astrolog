import type { CSSProperties } from "react"
import { Link } from "react-router"

import type { PlannerObject } from "./api/planner"
import type { TonightOut as Notte } from "./api/tipi"
import { ZENIT_DEG } from "./disegnoDellaLuna"
import { giornoEMese, gradi, numero, oraDelSito, t } from "./i18n"
import { asseDellaNotte, buioSulGrafico, oreDellAsse, percorso, verso } from "./PlannerDati"

// [T] Planner v84 1038: the night curve's box, 600 x 200
const W = 600
// Height of the night altitude chart, in its own units.
const H = 200
// Filter bands judged against the Moon: broadband, OIII, narrowband.
const BANDE = ["broad", "oiii", "narrow"] as const

/** "Luna, per il filtro": lit part and distance, then each band with or without the Moon. */
function lunaPerFiltro(oggetto: PlannerObject, notte: Notte | undefined): string {
  const luna = notte?.moon
  const d = oggetto.row.moon_deg
  if (!luna || d === null) return "\u2014"
  return [
    t("planner.night.moon.v", { pct: `${numero(luna.illumination_pct)}%`, luna: gradi(d) }),
    ...BANDE.map(
      (b) =>
        `${oggetto.moon_near.includes(b) ? "\u2715" : "\u2713"} ${t(`planner.night.moon.${b}`)}`,
    ),
  ].join(" \u00b7 ")
}

/** "Passa al meridiano": hour, altitude and direction, or not tonight. */
function meridianoDi(oggetto: PlannerObject): string {
  const m = oggetto.transit
  if (oggetto.state !== "ready") return "\u2014"
  return m
    ? t("planner.night.meridian.v", {
        ora: oraDelSito(m.at),
        alt: gradi(m.altitude_deg),
        dir: verso(m.toward),
      })
    : t("planner.night.meridian.none")
}

/** The hours under a night curve; on the sky's glass smaller and in its faint colour. */
function OreSottoLaCurva({ traccia, vetro }: { traccia: PlannerObject["track"]; vetro: boolean }) {
  return (
    <div className={vetro ? "al-plan__blocco-14" : "al-plan__blocco-7"}>
      {oreDellAsse(traccia, 2).map((o) => (
        <span
          key={o.x}
          className="al-plan__strato-80 app-ora-x"
          style={{ "--ora-x": o.x } as CSSProperties}
        >
          {o.l}
        </span>
      ))}
    </div>
  )
}

// y on the altitude chart of an altitude in degrees, clamped from horizon to zenith
const Y = (a: number) => H - (Math.max(0, Math.min(ZENIT_DEG, a)) / ZENIT_DEG) * H

// A label and value row under the curve: tonight's window, the highest point.
type Riga = { l: string; v: string }

/** The curve's pieces on the 600 x 200 box: dark band, line of now, path. */
function curvaDi(oggetto: PlannerObject, notte: Notte | undefined, adesso: string | null) {
  const { x } = asseDellaNotte(oggetto.track, W)
  const { bx, bw } = buioSulGrafico(notte, x)
  // The line of now only inside the night the track covers (adesso is null outside)
  const xOra = adesso !== null ? x(new Date().toISOString()) : null
  return { bx, bw, xOra, d: percorso(oggetto.track, x, Y) }
}

// The altitude chart's colours: dark band, faint lines, area, curve, now; paper or sky glass.
type Colori = { buio: string; tenue: string; area: string; linea: string; ora: string }

// [T] Planner v84 1043 on paper, 166-177 on the sky's glass
const SU_CARTA: Colori = {
  buio: "var(--carta-2)",
  tenue: "var(--tenue)",
  area: "var(--accento-14)",
  linea: "var(--accento)",
  ora: "var(--testo)",
}
// altitude chart colours over the sky's dark glass
const SUL_VETRO: Colori = {
  buio: "rgba(255,255,255,.07)",
  tenue: "var(--cielo-tenue)",
  area: "color-mix(in srgb, var(--cielo-accento) 16%, transparent)",
  linea: "var(--cielo-accento)",
  ora: "var(--cielo-testo)",
}

/** The curve with the dark, the minimum altitude and now, then its hours. */
function Curva({
  oggetto,
  notte,
  adesso,
  altezza,
  colori,
}: {
  oggetto: PlannerObject
  notte: Notte | undefined
  adesso: string | null
  altezza: number
  colori: Colori
}) {
  const { bx, bw, xOra, d } = curvaDi(oggetto, notte, adesso)
  const yMin = Y(oggetto.altitude_deg ?? 0)
  return (
    <div className="al-plan__colonna-16">
      <svg
        viewBox={`0 0 ${W} ${H}`}
        preserveAspectRatio="none"
        role="img"
        aria-label={t("planner.frame.tonight.curve")}
        className="al-plan__grafico-6"
        style={{ height: altezza }}
      >
        <rect x={bx} y={0} width={Math.max(0, bw)} height={H} fill={colori.buio} />
        <line
          x1={0}
          x2={W}
          y1={yMin}
          y2={yMin}
          stroke={colori.tenue}
          strokeWidth={1}
          strokeDasharray="3 4"
          vectorEffect="non-scaling-stroke"
        />
        <path d={`${d}L${W} ${H}L0 ${H}Z`} fill={colori.area} />
        <path
          d={d}
          fill="none"
          stroke={colori.linea}
          strokeWidth={2.5}
          strokeLinejoin="round"
          vectorEffect="non-scaling-stroke"
        />
        {xOra !== null && (
          <line
            x1={xOra}
            x2={xOra}
            y1={0}
            y2={H}
            stroke={colori.ora}
            strokeWidth={1.5}
            vectorEffect="non-scaling-stroke"
          />
        )}
      </svg>
      <OreSottoLaCurva traccia={oggetto.track} vetro={colori === SUL_VETRO} />
    </div>
  )
}

/** Label on the left, value on the right, one line each. */
function Righe({
  righe,
  fontSize,
  etichetta,
}: {
  righe: Riga[]
  fontSize: number
  etichetta: CSSProperties
}) {
  return righe.map((r) => (
    <span key={r.l} className="al-plan__riga-18" style={{ fontSize }}>
      <span style={etichetta}>{r.l}</span>
      <span className="al-plan__testo-17">{r.v}</span>
    </span>
  ))
}

/** Window and highest (tavola v84 1043 `R2`); no site or never up: one row that says so. */
function righeDiStanotte(oggetto: PlannerObject): Riga[] {
  const pronto = oggetto.state === "ready"
  const alto = oggetto.highest
  const finestra = oggetto.window
  if (oggetto.state === "no_site")
    return [{ l: t("planner.frame.tonight.site"), v: t("planner.frame.tonight.site.v") }]
  if (alto && alto.altitude_deg < 0)
    return [{ l: t("planner.frame.tonight.title"), v: t("planner.frame.tonight.never") }]
  return [
    {
      l: t("planner.night.window"),
      v: !pronto
        ? "\u{2014}"
        : finestra && finestra.length === 2
          ? `${oraDelSito(finestra[0] ?? "")} \u{2013} ${oraDelSito(finestra[1] ?? "")}`
          : t("planner.night.window.none"),
    },
    {
      l: t("planner.frame.tonight.highest"),
      v:
        pronto && alto
          ? t("planner.frame.tonight.highest.v", {
              ora: oraDelSito(alto.at),
              alt: gradi(alto.altitude_deg),
              dir: verso(alto.toward),
            })
          : "\u{2014}",
    },
  ]
}

/**
 * **Stanotte** in the phone's sheet (tavola v84 399-410, 1043-1044): the curve on paper, window
 * and highest, then the Moon per filter and the meridian.
 */
export function SezioneStanotte({
  oggetto,
  notte,
  adesso,
}: {
  oggetto: PlannerObject
  notte: Notte | undefined
  adesso: string | null
}) {
  const senzaSito = oggetto.state === "no_site"
  const traccia = oggetto.track
  const base = righeDiStanotte(oggetto)
  const mai = oggetto.highest !== null && oggetto.highest.altitude_deg < 0
  const righe =
    senzaSito || mai
      ? base
      : [
          ...base,
          { l: t("planner.criteria.moon"), v: lunaPerFiltro(oggetto, notte) },
          { l: t("planner.night.meridian"), v: meridianoDi(oggetto) },
        ]
  return (
    <section aria-label={t("planner.frame.tonight.title")} className="al-plan__colonna-48">
      <span className="al-plan__riga-33">
        <span className="al-plan__colonna-22">
          <b className="al-plan__testo-91">{t("planner.frame.tonight.title")}</b>
          <span className="al-plan__testo-7">
            {senzaSito
              ? t("state.noSite.word")
              : t("planner.frame.tonight.now", { ora: adesso ?? "\u{2014}" })}
          </span>
        </span>
        {oggetto.night && <span className="al-plan__testo-7">{giornoEMese(oggetto.night)}</span>}
      </span>
      {!senzaSito && traccia.length > 1 && (
        <Curva oggetto={oggetto} notte={notte} adesso={adesso} altezza={96} colori={SU_CARTA} />
      )}
      <Righe righe={righe} fontSize={14} etichetta={{ flex: "none", color: "var(--tenue)" }} />
      {senzaSito && (
        <Link to="/impostazioni/siti" className="al-bottone al-bottone--tenue al-plan__blocco-4">
          {t("planner.frame.tonight.addSite")}
        </Link>
      )}
    </section>
  )
}

/**
 * **Stanotte** over the Inquadratura (tavola v84 166-177): the object's curve with the dark, the
 * minimum altitude and now, the useful window and the highest. All from the object's card.
 */
export function PlannerInquadraStanotte({
  oggetto,
  notte,
  adesso,
  onChiudi,
}: {
  oggetto: PlannerObject
  notte: Notte | undefined
  /** "52 degrees", or null outside the night. */
  adesso: string | null
  onChiudi: () => void
}) {
  const senzaSito = oggetto.state === "no_site"
  const traccia = oggetto.track
  const righe = righeDiStanotte(oggetto)

  return (
    <section aria-label={t("planner.frame.tonight.title")} className="al-plan__strato-35">
      <span className="al-plan__riga-33">
        <button
          type="button"
          onClick={onChiudi}
          aria-expanded="true"
          aria-label={t("planner.frame.tonight.close.aria")}
          className="al-plan__riga-34"
        >
          {t("planner.frame.tonight.close")}
        </button>
        <span className="al-plan__testo-21">
          {senzaSito
            ? t("state.noSite.word")
            : t("planner.frame.tonight.now", { ora: adesso ?? "\u{2014}" })}
        </span>
      </span>
      {!senzaSito && traccia.length > 1 && (
        <Curva oggetto={oggetto} notte={notte} adesso={adesso} altezza={52} colori={SUL_VETRO} />
      )}
      <Righe righe={righe} fontSize={13} etichetta={{ color: "var(--cielo-tenue)" }} />
      {senzaSito && (
        <Link to="/impostazioni/siti" className="al-plan__riga-35">
          {t("planner.frame.tonight.addSite")}
        </Link>
      )}
    </section>
  )
}
