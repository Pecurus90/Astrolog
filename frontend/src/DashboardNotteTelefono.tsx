import { OreDeiConfini, FasceDelCielo, ScalaDelCielo } from "./CieloFasceTelefono"
import { Carta } from "./componenti/Carta"
import { tratteggio } from "./componenti/disegno"
import { TINTA } from "./componenti/esito"
import { PillolaScelta } from "./componenti/PillolaScelta"
import { Ripresa } from "./componenti/Ripresa"
import type { NotteMeteo } from "./DashboardDati"
import { type GraficoDellaNotte, type Testa, useGraficoDellaNotte } from "./DashboardNotte"
import type { TonightOut as Stanotte } from "./api/tipi"
import { ZENIT_DEG } from "./disegnoDellaLuna"
import { t } from "./i18n"

/**
 * The Dashboard's tonight card on the phone (board v76): the same chart as the desktop's, drawn
 * on the v58 sheet until step 48 redraws the phone.
 */

// Hatch of a narrowband shooting window under the tonight chart.
const TRATTEGGIO = tratteggio("var(--prot-tenue)")
// Pill colours of the night head when there is no verdict.
const NEUTRA = { bg: "var(--carta-2)", fg: "var(--testo)" }
// left margin of the phone's chart, room for the scale
export const PADL = 28
// height of the phone's chart
export const CH = 180

/** The head's pill colours from its outcome. */
function tintaDi(testa: Testa): { bg: string; fg: string } {
  return testa.esito === "neutra"
    ? NEUTRA
    : { bg: TINTA[testa.esito].fondo, fg: TINTA[testa.esito].testo }
}

/** The phone's chart: the v76 drawing, from the same worked-out night. */
function GraficoTelefono({ g }: { g: GraficoDellaNotte }) {
  const mostrati = g.confini.filter((c, k) => k === 0 || k === g.confini.length - 1 || c.forte)
  return (
    <div style={{ position: "relative", paddingTop: 34 }}>
      <OreDeiConfini confini={mostrati} sinistra={PADL} />
      <div style={{ position: "relative", height: CH }}>
        <ScalaDelCielo
          etichette={
            g.v === "notte"
              ? ["100", "50", "0"]
              : [ZENIT_DEG, ZENIT_DEG / 2, 0].map((d) => `${d}\u00b0`)
          }
        />
        <div
          {...g.cursore}
          style={{
            position: "absolute",
            left: PADL,
            right: 0,
            top: 0,
            bottom: 0,
            touchAction: "pan-y",
            borderRadius: 8,
          }}
        >
          <svg
            viewBox="0 0 1000 200"
            preserveAspectRatio="none"
            style={{
              position: "absolute",
              inset: 0,
              width: "100%",
              height: "100%",
              overflow: "visible",
            }}
            aria-hidden="true"
          >
            <defs>
              <linearGradient id="dash-area-tel" x1={0} y1={0} x2={0} y2={1}>
                <stop offset="0%" stopColor="var(--prot-barra)" stopOpacity={0.32} />
                <stop offset="100%" stopColor="var(--prot-barra)" stopOpacity={0} />
              </linearGradient>
            </defs>
            <FasceDelCielo fasce={g.fasce} confini={g.confini} x={g.x} />
            {g.area && <path d={g.area} fill="url(#dash-area-tel)" />}
            {g.serie.map((sr, k) => (
              <path
                key={`l${sr.n}`}
                d={g.linea(sr.punti)}
                fill="none"
                stroke={sr.c}
                strokeWidth={k === 0 ? 1.75 : 1.25}
                strokeDasharray={sr.tratteggio ? "4 4" : undefined}
                vectorEffect="non-scaling-stroke"
                strokeLinecap="round"
                strokeLinejoin="round"
              />
            ))}
          </svg>
          <span
            style={{
              position: "absolute",
              left: `${g.sinistra}%`,
              top: 0,
              bottom: 0,
              borderLeft: "1.5px dashed var(--prot-tenue)",
              pointerEvents: "none",
            }}
          />
          {g.qui && g.sopra !== null && (
            <div
              className="al-riquadro al-riquadro--lista"
              role="tooltip"
              style={{ position: "absolute", top: -38, left: 0, transform: "translateY(-100%)" }}
            >
              <b>{t("unit.at", { ora: g.ora })}</b>
              {g.serie.map((sr) => (
                <span key={sr.n}>{`${sr.n} ${sr.scrivi(g.idx)}`}</span>
              ))}
            </div>
          )}
        </div>
      </div>
      {g.tratti.length > 0 && (
        <div
          aria-hidden="true"
          style={{ position: "relative", height: 20, margin: `8px 0 0 ${PADL}px` }}
        >
          {g.tratti.map((tr) => (
            <span
              key={tr.k}
              style={{
                position: "absolute",
                left: `${tr.a}%`,
                width: `${tr.l}%`,
                top: 0,
                bottom: 0,
                borderRadius: 6,
                background: tr.larga ? "var(--prot-traccia)" : TRATTEGGIO,
                fontSize: 11,
                fontWeight: 600,
                overflow: "hidden",
                whiteSpace: "nowrap",
                padding: "0 8px",
              }}
            >
              {tr.l > 26
                ? tr.nome
                : t(tr.larga ? "dashboard.band.broad.short" : "dashboard.band.narrow.short")}
            </span>
          ))}
        </div>
      )}
    </div>
  )
}

