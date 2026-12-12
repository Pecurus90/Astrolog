/**
 * **La scelta** della Selezione (tavola v82, carta "La scelta"): da dove si parte, il calendario
 * delle notti con frame (piu' d'una), e a destra il resoconto per oggetto e setup, filtro per
 * filtro: tenuti, frame, ore. I progetti arrivano col passo 44 (tavola, "progetti non ancora").
 */
import type { ReactNode } from "react"

import { Carta } from "./componenti/Carta"
import { CorniceCalendario, cellaDi, giorniNelMese } from "./componenti/CalendarioNotti"
import { gesto } from "./componenti/gesto"
import { PillolaScelta } from "./componenti/PillolaScelta"
import type { Formato } from "./componenti/Tema"
import {
  giornoDelMese,
  numero,
  oreEMinuti,
  t,
  annoIso,
  numeroDelGiorno,
  numeroDelMese,
} from "./i18n"
import { pallinoDi } from "./MisureDati"
import { type Vista, nomeLinguetta } from "./SelezioneDati"

/** The month the selection's night calendar shows. */
export interface Mese {
  anno: number
  /** 0-11 */
  mese: number
}

// year and zero-based month of a YYYY-MM-DD date
export const meseDi = (data: string): Mese => ({
  anno: Number(annoIso(data)),
  mese: numeroDelMese(data) - 1,
})
// a month as one sortable number, for comparing months
const chiaveMese = (m: Mese): number => m.anno * 12 + m.mese

// month calendar of the nights with frames; tapping a night adds or removes it from the choice
function Calendario({
  vista,
  mese,
  setMese,
  tocca,
  formato,
}: {
  vista: Vista
  mese: Mese
  setMese: (m: Mese) => void
  tocca: (data: string) => void
  formato: Formato
}) {
  const scelte = new Set(vista.chosen)
  const qui = vista.nights.filter((n) => chiaveMese(meseDi(n.date)) === chiaveMese(mese))
  const perGiorno = new Map(qui.map((n) => [numeroDelGiorno(n.date), n]))
  const mesi = [...new Set(vista.nights.map((n) => chiaveMese(meseDi(n.date))))]
  const adesso = chiaveMese(mese)
  const prima = mesi.filter((k) => k < adesso).at(-1)
  const dopo = mesi.find((k) => k > adesso)
  const vai = (k: number | undefined) =>
    k === undefined ? undefined : () => setMese({ anno: Math.floor(k / 12), mese: k % 12 })
  const giorni = giorniNelMese(mese.anno, mese.mese)
  const celle: ReactNode[] = []
  for (let d = 1; d <= giorni; d++) {
    const n = perGiorno.get(d)
    const sel = n !== undefined && scelte.has(n.date)
    const stile = {
      ...cellaDi(formato),
      background: sel ? "var(--testo)" : n ? "var(--giorno-su)" : "var(--carta-2)",
      color: sel ? "var(--carta)" : n ? "var(--giorno-su-testo)" : "var(--testo)",
      cursor: n ? "pointer" : "default",
      fontWeight: 500,
    }
    if (!n) {
      celle.push(
        <span key={d} className="al-c-calendario-notti__colonna-4" style={stile}>
          <span>{d}</span>
        </span>,
      )
      continue
    }
    const aria = t(sel ? "selection.calendar.day.chosen" : "selection.calendar.day", {
      giorno: giornoDelMese(n.date),
      n: numero(n.frames),
    })
    celle.push(
      <a
        key={d}
        className="al-c-calendario-notti__colonna-4"
        href="#"
        role="button"
        onClick={gesto(() => tocca(n.date))}
        aria-pressed={sel ? "true" : "false"}
        aria-label={aria}
        style={stile}
      >
        <span>{d}</span>
        <span className="al-c-calendario-notti__blocco-2">{"\u2713"}</span>
        <span className="al-c-calendario-notti__strato-1" aria-hidden="true">
          {"\u2605"}
        </span>
      </a>,
    )
  }
  const tot = vista.nights.length
  const sub = t(tot === 1 ? "selection.calendar.one" : "selection.calendar.some", {
    n: numero(vista.chosen.length),
    tot: numero(tot),
  })
  return (
    <CorniceCalendario
      anno={mese.anno}
      mese={mese.mese}
      sub={sub}
      celle={celle}
      legenda={[
        {
          s: "\u2713",
          l: t("selection.calendar.legend"),
          bg: "var(--giorno-su)",
          fg: "var(--giorno-su-testo)",
        },
      ]}
      onPrima={vai(prima)}
      onDopo={vai(dopo)}
      primaNo={prima === undefined}
      dopoNo={dopo === undefined}
      formato={formato}
    />
  )
}

