/**
 * **La scelta** della Selezione (tavola v139, carta "La scelta"): da dove si parte, il calendario
 * delle notti con frame (piu' d'una) o la tendina dei progetti in corso, e a destra il resoconto:
 * per oggetto e setup delle notti, o l'anello del progetto e i suoi filtri per posa.
 */
import { Carta } from "./componenti/Carta"
import { MeseDelCalendario, giorniNelMese, vuotiPrima } from "./componenti/CalendarioNotti"
import { gesto } from "./componenti/gesto"
import { PallinoDelFiltro } from "./componenti/PallinoDelFiltro"
import { PillolaScelta } from "./componenti/PillolaScelta"
import type { Formato } from "./componenti/Tema"
import {
  annoIso,
  dueCifre,
  giornoDelMese,
  meseEAnno,
  numero,
  numeroDelGiorno,
  numeroDelMese,
  oreEMinuti,
  t,
} from "./i18n"
import { type ProgettoInCorso, type Vista, nomeLinguetta } from "./SelezioneDati"
import { AnelloDelProgetto, TendinaProgetti, nomeDelProgetto } from "./SelezioneProgetto"

/** Where the frames come from (board `parti`). */
export type Parti = "progetto" | "notte"

/** "Parti da" and its project: the choice, the projects in progress, the one chosen. */
export interface Partenza {
  parti: Parti
  setParti: (p: Parti) => void
  progetti: ProgettoInCorso[]
  /** The project shown; null: the nights, or no project in progress. */
  scelto: number | null
  scegli: (id: number) => void
}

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

// [T] CalendarioNotti.dc.html, tipo="luna" with `buone` and `stella`: a night with frames
const SEGNO = "\u2713" // glifo-ok: segno della tavola
const STELLA = "★" // glifo-ok: segno della tavola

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
  const vai = (k: number) => () => setMese({ anno: Math.floor(k / 12), mese: k % 12 })
  const celle = vuotiPrima(mese.anno, mese.mese)
  for (let d = 1; d <= giorniNelMese(mese.anno, mese.mese); d++) {
    const n = perGiorno.get(d)
    if (!n) {
      celle.push(
        <span key={d} className="al-calendario__giorno">
          <span>{d}</span>
          <span className="al-calendario__segni" />
        </span>,
      )
      continue
    }
    const sel = scelte.has(n.date)
    celle.push(
      <a
        key={d}
        className="al-calendario__giorno"
        data-tinta={sel ? "scelto-luna" : "su"}
        href="#"
        role="button"
        onClick={gesto(() => tocca(n.date))}
        aria-pressed={sel ? "true" : "false"}
        aria-label={t(sel ? "selection.calendar.day.chosen" : "selection.calendar.day", {
          giorno: giornoDelMese(n.date),
          n: numero(n.frames),
        })}
      >
        <span>{d}</span>
        <span className="al-calendario__segni al-testo al-testo--nota al-testo--forte al-testo--compatto">
          {SEGNO}
        </span>
        <span
          className="al-calendario__stella al-testo al-testo--nota al-testo--compatto"
          aria-hidden="true"
        >
          {STELLA}
        </span>
      </a>,
    )
  }
  const tot = vista.nights.length
  const scritto = meseEAnno(`${mese.anno}-${dueCifre(mese.mese + 1)}`)
  return (
    <MeseDelCalendario
      titolo={scritto.charAt(0).toUpperCase() + scritto.slice(1)}
      sub={t(tot === 1 ? "selection.calendar.one" : "selection.calendar.some", {
        n: numero(vista.chosen.length),
        tot: numero(tot),
      })}
      celle={celle}
      legenda={[{ k: "su", segno: SEGNO, tinta: "su", l: t("selection.calendar.legend") }]}
      {...(prima === undefined ? {} : { onPrima: vai(prima) })}
      {...(dopo === undefined ? {} : { onDopo: vai(dopo) })}
      primaNo={prima === undefined}
      dopoNo={dopo === undefined}
      formato={formato}
    />
  )
}

// a summary block's rows: per filter tab, frames kept and hours (board `rigaF`)
function Righe({ b }: { b: Vista["blocks"][number] }) {
  return b.rows.map((r) => (
    <div key={r.key} className="al-sel__griglia-1">
      <span className="al-riga al-spazio-3 al-testo al-testo--testo al-testo--forte">
        <PallinoDelFiltro passband={r.passband ?? undefined} />
        {nomeLinguetta(r)}
      </span>
      <span className="al-testo al-testo--testo">
        {t("selection.summary.kept", { tenuti: numero(r.kept), tot: numero(r.frames) })}
      </span>
      <span className="al-sel__riga-4">
        <b className="al-testo al-testo--grande">{oreEMinuti(r.kept_s)}</b>
        <span className="al-testo al-testo--piccolo al-testo--tenue">
          {r.kept < r.frames
            ? t("projects.row.of", { ore: oreEMinuti(r.total_s) })
            : t("selection.summary.integration")}
        </span>
      </span>
    </div>
  ))
}

