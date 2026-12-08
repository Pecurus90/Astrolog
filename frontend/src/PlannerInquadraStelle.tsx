import { type CSSProperties, useState } from "react"

import type { PlannerCreate } from "./api/planner"
import type { components } from "./api/schema"
import { CampoIntero, NIENTE, SceltaBinning, binningDi } from "./componenti/CampoIntero"
import { numero, oreEMinuti, t } from "./i18n"

type RigaChiesta = components["schemas"]["FilterRowIn"]
type Riga = components["schemas"]["CreateRow"]

// [T] tavola v93 Planner:966: five frames a step, five at least
const PASSO_STELLE = 5
// tavola v93 Planner:965: R, G and B in one dot
const RGB = "conic-gradient(#ff7a45 0 33%, #4fc05a 0 66%, #4a78f0 0)"
const TENUE: CSSProperties = { fontSize: 12, color: "var(--tenue)" }

/** The exposure in seconds: written freely, sent when it is a number above 0. */
export function Posa({
  valore,
  aria,
  onPosa,
  foglio,
}: {
  valore: number
  aria: string
  onPosa: (s: number) => void
  foglio: boolean
}) {
  const [scritto, setScritto] = useState<string | null>(null)
  const manda = () => {
    const n = Number((scritto ?? "").replace(",", "."))
    if (scritto !== null && n > 0 && n !== valore) onPosa(n)
    setScritto(null)
  }
  return (
    <label
      style={{ display: "flex", alignItems: "center", gap: 4, ...TENUE }}
      title={t("planner.crea.exposure.title")}
    >
      <input
        className="al-campo"
        type="text"
        inputMode="numeric"
        value={scritto ?? numero(valore)}
        onChange={(e) => setScritto(e.target.value.replace(/[^0-9,.]/g, ""))}
        onBlur={manda}
        onKeyDown={(e) => {
          if (e.key === "Enter") manda()
        }}
        aria-label={aria}
        style={{
          width: foglio ? 56 : 52,
          minHeight: foglio ? 44 : 36,
          padding: "0 8px",
          boxSizing: "border-box",
          fontSize: foglio ? 16 : 14,
          textAlign: "right",
        }}
      />
      {t("planner.crea.s")}
    </label>
  )
}

function Numero({
  foglio,
  ...p
}: {
  valore: number | null
  aria: string
  onNumero: (n: number | null) => void
  foglio: boolean
}) {
  const stile = {
    width: 48,
    minHeight: foglio ? 44 : 32,
    padding: "0 6px",
    fontSize: foglio ? 16 : 13,
  }
  return <CampoIntero {...p} stile={stile} />
}

/**
 * Gain, offset and binning of a row (tavola v93 Planner:238, 961): they start from Impostazioni >
 * N.I.N.A. and change for the project; the row's start, from Crea, tells which.
 */
export function RigaNina({
  r,
  riga,
  nome,
  foglio,
  onRiga,
}: {
  r: Riga
  riga: RigaChiesta
  nome: string
  foglio: boolean
  onRiga: (nuova: RigaChiesta) => void
}) {
  const cambiati =
    r.gain !== r.start_gain || r.offset !== r.start_offset || r.binning !== r.start_binning
  const etichetta: CSSProperties = { display: "inline-flex", alignItems: "center", gap: 4 }
  return (
    <span
      style={{
        gridColumn: "1 / -1",
        display: "flex",
        alignItems: "center",
        gap: "6px 10px",
        flexWrap: "wrap",
        margin: "-6px 0 8px 20px",
        ...TENUE,
      }}
    >
      <label style={etichetta}>
        {t("planner.crea.gain")}
        <Numero
          valore={r.gain}
          aria={t("planner.crea.gain.aria", { f: nome })}
          onNumero={(n) => onRiga({ ...riga, gain: n })}
          foglio={foglio}
        />
      </label>
      <label style={etichetta}>
        {t("planner.crea.offset")}
        <Numero
          valore={r.offset}
          aria={t("planner.crea.offset.aria", { f: nome })}
          onNumero={(n) => onRiga({ ...riga, offset: n })}
          foglio={foglio}
        />
      </label>
      <label style={etichetta}>
        {t("planner.crea.binning")}
        <SceltaBinning
          valore={r.binning}
          aria={t("planner.crea.binning.aria", { f: nome })}
          onBinning={(binning) => onRiga({ ...riga, binning })}
          stile={{ minHeight: foglio ? 44 : 32, padding: "0 24px 0 6px", fontSize: 13 }}
        />
      </label>
      <span style={{ color: cambiati ? "var(--accento)" : "var(--tenue)" }}>
        {cambiati ? t("planner.crea.nina.changed") : t("planner.crea.nina.start")}
      </span>
    </span>
  )
}

const valoreDi = (n: number | null) => (n === null ? NIENTE : String(n))

/**
 * "Frame per le stelle" (tavola v93.2 Planner:239-241, 964-970): a switch, then one row for the
 * star filters, moved together: frames per filter and their exposure. Crea counts the hours and
 * names the filters; a mono setup without R, G and B gets the row that says so.
 */
