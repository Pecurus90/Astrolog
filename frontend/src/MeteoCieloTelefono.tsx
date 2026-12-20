import { useState } from "react"

import { FasceDelCielo, OreDeiConfini, ScalaDelCielo } from "./CieloFasceTelefono"
import { lineaSpezzata } from "./componenti/disegno"
import { CH, PADL } from "./DashboardNotteTelefono"
import { ESITO, SEGNO, TINTA } from "./componenti/esito"
import { numero, oraDelSito, t } from "./i18n"
import {
  type Accesa,
  datiDelCielo,
  gestiDelCielo,
  MancanteDelCielo,
  MotivoDelMancante,
  StratiDelCielo,
  UMIDITA,
  y,
} from "./MeteoCielo"
import { conUnita, type Notte, parola } from "./MeteoDati"

/** The phone's sky chart (v76, until step 48): the same data as the desktop, its own drawing. */
export function MeteoCieloTelefono({
  notte: n,
  accese,
  ora,
  scegliOra,
  aria,
}: {
  notte: Notte
  accese: Accesa[]
  ora: number | null
  scegliOra: (i: number | null) => void
  telefono: boolean
  aria: string
}) {
  const [fuoco, setFuoco] = useState(false)
  const c = datiDelCielo(n, accese, ora)
  const { ore, x, punti, interattivo, fasce, confini, manca, destra, misura, yd, umidita, qui } = c
  const { sinistra, righe, oraQui, parole, media, primoBuio, ultimoBuio } = c
  const telefono = true
  const PADR = 8
  const etichette = confini.filter((b) => b.forte)
  const segmenti = c.tratti.map((s) => ({
    d: `M${x(s.a.at).toFixed(1)} ${yd(s.va).toFixed(1)} L${x(s.b.at).toFixed(1)} ${yd(s.vb).toFixed(1)}`,
    c: s.dentro && s.lv ? TINTA[ESITO[s.lv]].testo : "var(--prot-tenue)",
    dentro: s.dentro,
  }))

  return (
    <div style={{ position: "relative", paddingTop: 34 }}>
      <OreDeiConfini confini={etichette} sinistra={PADL} destra={PADR} />
      <div style={{ position: "relative", height: CH }}>
        <ScalaDelCielo etichette={["100%", "50%", "0"]} />
        <div
          {...gestiDelCielo(c, ora, scegliOra, aria, false)}
          onFocus={() => setFuoco(true)}
          onBlur={() => setFuoco(false)}
          style={{
            position: "absolute",
            left: PADL,
            right: PADR,
            top: 0,
            bottom: 0,
            cursor: interattivo ? "crosshair" : "default",
            touchAction: "pan-y",
            outline: fuoco && interattivo ? "2px solid var(--prot-testo)" : "none",
            outlineOffset: 6,
            borderRadius: 8,
          }}
        >
          <svg
            viewBox="0 0 1000 200"
            preserveAspectRatio="none"
            aria-hidden="true"
            style={{
              position: "absolute",
              inset: 0,
              width: "100%",
              height: "100%",
              overflow: "visible",
            }}
          >
            <MotivoDelMancante notte={n.night} />
            <FasceDelCielo fasce={fasce} confini={confini} x={x} />
            {!n.trend && <StratiDelCielo punti={punti} />}
            {manca >= 0 && ore[manca] && (
              <MancanteDelCielo x={x(ore[manca]?.at ?? "")} notte={n.night} />
            )}
            {!n.trend && (
              <>
                <path
                  d={lineaSpezzata(
                    punti((o) => o.transparency ?? null),
                    y,
                  )}
                  fill="none"
                  stroke="var(--prot-barra)"
                  strokeWidth={6}
                  strokeOpacity={0.14}
                  vectorEffect="non-scaling-stroke"
                  strokeLinecap="round"
                />
                <path
                  d={lineaSpezzata(
                    punti((o) => o.transparency ?? null),
                    y,
                  )}
                  fill="none"
                  stroke="var(--prot-barra)"
                  strokeWidth={1.75}
                  vectorEffect="non-scaling-stroke"
                  strokeLinecap="round"
                  strokeLinejoin="round"
                />
              </>
            )}
            {umidita && (
              <path
                d={lineaSpezzata(
                  punti((o) => o.humidity_pct),
                  y,
                )}
                fill="none"
                stroke={UMIDITA}
                strokeWidth={1.75}
                vectorEffect="non-scaling-stroke"
                strokeLinecap="round"
              />
            )}
            {destra === "condensation" && (
              <path
                d={lineaSpezzata(
                  punti((o) => o.dew_threshold_c ?? null),
                  yd,
                )}
                fill="none"
                stroke="var(--prot-tenue)"
                strokeWidth={1.5}
                strokeDasharray="5 4"
                vectorEffect="non-scaling-stroke"
                strokeLinecap="round"
              />
            )}
            {segmenti.map((s, k) => (
              <path
                key={k}
                d={s.d}
                fill="none"
                stroke={s.c}
                strokeOpacity={s.dentro ? 1 : 0.45}
                strokeWidth={s.dentro ? 2.5 : 1.25}
                vectorEffect="non-scaling-stroke"
                strokeLinecap="round"
              />
            ))}
            {n.trend && primoBuio && ultimoBuio && (
              <line
                x1={x(primoBuio.starts_at)}
                x2={x(ultimoBuio.ends_at)}
                y1={y(media)}
                y2={y(media)}
                stroke="var(--prot-testo)"
                strokeWidth={1.75}
                strokeDasharray="6 5"
                vectorEffect="non-scaling-stroke"
              />
            )}
          </svg>
          {manca >= 0 && ore[manca] && (
            <span
              style={{
                position: "absolute",
                left: `${x(ore[manca]?.at ?? "") / 10 + 1}%`,
                top: 8,
                fontSize: 11,
                color: "var(--prot-testo)",
                background: "var(--prot-fondo)",
                borderRadius: 8,
                padding: "2px 6px",
              }}
            >
              {t("meteo.chart.missing", { ora: oraDelSito(ore[manca]?.at ?? "") })}
            </span>
          )}
          {n.trend && n.sky_word && (
            <span
              style={{
                position: "absolute",
                left: "21%",
                top: `calc(${y(media) / 2}% - 24px)`,
                fontSize: 12,
                color: "var(--prot-testo)",
              }}
            >
              {t("meteo.chart.trend", {
                cielo: t(`weather.sky.word.${n.sky_word}`),
                pct: numero(n.cloud_shown_pct ?? 0),
              })}
            </span>
          )}
          {parole.map((p) => (
            <span
              key={`w${p.x}`}
              style={{
                position: "absolute",
                left: `${p.x / 10}%`,
                top: `${yd(p.v) / 2}%`,
                transform: "translate(-10%,-140%)",
                background: TINTA[ESITO[p.lv]].fondo,
                color: TINTA[ESITO[p.lv]].testo,
                borderRadius: 999,
                padding: "1px 7px",
                fontSize: 11,
                fontWeight: 600,
                whiteSpace: "nowrap",
                pointerEvents: "none",
                boxShadow: "0 0 0 2px var(--prot-fondo)",
              }}
            >
              {SEGNO[ESITO[p.lv]]} {destra ? parola(destra, p.lv) : ""}
            </span>
          ))}
          {destra &&
            misura &&
            misura.axis_max !== null &&
            misura.axis_min !== null &&
            [
              [misura.axis_max, 12.5],
              [misura.axis_min, 92.5],
            ].map(([v, top]) => (
              <span
                key={`ax${top}`}
                style={{
                  position: "absolute",
                  right: 0,
                  top: `${top}%`,
                  transform: "translate(calc(100% + 4px),-50%)",
                  fontSize: 11,
                  color: "var(--prot-tenue)",
                  whiteSpace: "nowrap",
                  pointerEvents: "none",
                }}
              >
                {conUnita(destra, v ?? 0)}
              </span>
            ))}
          {interattivo && qui && (
            <>
              <span
                style={{
                  position: "absolute",
                  left: `${sinistra}%`,
                  top: 0,
                  bottom: 0,
                  borderLeft: "1.5px dashed var(--prot-tenue)",
                  pointerEvents: "none",
                }}
              />
              {qui.transparency != null && (
                <span
                  style={{
                    position: "absolute",
                    left: `${sinistra}%`,
                    top: `${y(qui.transparency) / 2}%`,
                    width: 11,
                    height: 11,
                    marginLeft: -5.5,
                    marginTop: -5.5,
                    borderRadius: "50%",
                    background: "var(--punto-chiaro)",
                    boxShadow: "0 0 0 2px var(--prot-barra)",
                    pointerEvents: "none",
                  }}
                />
              )}
              <div
                className="al-riquadro al-riquadro--lista"
                role="tooltip"
                style={{
                  position: "absolute",
                  top: telefono ? -10 : 4,
                  left: telefono ? 0 : `${sinistra}%`,
                  transform: telefono
                    ? "translateY(-100%)"
                    : sinistra > 60
                      ? "translateX(calc(-100% - 14px))"
                      : "translateX(14px)",
                  zIndex: 3,
                }}
              >
                <b style={{ fontWeight: 600, fontSize: 13 }}>{t("unit.at", { ora: oraQui })}</b>
                {righe.map((r) => (
                  <span key={r.n} style={{ display: "flex", alignItems: "center", gap: 8 }}>
                    <i style={{ width: 8, height: 8, borderRadius: "50%", background: r.c }} />
                    <span style={{ flex: 1 }}>{r.n}</span>
                    <b style={{ fontWeight: 600, marginLeft: 12 }}>{r.v}</b>
                  </span>
                ))}
              </div>
            </>
          )}
        </div>
      </div>
    </div>
  )
}
