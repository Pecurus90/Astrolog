import { useEffect, useState } from "react"
import { useSearchParams } from "react-router"

import {
  type AzionePiano,
  codiceDelRifiuto,
  notteSuperata,
  type PianoPagina,
  useAzioneSulPiano,
  usePianoDellaNotte,
} from "./api/pianoDellaNotte"
import { ComingSoon } from "./ComingSoon"
import { Carta } from "./componenti/Carta"
import { useFormato } from "./componenti/formato"
import { gesto } from "./componenti/gesto"
import { Pagina as Cornice } from "./componenti/Pagina"
import { Scheletro } from "./componenti/Scheletro"
import { Tema } from "./componenti/Tema"
import { numero, t } from "./i18n"
import { PianoDellaNotteEventi } from "./PianoDellaNotteEventi"
import { PianoDellaNotteLinea } from "./PianoDellaNotteLinea"
import { PianoDellaNotteProposte } from "./PianoDellaNotteProposte"
import {
  AltroPiano,
  PianoNonLetto,
  SCHELETRO_DEL_PIANO,
  SitoDellaNotte,
  StrisciaDelleNotti,
} from "./PianoDellaNotteTesta"
import { PianoDellaNotteTotali } from "./PianoDellaNotteTotali"
import type { Fai, Proposta } from "./PianoDellaNotteDati"

/**
 * The **Piano della notte**, Deep sky (board v100+v101 on delivery v139): the step before
 * N.I.N.A. (Marco 21/12/2026). It opens on the automatic plan the backend composed and saved,
 * and edits it whole: drag, stretch, take out, add, frames per round. Every answer is the whole
 * plan again; nothing is counted here. `?setup=` and `?notte=` open one plan.
 *
 * - **Out until their step**: Sistema solare ("in arrivo"), comets, the phone (48). The Ricerca has its own page.
 */
export function PianoDellaNotte() {
  return useFormato() === "telefono" ? <ComingSoon pagina="nav.plan" /> : <PianoDesktop />
}

// The page's desktop: the night card, then proposals beside the timeline and the totals.
function PianoDesktop() {
  return (
    <Cornice formato="desktop">
      <Tema foglio="nuovo">
        <div className="al-colonna al-spazio-5">
          <IlPiano />
        </div>
      </Tema>
    </Cornice>
  )
}

// Proposals on the left, the timeline and the totals on the right; the proposal being dragged
// shows as the timeline's ghost.
function DueColonne({
  piano,
  fai,
  rifiuto,
  occupato,
}: {
  piano: PianoPagina
  fai: Fai
  rifiuto: string | null
  occupato: boolean
}) {
  const [trascinata, setTrascinata] = useState<Proposta | null>(null)
  // the plan's setup, named beside each proposal and in the timeline (board v100 `set`, `notteT`)
  const setup = piano.setups.find((s) => s.setup_id === piano.setup_id)?.name ?? ""
  return (
    <div className="al-piano__griglia-2">
      <div className="al-colonna al-spazio-5 al-riducibile">
        <PianoDellaNotteProposte
          piano={piano}
          fai={fai}
          rifiuto={rifiuto}
          trascina={setTrascinata}
          setup={setup}
        />
        <PianoDellaNotteEventi piano={piano} />
      </div>
      <div className="al-colonna al-spazio-5 al-riducibile">
        <PianoDellaNotteLinea
          piano={piano}
          fai={fai}
          occupato={occupato}
          trascinata={trascinata}
          setup={setup}
          rifiuto={rifiuto}
        />
        <PianoDellaNotteTotali piano={piano} />
      </div>
    </div>
  )
}

