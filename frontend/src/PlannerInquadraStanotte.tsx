import type { CSSProperties } from "react"
import { Link } from "react-router"

import type { PlannerObject } from "./api/planner"
import type { components } from "./api/schema"
import { lunaPerFiltro, meridianoDi, OreSottoLaCurva } from "./CieloNotte"
import { ZENIT_DEG } from "./disegnoDellaLuna"
import { giornoEMese, gradi, oraDelSito, t } from "./i18n"
import { asseDellaNotte, percorso, verso } from "./PlannerDati"

type Notte = components["schemas"]["TonightOut"]

// [T] Planner v84 1038: 600 x 200, from the horizon to the zenith
const W = 600
const H = 200
const Y = (a: number) => H - (Math.max(0, Math.min(ZENIT_DEG, a)) / ZENIT_DEG) * H

export const VETRO: CSSProperties = {
  background: "var(--vetro)",
  backdropFilter: "var(--vetro-filtro)",
  WebkitBackdropFilter: "var(--vetro-filtro)",
  boxShadow: "inset 0 0 0 1px var(--vetro-bordo)",
}

type Riga = { l: string; v: string }

/** The curve's pieces on the 600 x 200 box: dark band, line of now, path. */
function curvaDi(oggetto: PlannerObject, notte: Notte | undefined, adesso: string | null) {
  const { x } = asseDellaNotte(oggetto.track, W)
  const buio = notte?.chart
  const bx = buio?.dark_from ? x(buio.dark_from) : 0
  const bw = buio?.dark_from && buio.dark_until ? x(buio.dark_until) - bx : 0
  // The line of now only inside the night the track covers (adesso is null outside)
  const xOra = adesso !== null ? x(new Date().toISOString()) : null
  return { bx, bw, xOra, d: percorso(oggetto.track, x, Y) }
}

type Colori = { buio: string; tenue: string; area: string; linea: string; ora: string }

// [T] Planner v84 1043 on paper, 166-177 on the sky's glass
const SU_CARTA: Colori = {
  buio: "var(--carta-2)",
  tenue: "var(--tenue)",
  area: "var(--accento-14)",
  linea: "var(--accento)",
  ora: "var(--testo)",
}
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
  ore,
}: {
  oggetto: PlannerObject
  notte: Notte | undefined
  adesso: string | null
  altezza: number
  colori: Colori
  ore?: CSSProperties
}) {
  const { bx, bw, xOra, d } = curvaDi(oggetto, notte, adesso)
  const yMin = Y(oggetto.altitude_deg ?? 0)
  return (
    <div style={{ display: "flex", flexDirection: "column", gap: 3 }}>
      <svg
        viewBox={`0 0 ${W} ${H}`}
        preserveAspectRatio="none"
        role="img"
        aria-label={t("planner.frame.tonight.curve")}
        style={{ width: "100%", height: altezza, display: "block", overflow: "visible" }}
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
      <OreSottoLaCurva traccia={oggetto.track} stile={ore} />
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
    <span key={r.l} style={{ display: "flex", justifyContent: "space-between", gap: 12, fontSize }}>
      <span style={etichetta}>{r.l}</span>
      <span style={{ textAlign: "right" }}>{r.v}</span>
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
          { l: t("planner.night.moon"), v: lunaPerFiltro(oggetto, notte) },
          { l: t("planner.night.meridian"), v: meridianoDi(oggetto) },
        ]
  return (
    <section
      aria-label={t("planner.frame.tonight.title")}
      style={{
        display: "flex",
        flexDirection: "column",
        gap: 8,
        padding: "16px 0",
        borderBottom: "1px solid var(--linea)",
      }}
    >
      <span
        style={{
          display: "flex",
          justifyContent: "space-between",
          alignItems: "baseline",
          gap: 10,
        }}
      >
        <span style={{ display: "flex", flexDirection: "column" }}>
          <b style={{ fontSize: 16, fontWeight: 600 }}>{t("planner.frame.tonight.title")}</b>
          <span style={{ fontSize: 12, color: "var(--tenue)" }}>
            {senzaSito
              ? t("planner.frame.tonight.noSite")
              : t("planner.frame.tonight.now", { ora: adesso ?? "\u{2014}" })}
          </span>
        </span>
        {oggetto.night && (
          <span style={{ fontSize: 12, color: "var(--tenue)" }}>{giornoEMese(oggetto.night)}</span>
        )}
      </span>
      {!senzaSito && traccia.length > 1 && (
        <Curva oggetto={oggetto} notte={notte} adesso={adesso} altezza={96} colori={SU_CARTA} />
      )}
      <Righe righe={righe} fontSize={14} etichetta={{ flex: "none", color: "var(--tenue)" }} />
      {senzaSito && (
        <Link
          to="/impostazioni/siti"
          className="al-bottone al-bottone--tenue"
          style={{ alignSelf: "flex-start" }}
        >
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
    <section
      aria-label={t("planner.frame.tonight.title")}
      style={{
        ...VETRO,
        position: "absolute",
        top: 64,
        right: 16,
        width: 300,
        boxSizing: "border-box",
        zIndex: 4,
        borderRadius: 22,
        padding: "12px 16px",
        display: "flex",
        flexDirection: "column",
        gap: 6,
        color: "var(--bianco)",
        boxShadow: "inset 0 0 0 1px var(--vetro-bordo), var(--ombra-vetro)",
      }}
    >
      <span
        style={{
          display: "flex",
          justifyContent: "space-between",
          alignItems: "baseline",
          gap: 10,
        }}
      >
        <button
          type="button"
          onClick={onChiudi}
          aria-expanded="true"
          aria-label={t("planner.frame.tonight.close.aria")}
          style={{
            display: "flex",
            alignItems: "center",
            gap: 6,
            minHeight: 32,
            padding: 0,
            border: 0,
            background: "transparent",
            color: "inherit",
            font: "inherit",
            fontSize: 15,
            fontWeight: 600,
            cursor: "pointer",
          }}
        >
          {t("planner.frame.tonight.close")}
        </button>
        <span style={{ fontSize: 12, color: "var(--cielo-tenue)" }}>
          {senzaSito
            ? t("planner.frame.tonight.noSite")
            : t("planner.frame.tonight.now", { ora: adesso ?? "\u{2014}" })}
        </span>
      </span>
      {!senzaSito && traccia.length > 1 && (
        <Curva
          oggetto={oggetto}
          notte={notte}
          adesso={adesso}
          altezza={52}
          colori={SUL_VETRO}
          ore={{ height: 13, fontSize: 10, color: "var(--cielo-tenue)" }}
        />
      )}
      <Righe righe={righe} fontSize={13} etichetta={{ color: "var(--cielo-tenue)" }} />
      {senzaSito && (
        <Link
          to="/impostazioni/siti"
          style={{
            alignSelf: "flex-start",
            minHeight: 32,
            display: "flex",
            alignItems: "center",
            fontSize: 13,
            fontWeight: 600,
            color: "var(--cielo-accento)",
          }}
        >
          {t("planner.frame.tonight.addSite")}
        </Link>
      )}
    </section>
  )
}
