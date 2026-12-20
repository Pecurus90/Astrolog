import { type CSSProperties, useState } from "react"

import type { PlannerCreate } from "./api/planner"
import type { CreateRow as Riga, FilterRowIn as RigaChiesta } from "./api/tipi"
import { CampoIntero, NIENTE, SceltaBinning, binningDi } from "./componenti/CampoIntero"
import { PillolaScelta } from "./componenti/PillolaScelta"
import { numero, oreEMinuti, t, unite } from "./i18n"

// [T] tavola v93 Planner:966: five frames a step, five at least
const PASSO_STELLE = 5
// tavola v93 Planner:965: R, G and B in one dot
const RGB = "conic-gradient(#ff7a45 0 33%, #4fc05a 0 66%, #4a78f0 0)"

/** The exposure in seconds (tavola v139 Planner 202): written freely, sent when it is a number
 *  above 0. */
export function Posa({
  valore,
  aria,
  onPosa,
}: {
  valore: number
  aria: string
  onPosa: (s: number) => void
}) {
  const [scritto, setScritto] = useState<string | null>(null)
  const manda = () => {
    const n = Number((scritto ?? "").replace(",", "."))
    if (scritto !== null && n > 0 && n !== valore) onPosa(n)
    setScritto(null)
  }
  return (
    <label
      className="al-riga al-spazio-2 al-testo al-testo--nota al-testo--tenue"
      title={t("planner.crea.exposure.title")}
    >
      <input
        type="text"
        inputMode="numeric"
        value={scritto ?? numero(valore)}
        onChange={(e) => setScritto(e.target.value.replace(/[^0-9,.]/g, ""))}
        onBlur={manda}
        onKeyDown={(e) => {
          if (e.key === "Enter") manda()
        }}
        aria-label={aria}
        className="al-campo al-campo--numero al-campo--stretto"
      />
      {t("planner.crea.s")}
    </label>
  )
}

/**
 * Gain, offset and binning of a row (tavola v139 Planner 204): they start from Impostazioni >
 * N.I.N.A. and change for the project; the row's start, from Crea, tells which.
 */
export function RigaNina({
  r,
  riga,
  nome,
  onRiga,
}: {
  r: Riga
  riga: RigaChiesta
  nome: string
  onRiga: (nuova: RigaChiesta) => void
}) {
  const cambiati =
    r.gain !== r.start_gain || r.offset !== r.start_offset || r.binning !== r.start_binning
  return (
    <span className="al-plan__riga-47 al-testo al-testo--nota al-testo--tenue">
      <label className="al-riga al-spazio-2">
        {t("planner.crea.gain")}
        <CampoIntero
          valore={r.gain}
          aria={t("planner.crea.gain.aria", { f: nome })}
          onNumero={(n) => onRiga({ ...riga, gain: n })}
          classe="al-campo--numero al-campo--stretto"
        />
      </label>
      <label className="al-riga al-spazio-2">
        {t("planner.crea.offset")}
        <CampoIntero
          valore={r.offset}
          aria={t("planner.crea.offset.aria", { f: nome })}
          onNumero={(n) => onRiga({ ...riga, offset: n })}
          classe="al-campo--numero al-campo--stretto"
        />
      </label>
      <label className="al-riga al-spazio-2">
        {t("planner.crea.binning")}
        <SceltaBinning
          valore={r.binning}
          aria={t("planner.crea.binning.aria", { f: nome })}
          onBinning={(binning) => onRiga({ ...riga, binning })}
        />
      </label>
      <span className={cambiati ? "al-plan__da--cambiato" : "al-testo--tenue"}>
        {cambiati ? t("planner.crea.nina.changed") : t("planner.crea.nina.start")}
      </span>
    </span>
  )
}

// a number as text, or a dash when unset
const valoreDi = (n: number | null) => (n === null ? NIENTE : String(n))

/**
 * "Stelle" (tavola v139 Planner 207-208): a switch, then one row for the star filters, moved
 * together: frames per filter and their exposure. Crea counts the hours and names the filters;
 * a mono setup without R, G and B gets the row that says so.
 */
export function Stelle({
  p,
  righe,
  onStelle,
}: {
  p: PlannerCreate
  righe: RigaChiesta[]
  onStelle: (on: boolean, righe: RigaChiesta[] | null) => void
}) {
  const r0 = p.star_filters[0]
  const n = p.star_frames ?? 0
  const piu = righe.length > 1
  const manca = p.stars_missing.length > 0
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
    <div className="al-plan__colonna-31 al-separato al-separato--riga">
      <button
        type="button"
        className="al-interruttore al-plan__blocco-24"
        role="switch"
        aria-checked={p.stars}
        onClick={() => onStelle(!p.stars, null)}
      >
        <span className="al-colonna al-colonna--a-sinistra">
          <span className="al-testo al-testo--testo">{t("planner.crea.stars")}</span>
        </span>
        <span className="al-interruttore__binario" aria-hidden="true">
          <span className="al-interruttore__pomello" />
        </span>
      </button>
      {p.stars && (
        <div className="al-plan__griglia-7">
          <span className="al-riga al-spazio-3 al-riducibile">
            <i
              aria-hidden="true"
              className="al-plan__tondo-13 al-tondo al-sfondo"
              style={
                {
                  "--sfondo": manca ? "var(--tenue)" : piu ? RGB : "var(--testo)",
                } as CSSProperties
              }
            />
            <span className="al-colonna al-riducibile">
              <b className="al-testo al-testo--testo al-testo--forte">
                {manca
                  ? t("planner.crea.stars.missing", { f: p.stars_missing.join(", ") })
                  : p.star_title === null
                    ? t("planner.crea.stars.none")
                    : t("planner.crea.stars.title", { f: p.star_title })}
              </b>
              <span className="al-testo al-testo--nota al-testo--tenue">
                {manca
                  ? t("planner.crea.stars.missing.sub", { f: unite(p.stars_missing) })
                  : piu
                    ? t("planner.crea.stars.many.sub", { n: numero(n), ore })
                    : t("planner.crea.stars.one.sub", { n: numero(n), ore })}
              </span>
            </span>
          </span>
          {!r0 && <b className="al-testo al-testo--forte">{NIENTE}</b>}
          {r0 && <Controlli r0={r0} n={n} piu={piu} k={righe.length} manda={manda} />}
        </div>
      )}
    </div>
  )
}

/** Exposure, frames as the board's counter, and N.I.N.A.'s numbers, read only. */
function Controlli({
  r0,
  n,
  piu,
  k,
  manda,
}: {
  r0: Riga
  n: number
  piu: boolean
  k: number
  manda: (frame: number, posa?: number) => void
}) {
  return (
    <>
      <Posa
        valore={r0.exposure_s}
        aria={t("planner.crea.stars.exposure.aria")}
        onPosa={(s) => manda(n, s)}
      />
      <PillolaScelta
        forma="contatore"
        etichetta={t("planner.crea.stars")}
        opzioni={[
          {
            l: piu ? `${numero(n)} \u{00d7} ${numero(k)}` : numero(n),
            meno: n > PASSO_STELLE ? () => manda(n - PASSO_STELLE) : undefined,
            piu: () => manda(n + PASSO_STELLE),
            menoL: t("planner.crea.stars.less"),
            piuL: t("planner.crea.stars.more"),
          },
        ]}
      />
      <span className="al-plan__riga-47 al-testo al-testo--nota al-testo--tenue">
        {t("planner.crea.stars.nina", {
          g: valoreDi(r0.gain),
          o: valoreDi(r0.offset),
          b: binningDi(r0.binning),
        })}
      </span>
    </>
  )
}