// The plan of the chosen setup and night, opened, with its states.
function IlPiano() {
  const [indirizzo] = useSearchParams()
  const [scelto, setScelto] = useState<number | null>(Number(indirizzo.get("setup")) || null)
  const [notteScelta, setNotte] = useState<string | null>(indirizzo.get("notte"))
  // no setup chosen yet: the backend opens the first of its dropdown
  const q = { setup_id: scelto, night_id: notteScelta }
  const piano = usePianoDellaNotte(q, true)
  const azione = useAzioneSulPiano(q)
  const codice = codiceDelRifiuto(piano.error)
  const superata = notteSuperata(codice)
  useEffect(() => {
    if (superata) setNotte(null)
  }, [superata])
  if (piano.isPending || superata)
    return <Scheletro carte={SCHELETRO_DEL_PIANO} testo={t("plan.loading")} />
  if (!piano.data || codice === "no_active_site")
    return <PianoNonLetto codice={codice} riprova={() => void piano.refetch()} />
  const p = piano.data
  return (
    <>
      <CartaDellaNotte
        piano={p}
        scegliSetup={(id) => {
          azione.reset()
          setScelto(id)
        }}
        scegliNotte={(n) => {
          azione.reset()
          setNotte(n)
        }}
      />
      <DueColonne
        piano={p}
        fai={(d: AzionePiano) => azione.mutate(d)}
        rifiuto={codiceDelRifiuto(azione.error)}
        occupato={azione.isPending}
      />
    </>
  )
}

// A setup in the dropdown with its plan's blocks that night: "FRA400 / 4 blocchi" (board v100
// `set`); the name alone when it has none or none is saved.
const voceDelSetup = (nome: string, blocchi: number | null | undefined): string => {
  if (!blocchi) return nome
  return blocchi === 1
    ? t("plan.setup.block", { setup: nome })
    : t("plan.setup.blocks", { setup: nome, n: numero(blocchi) })
}

// The modes of the setup for the night: only Deep sky today (D7).
const MODI = [
  { l: "ui.word.deepSky", on: true },
  { l: "ui.word.solarSystem", on: false },
] as const

// The night card: the strip, the setup, the mode, the site with the Meteo's verdict.
function CartaDellaNotte({
  piano,
  scegliSetup,
  scegliNotte,
}: {
  piano: PianoPagina
  scegliSetup: (id: number) => void
  scegliNotte: (n: string) => void
}) {
  const setup = piano.setups
  const questo = setup.find((s) => s.setup_id === piano.setup_id)
  return (
    <Carta formato="desktop" padding="s-6" gap="s-4" etichetta={t("plan.night.label")}>
      <div className="al-colonna al-spazio-4">
        <StrisciaDelleNotti piano={piano} scegli={scegliNotte} />
        <div className="al-piano__riga-7">
          <div className="al-piano__riga-8">
            {setup.length > 0 && (
              <select
                value={piano.setup_id ?? undefined}
                onChange={(e) => scegliSetup(Number(e.target.value))}
                aria-label={t("ui.word.rig")}
                className="al-tendina al-tendina--tondo al-tendina--pillola"
              >
                {setup.map((s) => (
                  <option key={s.setup_id} value={s.setup_id}>
                    {voceDelSetup(s.name, s.blocks)}
                  </option>
                ))}
              </select>
            )}
            <div
              role="radiogroup"
              aria-label={t("plan.mode")}
              className="al-scelta al-scelta--segmentato al-scelta--sottili"
            >
              {MODI.map((m) => (
                <a
                  key={m.l}
                  href="#"
                  role="radio"
                  aria-checked={m.on}
                  aria-disabled={!m.on}
                  onClick={gesto()}
                  className="al-scelta__voce"
                >
                  {t(m.l)}
                  {!m.on && (
                    <span className="al-testo al-testo--micro al-testo--tenue">
                      {" "}
                      {t("ui.weather.in-arrivo.pill")}
                    </span>
                  )}
                </a>
              ))}
            </div>
            {questo && (
              <span className="al-testo al-testo--nota al-testo--tenue al-testo--di-fila">
                {questo.sub_line}
              </span>
            )}
          </div>
          <SitoDellaNotte piano={piano} />
        </div>
        <AltroPiano piano={piano} verso="ricerca" />
      </div>
    </Carta>
  )
}
