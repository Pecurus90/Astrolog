import { type ReactNode, useState } from "react"

import {
  type AzioneRicerca,
  type Minimo,
  type PianoRicerca,
  type QualeRicerca,
  type StellaTrovata,
  useCercaStella,
  useElencoBinarie,
} from "./api/ricerca"
import { Avviso } from "./componenti/Avviso"
import { Carta } from "./componenti/Carta"
import { PillolaScelta } from "./componenti/PillolaScelta"
import { giornoDelMese, numero, oraDelSito, t } from "./i18n"
import {
  diceNelPiano,
  type Famiglia,
  FAMIGLIE,
  inMotoDetto,
  motivoDellEscluso,
  rigaDellaStella,
  rispostaDellaStella,
  rispostaInMoto,
  siAggiunge,
  TUTTE,
  valeAncora,
} from "./RicercaDati"
import { CreditoInMoto, RigaInMoto } from "./RicercaInMoto"
import { MancanoInMoto, MancanoLeBinarie } from "./RicercaMancanze"

// Proposals shown at first and added by "Carica altre": a night has some sixty.
// [D ricerca.md, "Stanotte": ten at a time]
const PER_VOLTA = 10

/**
 * "Cosa si fa stanotte" of the Ricerca (board 24/12): the kinds to look at, each with its own
 * order, ten at a time, or what it lacks; an object looked for by name says why it is not there.
 */
export function RicercaProposte({
  piano,
  q,
  fai,
  famiglie,
  scegli,
}: {
  piano: PianoRicerca
  q: QualeRicerca
  fai: (d: AzioneRicerca) => void
  famiglie: Famiglia[]
  scegli: (famiglie: Famiglia[]) => void
}) {
  const quante =
    (famiglie.includes("binarie") ? piano.proposals.length : 0) +
    (famiglie.includes("mobili") ? piano.moving.length : 0)
  const titoli = famiglie.length > 1
  return (
    <Carta formato="desktop" gap="s-4" etichetta={t("plan.proposals")}>
      <h2 className="al-testo al-testo--grande al-testo--forte">
        {quante ? t("plan.proposals.n", { n: numero(quante) }) : t("plan.proposals")}
      </h2>
      <PillolaScelta
        forma="spunta"
        misura="piccola"
        etichetta={t("research.kinds")}
        opzioni={TUTTE.map((f) => ({
          l: t(FAMIGLIE[f].l),
          sel: famiglie.includes(f),
          on: () =>
            scegli(TUTTE.filter((x) => (x === f ? !famiglie.includes(f) : famiglie.includes(x)))),
        }))}
      />
      <AggiungiOggetto q={q} piano={piano} fai={fai} />
      {famiglie.length === 0 && (
        <Avviso
          tipo="vuoto"
          titolo={t("research.kinds.none")}
          testo={t("research.kinds.none.why")}
        />
      )}
      {famiglie.includes("binarie") && <Binarie piano={piano} fai={fai} titoli={titoli} />}
      {famiglie.includes("mobili") && <Mobili piano={piano} fai={fai} titoli={titoli} />}
    </Carta>
  )
}

// What a family's list takes: the plan, the page's action, whether it says its own name.
type Famigliare = { piano: PianoRicerca; fai: (d: AzioneRicerca) => void; titoli: boolean }

// The night's minima, or what they lack.
function Binarie({ piano, fai, titoli }: Famigliare) {
  return (
    <Elenco
      titolo={titoli ? t("research.kind.binaries") : null}
      come={t("research.how")}
      manca={piano.gap && <MancanoLeBinarie gap={piano.gap} />}
      buio={piano.has_dark}
      vuoto={[t("research.none"), t("research.none.why")]}
      righe={piano.proposals.map((m) => (
        <RigaMinimo key={`${m.star_id}.${m.cycle}`} m={m} fai={fai} />
      ))}
      credito={<CreditoDellElenco />}
    />
  )
}

// The night's NEOs and comets, or what they lack.
function Mobili({ piano, fai, titoli }: Famigliare) {
  return (
    <Elenco
      titolo={titoli ? t("research.kind.moving") : null}
      come={t("research.moving.how")}
      manca={piano.moving_gap && <MancanoInMoto gap={piano.moving_gap} sito={piano.site_id} />}
      buio={piano.has_dark}
      vuoto={[t("research.moving.none"), t("research.moving.none.why")]}
      righe={piano.moving.map((m) => (
        <RigaInMoto key={`${m.kind}.${m.target_id}`} m={m} fai={fai} />
      ))}
      credito={<CreditoInMoto sito={piano.site_id} />}
    />
  )
}

