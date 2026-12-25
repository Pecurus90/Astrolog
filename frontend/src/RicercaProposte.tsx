import { type ComponentType, type ReactNode, useState } from "react"

import {
  type AzioneRicerca,
  type ElencoIntero,
  type Minimo,
  type PianoRicerca,
  type QualeRicerca,
  type StellaTrovata,
  useCercaStella,
  useElenco,
} from "./api/ricerca"
import { Avviso } from "./componenti/Avviso"
import { Carta } from "./componenti/Carta"
import { PillolaScelta } from "./componenti/PillolaScelta"
import { type Chiave, giornoDelMese, numero, t } from "./i18n"
import {
  diceNelPiano,
  type Famiglia,
  FAMIGLIE,
  inMotoDetto,
  motivoDellEscluso,
  noteDelPianeta,
  quandoCade,
  rigaDellaStella,
  rispostaDellaStella,
  rispostaDellaVariabile,
  rispostaInMoto,
  siAggiunge,
  TUTTE,
  valeAncora,
} from "./RicercaDati"
import {
  CreditoInMoto,
  RigaCampagna,
  RigaDaVisitare,
  RigaInMoto,
  RigaSupernova,
} from "./RicercaInMoto"
import { MancanoInMoto, MancaUnElenco } from "./RicercaMancanze"

// The night's proposals of one kind of event.
const diUnEvento = (kind: Minimo["kind"]) => (p: PianoRicerca) =>
  p.proposals.filter((m) => m.kind === kind)
// Each family's proposals tonight.
const PROPOSTE: Record<Famiglia, (p: PianoRicerca) => readonly object[]> = {
  binarie: diUnEvento("minimo"),
  pianeti: diUnEvento("transito"),
  variabili: (p) => p.visits,
  campagne: (p) => p.campaigns,
  supernove: (p) => p.supernovae,
  mobili: (p) => p.moving,
}
// No list of stars was ever downloaded.
const senzaElenchi = (p: PianoRicerca) =>
  [p.gap, p.transit_gap, p.visit_gap, p.supernova_gap].every((g) => g === "no_list") &&
  p.campaigns.length === 0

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
  const quante = famiglie.flatMap((f) => PROPOSTE[f](piano)).length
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
      {TUTTE.filter((f) => famiglie.includes(f)).map((f) => {
        const Lista = LISTE[f]
        return <Lista key={f} piano={piano} fai={fai} titoli={titoli} />
      })}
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
      manca={piano.gap && <MancaUnElenco elenco="binaries" gap={piano.gap} />}
      buio={piano.has_dark}
      vuoto={[t("research.none"), t("research.none.why")]}
      righe={righeDi("minimo", piano, fai)}
      credito={<CreditoDellElenco elenco="binaries" l="research.list.credit" />}
    />
  )
}

// The night's transits, or what they lack.
function Pianeti({ piano, fai, titoli }: Famigliare) {
  // without a diameter written the order is another
  const ignoto = piano.proposals.some((m) => m.planet && !m.planet.aperture_known)
  return (
    <Elenco
      titolo={titoli ? t("research.kind.planets") : null}
      come={t(ignoto ? "research.planets.howUnknown" : "research.planets.how")}
      manca={piano.transit_gap && <MancaUnElenco elenco="exoplanets" gap={piano.transit_gap} />}
      buio={piano.has_dark}
      vuoto={[t("research.planets.none"), t("research.planets.none.why")]}
      righe={righeDi("transito", piano, fai)}
      credito={<CreditoDellElenco elenco="exoplanets" l="research.planets.credit" />}
    />
  )
}

// The rows of the proposals of one kind of event, in the API's order.
const righeDi = (kind: Minimo["kind"], piano: PianoRicerca, fai: (d: AzioneRicerca) => void) =>
  piano.proposals
    .filter((m) => m.kind === kind)
    .map((m) => <RigaMinimo key={`${m.star_id}.${m.cycle}`} m={m} fai={fai} />)

// The pulsating variables due tonight, or what they lack.
function Variabili({ piano, fai, titoli }: Famigliare) {
  return (
    <Elenco
      titolo={titoli ? t("research.kind.variables") : null}
      come={t("research.visit.how")}
      manca={piano.visit_gap && <MancaUnElenco elenco="variables" gap={piano.visit_gap} />}
      buio={piano.has_dark}
      vuoto={[t("research.visit.none"), t("research.visit.none.why")]}
      righe={piano.visits.map((v) => (
        <RigaDaVisitare key={v.star_id} v={v} fai={fai} />
      ))}
      credito={<CreditoDellElenco elenco="variables" l="research.visit.credit" />}
    />
  )
}

// The stars the AAVSO asks for tonight, or what they lack.
function Campagne({ piano, fai, titoli }: Famigliare) {
  return (
    <Elenco
      titolo={titoli ? t("research.kind.campaigns") : null}
      come={t("research.campaign.how")}
      manca={piano.campaign_gap && <MancaUnElenco elenco="campaigns" gap={piano.campaign_gap} />}
      buio={piano.has_dark}
      vuoto={[t("research.campaign.none"), t("research.visit.none.why")]}
      righe={piano.campaigns.map((c) => (
        <RigaCampagna key={c.star_id} c={c} fai={fai} />
      ))}
      credito={<CreditoDellElenco elenco="campaigns" l="research.campaign.credit" />}
    />
  )
}

