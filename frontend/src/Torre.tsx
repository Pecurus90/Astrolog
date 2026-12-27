import { type ReactNode, useState } from "react"

import { type SchedaTorre, type Torre as Notte, useTorre } from "./api/torre"
import { ComingSoon } from "./ComingSoon"
import { Avanzamento } from "./componenti/Avanzamento"
import { Avviso, NonDisponibile } from "./componenti/Avviso"
import { Carta } from "./componenti/Carta"
import { Eventi } from "./componenti/Eventi"
import { useFormato } from "./componenti/formato"
import { Pagina } from "./componenti/Pagina"
import { Pillola } from "./componenti/Pillola"
import { Scheletro } from "./componenti/Scheletro"
import { Tema } from "./componenti/Tema"
import { TesseraMisura } from "./componenti/TesseraMisura"
import { giornoEMese, minutiOOre, numero, oraDelSito, t } from "./i18n"
import {
  adesso,
  filtriDelBlocco,
  frameFinora,
  nottePassata,
  oggettiDellaNotte,
  type QualeGrafico,
  righeDopo,
  sommaDellaNotte,
  sopraLOggetto,
  statoDellaScheda,
  tessere,
  ultimi,
} from "./TorreDati"
import { righeAttrezzatura, titoloAttrezzatura } from "./TorreAttrezzatura"
import { RigheDelDiario } from "./TorreDiario"
import { UltimoFrame } from "./TorreFoto"
import { GraficoDellaScheda } from "./TorreGrafico"
import { PUNTO } from "./TorreParole"

/**
 * The **control tower** (board `Torre di controllo`, contract `notte-col-plugin.md` par. 8): a card per
 * setup, read again every few seconds, and under them the night's diary. It only looks: nothing
 * here commands N.I.N.A.
 *
 * - **Out until its step**: the phone (48).
 */
export function Torre() {
  return useFormato() === "telefono" ? <ComingSoon pagina="nav.tower" /> : <TorreDesktop />
}

/** The page while it is read, when it does not read, and full; the paired phone's too. */
export function TorreDesktop() {
  const letta = useTorre()
  let corpo: ReactNode
  if (letta.data) corpo = <LaNotte torre={letta.data} />
  else if (letta.isError)
    corpo = (
      <NonDisponibile
        formato="desktop"
        titolo={t("tower.failed")}
        riprova={() => void letta.refetch()}
      />
    )
  else corpo = <Scheletro testo={t("tower.loading")} />
  return (
    <Pagina formato="desktop">
      <Tema foglio="nuovo">
        <div className="al-colonna al-spazio-5">{corpo}</div>
      </Tema>
    </Pagina>
  )
}

// "2 setup al lavoro", or that none is
const alLavoro = (n: number): string =>
  n > 0 ? t("tower.working", { n: numero(n) }) : t("tower.working.none")

// Title, cards, diary; without a card, how to connect the plugin.
function LaNotte({ torre }: { torre: Notte }) {
  const { night, cards } = torre
  return (
    <>
      <div className="al-testata-pagina">
        <span className="al-titolo-pagina" aria-hidden="true">
          {t("nav.tower")}
        </span>
        {night && (
          <span className="al-testo al-testo--testo al-testo--tenue">
            {t("tower.sub", {
              giorno: giornoEMese(night),
              ora: oraDelSito(torre.now),
              stato: alLavoro(torre.shooting),
            })}
          </span>
        )}
      </div>
      {cards.length === 0 ? (
        <Avviso
          tipo="vuoto"
          titolo={t("tower.empty")}
          testo={t("tower.empty.why")}
          azione={t("tower.empty.do")}
          a="/impostazioni/nina"
        />
      ) : (
        <>
          {!torre.tonight && (
            <Avviso tipo="riga" segno="?" titolo={t("tower.day")} testo={t("tower.day.why")} />
          )}
          {torre.offline_min !== null && (
            <Avviso
              titolo={t("tower.offline.all", { tempo: minutiOOre(torre.offline_min * 60) })}
              testo={t("tower.offline.all.why")}
            />
          )}
          <div className="al-torre__griglia-1">
            {cards.map((c) => (
              <SchedaDelSetup key={c.setup_id} c={c} />
            ))}
          </div>
          <Diario torre={torre} />
        </>
      )}
    </>
  )
}

// A pause, a silence or the guide star lost said in words, over the card's body.
function AvvisoDellaScheda({ c }: { c: SchedaTorre }) {
  if (c.state === "paused" && c.since)
    return (
      <Avviso
        tipo="riga"
        titolo={t("tower.paused", { ora: oraDelSito(c.since) })}
        testo={t("tower.paused.why")}
      />
    )
  if (c.state === "silent")
    return (
      <Avviso
        tipo="riga"
        titolo={t("tower.silent", { tempo: minutiOOre((c.silent_min ?? 0) * 60) })}
        testo={t("tower.silent.why")}
      />
    )
  if (c.state === "offline")
    return (
      <Avviso
        tipo="riga"
        titolo={t("tower.offline", { tempo: minutiOOre((c.silent_min ?? 0) * 60) })}
        testo={t("tower.offline.why")}
      />
    )
  if (c.star_lost_at)
    return (
      <Avviso
        tipo="riga"
        titolo={t("tower.star", { ora: oraDelSito(c.star_lost_at) })}
        testo={t("tower.star.why")}
      />
    )
  return null
}

