import { useNavigate, useSearchParams } from "react-router"

import { type Domanda, type Statistiche as Dati, useStatistiche } from "./api/statistiche"
import { ComingSoon } from "./ComingSoon"
import { Avviso, NonDisponibile } from "./componenti/Avviso"
import { Carta } from "./componenti/Carta"
import { useFormato } from "./componenti/formato"
import { Pagina } from "./componenti/Pagina"
import { PillolaScelta } from "./componenti/PillolaScelta"
import { Scheletro } from "./componenti/Scheletro"
import { Tema } from "./componenti/Tema"
import { maiuscola, t } from "./i18n"
import { LAnnoInUnColpo, Volumi } from "./StatisticheAnno"
import { CalendarioDellAnno } from "./StatisticheCalendario"
import { CieloDelSito } from "./StatisticheCielo"
import { type SetupPerId, setupPerId } from "./StatisticheDati"
import { PerFiltro, PerSetup } from "./StatisticheFiltri"
import { Tendina, vociDi } from "./StatisticheGrafico"
import { Capacita } from "./StatisticheQualita"
import { LeStagioni } from "./StatisticheStagioni"

// The address' word for every year together.
const TUTTI = "tutti"
// The address' word for no comparison.
const NESSUNO = "nessuno"

// A choice of the page: its key in the address and the value, or none for the page's own.
type Scegli = (chiave: string, valore: string | null) => void

/**
 * **Statistiche** (board `Statistiche` v139, contract `docs/domini/statistiche.md`): a site's year
 * beside another. What is chosen lives in the address (`sito`, `anno`, `con`, `setup`), so a view
 * can be sent; the numbers come ready from the backend.
 *
 * - **Out until its step**: the phone (48).
 */
export function Statistiche() {
  return useFormato() === "telefono" ? <ComingSoon pagina="nav.stats" /> : <StatisticheDesktop />
}

// A number of the address, or nothing.
const numeroDa = (scritto: string | null): number | null => Number(scritto) || null

// What the address asks, in the backend's words.
function domandaDa(indirizzo: URLSearchParams): Domanda {
  const [anno, con] = [indirizzo.get("anno"), indirizzo.get("con")]
  return {
    site: numeroDa(indirizzo.get("sito")),
    rig: numeroDa(indirizzo.get("setup")),
    year: numeroDa(anno),
    compare: numeroDa(con),
    calendar_year: numeroDa(indirizzo.get("calendario")),
    every_year: anno === TUTTI,
    no_compare: con === NESSUNO,
  }
}

// What a choice empties: another site has its own years and setups, another year its neighbour.
const CADONO: Record<string, string[]> = {
  sito: ["anno", "con", "setup", "calendario"],
  anno: ["con"],
}

// The page while it is read, when it does not read, and full.
function StatisticheDesktop() {
  const [indirizzo, cambia] = useSearchParams()
  const domanda = domandaDa(indirizzo)
  const letti = useStatistiche(domanda)
  const scegli: Scegli = (chiave, valore) =>
    cambia(
      (p) => {
        for (const k of [chiave, ...(CADONO[chiave] ?? [])]) p.delete(k)
        if (valore !== null) p.set(chiave, valore)
        return p
      },
      { replace: true },
    )
  let corpo = <Scheletro testo={t("stats.loading")} />
  if (letti.data) corpo = <Contenuto dati={letti.data} domanda={domanda} scegli={scegli} />
  else if (letti.isError)
    corpo = (
      <NonDisponibile
        formato="desktop"
        titolo={t("stats.failed")}
        riprova={() => void letti.refetch()}
      />
    )
  return (
    <Pagina formato="desktop">
      <Tema foglio="nuovo">
        <div className="al-stat__centro-1" data-formato="desktop">
          {corpo}
        </div>
      </Tema>
    </Pagina>
  )
}

// The cards in the board's order; without a night, how the page is born.
function Contenuto({ dati, domanda, scegli }: { dati: Dati; domanda: Domanda; scegli: Scegli }) {
  const vai = useNavigate()
  if (!dati.chosen)
    return (
      <>
        <Carta colonne={12} ritardo={0} padding="s-6 s-7" gap="s-5" etichetta={t("nav.stats")}>
          <span className="al-titolo-pagina" aria-hidden="true">
            {t("nav.stats")}
          </span>
        </Carta>
        <Avviso
          tipo="pagina"
          segno="?"
          titolo={t("stats.empty")}
          testo={t("stats.empty.why")}
          azione={t("action.addFolders")}
          onAzione={() => void vai("/impostazioni/cartelle")}
        />
      </>
    )
  const setup = setupPerId(dati.choices.rigs)
  const piuSetup = dati.choices.rigs.length > 1
  return (
    <>
      <TestaDellaPagina dati={dati} chosen={dati.chosen} setup={setup} scegli={scegli} />
      <LAnnoInUnColpo dati={dati} />
      <CalendarioDellAnno dati={dati} su={(anno) => scegli("calendario", anno)} />
      <Volumi dati={dati} setup={setup} />
      <Capacita dati={dati} domanda={domanda} setup={setup} />
      <CieloDelSito dati={dati} />
      <LeStagioni dati={dati} setup={setup} />
      <PerFiltro dati={dati} colonne={piuSetup ? 7 : 12} />
      {piuSetup && <PerSetup dati={dati} setup={setup} />}
    </>
  )
}

