import type { CSSProperties } from "react"
import { Link } from "react-router"

import type { PlannerObject } from "./api/planner"
import type { components } from "./api/schema"
import { Carta } from "./componenti/Carta"
import type { Formato } from "./componenti/Tema"
import { gradi, mesiBrevi, nomeDelMese, numero, oraDelSito, oreEMinuti, t } from "./i18n"
import {
  altezzaDelMese,
  asseDellaNotte,
  oreDellAsse,
  percorso,
  periodo,
  verso,
} from "./PlannerDati"

type Notte = components["schemas"]["TonightOut"]

// [T] CieloNotte v84 1016: 600 x 200, from -5 to 90 degrees
const W = 600
const H = 200
const Y = (a: number) => ((90 - Math.max(-5, Math.min(90, a))) / 95) * H
// [T] CieloNotte v84 1025: the altitude scale's marks
const TACCHE = [90, 60, 30, 0]
const BANDE = ["broad", "oiii", "narrow"] as const

const NOTA: CSSProperties = { fontSize: 13, color: "var(--tenue)", textWrap: "pretty" }
const LEGENDA: CSSProperties = { display: "flex", alignItems: "center", gap: 6 }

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
    <div style={{ position: "relative", ...stile }}>
      {oreDellAsse(traccia, 2).map((o) => (
        <span key={o.x} style={{ position: "absolute", left: o.x, transform: "translateX(-50%)" }}>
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
  const bx = buio?.dark_from ? x(buio.dark_from) : 0
  const bw = buio?.dark_from && buio.dark_until ? x(buio.dark_until) - bx : 0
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
    { l: t("planner.night.moon"), v: lunaV },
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
  const meseDiStanotte = oggetto.night ? Number(oggetto.night.slice(5, 7)) : null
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
          <div
            style={{
              display: "flex",
              justifyContent: "space-between",
              alignItems: "flex-start",
              gap: "12px 16px",
              flexWrap: "wrap",
            }}
          >
            <div
              style={{
                display: "flex",
                flexDirection: "column",
                gap: 4,
                minWidth: 0,
                flex: "1 1 240px",
              }}
            >
              <span style={{ fontSize: 22, fontWeight: 500 }}>
                {t("planner.night.title", { id: r.name })}
              </span>
              <span style={NOTA}>
                {t("planner.night.sub", {
                  sito,
                  da: oraDelSito(traccia[0]?.at ?? ""),
                  a: oraDelSito(traccia[traccia.length - 1]?.at ?? ""),
                })}
              </span>
              <Link
                to="/meteo"
                className="al-bottone al-bottone--testo al-bottone--piccolo"
                style={{ alignSelf: "flex-start", marginLeft: -14 }}
              >
                {t("planner.night.weather")}
              </Link>
            </div>
            <span
              style={{
                display: "flex",
                flexDirection: "column",
                alignItems: "flex-end",
                gap: 2,
                marginLeft: "auto",
                textAlign: "right",
              }}
            >
              <b
                style={{
                  fontSize: 44,
                  fontWeight: 300,
                  lineHeight: 1,
                  letterSpacing: "-.02em",
                  whiteSpace: "nowrap",
                }}
              >
                {r.visible_min !== null && r.visible_min > 0
                  ? oreEMinuti(r.visible_min * 60)
                  : "\u2014"}
              </b>
              <span style={{ fontSize: 12, color: "var(--tenue)" }}>
                {t("planner.night.hours", { alt: gradi(alt) })}
              </span>
            </span>
          </div>
          <div style={{ display: "grid", gridTemplateColumns: "30px minmax(0,1fr)", gap: "0 8px" }}>
            <div style={{ position: "relative", height: h, fontSize: 11, color: "var(--tenue)" }}>
              {TACCHE.map((a) => (
                <span
                  key={a}
                  style={{
                    position: "absolute",
                    right: 0,
                    top: `${((Y(a) / H) * 100).toFixed(1)}%`,
                    transform: "translateY(-50%)",
                  }}
                >
                  {gradi(a)}
                </span>
              ))}
            </div>
            <div style={{ display: "flex", flexDirection: "column", gap: 6, minWidth: 0 }}>
              <svg
                viewBox={`0 0 ${W} ${H}`}
                preserveAspectRatio="none"
                role="img"
                aria-label={t("planner.night.aria", { id: r.name })}
                style={{ width: "100%", height: h, display: "block", overflow: "visible" }}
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
          <div
            style={{
              display: "flex",
              flexWrap: "wrap",
              gap: "6px 16px",
              fontSize: 12,
              color: "var(--tenue)",
            }}
          >
            <span style={LEGENDA}>
              <i
                aria-hidden="true"
                style={{ width: 18, height: 3.5, borderRadius: 2, background: "var(--accento)" }}
              />
              {t("planner.night.legend.useful", { alt: gradi(alt), sito })}
            </span>
            <span style={LEGENDA}>
              <i
                aria-hidden="true"
                style={{ width: 18, height: 1.5, background: "var(--tenue)" }}
              />
              {t("planner.night.legend.rest")}
            </span>
            {conOrizzonte && (
              <span style={LEGENDA}>
                <i
                  aria-hidden="true"
                  style={{ width: 14, height: 10, borderRadius: 3, background: "var(--traccia)" }}
                />
                {t("planner.night.legend.horizon")}
              </span>
            )}
            {transito && (
              <span style={LEGENDA}>
                <i
                  aria-hidden="true"
                  style={{ height: 12, borderLeft: "1.5px dotted var(--accento)" }}
                />
                {t("planner.night.legend.meridian", { ora: oraDelSito(transito.at) })}
              </span>
            )}
            <span style={LEGENDA}>
              <i
                aria-hidden="true"
                style={{
                  width: 14,
                  height: 10,
                  borderRadius: 3,
                  background: "var(--carta-2)",
                  boxShadow: "inset 0 0 0 1px var(--linea)",
                }}
              />
              {t("planner.night.legend.dark")}
            </span>
          </div>
          <div
            style={{
              display: "grid",
              gridTemplateColumns: "repeat(auto-fit,minmax(150px,1fr))",
              gap: "10px 18px",
              paddingTop: 12,
              borderTop: "1px solid var(--linea)",
            }}
          >
            {righe.map((x) => (
              <span
                key={x.l}
                style={{ display: "flex", flexDirection: "column", gap: 2, minWidth: 0 }}
              >
                <span style={{ fontSize: 12, color: "var(--tenue)" }}>{x.l}</span>
                <b style={{ fontWeight: 500, fontVariantNumeric: "tabular-nums" }}>{x.v}</b>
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
          <div style={{ display: "flex", flexDirection: "column", gap: 4 }}>
            <span style={{ fontSize: 22, fontWeight: 500 }}>{t("planner.year.title")}</span>
            <span style={NOTA}>
              {t("planner.year.sub", {
                alt: gradi(alt),
                ore: numero(oreMese),
                pct: numero(pctStagione),
              })}
            </span>
          </div>
          <b style={{ fontSize: 20, fontWeight: 500, textWrap: "pretty" }}>
            {periodo(oggetto, oreMese)}
          </b>
          <div
            role="img"
            aria-label={t("planner.year.aria", {
              mesi: mesi.map((m, i) => `${brevi[i]} ${oreEMinuti(m.visible_s)}`).join(", "),
            })}
            style={{
              display: "grid",
              gridTemplateColumns: "repeat(12,minmax(0,1fr))",
              gap: 4,
              alignItems: "end",
              height: 150,
            }}
          >
            {mesi.map((m, i) => (
              <div
                key={m.month}
                style={{
                  display: "flex",
                  flexDirection: "column",
                  alignItems: "center",
                  justifyContent: "flex-end",
                  gap: 4,
                  height: "100%",
                  minWidth: 0,
                }}
              >
                <span
                  style={{
                    fontSize: 10,
                    color: "var(--tenue)",
                    fontVariantNumeric: "tabular-nums",
                    whiteSpace: "nowrap",
                  }}
                >
                  {/* [T] Planner v84 1037: whole hours over each month's bar */}
                  {m.visible_s > 0
                    ? t("planner.year.bar", { ore: numero(Math.round(m.visible_s / 3600)) })
                    : "\u2014"}
                </span>
                <span
                  style={{
                    width: "100%",
                    maxWidth: 24,
                    borderRadius: "6px 6px 3px 3px",
                    height: altezzaDelMese(m.visible_s, 3),
                    background: m.good ? "var(--accento)" : "var(--traccia)",
                    boxShadow: meseDiStanotte === i + 1 ? "0 0 0 2px var(--testo)" : "none",
                  }}
                />
              </div>
            ))}
          </div>
          <div
            style={{
              display: "grid",
              gridTemplateColumns: "repeat(12,minmax(0,1fr))",
              gap: 4,
              fontSize: 11,
              textAlign: "center",
            }}
          >
            {mesi.map((m, i) => (
              <span
                key={m.month}
                style={{
                  display: "flex",
                  flexDirection: "column",
                  gap: 2,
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
            <span style={{ fontSize: 12, color: "var(--tenue)", textWrap: "pretty" }}>
              {t("planner.year.now", { mese: nomeDelMese(meseDiStanotte) })}
            </span>
          )}
        </Carta>
      )}
    </>
  )
}
