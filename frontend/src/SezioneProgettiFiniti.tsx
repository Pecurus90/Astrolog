import { useContext, useState } from "react"

import { FormatoConf } from "./ConfermareGuscio"
import { Sezione } from "./Sezione"
import { PillolaScelta } from "./componenti/PillolaScelta"
import { gesto } from "./componenti/gesto"
import { useDomandaDeiFiniti } from "./api/progetti"
import type { components } from "./api/schema"
import type { ProjectOffer as Offerta } from "./api/tipi"
import { notte, numero, oreEMinuti, t } from "./i18n"

// The first reading's answer: finished stays in the Archivio, running becomes a project.
type Risposta = components["schemas"]["ProjectOfferEdit"]
// The rows' order: latest night, object name, or hours done.
type Ordine = "notte" | "nome" | "ore"

// [T] Da confermare.dc.html 234, 244: 12 righe, poi 50 alla volta
const PRIME = 12
// how many more rows each "show more" adds
const ALTRE = 50

/** La chiave di una riga: oggetto e setup, come li risponde l'API. */
export const chiaveDi = (o: Offerta) => `${o.catalog_slug}\u0000${o.rig_key}`

// orders of the finished-projects rows: latest night, object name, hours done
const ORDINI: Record<Ordine, (a: Offerta, b: Offerta) => number> = {
  notte: (a, b) => (b.last_night ?? "").localeCompare(a.last_night ?? ""),
  nome: (a, b) =>
    a.object_name.localeCompare(b.object_name, undefined, { numeric: true }) ||
    (a.rig_title ?? "").localeCompare(b.rig_title ?? ""),
  ore: (a, b) => b.done_s - a.done_s,
}

/**
 * Da confermare > Progetti finiti (tavola v72, `fin`, 67-72 e 231-245; ADR 0052): una riga per
 * oggetto e setup della prima scansione, Finito, In corso.
 *
 * - **Finito resta in Archivio**; **In corso** diventa un progetto con le ore fatte, l'obiettivo
 *   da scrivere. Le risposte partono con l'Applica della pagina, come le altre.
 * - **Tutti finiti** mette Finito su chi non ha In corso (allora si chiama *Gli altri finiti*).
 * - **Decido dopo** chiude la sezione: restano in Archivio, la domanda resta qui.
 */
