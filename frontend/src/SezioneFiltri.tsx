import { useState } from "react"

import { statoDi } from "./ConfermareGuscio"
import { Campi, Domanda, Parte, Risposte, Sotto, rigaDeiFrame, voce } from "./Domanda"
import { Sezione } from "./Sezione"
import { provaDegliOggetti, provaDegliStrumenti } from "./Soggetti"
import { BANDE, nomeDellaBanda } from "./bande"
import type { components } from "./api/schema"
import type { Band as Banda, FilterCandidate as Mio } from "./api/tipi"
import { type Chiave, numero, numeroNelCampo, t } from "./i18n"
import { type Limiti, percheNo, useLimitiDellaScheda } from "./limitiDellaScheda"

// A filter whose passband is unknown, asked in Da confermare: bands, frames, objects, rigs.
type Filtro = components["schemas"]["FilterOut"]
// The answer on a filter card: its bands, a merge into one of yours, or "it is no filter".
type Risposta = components["schemas"]["FilterEdit"]

/**
 * I filtri che l'app ha trovato negli header e **non riconosce** (Marco, 25/9/2026): "che filtro e'
 * H?". Quelli che riconosce non sono una domanda e qui non arrivano.
 *
 * **Due strade, e si sa sempre in quale sei** (Marco, 14/9/2026; tavola v139, 197-205; il catalogo
 * dei modelli e' uscito con l'ADR 0031):
 *
 * - **filtro esistente**: uno dei filtri con la banda nota; la grafia dell'header diventa quello.
 * - **nuovo filtro**: nome, una o piu' bande (i filtri doppi ne hanno due), la larghezza facoltativa.
 *   Parte solo intero: un filtro a meta' non e' una modifica.
 *
 * Il filtro **esiste gia'**: nasce dagli header con banda `UNKNOWN`. Qui gli si da' un'identita'.
 */
export function SezioneFiltri({
  filtri,
  miei,
  risposte,
  onRisposta,
}: {
  filtri: Filtro[]
  miei: Mio[]
  risposte: Record<number, Risposta>
  onRisposta: (id: number, r: Risposta | null) => void
}) {
  return (
    <Sezione
      quale="filters"
      domanda={t("review.filters.why")}
      voci={filtri}
      chiave={(f) => f.id}
      riga={(f) => (
        <RigaFiltri filtro={f} miei={miei} risposta={risposte[f.id]} onRisposta={onRisposta} />
      )}
    />
  )
}

// I due modi di rispondere, esclusivi: se ne vede uno alla volta.
const MODI = {
  mio: "review.filters.way.mine",
  nuovo: "review.filters.way.new",
} as const satisfies Record<string, Chiave>
// The way a filter card is answered: one of your filters, or a new filter's bands.
type Modo = keyof typeof MODI
// the line under each way (tavola v139, 200)
const SOTTO_DEI_MODI = {
  mio: "review.filters.way.mine.why",
  nuovo: "review.filters.way.new.why",
} as const satisfies Record<Modo, Chiave>

/** Bands as the board writes them (v139, 362): "HA + OIII, 7 nm" with one shared width, each
 *  band with its own when they differ, names alone when no width is known. */
const bandeScritte = (bande: readonly { band: Banda; width_nm?: number | null }[]): string => {
  const nomi = bande.map((b) => nomeDellaBanda(b.band)).join(" + ")
  const larghe = new Set(bande.map((b) => b.width_nm ?? null))
  const [una] = larghe
  if (larghe.size === 1) return una == null ? nomi : `${nomi} \u00b7 ${numero(una)} nm`
  return bande
    .map((b) =>
      b.width_nm == null
        ? nomeDellaBanda(b.band)
        : `${nomeDellaBanda(b.band)} ${numero(b.width_nm)} nm`,
    )
    .join(" + ")
}

/** Cio' che si scrive per un filtro nuovo: nome, bande nell'ordine dell'elenco, larghezze. */
interface Nuovo {
  nome: string
  bande: readonly Banda[]
  nm: Partial<Record<Banda, string>>
}

/** Why the width written for a band cannot go; empty: it can, or there is none. */
const larghezzaNo = (b: Banda, n: Nuovo, limiti: Limiti) =>
  percheNo(
    "width_nm",
    t("review.filters.width", { banda: nomeDellaBanda(b) }),
    n.nm[b] ?? "",
    limiti,
  )

/** Il filtro nuovo come risposta, o `null` finche' non e' intero (nome, una banda, larghezze lette). */
function diNuovo(id: number, n: Nuovo, limiti: Limiti): Risposta | null {
  if (n.nome.trim() === "" || n.bande.length === 0) return null
  const bande = n.bande.map((band) => {
    const scritta = (n.nm[band] ?? "").trim()
    return { band, width_nm: scritta === "" ? null : Number(scritta.replace(",", ".")) }
  })
  // una larghezza che non si puo' mandare non parte vuota: la risposta aspetta
  if (n.bande.some((b) => larghezzaNo(b, n, limiti))) return null
  return {
    id,
    name: n.nome.trim(),
    bands: bande.map((b) => (b.width_nm === null ? { band: b.band } : b)),
  }
}

/** Il modo da cui riparte una domanda gia' in mano (la sezione si rimonta), o quello consigliato:
 *  un filtro proprio se ce n'e' uno fra cui scegliere. */
