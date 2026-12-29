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
  RigaSolare,
  SchedaSolare,
  type SolariDellaPagina,
  useSolariDellaPagina,
} from "./ProgettiSolari"
import {
  GRUPPI,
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

import { type Chiave, numero, oreOSenzaDurata, t, maiuscola } from "./i18n"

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
 * - **The chosen project is in the address** (`?p=`): the Dashboard's rows open it; `?s=` a body
 *   saved from the Planner, in the last group.
 */
export function Progetti() {
  return useFormato() === "telefono" ? <ProgettiTelefono /> : <ProgettiDesktop />
}

/** The list card: search, order, the first reading's question, the groups, the saved bodies last. */
function ElencoDeiProgetti({
  pg,
  solari,
  scelto,
  domanda,
}: {
  pg: ReturnType<typeof usePaginaDeiProgetti>
  solari: SolariDellaPagina
  scelto: Riga | null
  domanda: ReactNode
}) {
  const cerca = pg.cerca.trim()
  return (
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
      {pg.nessuno && solari.righe.length === 0 && (
        <span className="al-prog__blocco-5 al-testo al-testo--testo">
          {t("search.nothing", { q: cerca })}
        </span>
      )}
      {GRUPPI.map((g) => (
        <GruppoDellElenco
          key={g}
          nome={NOME_GRUPPO[g]}
          vuoto={VUOTO_GRUPPO[g]}
          intero={g === "running"}
          cerca={cerca}
          righe={pg.righeDel(g)}
          scelto={scelto?.id}
          riga={(p) => (
            <RigaDelProgetto
              key={p.id}
              p={p}
              scelto={p.id === scelto?.id}
              nuovo={p.id === pg.nuovo}
              onScegli={() => pg.scegli(p.id)}
            />
          )}
        />
      ))}
      <GruppoDellElenco
        nome="ui.word.solarSystem"
        vuoto="projects.group.solar.empty"
        cerca={cerca}
        righe={solari.righe}
        scelto={solari.scelto?.id}
        riga={(p) => (
          <RigaSolare
            key={p.id}
            p={p}
            scelto={p.id === solari.scelto?.id}
            nuovo={p.id === solari.nuovo}
            onScegli={() => solari.scegli(p.id)}
          />
        )}
      />
    </Carta>
  )
}

/** The two lists as one page: read when both are, tried again together. */
function statoDegliElenchi(
  elenco: ReturnType<typeof usePaginaDeiProgetti>["elenco"],
  solari: SolariDellaPagina["elenco"],
) {
  return {
    legge: elenco.isPending || solari.isPending,
    muto: !elenco.data || !solari.data,
    onRiprova: () => {
      void elenco.refetch()
      void solari.refetch()
    },
  }
}

// Desktop page on board v139: list card left, chosen project right
function ProgettiDesktop() {
  const pg = usePaginaDeiProgetti(false)
  const { progetti } = pg
  const solari = useSolariDellaPagina(pg.cerca, pg.ordine, progetti.length)
  // one card at a time: a saved body in the address takes the place of the first project
  const scelto = solari.scelto ? null : pg.scelto
  const domanda = pg.domanda > 0 && (
    <CartaPrimaLettura dove="progetti" asked={pg.domanda} formato="desktop" />
  )
  const corpo = corpoDeiProgetti({
    ...statoDegliElenchi(pg.elenco, solari.elenco),
    vuoto: progetti.length + solari.tutti.length === 0,
    domanda,
  })

  return (
    <Cornice formato="desktop">
      <Tema foglio="nuovo">
        <div className="al-colonna al-spazio-5">
          {corpo === null && (
            <div className="al-comune__riga-64">
              <span className="al-solo-voce al-testo al-testo--forte al-testo--titolo-grande">
                {t("nav.projects")}
              </span>
              <span className="al-testo al-testo--testo al-testo--tenue">
                {sottotitoloDeiProgetti(progetti, solari.tutti.length)}
              </span>
            </div>
          )}
          {corpo}
          {corpo === null && (
            <div className="al-prog__centro-1 al-prog__blocco-1" data-vista="desktop">
              <ElencoDeiProgetti pg={pg} solari={solari} scelto={scelto} domanda={domanda} />
              {scelto !== null && (
                <ProgettiScheda
                  key={scelto.id}
                  riga={scelto}
                  tutti={progetti}
                  onVia={() => pg.scegli(null)}
                  senzaCasa={pg.senzaCasa}
                />
              )}
              {solari.scelto && (
                <SchedaSolare
                  key={`s${solari.scelto.id}`}
                  p={solari.scelto}
                  onVia={() => solari.scegli(null)}
                />
              )}
            </div>
          )}
        </div>
      </Tema>
    </Cornice>
  )
}

/** A group of the list (`gruppi`, 208): its name and count, three rows and the chosen one until it
 *  is opened; whole when `intero` and while searching. */
function GruppoDellElenco<R extends { id: number }>({
  nome,
  vuoto,
  intero = false,
  cerca,
  righe,
  scelto,
  riga,
}: {
  nome: Chiave
  vuoto: Chiave
  intero?: boolean
  cerca: string
  righe: R[]
  scelto: number | undefined
  riga: (r: R) => ReactNode
}) {
  const [voluto, setVoluto] = useState(false)
  const sempre = intero || cerca !== "" || righe.length <= RIGHE_CHIUSE
  const aperto = sempre || voluto
  const viste = righe.filter((r, i) => aperto || i < RIGHE_CHIUSE || r.id === scelto)
  return (
    <div className="al-colonna al-spazio-2">
      <span className="al-prog__riga-4">
        <b className="al-testo al-testo--nota al-testo--forte al-testo--di-fila">
          {`${t(nome).toUpperCase()} \u00b7 ${numero(righe.length)}`}
        </b>
      </span>
      {viste.map(riga)}
      {!sempre && (
        <a
          href="#"
          onClick={gesto(() => setVoluto(!aperto))}
          aria-expanded={aperto ? "true" : "false"}
          className="al-bottone al-bottone--contorno al-bottone--blocco al-bottone--a-sinistra al-prog__blocco-8"
        >
          {aperto ? t("action.showLess") : t("projects.more", { n: numero(righe.length) })}
        </a>
      )}
      {righe.length === 0 && (
        <span className="al-prog__blocco-9 al-testo al-testo--piccolo al-testo--tenue">
          {t(cerca ? "projects.search.noneHere" : vuoto)}
        </span>
      )}
    </div>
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