export function SezioneProgettiFiniti({
  offerte,
  risposte,
  onRisposta,
}: {
  offerte: Offerta[]
  risposte: Record<string, Risposta>
  onRisposta: (chiave: string, r: Risposta | null) => void
}) {
  const tel = useContext(FormatoConf) === "telefono"
  const [ordine, setOrdine] = useState<Ordine>("notte")
  const [quante, setQuante] = useState(PRIME)
  const { rimanda } = useDomandaDeiFiniti()
  const detta = (o: Offerta) => risposte[chiaveDi(o)]?.answer
  const metti = (o: Offerta, answer: Risposta["answer"]) =>
    onRisposta(chiaveDi(o), { catalog_slug: o.catalog_slug, rig_key: o.rig_key, answer })

  const tutte = [...offerte].sort(ORDINI[ordine])
  const inCorso = offerte.filter((o) => detta(o) === "running").length
  const finite = offerte.filter((o) => detta(o) === "finished").length
  const senza = offerte.length - inCorso - finite
  const conto = [
    offerte.length === 1
      ? t("review.projects.count.one")
      : t("review.projects.count", { n: numero(offerte.length) }),
    inCorso ? t("review.projects.running", { n: numero(inCorso) }) : "",
    finite === 1
      ? t("review.projects.finished.one")
      : finite
        ? t("review.projects.finished", { n: numero(finite) })
        : "",
    senza && senza < offerte.length ? t("unit.unanswered", { n: numero(senza) }) : "",
  ]
    .filter(Boolean)
    .join(" \u00b7 ")
  const resto = tutte.length - quante

  const corpo = (
    <div className="al-conf__fin">
      <div className="al-conf__fin-barra">
        <span className="al-conf__fin-conto">{conto}</span>
        <span className="al-conf__fin-comandi">
          <span className="al-conf__fin-tendina">
            <select
              value={ordine}
              onChange={(e) => setOrdine(e.target.value as Ordine)}
              aria-label={t("review.projects.order")}
              className="al-tendina al-tendina--vuoto al-tendina--freccia"
            >
              {(["notte", "nome", "ore"] as const).map((k) => (
                <option key={k} value={k}>
                  {t(
                    k === "notte"
                      ? "review.projects.order.night"
                      : k === "nome"
                        ? "review.projects.order.name"
                        : "dashboard.projects.order.hours",
                  )}
                </option>
              ))}
            </select>
            <svg
              aria-hidden="true"
              width="14"
              height="14"
              viewBox="0 0 24 24"
              fill="none"
              stroke="currentColor"
              strokeWidth="2.2"
              strokeLinecap="round"
              strokeLinejoin="round"
              className="al-tendina__freccia"
            >
              <path d="M6 9l6 6 6-6" />
            </svg>
          </span>
          <a
            href="#"
            role="button"
            onClick={gesto(() => {
              for (const o of offerte) if (detta(o) !== "running") metti(o, "finished")
            })}
            className="al-bottone al-bottone--contorno"
          >
            {t(inCorso ? "review.projects.others" : "projects.offers.all")}
          </a>
        </span>
      </div>
      <ul className="al-conf__fin-lista">
        {tutte.slice(0, quante).map((o) => {
          const setup = o.rig_title ?? ""
          const ore = o.filters
            .map((f) => {
              const nome = `${f.filter_name ?? t("projects.noFilter")} ${oreEMinuti(f.done_s)}`
              // #141: frames without a duration are said, as the Archive says them
              if (f.untimed === 0) return nome
              return `${nome} (${t("unit.untimed", { n: numero(f.untimed) })})`
            })
            .join(" \u00b7 ")
          const quando = o.last_night
            ? t("review.projects.lastNight", { notte: notte(o.last_night) })
            : ""
          return (
            <li
              key={chiaveDi(o)}
              className="al-conf__centro-2 al-conf__fin-riga"
              style={{ gridTemplateColumns: tel ? "minmax(0,1fr)" : "minmax(0,1fr) auto" }}
            >
              <span className="al-conf__colonna-14">
                <span className="al-conf__testo-11">{o.object_name}</span>
                {setup && <span className="al-conf__fin-setup">{setup}</span>}
                <span className="al-conf__testo-10">
                  {[ore, quando].filter(Boolean).join(" \u00b7 ")}
                </span>
              </span>
              <PillolaScelta
                forma="risposta"
                classe="al-conf__fin-scelte"
                etichetta={setup ? `${o.object_name}, ${setup}` : o.object_name}
                formato={tel ? "telefono" : "desktop"}
                opzioni={[
                  {
                    l: t("projects.nights.finished"),
                    sel: detta(o) === "finished",
                    on: () => metti(o, "finished"),
                  },
                  {
                    l: t("review.projects.inCorso"),
                    sel: detta(o) === "running",
                    on: () => metti(o, "running"),
                  },
                ]}
              />
              {detta(o) === "running" && (
                <span className="al-conf__testo-17 al-conf__fin-nota">
                  {t("review.projects.note", { ore: oreEMinuti(o.done_s) })}
                </span>
              )}
            </li>
          )
        })}
      </ul>
      {resto > 0 && (
        <a
          href="#"
          role="button"
          onClick={gesto(() => setQuante(quante + ALTRE))}
          className="al-bottone al-bottone--tenue al-bottone--rovescio al-bottone--blocco"
        >
          {t("review.projects.more", {
            n: numero(Math.min(ALTRE, resto)),
            resto: numero(resto),
          })}
        </a>
      )}
      <span className="al-conf__fin-piede">
        <a
          href="#"
          role="button"
          aria-disabled={rimanda.isPending ? "true" : undefined}
          onClick={gesto(() => {
            for (const o of offerte) onRisposta(chiaveDi(o), null)
            rimanda.mutate()
          })}
          className="al-bottone al-bottone--contorno"
        >
          {t("action.decideLater")}
        </a>
        <span className="al-conf__testo-17">
          {rimanda.error ? rimanda.error.message : t("review.projects.later.text")}
        </span>
      </span>
    </div>
  )
  return (
    <Sezione
      quale="projects"
      domanda={t("review.projects.why")}
      voci={offerte}
      chiave={chiaveDi}
      riga={() => null}
      corpo={corpo}
    />
  )
}
