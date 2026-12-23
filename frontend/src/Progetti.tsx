import { type CSSProperties, type ReactNode, useState } from "react"

import { Carta } from "./componenti/Carta"
import { useFormato } from "./componenti/formato"
import { gesto } from "./componenti/gesto"
import { Pagina as Cornice } from "./componenti/Pagina"
import { RigaElenco } from "./componenti/RigaElenco"
import { type CartaScheletro, Scheletro } from "./componenti/Scheletro"
import { Tema } from "./componenti/Tema"
import { CartaPrimaLettura } from "./CartaPrimaLettura"
import { usePaginaDeiProgetti } from "./ProgettiAzioni"
import { ApriIlPlanner, ErroreDeiProgetti, ProgettiSenzaSito } from "./ProgettiPezzi"
import { ProgettiScheda } from "./ProgettiScheda"
import { ProgettiTelefono } from "./ProgettiTelefono"
import {
  GRUPPI,
  type Gruppo,
  NOME_GRUPPO,
  ORDINI,
  type Ordine,
  type Riga,
  VUOTO_GRUPPO,
  anelloDi,
  annunciateDi,
  filtriDi,
  nomeDi,
  riempimento,
  sottoDi,
  sottotitoloDeiProgetti,
  statoDi,
} from "./ProgettiDati"

import { numero, oreOSenzaDurata, t, maiuscola } from "./i18n"

// [T] Progetti.dc.html `gruppi` (208): a closed group shows three rows
const RIGHE_CHIUSE = 3

// loading skeleton of the Projects page: the list and the card
const SCHELETRO: CartaScheletro[] = [
  {
    col: "1",
    h: "520px",
    blocchi: [
      { h: "40px", r: "999px" },
      { h: "14px", w: "120px" },
      { h: "64px", r: "18px" },
      { h: "64px", r: "18px" },
      { h: "64px", r: "18px" },
      { flex: "1" },
    ],
  },
  {
    col: "2",
    h: "520px",
    blocchi: [
      { riga: [{ h: "30px", w: "220px" }, t("state.loading")], tra: true },
      { h: "170px", w: "170px", r: "999px" },
      { flex: "1" },
    ],
  },
]

/**
 * **Progetti** (board v139): every project in its group, from the good months the backend wrote;
 * the card of the chosen one beside it. The phone keeps its v76 page until step 48.
 *
 * - **Nothing is counted here**: percentages, bars, groups, nights and medians come ready.
 * - **The chosen project is in the address** (`?p=`): the Dashboard's rows open it.
 */
export function Progetti() {
  return useFormato() === "telefono" ? <ProgettiTelefono /> : <ProgettiDesktop />
}

// Desktop page on board v139: list card left, chosen project right
function ProgettiDesktop() {
  const pg = usePaginaDeiProgetti(false)
  const { elenco, progetti, scelto } = pg
  const [aperti, setAperti] = useState<Partial<Record<Gruppo, boolean>>>({})
  const domanda = pg.domanda > 0 && (
    <CartaPrimaLettura dove="progetti" asked={pg.domanda} formato="desktop" />
  )

  const corpo = corpoDeiProgetti({
    legge: elenco.isPending,
    muto: !elenco.data,
    vuoto: progetti.length === 0,
    domanda,
    onRiprova: () => void elenco.refetch(),
  })

  const elencoDeiGruppi = (
    <Carta formato="desktop" padding="s-6 s-5" gap="s-5" etichetta={t("projects.list")}>
      <div className="al-colonna al-spazio-3">
        <input
          value={pg.cerca}
          onChange={(e) => pg.setCerca(e.target.value)}
          placeholder={t("projects.search")}
          aria-label={t("projects.search")}
          type="search"
          className="al-campo al-campo--tondo"
        />
        <select
          value={pg.ordine}
          onChange={(e) => pg.setOrdine(e.target.value as Ordine)}
          aria-label={t("projects.order")}
          className="al-tendina al-tendina--tondo al-prog__ordine"
        >
          {ORDINI.map(([v, k]) => (
            <option key={v} value={v}>
              {t(k)}
            </option>
          ))}
        </select>
      </div>
      {domanda}
      {pg.senzaCasa && <ProgettiSenzaSito formato="desktop" />}
      {pg.nessuno && (
        <span className="al-prog__blocco-5 al-testo al-testo--testo">
          {t("search.nothing", { q: pg.cerca.trim() })}
        </span>
      )}
      {GRUPPI.map((g) => {
        const tutte = pg.righeDel(g)
        const sempre = g === "running" || !!pg.cerca.trim() || tutte.length <= RIGHE_CHIUSE
        const aperto = sempre || !!aperti[g]
        const viste = aperto
          ? tutte
          : [
              ...tutte.slice(0, RIGHE_CHIUSE),
              ...tutte.slice(RIGHE_CHIUSE).filter((p) => p.id === scelto?.id),
            ]
        return (
          <div key={g} className="al-colonna al-spazio-2">
            <span className="al-prog__riga-4">
              <b className="al-testo al-testo--nota al-testo--forte al-testo--di-fila">
                {
                  `${t(NOME_GRUPPO[g]).toUpperCase()} · ${numero(tutte.length)}` /* glifo-ok: punto della tavola */
                }
              </b>
            </span>
            {viste.map((p) => (
              <RigaDelProgetto
                key={p.id}
                p={p}
                scelto={p.id === scelto?.id}
                nuovo={p.id === pg.nuovo}
                onScegli={() => pg.scegli(p.id)}
              />
            ))}
            {!sempre && (
              <a
                href="#"
                onClick={gesto(() => setAperti({ ...aperti, [g]: !aperto }))}
                aria-expanded={aperto ? "true" : "false"}
                className="al-bottone al-bottone--contorno al-bottone--blocco al-bottone--a-sinistra al-prog__blocco-8"
              >
                {aperto ? t("action.showLess") : t("projects.more", { n: numero(tutte.length) })}
              </a>
            )}
            {tutte.length === 0 && (
              <span className="al-prog__blocco-9 al-testo al-testo--piccolo al-testo--tenue">
                {pg.cerca.trim() ? t("projects.search.noneHere") : t(VUOTO_GRUPPO[g])}
              </span>
            )}
          </div>
        )
      })}
    </Carta>
  )

  return (
    <Cornice formato="desktop">
      <Tema foglio="nuovo">
        <div className="al-colonna al-spazio-5">
          {elenco.data && progetti.length > 0 && (
            <div className="al-comune__riga-64">
              <span className="al-solo-voce al-testo al-testo--forte al-testo--titolo-grande">
                {t("nav.projects")}
              </span>
              <span className="al-testo al-testo--testo al-testo--tenue">
                {sottotitoloDeiProgetti(progetti)}
              </span>
            </div>
          )}
          {corpo}
          {corpo === null && (
            <div className="al-prog__centro-1 al-prog__blocco-1" data-vista="desktop">
              {elencoDeiGruppi}
              {scelto !== null && (
                <ProgettiScheda
                  key={scelto.id}
                  riga={scelto}
                  tutti={progetti}
                  onVia={() => pg.scegli(null)}
                  senzaCasa={pg.senzaCasa}
                />
              )}
            </div>
          )}
        </div>
      </Tema>
    </Cornice>
  )
}