/** A setup's card: its state, the object with its block, the measures with a chart, what comes,
 *  the last error and warning. */
function SchedaDelSetup({ c }: { c: SchedaTorre }) {
  const [aperto, setAperto] = useState<QualeGrafico | null>(null)
  const stato = statoDellaScheda(c)
  const dopo = righeDopo(c)
  const attrezzatura = righeAttrezzatura(c)
  const muta = c.state === "silent" || c.state === "offline"
  return (
    <Carta padding="s-6" {...(muta ? { anello: "linea" as const } : {})}>
      <section
        className="al-torre__colonna-3"
        id={`setup-${c.setup_id}`}
        aria-label={t("tower.card", { nome: c.name })}
      >
        <header className="al-testata">
          <span className="al-testata__testi">
            <h2 className="al-testo al-testo--titolo al-testo--forte">{c.name}</h2>
            {c.site && <span className="al-testo al-testo--piccolo al-testo--tenue">{c.site}</span>}
          </span>
          <span className="al-testata__fine">
            <span aria-live="polite">
              <Pillola {...stato} />
            </span>
            {c.heard_at && (
              <span className="al-testo al-testo--nota al-testo--tenue">
                {c.closed_at
                  ? t("tower.closed.at", { ora: oraDelSito(c.closed_at) })
                  : t("tower.heard", { ora: oraDelSito(c.heard_at) })}
              </span>
            )}
          </span>
        </header>
        <AvvisoDellaScheda c={c} />
        <div className="al-colonna al-spazio-4">
          <UltimoFrame c={c} />
          <LOggetto c={c} />
          <div className="al-torre__misure">
            {tessere(c).map(({ grafico, ...x }) => (
              <TesseraMisura
                key={x.nome}
                {...x}
                piccola
                {...(grafico && {
                  aperta: aperto === grafico,
                  onPremi: () => setAperto(aperto === grafico ? null : grafico),
                })}
              />
            ))}
          </div>
          {aperto && (
            <GraficoDellaScheda
              setup={c.setup_id}
              quale={aperto}
              oggetto={c.object}
              onChiudi={() => setAperto(null)}
            />
          )}
          {dopo.length > 0 && <Eventi titolo={t("tower.next")} righe={dopo} />}
          <Eventi titolo={t("tower.last.both")} righe={ultimi(c)} />
          {attrezzatura.length > 0 && (
            <Eventi titolo={titoloAttrezzatura(c)} righe={attrezzatura} />
          )}
        </div>
      </section>
    </Carta>
  )
}

// What is being shot, with its block; once the night is over, what was.
function LOggetto({ c }: { c: SchedaTorre }) {
  const passata = nottePassata(c)
  const ora = adesso(c)
  const finora = frameFinora(c)
  return (
    <div className="al-colonna al-spazio-2">
      <span className="al-testo al-testo--nota al-testo--tenue">{sopraLOggetto(c)}</span>
      <b className="al-testo al-testo--titolo-grande al-testo--forte">
        {passata ? sommaDellaNotte(c) : (c.object ?? t("tower.object.none"))}
      </b>
      {passata &&
        oggettiDellaNotte(c).map((riga) => (
          <span key={riga} className="al-testo al-testo--testo">
            {riga}
          </span>
        ))}
      {c.plan && (
        <div className="al-torre__piano">
          <Avanzamento
            riga
            percento={c.plan.percent}
            testo={`${numero(c.plan.percent)}%`}
            sotto={t("tower.plan.word")}
            fatte={minutiOOre(c.plan.done_s)}
            obiettivo={t("tower.plan.of", { ore: minutiOOre(c.plan.planned_s) })}
            aria={t("tower.plan.aria", {
              fatte: minutiOOre(c.plan.done_s),
              tutte: minutiOOre(c.plan.planned_s),
            })}
            titolo={t("tower.plan")}
            filtri={filtriDelBlocco(c.plan)}
            nota={[ora, t("tower.plan.end", { ora: oraDelSito(c.plan.ends_at) })]
              .filter(Boolean)
              .join(PUNTO)}
          />
        </div>
      )}
      {!c.plan && ora && <span className="al-testo al-testo--testo">{ora}</span>}
      {finora && <span className="al-testo al-testo--piccolo al-testo--tenue">{finora}</span>}
    </div>
  )
}

// The night's events of every setup, or of one, the latest on top.
function Diario({ torre }: { torre: Notte }) {
  const nomi = new Map(torre.cards.map((c) => [c.setup_id, c.name]))
  return (
    <Carta padding="s-6" gap="s-4" etichetta={t("tower.diary")}>
      <div className="al-torre__riga-22">
        <h2 className="al-testo al-testo--grande al-testo--forte">{t("tower.diary")}</h2>
        <span className="al-testo al-testo--piccolo al-testo--tenue">{t("tower.diary.sub")}</span>
      </div>
      <RigheDelDiario righe={torre.diary} nomi={nomi} />
    </Carta>
  )
}