// summary of the chosen nights: per object, setup and filter, frames kept and hours
function Resoconto({ vista }: { vista: Vista }) {
  const frame = vista.remain.total_frames
  const titolo =
    vista.chosen.length === 1
      ? t("selection.summary.night", { data: giornoDelMese(vista.chosen[0] ?? "") })
      : t("unit.nights", { n: numero(vista.chosen.length) })
  return (
    <div className="al-sel__colonna-8">
      <div className="al-sel__colonna-9">
        <span className="al-sel__testo-9">{titolo}</span>
        <span className="al-sel__testo-3">{t("selection.summary.sub", { n: numero(frame) })}</span>
      </div>
      {vista.blocks.map((b) => (
        <div
          key={`${b.object_key}|${b.setup_name ?? ""}|${b.rows[0]?.groups[0] ?? ""}`}
          className="al-sel__colonna-10"
        >
          <span className="al-sel__blocco-6">
            {[b.object_name, b.setup_name].filter(Boolean).join(" \u00b7 ")}
          </span>
          {b.rows.map((r) => (
            <div key={r.key} className="al-sel__griglia-1">
              <span className="al-sel__riga-3">
                <span
                  className="al-sel__tondo-1"
                  aria-hidden="true"
                  style={pallinoDi(r.passband ?? undefined)}
                />
                {nomeLinguetta(r)}
              </span>
              <span className="al-sel__testo-10">
                {t("selection.summary.kept", { tenuti: numero(r.kept), tot: numero(r.frames) })}
              </span>
              <span className="al-sel__riga-4">
                <b className="al-sel__testo-11">{oreEMinuti(r.kept_s)}</b>
                <span className="al-sel__testo-4">
                  {r.kept < r.frames
                    ? t("projects.row.of", { ore: oreEMinuti(r.total_s) })
                    : t("selection.summary.integration")}
                </span>
              </span>
            </div>
          ))}
        </div>
      ))}
      {frame === 0 && <span className="al-sel__testo-12">{t("selection.summary.none")}</span>}
    </div>
  )
}

// "Your choice" card: start from nights, their calendar, and the summary of what they hold
export function LaScelta({
  vista,
  mese,
  setMese,
  tocca,
  formato,
}: {
  vista: Vista
  mese: Mese
  setMese: (m: Mese) => void
  tocca: (data: string) => void
  formato: Formato
}) {
  return (
    <Carta
      formato={formato}
      padding="var(--sel-carta-pad)"
      gap={14}
      etichetta={t("selection.choice")}
    >
      <div className="al-sel__centro-1">
        <div className="al-sel__colonna-3">
          <div className="al-sel__colonna-4">
            <span className="al-sel__testo-4">{t("selection.from")}</span>
            <PillolaScelta
              forma="segmentato"
              ruolo="radio"
              allinea="flex-start"
              classe="al-scelta--sottili"
              etichetta={t("selection.from")}
              formato={formato}
              opzioni={[{ l: t("selection.from.nights"), sel: true }]}
            />
            <span className="al-sel__testo-5">{t("selection.from.noProjects")}</span>
          </div>
          <Calendario vista={vista} mese={mese} setMese={setMese} tocca={tocca} formato={formato} />
        </div>
        <Resoconto vista={vista} />
      </div>
    </Carta>
  )
}