// One family's proposals: its order in words, ten rows at a time, its source; or what it lacks.
function Elenco({
  titolo,
  come,
  manca,
  buio,
  vuoto,
  righe,
  credito,
}: {
  /** Null when it is the only one shown. */
  titolo: string | null
  come: string
  manca: ReactNode
  buio: boolean
  vuoto: [string, string]
  righe: ReactNode[]
  credito: ReactNode
}) {
  const [quante, setQuante] = useState(PER_VOLTA)
  return (
    <div className="al-colonna al-spazio-4">
      <span className="al-colonna al-spazio-1">
        {titolo && <h3 className="al-testo al-testo--medio al-testo--forte">{titolo}</h3>}
        {!manca && <span className="al-testo al-testo--piccolo al-testo--tenue">{come}</span>}
      </span>
      {manca || (
        <>
          {righe.length === 0 && (
            <Avviso
              tipo="vuoto"
              titolo={buio ? vuoto[0] : t("plan.noDark")}
              testo={buio ? vuoto[1] : ""}
            />
          )}
          {righe.slice(0, quante)}
          {righe.length > quante && (
            <button
              type="button"
              className="al-bottone al-bottone--contorno"
              onClick={() => setQuante(quante + PER_VOLTA)}
            >
              {t("research.more")}
            </button>
          )}
          {credito}
        </>
      )}
    </div>
  )
}

// One star: its minimum, magnitudes,last minimum measured; in the plan, free, or left out.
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

// "Aggiungi oggetto": tonight's NEO or comet, else a star by name, goes into the plan at once when
// it can; else the answer says why, and a star already done waits for a second click.
function AggiungiOggetto({
  q,
  piano,
  fai,
}: {
  q: QualeRicerca
  piano: PianoRicerca
  fai: (d: AzioneRicerca) => void
}) {
  const [scritto, setScritto] = useState("")
  const [mandato, setMandato] = useState("")
  const cerca = useCercaStella(q)
  const aggiungi = (m: Minimo) => fai({ action: "add", star_id: m.star_id, cycle: m.cycle })
  const manda = () => {
    const nome = scritto.trim()
    if (!nome) return
    setMandato(nome)
    const m = inMotoDetto(nome, piano.moving)
    if (m) {
      if (!m.planned && m.room) fai({ action: "add", kind: m.kind, target_id: m.target_id })
      return
    }
    // without the binaries' list there is no star to look for
    if (piano.gap === "no_list") return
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
            setMandato("")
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
      {mandato && <RispostaInMoto nome={mandato} piano={piano} />}
      {r && (
        <RispostaDellaStella
          nome={scritto.trim()}
          r={r}
          piano={piano}
          rifai={(m) => {
            aggiungi(m)
            cerca.reset()
          }}
        />
      )}
      {cerca.isError && <Avviso tipo="riga" segno="!" titolo={t("plan.refused")} />}
    </>
  )
}

// The answer for tonight's NEO or comet; without the binaries' list, that the name is unknown.
function RispostaInMoto({ nome, piano }: { nome: string; piano: PianoRicerca }) {
  const m = inMotoDetto(nome, piano.moving)
  if (m === null)
    return piano.gap === "no_list" ? (
      <Avviso tipo="riga" segno="?" titolo={t("research.found.none", { nome })} />
    ) : null
  if (!m.planned && m.room) return null
  return (
    <Avviso
      tipo="riga"
      segno={m.planned ? "✓" /* glifo-ok: segno della tavola */ : "?"}
      titolo={rispostaInMoto(m)}
    />
  )
}

// The answer for a star, and the second click for one already done.
function RispostaDellaStella({
  nome,
  r,
  piano,
  rifai,
}: {
  nome: string
  r: StellaTrovata
  piano: PianoRicerca
  rifai: (m: Minimo) => void
}) {
  return (
    <>
      {valeAncora(r, piano.blocks) && (
        <Avviso
          tipo="riga"
          segno={diceNelPiano(r) ? "✓" /* glifo-ok: segno della tavola */ : "?"}
          titolo={rispostaDellaStella(nome, r)}
        />
      )}
      {r.done && siAggiunge(r) && (
        <button
          type="button"
          className="al-bottone al-bottone--tenue"
          onClick={() => rifai(r.tonight)}
        >
          {t("plan.add.aria", { nome: r.name ?? "" })}
        </button>
      )}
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
