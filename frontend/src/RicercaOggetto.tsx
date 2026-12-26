import { Fragment, useEffect, useRef, useState } from "react"

import {
  type OggettoAperto,
  type OggettoMisurato,
  type Parole,
  type Segni,
  useOggettoMisurato,
  useOrbita,
  useScriviParole,
  useUnisci,
} from "./api/registro"
import { Avviso } from "./componenti/Avviso"
import { Carta } from "./componenti/Carta"
import { Finestra } from "./componenti/Finestra"
import { Pillola } from "./componenti/Pillola"
import { PillolaScelta } from "./componenti/PillolaScelta"
import { t } from "./i18n"
import { CurvaDiLuce } from "./RicercaCurva"
import {
  collegamenti,
  datiDellOggetto,
  ESITO_DELLO_STATO,
  qualitaDetta,
  rigaDellOggetto,
} from "./RicercaOggettiDati"
import { IlSistemaSolare } from "./RicercaOrbita"
import { datiDellOrbita } from "./RicercaOrbitaDati"

/** The window of an object of the register (board `Ricerca`, `D`): its orbit or its light curve, its data,
 *  the user's words, and the union with another one. */
export function FinestraOggetto({
  id,
  altri,
  apri,
}: {
  id: number
  /** The objects it may be the same as. */
  altri: readonly OggettoMisurato[]
  /** Opens another one, or none. */
  apri: (id: number | null) => void
}) {
  const letto = useOggettoMisurato(id)
  const stella = letto.data?.object.kind === "star"
  const [luce, setLuce] = useState(false)
  const chiudi = () => apri(null)
  if (!letto.data)
    return (
      <Finestra titolo={t("register.col.name")} onChiudi={chiudi}>
        {letto.isPending ? (
          <span aria-live="polite">{t("register.loading")}</span>
        ) : (
          <Avviso
            tipo="riga"
            segno={letto.data === null ? "?" : "!"}
            titolo={t(letto.data === null ? "register.gone" : "register.failed")}
          />
        )}
      </Finestra>
    )
  const { object: o, curves } = letto.data
  return (
    <Finestra
      titolo={o.name}
      sottotitolo={t(`register.kind.${o.kind}`)}
      larghezza="larga"
      onChiudi={chiudi}
    >
      <div className="al-ric__dettaglio">
        <span className="al-riga al-riga--in-alto al-tra al-spazio-4">
          <span className="al-testo al-testo--testo">{rigaDellOggetto(o)}</span>
          <Pillola
            esito={ESITO_DELLO_STATO[o.state]}
            testo={t(`register.state.${o.state}`)}
            dimensione="piccola"
          />
        </span>
        {!stella && (
          <div className="al-riga">
            <PillolaScelta
              forma="segmentato"
              etichetta={t("research.orbit.show")}
              opzioni={[
                { l: t("research.orbit"), sel: !luce, on: () => setLuce(false) },
                { l: t("register.curve"), sel: luce, on: () => setLuce(true) },
              ]}
            />
          </div>
        )}
        <div className="al-stat__centro-1" data-formato="desktop">
          {stella || luce ? (
            <CurvaDiLuce key={o.id} curve={curves} banda={o.band} />
          ) : (
            <IlSistemaSolare key={o.id} id={o.id} nome={o.name} />
          )}
          <Dati aperto={letto.data} />
        </div>
        <Appunti key={`appunti-${o.id}`} o={o} />
        <Unione
          key={`unione-${o.id}`}
          o={o}
          altri={altri.filter((x) => x.id !== o.id && (x.kind === "star") === (o.kind === "star"))}
          apri={apri}
        />
        <div className="al-riga al-a-capo al-spazio-3 al-separato">
          {collegamenti(o).map((c) => (
            <a
              key={c.l}
              href={c.href}
              target="_blank"
              rel="noopener"
              className="al-bottone al-bottone--testo"
            >
              {`${c.l} \u2197`}
            </a>
          ))}
        </div>
      </div>
    </Finestra>
  )
}

// What is known of the object: the measures, its orbit today, how good its places are.
function Dati({ aperto }: { aperto: OggettoAperto }) {
  const o = aperto.object
  const orbita = useOrbita(o.id, 0, o.kind !== "star")
  return (
    <Carta colonne={5} padding="s-6 s-5" gap="s-4" etichetta={t("register.data")}>
      <dl className="al-ric__cit al-testo al-testo--testo">
        {[...datiDellOggetto(aperto), ...datiDellOrbita(orbita.data?.orbit)].map(({ k, v }) => (
          <Fragment key={k}>
            <dt>{t(k)}</dt>
            <dd>{v}</dd>
          </Fragment>
        ))}
      </dl>
      {o.quality && (
        <div className="al-ric__blocco al-separato">
          <h2 className="al-ric__blocco-t al-testo al-testo--nota al-testo--forte al-testo--tenue">
            {t("research.quality.mine")}
          </h2>
          {qualitaDetta(o.quality).map((q) => (
            <div key={q.k} className="al-riga al-spazio-3">
              <span className="al-fisso">
                <Pillola esito={q.e} testo={t(q.k)} dimensione="piccola" />
              </span>
              <span className="al-testo al-testo--piccolo">{q.v}</span>
            </div>
          ))}
        </div>
      )}
    </Carta>
  )
}

