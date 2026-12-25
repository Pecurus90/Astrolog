import type { CSSProperties } from "react"

import {
  type AzioneRicerca,
  type CampagnaDaFare,
  type SupernovaDaFare,
  type DaVisitare,
  type Proposto,
  useInMoto,
} from "./api/ricerca"
import { fa, t } from "./i18n"
import { type Asse, curvaDelBlocco, daA, larghezza } from "./PianoDellaNotteDati"
import { LARGO_PCT } from "./PianoDellaNotteBlocco"
import { RiquadroDelBlocco } from "./PianoDellaNotteRiquadro"
import { useTrascina } from "./PianoDellaNotteTrascina"
import {
  CORTO_PCT,
  type Libero,
  nomeDi,
  notaDellOggetto,
  noteDellaCampagna,
  noteDellaSupernova,
  noteDellaVariabile,
  rigaDellaCampagna,
  rigaDellaSupernova,
  rigaDellaVariabile,
  rigaDellOggetto,
  SCALA_ALTEZZA,
  TINTA_LIBERI,
} from "./RicercaDati"

/**
 * What the Ricerca shoots at any hour (contract `ricerca.md`): NEOs and comets (board 24/12,
 * "Asteroidi e comete") and the pulsating variables; the proposal's row, the block that may
 * be dragged, the download from the Minor Planet Center.
 */

// The page's one action on the plan.
type Fai = (d: AzioneRicerca) => void

/** One NEO or comet: how bright, how fast, whether more positions help. */
export function RigaInMoto({ m, fai }: { m: Proposto; fai: Fai }) {
  const nota = notaDellOggetto(m)
  return (
    <RigaLibera
      nome={m.title}
      riga={rigaDellOggetto(m)}
      note={nota ? [nota] : []}
      m={m}
      aggiungi={() => fai({ action: "add", kind: m.kind, target_id: m.target_id })}
    />
  )
}

/** One pulsating variable due: its range and period, about where it is, the last visit. */
export function RigaDaVisitare({ v, fai }: { v: DaVisitare; fai: Fai }) {
  return (
    <RigaLibera
      nome={v.name}
      riga={rigaDellaVariabile(v)}
      note={noteDellaVariabile(v)}
      m={v}
      aggiungi={() => fai({ action: "add", kind: v.kind, star_id: v.star_id })}
    />
  )
}

/** One star the AAVSO asks for: its range and filters, how long it waits, the notice that asks. */
export function RigaCampagna({ c, fai }: { c: CampagnaDaFare; fai: Fai }) {
  return (
    <RigaLibera
      nome={c.name}
      riga={rigaDellaCampagna(c)}
      note={noteDellaCampagna(c)}
      m={c}
      aggiungi={() => fai({ action: "add", kind: c.kind, star_id: c.star_id })}
      avviso={c.notice}
    />
  )
}

/** One supernova: its type, galaxy and last magnitude, its maximum, its page in the register. */
export function RigaSupernova({ s, fai }: { s: SupernovaDaFare; fai: Fai }) {
  return (
    <RigaLibera
      nome={s.name}
      riga={rigaDellaSupernova(s)}
      note={noteDellaSupernova(s)}
      m={s}
      aggiungi={() => fai({ action: "add", kind: s.kind, star_id: s.star_id })}
      avviso={{ title: t("research.supernova.page"), url: s.url }}
    />
  )
}