/** The page in place of the list: the skeleton, the error, or no project yet (board 21-24). */
function corpoDeiProgetti(x: {
  legge: boolean
  muto: boolean
  vuoto: boolean
  domanda: ReactNode
  onRiprova: () => void
}): ReactNode {
  if (x.legge)
    return (
      <Scheletro
        formato="desktop"
        carte={SCHELETRO}
        griglia="minmax(0,5fr) minmax(0,7fr)"
        gap="16px"
      />
    )
  if (x.muto) return <ErroreDeiProgetti formato="desktop" onRiprova={x.onRiprova} />
  if (!x.vuoto) return null
  return (
    <>
      {x.domanda}
      <Carta
        formato="desktop"
        padding="s-7 s-7"
        gap="s-5"
        allinea="flex-start"
        etichetta={maiuscola(t("ui.word.noProjects"))}
      >
        <span
          className="al-comune__tondo-12 al-testo al-testo--titolo al-testo--tenue"
          aria-hidden="true"
        >
          {"◉" /* glifo-ok: segno della tavola */}
        </span>
        <span className="al-testo al-testo--titolo al-testo--forte">{t("projects.empty")}</span>
        <ApriIlPlanner />
      </Carta>
    </>
  )
}

/** A list row (`riga`, 190-199): ring, name, rig, the filters' bar, state; hours and goal. */
function RigaDelProgetto({
  p,
  scelto,
  nuovo,
  onScegli,
}: {
  p: Riga
  scelto: boolean
  nuovo: boolean
  onScegli: () => void
}) {
  const { provvisorie, nonTrovate } = annunciateDi(p)
  const grande = p.done_pct === null || p.goal_reached
  return (
    <RigaElenco
      classe="al-prog__griglia-1"
      titolo={nomeDi(p)}
      attiva={scelto}
      evidenza={nuovo}
      onScegli={onScegli}
    >
      <span
        className="al-prog__tondo-3 al-sfondo"
        style={{ "--sfondo": riempimento(p) } as CSSProperties}
      >
        <span
          className="al-prog__tondo-4 al-testo al-testo--nota al-testo--forte"
          data-grande={grande ? "true" : undefined}
        >
          {anelloDi(p)}
        </span>
      </span>
      <span className="al-colonna al-spazio-1 al-riducibile">
        <b className="al-testo al-testo--medio al-testo--forte al-prog__taglia">{nomeDi(p)}</b>
        <span className="al-testo al-testo--piccolo al-testo--tenue al-prog__taglia">
          {p.rig_title ?? ""}
        </span>
        {p.bar.length > 0 && p.done_s > 0 && (
          <span className="al-comune__riga-41 al-fondo--traccia al-prog__barra" aria-hidden="true">
            {filtriDi(p).map((b) => (
              <span
                key={b.l}
                className="al-prog__blocco-4 al-sfondo"
                style={{ "--prog-width": b.w, "--sfondo": b.c } as CSSProperties}
              />
            ))}
          </span>
        )}
        <span
          className="al-prog__blocco-7 al-puntini al-testo al-testo--piccolo al-prog__taglia"
          data-fermo={p.group === "stalled" ? "true" : undefined}
        >
          {statoDi(p)}
        </span>
      </span>
      <span className="al-prog__colonna-5">
        <b className="al-testo al-testo--medio al-testo--forte al-testo--di-fila">
          {oreOSenzaDurata(p.done_s, p.untimed)}
        </b>
        <span
          className="al-prog__testo-11 al-testo al-testo--nota"
          data-oltre={p.over_s > 0 ? "true" : undefined}
        >
          {sottoDi(p)}
        </span>
        {provvisorie && (
          <span className="al-ore-provvisorie al-testo al-testo--nota al-testo--forte al-testo--tenue">
            {provvisorie}
          </span>
        )}
        {nonTrovate && (
          <span className="al-ore-provvisorie al-testo al-testo--nota al-testo--forte al-testo--tenue al-ore-provvisorie--non-trovate">
            {nonTrovate}
          </span>
        )}
      </span>
    </RigaElenco>
  )
}
