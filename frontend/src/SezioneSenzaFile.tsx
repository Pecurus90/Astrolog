import { statoDi } from "./ConfermareGuscio"
import { Domanda, Parte, Risposte, righeDelleNotti, rigaDeiFrame, voce } from "./Domanda"
import { type PerGruppo, Sezione } from "./Sezione"
import type { components } from "./api/schema"
import { type Chiave, maiuscola, numero, t } from "./i18n"

// Frames of one object whose files are in no folder any more, with the answer they carry.
type Gruppo = components["schemas"]["GoneFrames"]
// The answer on those frames, sent with the group's key read from the page.
type Risposta = components["schemas"]["GoneEdit"]
// Their hours go too, or stay.
type Parola = Risposta["answer"]

// The two answers in page order: the word, and the line that says what follows.
const PAROLE: readonly (readonly [Parola, Chiave, Chiave])[] = [
  ["drop", "state.yes", "review.gone.yes.sub"],
  ["keep", "state.no", "review.gone.no.sub"],
]

// An answer as a word; null without one.
const detto = (parola: Parola | null): string | null => {
  const trovata = PAROLE.find(([p]) => p === parola)
  return trovata ? maiuscola(t(trovata[1])) : null
}

/**
 * I frame il cui **file non c'e' piu'** in nessuna cartella: le loro ore restano o escono (Marco,
 * 1/1/2027). Una domanda per oggetto; la risposta resta in pagina e si cambia. Ridare la risposta
 * salvata non manda niente.
 */
export function SezioneSenzaFile({ gruppi, risposte, onRisposta }: PerGruppo<Gruppo, Risposta>) {
  return (
    <Sezione
      quale="gone"
      domanda={t("review.gone.why")}
      voci={gruppi}
      chiave={(g) => g.key}
      riga={(g) => <RigaSenzaFile gruppo={g} risposta={risposte[g.key]} onRisposta={onRisposta} />}
    />
  )
}

// review question for one object's frames left without files: do their hours go too
function RigaSenzaFile({
  gruppo,
  risposta,
  onRisposta,
}: {
  gruppo: Gruppo
  risposta: Risposta | undefined
  onRisposta: (chiave: string, r: Risposta | null) => void
}) {
  const nome = gruppo.object ?? t("review.objects.unnamed")
  const n = numero(gruppo.frames)
  const domanda = gruppo.object
    ? t("review.gone.question", { n, oggetto: gruppo.object })
    : t("review.gone.question.unnamed", { n })
  const scelta = risposta?.answer ?? gruppo.answer
  const breve = detto(scelta)
  return (
    <Domanda
      id={`gone:${gruppo.key}`}
      voce={nome}
      nome={nome}
      frame={rigaDeiFrame(gruppo.frames, gruppo.integration_s, gruppo.untimed)}
      stato={statoDi(gruppo.answer !== null, risposta !== undefined)}
      era={detto(gruppo.answer) ?? undefined}
      detta={breve !== null}
      breve={breve ?? PAROLE.map(([p]) => detto(p)).join(" \u00b7 ")}
      prova={
        gruppo.nights.length > 0
          ? [{ nome: t("review.proof.night"), righe: righeDelleNotti(gruppo.nights) }]
          : []
      }
    >
      <Parte capo={domanda}>
        <Risposte
          etichetta={domanda}
          opzioni={PAROLE.map(([parola, chiave, sotto]) =>
            voce(
              scelta === parola,
              maiuscola(t(chiave)),
              () =>
                onRisposta(
                  gruppo.key,
                  gruppo.answer === parola ? null : { key: gruppo.key, answer: parola },
                ),
              t(sotto),
            ),
          )}
        />
      </Parte>
    </Domanda>
  )
}
