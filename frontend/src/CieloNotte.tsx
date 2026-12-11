import type { CSSProperties } from "react"
import { Link } from "react-router"

import type { PlannerObject } from "./api/planner"
import type { TonightOut as Notte } from "./api/tipi"
import { Carta } from "./componenti/Carta"
import type { Formato } from "./componenti/Tema"
import {
  gradi,
  mesiBrevi,
  nomeDelMese,
  numero,
  oraDelSito,
  oreEMinuti,
  t,
  numeroDelMese,
} from "./i18n"
import {
  altezzaDelMese,
  asseDellaNotte,
  oreDellAsse,
  percorso,
  periodo,
  verso,
} from "./PlannerDati"

// [T] CieloNotte v84 1016 and Planner v84 1038: the night curve's box, 600 x 200
export const W = 600
// Height of the night altitude chart, in its own units.
export const H = 200
// Vertical position on the night chart of an altitude in degrees, clamped to -5..90.
const Y = (a: number) => ((90 - Math.max(-5, Math.min(90, a))) / 95) * H
// [T] CieloNotte v84 1025: the altitude scale's marks
const TACCHE = [90, 60, 30, 0]
// Filter bands judged against the Moon: broadband, OIII, narrowband.
const BANDE = ["broad", "oiii", "narrow"] as const

/** The dark band on the night curve's box: where it starts and how wide, 0 without a dark. */
export function buioSulGrafico(
  notte: Notte | undefined,
  x: (iso: string) => number,
): { bx: number; bw: number } {
  const buio = notte?.chart
  const bx = buio?.dark_from ? x(buio.dark_from) : 0
  const bw = buio?.dark_from && buio.dark_until ? x(buio.dark_until) - bx : 0
  return { bx, bw }
}

/** A month's label in two lines, its last word below: "2 h" over "45", "19" over "min". */
function dueRighe(testo: string): string[] {
  const i = testo.lastIndexOf(" ")
  return i < 0 ? [testo] : [testo.slice(0, i), testo.slice(i + 1)]
}

