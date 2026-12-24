import { useState } from "react"

import {
  type AzioneRicerca,
  type Minimo,
  type PianoRicerca,
  type QualeRicerca,
  type Serie,
  useCercaStella,
  useElencoBinarie,
} from "./api/ricerca"
import { Avviso } from "./componenti/Avviso"
import { Carta } from "./componenti/Carta"
import { giornoDelMese, numero, oraDelSito, t } from "./i18n"
import {
  diceNelPiano,
  motivoDellEscluso,
  rigaDellaStella,
  rispostaDellaStella,
  siAggiunge,
  valeAncora,
} from "./RicercaDati"

// Proposals shown at first and added by "Carica altre": a night has some sixty.
// [D ricerca.md, "Stanotte": ten at a time]
const PER_VOLTA = 10

/**
 * "Cosa si fa stanotte" of the Ricerca (board 24/12): the night's minima, the least followed star
 * first, ten at a time; a star looked for by name says whether tonight has it, and why not.
 */
export function RicercaProposte({
  piano,
  q,
  fai,
}: {
  piano: PianoRicerca
  q: QualeRicerca
  fai: (d: AzioneRicerca) => void
}) {
  const [quante, setQuante] = useState(PER_VOLTA)
  const prop = piano.proposals
  return (
    <Carta formato="desktop" gap="s-4" etichetta={t("plan.proposals")}>
      <span className="al-colonna al-spazio-1">
        <h2 className="al-testo al-testo--grande al-testo--forte">
          {prop.length ? t("plan.proposals.n", { n: numero(prop.length) }) : t("plan.proposals")}
        </h2>
        <span className="al-testo al-testo--piccolo al-testo--tenue">{t("research.how")}</span>
      </span>
      <AggiungiOggetto q={q} serie={piano.blocks} fai={fai} />
      {prop.length === 0 && (
        <Avviso
          tipo="vuoto"
          titolo={t(piano.has_dark ? "research.none" : "plan.noDark")}
          testo={t("research.none.why")}
        />
      )}
      <div className="al-colonna al-spazio-4">
        {prop.slice(0, quante).map((m) => (
          <RigaMinimo key={`${m.star_id}.${m.cycle}`} m={m} fai={fai} />
        ))}
      </div>
      {prop.length > quante && (
        <button
          type="button"
          className="al-bottone al-bottone--contorno"
          onClick={() => setQuante(quante + PER_VOLTA)}
        >
          {t("research.more")}
        </button>
      )}
      <CreditoDellElenco />
    </Carta>
  )
}

// One star: its minimum, magnitudes, last minimum measured; in the plan, free, or left out.
function RigaMinimo({ m, fai }: { m: Minimo; fai: (d: AzioneRicerca) => void }) {
  const escluso = motivoDellEscluso(m)
  return (
    <div className="al-riga al-riga--in-alto al-separato al-spazio-3">
      <span className="al-colonna al-spazio-1 al-flessibile al-riducibile">
        <b className="al-testo al-testo--testo al-testo--forte">{m.name}</b>
        <span className="al-testo al-testo--piccolo">
          {t("research.minimum", { ora: oraDelSito(m.minimum) })}
        </span>
        <span className="al-testo al-testo--nota al-testo--tenue">{rigaDellaStella(m)}</span>
        {escluso && <span className="al-testo al-testo--nota">{escluso}</span>}
      </span>
      {m.planned && (
        <span className="al-testo al-testo--piccolo al-testo--tenue al-testo--di-fila">
          {t("research.planned")}
        </span>
      )}
      {!m.planned && !escluso && (
        <button
          type="button"
          className="al-bottone al-bottone--tenue"
          aria-label={t("plan.add.aria", { nome: m.name })}
          onClick={() => fai({ action: "add", star_id: m.star_id, cycle: m.cycle })}
        >
          {t("plan.add")}
        </button>
      )}
    </div>
  )
}

// "Aggiungi oggetto": a star by name goes into the plan at once when it can; else the answer says
// why, and a star already done waits for a second click.
function AggiungiOggetto({
  q,
  serie,
  fai,
}: {
  q: QualeRicerca
  serie: Serie[]
  fai: (d: AzioneRicerca) => void
}) {
  const [scritto, setScritto] = useState("")
  const cerca = useCercaStella(q)
  const aggiungi = (m: Minimo) => fai({ action: "add", star_id: m.star_id, cycle: m.cycle })
  const manda = () => {
    const nome = scritto.trim()
    if (!nome) return
    cerca.mutate(nome, {
      onSuccess: (r) => {
        if (siAggiunge(r) && !r.done) aggiungi(r.tonight)
      },
    })
  }
  const r = cerca.data
  return (
    <>
      <form
        className="al-riga al-riga--estesa al-spazio-3"
        onSubmit={(e) => {
          e.preventDefault()
          manda()
        }}
      >
        <input
          value={scritto}
          onChange={(e) => {
            setScritto(e.target.value)
            cerca.reset()
          }}
          maxLength={40}
          aria-label={t("research.add")}
          placeholder={t("research.add.placeholder")}
          className="al-campo al-campo--tondo al-flessibile al-riducibile"
        />
        <button
          type="submit"
          className="al-bottone al-bottone--pieno"
          aria-disabled={cerca.isPending || undefined}
        >
          {t("research.add")}
        </button>
      </form>
      {r && valeAncora(r, serie) && (
        <Avviso
          tipo="riga"
          segno={diceNelPiano(r) ? "✓" /* glifo-ok: segno della tavola */ : "?"}
          titolo={rispostaDellaStella(scritto.trim(), r)}
        />
      )}
      {r?.done && siAggiunge(r) && (
        <button
          type="button"
          className="al-bottone al-bottone--tenue"
          onClick={() => {
            aggiungi(r.tonight)
            cerca.reset()
          }}
        >
          {t("plan.add.aria", { nome: r.name ?? "" })}
        </button>
      )}
      {cerca.isError && <Avviso tipo="riga" segno="!" titolo={t("plan.refused")} />}
    </>
  )
}

// "Elenco del 1 dicembre / Osservatorio di Cracovia, GCVS": the credit and the list's age.
function CreditoDellElenco() {
  const letto = useElencoBinarie().data?.succeeded_at
  if (!letto) return null
  return (
    <span className="al-testo al-testo--nota al-testo--tenue">
      {t("research.list.credit", { giorno: giornoDelMese(letto.slice(0, 10)) })}
    </span>
  )
}
