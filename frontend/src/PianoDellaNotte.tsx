import { useState } from "react"
import { useNavigate } from "react-router"

import {
  type AzionePiano,
  type PianoPagina,
  RifiutoDelPiano,
  useAzioneSulPiano,
  usePianoDellaNotte,
} from "./api/pianoDellaNotte"
import { ComingSoon } from "./ComingSoon"
import { Avviso } from "./componenti/Avviso"
import { Carta } from "./componenti/Carta"
import { useFormato } from "./componenti/formato"
import { gesto } from "./componenti/gesto"
import { Pagina as Cornice } from "./componenti/Pagina"
import { Pillola } from "./componenti/Pillola"
import { type CartaScheletro, Scheletro } from "./componenti/Scheletro"
import { Tema } from "./componenti/Tema"
import { giornoENumero, maiuscola, notte, numero, t } from "./i18n"
import { PianoDellaNotteLinea } from "./PianoDellaNotteLinea"
import { PianoDellaNotteProposte } from "./PianoDellaNotteProposte"
import { PianoDellaNotteTotali } from "./PianoDellaNotteTotali"
import { type Fai, type Proposta, verdettoDellaNotte } from "./PianoDellaNotteDati"

/**
 * The **Piano della notte**, Deep sky (board v100+v101 on delivery v139): the step before
 * N.I.N.A. (Marco 21/12/2026). It opens on the automatic plan the backend composed and saved,
 * and edits it whole: drag, stretch, take out, add, frames per round. Every answer is the whole
 * plan again; nothing is counted here.
 *
 * - **Out until their step**: Sistema solare and Ricerca ("in arrivo"), Eventi di stanotte (45.2),
 *   comets, the upper edge (44.5.1), the phone (48).
 */
export function PianoDellaNotte() {
  return useFormato() === "telefono" ? <ComingSoon pagina="nav.plan" /> : <PianoDesktop />
}

// [T] Piano della notte v100 `skPiano`: the head, the timeline, the totals
const SCHELETRO: CartaScheletro[] = [
  {
    col: "span 12",
    h: "var(--z-56)",
    pad: "0",
    gap: "var(--s-3)",
    blocchi: [
      { h: "var(--z-18)", w: "40%" },
      { h: "var(--z-14)", w: "60%" },
    ],
  },
  {
    col: "span 12",
    h: "var(--z-220)",
    pad: "var(--s-5)",
    gap: "var(--s-4)",
    blocchi: [
      { h: "var(--z-14)", w: "30%" },
      { h: "var(--z-120)", w: "100%" },
      { h: "var(--z-14)", w: "70%" },
    ],
  },
  {
    col: "span 12",
    h: "var(--z-160)",
    pad: "var(--s-5)",
    gap: "var(--s-4)",
    blocchi: [
      { h: "var(--z-14)", w: "50%" },
      { h: "var(--z-40)", w: "100%" },
      { h: "var(--z-40)", w: "100%" },
    ],
  },
]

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
  const [scelto, setScelto] = useState<number | null>(null)
  const [notteScelta, setNotte] = useState<string | null>(null)
  // no setup chosen yet: the backend opens the first of its dropdown
  const q = { setup_id: scelto, night_id: notteScelta }
  const piano = usePianoDellaNotte(q, true)
  const azione = useAzioneSulPiano(q)
  let corpo
  if (piano.isPending) {
    corpo = <Scheletro carte={SCHELETRO} testo={t("plan.loading")} />
  } else if (piano.error instanceof RifiutoDelPiano && piano.error.codice === "no_active_site") {
    corpo = <SenzaSito />
  } else if (!piano.data) {
    corpo = (
      <Avviso
        tipo="blocco"
        formato="desktop"
        segno="!"
        titolo={t("plan.failed")}
        testo={t("plan.failed.why")}
        azione={t("action.retry")}
        onAzione={() => void piano.refetch()}
      />
    )
  } else {
    const p = piano.data
    const fai = (d: AzionePiano) => azione.mutate(d)
    corpo = (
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
          fai={fai}
          rifiuto={codiceDel(azione.error)}
          occupato={azione.isPending}
        />
      </>
    )
  }
  return corpo
}

// The code of a refused action, for the line that says it.
const codiceDel = (e: unknown): string | null =>
  e instanceof RifiutoDelPiano ? (e.codice ?? "") : e ? "" : null

// No site: the plan depends on where one is (board v100 `senzaSito`).
function SenzaSito() {
  const vai = useNavigate()
  return (
    <Carta
      formato="desktop"
      padding="var(--z-36) var(--s-7)"
      gap="s-4"
      allinea="flex-start"
      etichetta={t("plan.noSite.label")}
    >
      <span
        className="al-comune__tondo-12 al-testo al-testo--titolo al-testo--tenue"
        aria-hidden="true"
      >
        ◎{/* glifo-ok: segno della tavola */}
      </span>
      <span className="al-testo al-testo--titolo al-testo--forte">{t("plan.noSite")}</span>
      <a
        href="/impostazioni/siti"
        onClick={gesto(() => void vai("/impostazioni/siti"))}
        className="al-bottone al-bottone--pieno al-bottone--blocco al-bottone--a-sinistra"
      >
        {t("dashboard.start.site.how")}
      </a>
    </Carta>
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

// The night strip's label: Stanotte, then the weekday with its number.
const nomeDellaNotte = (n: string, i: number): string =>
  i === 0 ? maiuscola(t("ui.word.tonight")) : giornoENumero(n, true)

// The modes of the setup for the night: only Deep sky today (D7).
const MODI = [
  { l: "ui.word.deepSky", on: true },
  { l: "ui.word.solarSystem", on: false },
  { l: "plan.mode.research", on: false },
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
  const vai = useNavigate()
  const setup = piano.setups
  const questo = setup.find((s) => s.setup_id === piano.setup_id)
  const v = verdettoDellaNotte(piano.verdict)
  return (
    <Carta formato="desktop" padding="s-6" gap="s-4" etichetta={t("plan.night.label")}>
      <div className="al-colonna al-spazio-4">
        <div
          role="tablist"
          aria-label={t("review.proof.night")}
          className="al-scelta al-scelta--linguette al-scelta--sottili al-scelta--scorre al-piano__testo-8"
        >
          {piano.nights.map((n, i) => (
            <a
              key={n}
              href="#"
              role="tab"
              aria-selected={n === piano.night}
              aria-label={t("review.undated.night", { notte: notte(n) })}
              onClick={gesto(() => scegliNotte(n))}
              className="al-scelta__voce"
            >
              {nomeDellaNotte(n, i)}
            </a>
          ))}
        </div>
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
          <span className="al-riga al-a-capo al-spazio-3 al-testo al-testo--testo">
            <b className="al-testo al-testo--forte al-testo--di-fila">{piano.site}</b>
            <Pillola
              esito={v.esito === -1 ? "mancante" : v.esito}
              testo={v.parola}
              dimensione="piccola"
            />
            {v.sotto && <span className="al-piano__testo-15">{v.sotto}</span>}
            <a
              className="al-bottone al-bottone--tenue al-bottone--icona al-piano__blocco-20"
              href="/meteo"
              onClick={gesto(() => void vai("/meteo"))}
              aria-label={t("dashboard.weather.open")}
              title={t("nav.weather")}
            >
              ↗{/* glifo-ok: segno della tavola */}
            </a>
          </span>
        </div>
      </div>
    </Carta>
  )
}