// What the page shows, with every choice resolved.
type Scelto = NonNullable<Dati["chosen"]>

// The setup in the title: the chosen one, the only one, or all of them.
function qualeSetup(choices: Dati["choices"], chosen: Scelto, setup: SetupPerId): string {
  const [primo, ...altri] = choices.rigs
  if (chosen.rig === null && altri.length > 0) return t("stats.rigs.all")
  return setup(chosen.rig ?? primo?.id ?? null).nome
}

// The title with the site and the setup, the years, and the menus.
function TestaDellaPagina({
  dati: { choices },
  chosen,
  setup,
  scegli,
}: {
  dati: Dati
  chosen: Scelto
  setup: SetupPerId
  scegli: Scegli
}) {
  const sito = choices.sites.find((s) => s.id === chosen.site)
  const anni = choices.years.map((a) => ({
    l: String(a),
    sel: a === chosen.year,
    on: () => scegli("anno", String(a)),
  }))
  const tutti = { l: t("stats.all"), sel: chosen.year === null, on: () => scegli("anno", TUTTI) }
  return (
    <Carta colonne={12} ritardo={0} padding="s-6 s-7" gap="s-5" etichetta={t("nav.stats")}>
      <div className="al-riga al-a-capo al-tra al-spazio-5">
        <span className="al-colonna al-spazio-1">
          <span className="al-titolo-pagina" aria-hidden="true">
            {t("nav.stats")}
          </span>
          <span className="al-testo al-testo--piccolo al-testo--tenue">
            {
              `${sito?.name ?? ""} · ${qualeSetup(choices, chosen, setup)}` /* glifo-ok: punto della tavola */
            }
          </span>
        </span>
        <PillolaScelta
          forma="segmentato"
          classe="al-scelta--sottili"
          etichetta={t("research.measures.year")}
          opzioni={anni.length > 1 ? [...anni, tutti] : anni}
        />
      </div>
      <LeScelte choices={choices} chosen={chosen} scegli={scegli} />
    </Carta>
  )
}

// What to compare with, the site, the setup: each where there is something to choose.
function LeScelte({
  choices,
  chosen,
  scegli,
}: {
  choices: Dati["choices"]
  chosen: Scelto
  scegli: Scegli
}) {
  const altri = choices.years.filter((a) => a !== chosen.year).reverse()
  const setup = choices.rigs.filter((r) => r.id !== null)
  return (
    <div className="al-stat__riga-3 al-separato">
      {chosen.year !== null && altri.length > 0 && (
        <Scelta
          etichetta={t("stats.compare")}
          valore={String(chosen.compare ?? NESSUNO)}
          voci={[...vociDi(altri), { v: NESSUNO, l: t("ui.word.noneM") }]}
          su={(v) => scegli("con", v)}
        />
      )}
      <Scelta
        etichetta={maiuscola(t("ui.word.site"))}
        valore={String(chosen.site)}
        voci={choices.sites.map((s) => ({
          v: String(s.id),
          l: s.home ? t("stats.site.home", { nome: s.name }) : s.name,
        }))}
        su={(v) => scegli("sito", v)}
      />
      {choices.rigs.length > 1 && (
        <Scelta
          etichetta={t("ui.word.rig")}
          valore={String(chosen.rig ?? "")}
          voci={[
            { v: "", l: maiuscola(t("ui.word.all")) },
            ...setup.map((r) => ({ v: String(r.id), l: r.title ?? "" })),
          ]}
          su={(v) => scegli("setup", v || null)}
        />
      )}
    </div>
  )
}

// A menu of the head with its word before it.
function Scelta(p: Omit<Parameters<typeof Tendina>[0], "classe">) {
  return (
    <span className="al-stat__riga-4 al-testo al-testo--testo al-testo--tenue">
      <span aria-hidden="true">{p.etichetta}</span>
      <Tendina {...p} classe="al-stat__blocco-4" />
    </span>
  )
}