// the summary's title and line: the project, the night, the nights (board `RS.tit`, `RS.sub`)
function testa(vista: Vista): { tit: string; sub: string } {
  if (vista.project)
    return { tit: nomeDelProgetto(vista.project), sub: t("selection.summary.project") }
  const tit =
    vista.chosen.length === 1
      ? t("selection.summary.night", { data: giornoDelMese(vista.chosen[0] ?? "") })
      : t("unit.nights", { n: numero(vista.chosen.length) })
  return { tit, sub: t("selection.summary.sub", { n: numero(vista.remain.total_frames) }) }
}

// summary of the choice: the project's ring, then per object and setup (or per filter and
// exposure, from a project) each filter's frames kept and hours
function Resoconto({ vista, formato }: { vista: Vista; formato: Formato }) {
  const { tit, sub } = testa(vista)
  return (
    <div className="al-colonna al-spazio-5 al-riducibile">
      <div className="al-colonna al-spazio-2">
        <span className="al-testo al-testo--numero al-testo--forte">{tit}</span>
        <span className="al-testo al-testo--testo al-testo--tenue">{sub}</span>
      </div>
      {vista.project && <AnelloDelProgetto p={vista.project} formato={formato} />}
      {vista.blocks.map((b) => (
        <div
          key={`${b.object_key}|${b.setup_name ?? ""}|${b.rows[0]?.groups[0] ?? ""}`}
          className="al-sel__colonna-10 al-separato"
        >
          <span className="al-sel__blocco-6 al-testo al-testo--testo al-testo--forte">
            {vista.project
              ? t("selection.summary.perExposure")
              : [b.object_name, b.setup_name].filter(Boolean).join(" \u00b7 ")}
          </span>
          <Righe b={b} />
        </div>
      ))}
      {vista.remain.total_frames === 0 && (
        <span className="al-testo al-testo--testo al-testo--tenue">
          {t("selection.summary.none")}
        </span>
      )}
    </div>
  )
}

// no project in progress (board `RS` with `nessuno`): say so, and start from the nights
function NessunProgetto({ notti }: { notti: () => void }) {
  return (
    <div className="al-colonna al-spazio-5 al-riducibile">
      <div className="al-colonna al-spazio-2">
        <span className="al-testo al-testo--numero al-testo--forte">
          {t("selection.noProject")}
        </span>
        <span className="al-testo al-testo--testo al-testo--tenue">
          {t("selection.noProject.sub")}
        </span>
      </div>
      <button
        type="button"
        onClick={notti}
        className="al-bottone al-bottone--pieno al-sel__blocco-5"
      >
        {t("selection.noProject.action")}
      </button>
    </div>
  )
}

// "Parti da": a project in progress or the nights, and the line that says what it takes
function PartiDa({ partenza, formato }: { partenza: Partenza; formato: Formato }) {
  const { parti, setParti } = partenza
  return (
    <div className="al-colonna al-spazio-3">
      <span className="al-testo al-testo--piccolo al-testo--tenue">{t("selection.from")}</span>
      <PillolaScelta
        forma="segmentato"
        ruolo="radio"
        allinea="inizio"
        classe="al-scelta--sottili"
        etichetta={t("selection.from")}
        formato={formato}
        opzioni={(["progetto", "notte"] as const).map((k) => ({
          l: t(k === "progetto" ? "selection.from.project" : "selection.from.nights"),
          sel: k === parti,
          on: () => setParti(k),
        }))}
      />
      <span className="al-testo al-testo--piccolo al-testo--tenue">
        {t(parti === "progetto" ? "selection.from.project.sub" : "selection.from.nights.sub")}
      </span>
    </div>
  )
}

/**
 * "La scelta": where to start from, the nights' calendar or the projects' dropdown, and the
 * summary of what they hold; `vista` null: no project in progress, the board's empty state.
 */
export function LaScelta({
  vista,
  partenza,
  calendario,
  formato,
}: {
  vista: Vista | null
  partenza: Partenza
  /** The month shown and its gestures; null: no calendar. */
  calendario: { mese: Mese; setMese: (m: Mese) => void; tocca: (data: string) => void } | null
  formato: Formato
}) {
  const { parti, progetti, scelto, scegli } = partenza
  return (
    <Carta
      formato={formato}
      padding="var(--sel-carta-pad)"
      gap="s-5"
      etichetta={t("selection.choice")}
    >
      <div className="al-sel__centro-1">
        <div className="al-colonna al-spazio-4 al-riducibile">
          <PartiDa partenza={partenza} formato={formato} />
          {parti === "progetto" && scelto !== null && (
            <TendinaProgetti
              progetti={progetti}
              scelto={scelto}
              nome={vista?.project ? nomeDelProgetto(vista.project) : ""}
              onScegli={scegli}
            />
          )}
          {parti === "notte" && vista && calendario && (
            <Calendario vista={vista} {...calendario} formato={formato} />
          )}
        </div>
        {vista ? (
          <Resoconto vista={vista} formato={formato} />
        ) : (
          <NessunProgetto notti={() => partenza.setParti("notte")} />
        )}
      </div>
    </Carta>
  )
}