// The supernovae due tonight, or what they lack.
function Supernove({ piano, fai, titoli }: Famigliare) {
  return (
    <Elenco
      titolo={titoli ? t("research.kind.supernovae") : null}
      come={t("research.supernova.how")}
      manca={piano.supernova_gap && <MancaUnElenco elenco="supernovae" gap={piano.supernova_gap} />}
      buio={piano.has_dark}
      vuoto={[t("research.supernova.none"), t("research.visit.none.why")]}
      righe={piano.supernovae.map((s) => (
        <RigaSupernova key={s.star_id} s={s} fai={fai} />
      ))}
      credito={<CreditoDellElenco elenco="supernovae" l="research.supernova.credit" />}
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

// Each family's list.
const LISTE: Record<Famiglia, ComponentType<Famigliare>> = {
  binarie: Binarie,
  pianeti: Pianeti,
  variabili: Variabili,
  campagne: Campagne,
  supernove: Supernove,
  mobili: Mobili,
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

// One star: its minimum, magnitudes, last minimum measured; in the plan, free, or left out.
function RigaMinimo({ m, fai }: { m: Minimo; fai: (d: AzioneRicerca) => void }) {
  const escluso = motivoDellEscluso(m)
  return (
    <div className="al-riga al-riga--in-alto al-separato al-spazio-3">
      <span className="al-colonna al-spazio-1 al-flessibile al-riducibile">
        <b className="al-testo al-testo--testo al-testo--forte">{m.name}</b>
        <span className="al-testo al-testo--piccolo">{quandoCade(m)}</span>
        <span className="al-testo al-testo--nota al-testo--tenue">{rigaDellaStella(m)}</span>
        {noteDelPianeta(m).map((n) => (
          <span key={n} className="al-testo al-testo--nota al-testo--tenue">
            {n}
          </span>
        ))}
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
          onClick={() => fai({ action: "add", kind: m.kind, star_id: m.star_id, cycle: m.cycle })}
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
  const aggiungi = (m: Minimo) =>
    fai({ action: "add", kind: m.kind, star_id: m.star_id, cycle: m.cycle })
  const manda = () => {
    const nome = scritto.trim()
    if (!nome) return
    setMandato(nome)
    const m = inMotoDetto(nome, piano.moving)
    if (m) {
      if (!m.planned && m.room) fai({ action: "add", kind: m.kind, target_id: m.target_id })
      return
    }
    // without a list there is no star to look for
    if (senzaElenchi(piano)) return
    cerca.mutate(nome, {
      onSuccess: (r) => {
        const v = daRiprendere(r, piano)
        if (siAggiunge(r) && !r.done) aggiungi(r.tonight)
        else if (v && !v.planned && v.room) fai({ action: "add", kind: v.kind, star_id: v.star_id })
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
    return senzaElenchi(piano) ? (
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
  if (r.kind === "variabile" || r.kind === "campagna" || r.kind === "supernova")
    return <RispostaDellaVariabile r={r} piano={piano} />
  return (
    <>
      {valeAncora(r, piano.blocks) && (
        <Avviso
          tipo="riga"
          segno={diceNelPiano(r) ? "✓" /* glifo-ok: segno della tavola */ : "?"}
          titolo={rispostaDellaStella(nome, r)}
        />
      )}
      {r.due !== null && (
        <RispostaDellaVariabile
          r={{ ...r, name: `${r.name} (${t("research.legend.campaign")})` }}
          piano={piano}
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

// What the kind of the one found lacks; an event's `due` is its campaign.
function mancaAlTipo(r: StellaTrovata, p: PianoRicerca) {
  if (r.kind === "variabile") return p.visit_gap
  return r.kind === "supernova" ? p.supernova_gap : p.campaign_gap
}

// The one found among those due of its kind.
function daRiprendere(r: StellaTrovata, p: PianoRicerca) {
  const due = <T extends { star_id: number }>(tutte: T[]) => tutte.find((x) => x.star_id === r.due)
  if (r.kind === "variabile") return due(p.visits)
  return r.kind === "supernova" ? due(p.supernovae) : due(p.campaigns)
}

// The answer for who may be shot at any hour; what the setup lacks is said by the family itself.
function RispostaDellaVariabile({ r, piano }: { r: StellaTrovata; piano: PianoRicerca }) {
  const v = daRiprendere(r, piano)
  const gap = mancaAlTipo(r, piano)
  const detto = gap ? null : rispostaDellaVariabile(r, v)
  if (detto === null) return null
  return (
    <Avviso
      tipo="riga"
      segno={v?.planned ? "✓" /* glifo-ok: segno della tavola */ : "?"}
      titolo={detto}
    />
  )
}

// "Elenco del 1 dicembre / Osservatorio di Cracovia, GCVS": the credit and the list's age.
function CreditoDellElenco({ elenco, l }: { elenco: ElencoIntero; l: Chiave }) {
  const letto = useElenco(elenco).data?.succeeded_at
  if (!letto) return null
  return (
    <span className="al-testo al-testo--nota al-testo--tenue">
      {t(l, { giorno: giornoDelMese(letto.slice(0, 10)) })}
    </span>
  )
}