// A proposal that may stand at any hour: in the plan, free to add, or without room.
function RigaLibera({
  nome,
  riga,
  note,
  m,
  aggiungi,
  avviso,
}: {
  nome: string
  riga: string
  note: string[]
  m: { planned: boolean; room: boolean }
  aggiungi: () => void
  /** The page that says more of it. */
  avviso?: CampagnaDaFare["notice"]
}) {
  return (
    <div className="al-riga al-riga--in-alto al-separato al-spazio-3">
      <span className="al-colonna al-spazio-1 al-flessibile al-riducibile">
        <b className="al-testo al-testo--testo al-testo--forte">{nome}</b>
        <span className="al-testo al-testo--piccolo">{riga}</span>
        {note.map((n) => (
          <span key={n} className="al-testo al-testo--nota al-testo--tenue">
            {n}
          </span>
        ))}
        {avviso && (
          <a
            href={avviso.url}
            target="_blank"
            rel="noopener noreferrer"
            className="al-testo al-testo--nota"
          >
            {`${avviso.title} \u2197`}
          </a>
        )}
        {!m.planned && !m.room && (
          <span className="al-testo al-testo--nota">{t("research.moving.noRoom")}</span>
        )}
      </span>
      {m.planned && (
        <span className="al-testo al-testo--piccolo al-testo--tenue al-testo--di-fila">
          {t("research.planned")}
        </span>
      )}
      {!m.planned && m.room && (
        <button
          type="button"
          className="al-bottone al-bottone--tenue"
          aria-label={t("plan.add.aria", { nome })}
          onClick={aggiungi}
        >
          {t("plan.add")}
        </button>
      )}
    </div>
  )
}

/** A NEO, a comet, a visit or a campaign on the track: it moves whole, by pointer or by arrows; Canc takes it out. */
export function BloccoLibero({
  b,
  asse,
  fila,
  larga,
  scelto,
  scegli,
  fai,
}: {
  b: Libero
  /** Its row, '1-2' is the first of two, when it is a thin bar. */
  fila?: string | undefined
  asse: Asse
  larga: () => number
  scelto: boolean
  scegli: () => void
  fai: Fai
}) {
  const { span, trascinato, inizia, tasto } = useTrascina({
    b,
    asse,
    larga,
    sposta: ({ start }) => fai({ action: "put", block_id: b.id, start }),
    togli: () => fai({ action: "remove", block_id: b.id }),
    scegli,
  })
  const colore = TINTA_LIBERI[b.kind]
  const ore = daA(span.start, span.end)
  const quanto = larghezza(span.start, span.end, asse)
  const largo = quanto >= LARGO_PCT
  const corto = quanto < CORTO_PCT
  return (
    <RiquadroDelBlocco
      da={span.start}
      a={span.end}
      asse={asse}
      colore={colore}
      scelto={scelto}
      title={`${nomeDi(b)} \u00b7 ${ore}`}
      aria-label={t("research.moving.aria", { nome: nomeDi(b), ore })}
      data-attuale={trascinato}
      data-corto={corto ? "si" : undefined}
      data-fila={fila}
      onPointerDown={(e) => inizia(e, "m")}
      onKeyDown={tasto}
    >
      {!corto && (
        <svg
          className="al-piano__grafico-2"
          aria-hidden="true"
          viewBox="0 0 100 100"
          preserveAspectRatio="none"
        >
          <path
            className="al-curva"
            d={curvaDelBlocco(b, SCALA_ALTEZZA)}
            style={{ "--curva-colore": colore } as CSSProperties}
          />
        </svg>
      )}
      <div className="al-piano__colonna-16" data-stretto={largo ? "no" : corto ? "corto" : "si"}>
        <b
          className={`al-piano__blocco-19 al-testo al-testo--forte al-testo--una-riga ${corto ? "al-testo--nota" : "al-testo--testo"}`}
        >
          {b.name}
        </b>
        {largo && <span className="al-testo al-testo--nota al-testo--una-riga">{ore}</span>}
      </div>
    </RiquadroDelBlocco>
  )
}

/** "Letti 2 ore fa / Minor Planet Center": the credit, the copy's age, a failed last try. */
export function CreditoInMoto({ sito }: { sito: number }) {
  const stato = useInMoto(sito).data
  if (!stato?.succeeded_at) return null
  return (
    <span className="al-testo al-testo--nota al-testo--tenue">
      {t("research.moving.credit", { quando: fa(stato.succeeded_at) })}
      {stato.status !== "ok" && ` ${t("research.moving.stale")}`}
    </span>
  )
}