// The marks, in the board's order.
const SEGNI = ["watched", "priority", "archived", "uncounted"] as const

// The user's note and the names they know it by, saved on leaving the field and on closing. What is
// not being written follows the register: a union adds the other object's.
function Appunti({ o }: { o: OggettoMisurato }) {
  const scrivi = useScriviParole(o.id)
  const [scritto, setScritto] = useState<Partial<Parole>>({})
  const mandato = useRef<string | null>(null)
  const salva = (scritto: Partial<Parole>) => {
    const parole: Parole = {
      note: (scritto.note ?? o.note).trim(),
      own_names: (scritto.own_names ?? o.own_names).trim(),
      marks: scritto.marks ?? o.marks,
    }
    const firma = JSON.stringify(parole)
    // what is on its way counts as written: a mark put on and off again must go off
    const { note, own_names, marks } = o
    if (firma === (mandato.current ?? JSON.stringify({ note, own_names, marks }))) return
    mandato.current = firma
    scrivi.mutate(parole, {
      onSuccess: () => setScritto((ora) => (ora === scritto ? {} : ora)),
      onSettled: () => {
        if (mandato.current === firma) mandato.current = null
      },
    })
  }
  const ultimo = useRef(() => salva(scritto))
  useEffect(() => {
    ultimo.current = () => salva(scritto)
  })
  const segna = (k: keyof Segni) => {
    const marks = scritto.marks ?? o.marks
    const nuovo = { ...scritto, marks: { ...marks, [k]: !marks[k] } }
    setScritto(nuovo)
    salva(nuovo)
  }
  // Esc takes the window away without a blur
  useEffect(() => () => ultimo.current(), [])
  return (
    <div className="al-ric__blocco">
      <h2 className="al-ric__blocco-t al-testo al-testo--nota al-testo--forte al-testo--tenue">
        {t("register.words")}
      </h2>
      <div className="al-riga al-riga--estesa al-riga--in-alto al-spazio-3">
        <textarea
          rows={3}
          value={scritto.note ?? o.note}
          onChange={(e) => setScritto({ ...scritto, note: e.target.value })}
          onBlur={() => salva(scritto)}
          aria-label={t("register.words.note")}
          placeholder={t("register.words.note")}
          maxLength={4000}
          className="al-campo al-flessibile al-riducibile"
        />
        <input
          value={scritto.own_names ?? o.own_names}
          onChange={(e) => setScritto({ ...scritto, own_names: e.target.value })}
          onBlur={() => salva(scritto)}
          onKeyDown={(e) => e.key === "Enter" && salva(scritto)}
          aria-label={t("register.words.names")}
          placeholder={t("register.words.names")}
          maxLength={300}
          className="al-campo"
        />
      </div>
      <div className="al-riga al-a-capo al-spazio-5">
        {SEGNI.map((k) => (
          <PillolaScelta
            key={k}
            forma="interruttore"
            etichetta={t(`register.mark.${k}`)}
            opzioni={[
              {
                l: t(`register.mark.${k}`),
                titolo: t(`register.mark.${k}`),
                sel: (scritto.marks ?? o.marks)[k],
                on: () => segna(k),
              },
            ]}
          />
        ))}
      </div>
      {scrivi.isError && <Avviso tipo="riga" titolo={t("register.words.failed")} />}
    </div>
  )
}

// Two names, one object: first what happens, then the union.
function Unione({
  o,
  altri,
  apri,
}: {
  o: OggettoMisurato
  altri: readonly OggettoMisurato[]
  apri: (id: number) => void
}) {
  const unisci = useUnisci(o.id, apri)
  const [id, setId] = useState<number | null>(null)
  const altro = altri.find((x) => x.id === id)
  if (altri.length === 0) return null
  return (
    <div className="al-ric__blocco">
      <h2 className="al-ric__blocco-t al-testo al-testo--nota al-testo--forte al-testo--tenue">
        {t("register.join")}
      </h2>
      <div className="al-riga al-a-capo al-spazio-3">
        <select
          value={altro?.id ?? ""}
          onChange={(e) => setId(Number(e.target.value) || null)}
          aria-label={t("register.join.choose")}
          className="al-tendina"
        >
          <option value="">{t("register.join.choose")}</option>
          {altri.map((x) => (
            <option key={x.id} value={x.id}>
              {x.name}
            </option>
          ))}
        </select>
      </div>
      {altro && (
        <Avviso
          tipo="riga"
          segno="?"
          titolo={t("register.join.why", { uno: o.name, altro: altro.name })}
          azione={t("register.join.do")}
          onAzione={() => {
            if (!unisci.isPending) unisci.mutate(altro.id)
          }}
        />
      )}
      {unisci.isError && <Avviso tipo="riga" titolo={t("register.join.failed")} />}
    </div>
  )
}