/** The Dashboard's tonight card on the phone: the view, the head, the chart, the legend. */
export function DashboardNotteTelefono({
  stanotte: s,
  notte,
}: {
  stanotte: Stanotte
  notte: NotteMeteo | undefined
}) {
  const g = useGraficoDellaNotte(s, notte)
  const tinta = tintaDi(g.testa)
  return (
    <Carta
      formato="telefono"
      etichetta={t("dashboard.tonight.label")}
      tono="protagonista"
      ritardo={0}
      padding="20px 16px"
      gap="14"
    >
      <PillolaScelta
        forma="segmentato"
        classe="al-scelta--sottili"
        fondo="protagonista"
        opzioni={g.viste}
        etichetta={t("dashboard.view.label")}
        formato="telefono"
        misura="piccola"
      />
      <div className="al-dash__colonna-18">
        <span className="al-dash__testo-30">{g.testa.label}</span>
        <span className="al-dash__riga-30">
          <span className="al-dash__testo-31">{g.testa.value}</span>
          <span className="al-dash__pillola-12" style={{ background: tinta.bg, color: tinta.fg }}>
            {g.testa.pill}
          </span>
        </span>
        {g.rip && (
          <span className="al-dash__riga-31">
            <Ripresa tipo={g.rip.tipo} testo={g.rip.testo} forma="riga" />
          </span>
        )}
        <span className="al-dash__testo-32">{g.testa.sub.split(" \u00b7 ")[0]}</span>
      </div>
      {g.disegnato && <GraficoTelefono g={g} />}
      <div className="al-dash__riga-32" aria-hidden="true">
        <span style={{ position: "relative", display: "block", flex: 1, height: 16 }}>
          {g.tacchi.map((h) => (
            <span
              key={h.x}
              style={{ position: "absolute", left: `${h.x}%`, transform: "translateX(-50%)" }}
            >
              {h.h}
            </span>
          ))}
        </span>
      </div>
      <div className="al-dash__riga-24">
        {g.legenda.map((l) => (
          <span key={l.n} className="al-dash__riga-33">
            <i className="al-dash__tondo-13" style={{ background: l.c }} />
            <b className="al-dash__testo-7">{l.n}</b>
            <span className="al-dash__testo-8">{l.note}</span>
          </span>
        ))}
      </div>
    </Carta>
  )
}