function modoDi(risposta: Risposta | undefined, miei: readonly Mio[]): Modo {
  if (risposta?.merge_into != null) return "mio"
  if (risposta) return "nuovo"
  return miei.length > 0 ? "mio" : "nuovo"
}

// review question for one unrecognised header filter: an existing filter, or a new one
function RigaFiltri({
  filtro,
  miei,
  risposta,
  onRisposta,
}: {
  filtro: Filtro
  miei: Mio[]
  risposta: Risposta | undefined
  onRisposta: (id: number, r: Risposta | null) => void
}) {
  const limiti = useLimitiDellaScheda()
  const [modo, setModo] = useState<Modo>(() => modoDi(risposta, miei))
  const [mio, setMio] = useState<number | null>(risposta?.merge_into ?? null)
  const [nuovo, setNuovo] = useState<Nuovo>(() => ({
    nome: risposta?.name ?? "",
    bande: (risposta?.bands ?? []).map((b) => b.band),
    nm: Object.fromEntries(
      (risposta?.bands ?? [])
        .filter((b) => b.width_nm != null)
        .map((b) => [b.band, numeroNelCampo(b.width_nm ?? 0)]),
    ),
  }))

  // La risposta e' quella della strada scelta: l'altra resta scritta, ma non parte.
  const manda = (m: Modo, quale: { mio?: number | null; nuovo?: Nuovo }) => {
    const sceltoMio = quale.mio !== undefined ? quale.mio : mio
    const r: Risposta | null =
      m === "mio"
        ? sceltoMio === null
          ? null
          : { id: filtro.id, merge_into: sceltoMio }
        : diNuovo(filtro.id, quale.nuovo ?? nuovo, limiti)
    onRisposta(filtro.id, r)
  }
  const scriviNuovo = (n: Nuovo) => {
    setNuovo(n)
    manda("nuovo", { nuovo: n })
  }

  const breve = (): string | null => {
    if (!risposta) return null
    if (risposta.merge_into != null)
      return t("review.filters.mine", {
        nome: miei.find((f) => f.id === risposta.merge_into)?.name ?? "",
      })
    const bande = bandeScritte(risposta.bands ?? [])
    return t("review.filters.newNamed", { nome: risposta.name ?? "", bande })
  }
  const detta = breve()
  const capo = t("review.filters.how", { nome: filtro.name })
  return (
    <Domanda
      id={`filters:${filtro.id}`}
      voce={filtro.name}
      nome={filtro.name}
      frame={rigaDeiFrame(filtro.frames)}
      stato={statoDi(false, risposta !== undefined)}
      detta={detta !== null}
      breve={
        detta ??
        Object.values(MODI)
          .map((parola) => t(parola))
          .join(" · ") /* glifo-ok: separatore della tavola */
      }
      prova={[...provaDegliOggetti(filtro.subjects), ...provaDegliStrumenti(filtro.rigs)]}
    >
      <Parte capo={capo}>
        <Risposte
          etichetta={capo}
          opzioni={(Object.keys(MODI) as Modo[]).map((m) =>
            voce(
              modo === m,
              t(MODI[m]),
              () => {
                setModo(m)
                manda(m, {})
              },
              m === "mio" && miei.length === 0 ? undefined : t(SOTTO_DEI_MODI[m]),
            ),
          )}
        />
        {modo === "mio" && (
          <Sotto
            etichetta={t("review.filters.way.mine")}
            opzioni={miei.map((f) =>
              voce(
                mio === f.id,
                f.name,
                () => {
                  setMio(f.id)
                  manda("mio", { mio: f.id })
                },
                f.bands.length ? bandeScritte(f.bands) : undefined,
              ),
            )}
          />
        )}
        {modo === "nuovo" && (
          <>
            <Campi
              campi={[
                {
                  id: `nome-${filtro.id}`,
                  etichetta: t("ui.word.name"),
                  valore: nuovo.nome,
                  onValore: (nome) => scriviNuovo({ ...nuovo, nome }),
                },
              ]}
            />
            <Sotto
              titolo={t("review.filters.bands")}
              etichetta={t("review.filters.bands.label")}
              multipla
              opzioni={BANDE.map((b) =>
                voce(nuovo.bande.includes(b), nomeDellaBanda(b), () =>
                  scriviNuovo({
                    ...nuovo,
                    bande: nuovo.bande.includes(b)
                      ? nuovo.bande.filter((x) => x !== b)
                      : BANDE.filter((x) => x === b || nuovo.bande.includes(x)),
                  }),
                ),
              )}
            />
          </>
        )}
      </Parte>
      {modo === "nuovo" && nuovo.bande.length > 0 && (
        <Parte capo={t("review.filters.widths")}>
          <Campi
            campi={nuovo.bande.map((b) => ({
              id: `nm-${filtro.id}-${b}`,
              etichetta: t("review.filters.width", { banda: nomeDellaBanda(b) }),
              valore: nuovo.nm[b] ?? "",
              onValore: (v: string) => scriviNuovo({ ...nuovo, nm: { ...nuovo.nm, [b]: v } }),
              suggerimento: t("review.filters.width.hint"),
              aiuto: larghezzaNo(b, nuovo, limiti) || t("review.gear.optics.optional"),
              numerico: true,
            }))}
          />
        </Parte>
      )}
    </Domanda>
  )
}