export function Stelle({
  p,
  righe,
  foglio,
  onStelle,
}: {
  p: PlannerCreate
  righe: RigaChiesta[]
  foglio: boolean
  onStelle: (on: boolean, righe: RigaChiesta[] | null) => void
}) {
  const r0 = p.star_filters[0]
  const n = p.star_frames ?? 0
  const piu = righe.length > 1
  const manda = (frame: number, posa?: number) =>
    onStelle(
      true,
      righe.map((r) => ({
        ...r,
        goal_s: null,
        frames: frame,
        exposure_s: posa ?? r.exposure_s ?? null,
      })),
    )
  const ore = oreEMinuti(p.stars_s)
  return (
    <div
      style={{
        display: "flex",
        flexDirection: "column",
        gap: 6,
        padding: "8px 0",
        borderTop: "1px solid var(--linea)",
      }}
    >
      <button
        type="button"
        className="al-interruttore"
        role="switch"
        aria-checked={p.stars}
        onClick={() => onStelle(!p.stars, null)}
        style={{
          justifyContent: "space-between",
          width: "100%",
          minHeight: foglio ? 44 : undefined,
        }}
      >
        <span style={{ display: "flex", flexDirection: "column", alignItems: "flex-start" }}>
          <span style={{ fontSize: 14 }}>{t("planner.crea.stars")}</span>
          <span style={{ fontSize: 11, color: "var(--tenue)" }}>{t("planner.crea.stars.sub")}</span>
        </span>
        <span className="al-interruttore__binario" aria-hidden="true">
          <span className="al-interruttore__pomello" />
        </span>
      </button>
      {p.stars && (
        <div
          style={{
            display: "grid",
            gridTemplateColumns: "minmax(0,1fr) auto auto",
            gap: 8,
            alignItems: "center",
            minHeight: foglio ? 56 : 46,
          }}
        >
          <span style={{ display: "flex", alignItems: "center", gap: 9, minWidth: 0 }}>
            <i
              aria-hidden="true"
              style={{
                flex: "none",
                width: 11,
                height: 11,
                borderRadius: "50%",
                background: p.stars_missing ? "var(--tenue)" : piu ? RGB : "var(--testo)",
              }}
            />
            <span style={{ display: "flex", flexDirection: "column", minWidth: 0 }}>
              <b style={{ fontSize: foglio ? 15 : 14, fontWeight: 600 }}>
                {p.stars_missing
                  ? t("planner.crea.stars.missing")
                  : p.star_title === null
                    ? t("planner.crea.stars.none")
                    : t("planner.crea.stars.title", { f: p.star_title })}
              </b>
              <span style={{ ...TENUE, fontSize: 11, textWrap: "pretty", lineHeight: 1.3 }}>
                {p.stars_missing
                  ? t("planner.crea.stars.missing.sub")
                  : piu
                    ? t("planner.crea.stars.many.sub", { n: numero(n), ore })
                    : t("planner.crea.stars.one.sub", { n: numero(n), ore })}
              </span>
            </span>
          </span>
          {!r0 && <b style={{ gridColumn: "3", minWidth: 54, textAlign: "center" }}>{NIENTE}</b>}
          {r0 && (
            <Controlli r0={r0} n={n} piu={piu} k={righe.length} foglio={foglio} manda={manda} />
          )}
        </div>
      )}
    </div>
  )
}

/** Exposure, frames with minus and plus, and N.I.N.A.'s numbers, read only. */
function Controlli({
  r0,
  n,
  piu,
  k,
  foglio,
  manda,
}: {
  r0: Riga
  n: number
  piu: boolean
  k: number
  foglio: boolean
  manda: (frame: number, posa?: number) => void
}) {
  return (
    <>
      <Posa
        valore={r0.exposure_s}
        aria={t("planner.crea.stars.exposure.aria")}
        onPosa={(s) => manda(n, s)}
        foglio={foglio}
      />
      <span style={{ display: "flex", alignItems: "center" }}>
        <button
          type="button"
          className={
            "al-bottone al-bottone--tenue al-bottone--icona" +
            (foglio ? "" : " al-bottone--piccolo")
          }
          onClick={n > PASSO_STELLE ? () => manda(n - PASSO_STELLE) : undefined}
          aria-disabled={n <= PASSO_STELLE || undefined}
          aria-label={t("planner.crea.stars.less")}
        >
          {"\u{2212}"}
        </button>
        <b
          style={{
            minWidth: foglio ? 58 : 54,
            textAlign: "center",
            fontSize: foglio ? 15 : 14,
            fontWeight: 500,
            fontVariantNumeric: "tabular-nums",
          }}
        >
          {piu ? `${numero(n)} \u{00d7} ${numero(k)}` : numero(n)}
        </b>
        <button
          type="button"
          className={
            "al-bottone al-bottone--tenue al-bottone--icona" +
            (foglio ? "" : " al-bottone--piccolo")
          }
          onClick={() => manda(n + PASSO_STELLE)}
          aria-label={t("planner.crea.stars.more")}
        >
          +
        </button>
      </span>
      <span
        style={{
          gridColumn: "1 / -1",
          margin: "-6px 0 4px 20px",
          ...TENUE,
        }}
      >
        {t("planner.crea.stars.nina", {
          g: valoreDi(r0.gain),
          o: valoreDi(r0.offset),
          b: binningDi(r0.binning),
        })}
      </span>
    </>
  )
}