/** "Luna, per il filtro": lit part and distance, then each band with or without the Moon. */
export function lunaPerFiltro(oggetto: PlannerObject, notte: Notte | undefined): string {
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
export function meridianoDi(oggetto: PlannerObject): string {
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

/** The hours under a night curve; the sky's glass passes its smaller type and colour. */
export function OreSottoLaCurva({
  traccia,
  stile = { height: 14, fontSize: 11, color: "var(--tenue)" },
}: {
  traccia: PlannerObject["track"]
  stile?: CSSProperties | undefined
}) {
  return (
    <div className="al-plan__curva" style={stile}>
      {oreDellAsse(traccia, 2).map((o) => (
        <span key={o.x} className="al-plan__strato-80" style={{ left: o.x }}>
          {o.l}
        </span>
      ))}
    </div>
  )
}

/**
 * **CieloNotte** (tavola v84): the chosen object's night with the site's horizon and its year,
 * month by month on the 15th. Curve, window, highest and meridian come from the backend.
 */
export function CieloNotte({
  oggetto,
  notte,
  sito,
  oreMese,
  pctStagione,
  formato,
  intero = false,
}: {
  oggetto: PlannerObject
  notte: Notte | undefined
  sito: string
  oreMese: number
  pctStagione: number
  formato: Formato
  /** Under the Inquadratura the two cards take the whole row (tavola v84 1079, colA/colB). */
  intero?: boolean
}) {
  const tel = formato === "telefono"
  const largo = tel || intero
  const r = oggetto.row
  const alt = oggetto.altitude_deg ?? 0
  const traccia = oggetto.track
  const { x } = asseDellaNotte(traccia, W)
  const buio = notte?.chart
  const { bx, bw } = buioSulGrafico(notte, x)
  const alto = oggetto.highest
  const transito = oggetto.transit
  const finestra = oggetto.window
  // stale or pending: the sky is being rewritten, nothing to say yet (PlannerScheda does so too)
  const pronto = oggetto.state === "ready"
  const conOrizzonte = traccia.some((p) => p.horizon_deg !== null)
  const orizzonte = conOrizzonte
    ? `M0 ${H}${traccia.map((p) => `L${x(p.at).toFixed(1)} ${Y(p.horizon_deg ?? 0).toFixed(1)}`).join("")}L${W} ${H}Z`
    : ""
  const h = tel ? "160px" : "220px"
  const lunaV = lunaPerFiltro(oggetto, notte)
  const righe = [
    {
      l: t("planner.night.window"),
      v: !pronto
        ? "\u2014"
        : finestra && finestra.length === 2
          ? `${oraDelSito(finestra[0] ?? "")}\u2013${oraDelSito(finestra[1] ?? "")}`
          : t("planner.night.window.none"),
    },
    {
      l: t("planner.night.highest"),
      v: !pronto
        ? "\u2014"
        : alto && alto.altitude_deg > 0
          ? t("planner.night.highest.v", {
              alt: gradi(alto.altitude_deg),
              ora: oraDelSito(alto.at),
              dir: verso(alto.toward),
            })
          : t("planner.card.below"),
    },
    { l: t("planner.criteria.moon"), v: lunaV },
    {
      l: t("planner.night.dark"),
      v:
        buio?.dark_from && buio.dark_until
          ? `${oraDelSito(buio.dark_from)}\u2013${oraDelSito(buio.dark_until)}`
          : "\u2014",
    },
    { l: t("planner.night.meridian"), v: meridianoDi(oggetto) },
  ]
  const mesi = oggetto.months
  const brevi = mesiBrevi()
  const meseDiStanotte = oggetto.night ? numeroDelMese(oggetto.night) : null
  const pad = tel ? "18px 18px" : "24px 28px"

  return (
    <>
      {traccia.length > 1 && (
        <Carta
          formato={formato}
          colonne={largo ? 12 : 8}
          padding={pad}
          gap={14}
          ritardo={0}
          etichetta={t("planner.night.title", { id: r.name })}
        >
          <div className="al-plan__riga-85">
            <div className="al-plan__colonna-66">
              <span className="al-plan__testo-117">{t("planner.night.title", { id: r.name })}</span>
              <span className="al-plan__testo-118">
                {t("planner.night.sub", {
                  sito,
                  da: oraDelSito(traccia[0]?.at ?? ""),
                  a: oraDelSito(traccia[traccia.length - 1]?.at ?? ""),
                })}
              </span>
              <Link
                to="/meteo"
                className="al-bottone al-bottone--testo al-bottone--piccolo al-plan__testo-119"
              >
                {t("planner.night.weather")}
              </Link>
            </div>
            <span className="al-plan__colonna-67">
              <b className="al-plan__testo-120">
                {r.visible_min !== null && r.visible_min > 0
                  ? oreEMinuti(r.visible_min * 60)
                  : "\u2014"}
              </b>
              <span className="al-plan__testo-121">
                {t("planner.night.hours", { alt: gradi(alt) })}
              </span>
            </span>
          </div>
          <div className="al-plan__griglia-17">
            <div className="al-plan__blocco-42" style={{ height: h }}>
              {TACCHE.map((a) => (
                <span
                  key={a}
                  className="al-plan__strato-79"
                  style={{ top: `${((Y(a) / H) * 100).toFixed(1)}%` }}
                >
                  {gradi(a)}
                </span>
              ))}
            </div>
            <div className="al-plan__colonna-68">
              <svg
                viewBox={`0 0 ${W} ${H}`}
                preserveAspectRatio="none"
                role="img"
                aria-label={t("planner.night.aria", { id: r.name })}
                className="al-plan__grafico-6"
                style={{ height: h }}
              >
                <rect x={bx} y={0} width={Math.max(0, bw)} height={H} fill="var(--carta-2)" />
                {orizzonte && <path d={orizzonte} fill="var(--traccia)" />}
                <line
                  x1={0}
                  x2={W}
                  y1={Y(alt)}
                  y2={Y(alt)}
                  stroke="var(--tenue)"
                  strokeWidth={1}
                  strokeDasharray="4 5"
                  vectorEffect="non-scaling-stroke"
                />
                <line
                  x1={0}
                  x2={W}
                  y1={Y(0)}
                  y2={Y(0)}
                  stroke="var(--linea)"
                  strokeWidth={1}
                  vectorEffect="non-scaling-stroke"
                />
                <path
                  d={percorso(traccia, x, Y)}
                  fill="none"
                  stroke="var(--tenue)"
                  strokeWidth={1.5}
                  strokeLinejoin="round"
                  vectorEffect="non-scaling-stroke"
                />
                {finestra && finestra.length === 2 && (
                  <path
                    d={percorso(traccia, x, Y, [finestra[0] ?? "", finestra[1] ?? ""])}
                    fill="none"
                    stroke="var(--accento)"
                    strokeWidth={3.5}
                    strokeLinejoin="round"
                    strokeLinecap="round"
                    vectorEffect="non-scaling-stroke"
                  />
                )}
                {transito && (
                  <line
                    x1={x(transito.at)}
                    x2={x(transito.at)}
                    y1={0}
                    y2={H}
                    stroke="var(--accento)"
                    strokeWidth={1.5}
                    strokeDasharray="2 4"
                    vectorEffect="non-scaling-stroke"
                  />
                )}
              </svg>
              <OreSottoLaCurva traccia={traccia} />
            </div>
          </div>
          <div className="al-plan__riga-86">
            <span className="al-plan__riga-87">
              <i aria-hidden="true" className="al-plan__testo-122" />
              {conOrizzonte
                ? t("planner.night.legend.useful", { alt: gradi(alt), sito })
                : t("planner.night.legend.useful.noHorizon", { alt: gradi(alt) })}
            </span>
            <span className="al-plan__riga-87">
              <i aria-hidden="true" className="al-plan__testo-123" />
              {t("planner.night.legend.rest")}
            </span>
            {conOrizzonte && (
              <span className="al-plan__riga-87">
                <i aria-hidden="true" className="al-plan__testo-125" />
                {t("planner.night.legend.horizon")}
              </span>
            )}
            {transito && (
              <span className="al-plan__riga-87">
                <i aria-hidden="true" className="al-plan__testo-126" />
                {t("planner.night.legend.meridian", { ora: oraDelSito(transito.at) })}
              </span>
            )}
            <span className="al-plan__riga-87">
              <i aria-hidden="true" className="al-plan__testo-127" />
              {t("planner.night.legend.dark")}
            </span>
          </div>
          <div className="al-plan__griglia-18">
            {righe.map((x) => (
              <span key={x.l} className="al-plan__colonna-69">
                <span className="al-plan__testo-121">{x.l}</span>
                <b className="al-plan__testo-128">{x.v}</b>
              </span>
            ))}
          </div>
        </Carta>
      )}
      {mesi.length === 12 && (
        <Carta
          formato={formato}
          colonne={largo ? 12 : 4}
          padding={pad}
          gap={14}
          ritardo={60}
          etichetta={t("planner.year.title")}
        >
          <div className="al-plan__colonna-70">
            <span className="al-plan__testo-117">{t("planner.year.title")}</span>
            <span className="al-plan__testo-118">
              {t("planner.year.sub", {
                alt: gradi(alt),
                ore: numero(oreMese),
                pct: numero(pctStagione),
              })}
            </span>
          </div>
          <b className="al-plan__testo-129">{periodo(oggetto, oreMese)}</b>
          <div
            role="img"
            aria-label={t("planner.year.aria", {
              mesi: mesi.map((m, i) => `${brevi[i]} ${oreEMinuti(m.visible_s)}`).join(", "),
            })}
            className="al-plan__griglia-19"
          >
            {mesi.map((m, i) => (
              <div key={m.month} className="al-plan__colonna-71">
                {/* hours and minutes as everywhere (Marco, #141); the last word below, in every
                    column: on one line "19 min" was wider than a 24 px column at 390 */}
                <span className="al-plan__testo-130 app-anno-ore">
                  {dueRighe(m.visible_s > 0 ? oreEMinuti(m.visible_s) : "\u2014").map((r, j) => (
                    <span key={j}>{j ? ` ${r}` : r}</span>
                  ))}
                </span>
                <span
                  className="al-plan__testo-131"
                  style={{
                    height: altezzaDelMese(m.visible_s, 3),
                    background: m.good ? "var(--accento)" : "var(--traccia)",
                    boxShadow: meseDiStanotte === i + 1 ? "0 0 0 2px var(--testo)" : "none",
                  }}
                />
              </div>
            ))}
          </div>
          <div className="al-plan__griglia-20">
            {mesi.map((m, i) => (
              <span
                key={m.month}
                className="al-plan__colonna-72"
                style={{
                  color: meseDiStanotte === i + 1 ? "var(--testo)" : "var(--tenue)",
                  fontWeight: meseDiStanotte === i + 1 ? 600 : 400,
                }}
              >
                <span>{brevi[i]}</span>
                <span aria-hidden="true">{m.good ? "\u2713" : ""}</span>
              </span>
            ))}
          </div>
          {meseDiStanotte !== null && (
            <span className="al-plan__testo-132">
              {t("planner.year.now", { mese: nomeDelMese(meseDiStanotte) })}
            </span>
          )}
        </Carta>
      )}
    </>
  )
}
