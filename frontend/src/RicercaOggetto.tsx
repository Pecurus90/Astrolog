import { Fragment, useEffect, useRef, useState } from "react"

import {
  type OggettoMisurato,
  useOggettoMisurato,
  useScriviParole,
  useUnisci,
} from "./api/registro"
import { Avviso } from "./componenti/Avviso"
import { Carta } from "./componenti/Carta"
import { Finestra } from "./componenti/Finestra"
import { gesto } from "./componenti/gesto"
import { Pillola } from "./componenti/Pillola"
import { t } from "./i18n"
import { CurvaDiLuce } from "./RicercaCurva"
import {
  collegamenti,
  datiDellOggetto,
  ESITO_DELLO_STATO,
  rigaDellOggetto,
} from "./RicercaOggettiDati"

/** The window of an object of the register (board `Ricerca`, `D`): its light curve, its data, the
 *  user's words, and the union with another one. */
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
  const chiudi = () => apri(null)
  if (!letto.data)
    return (
      <Finestra titolo={t("register.col.name")} onChiudi={chiudi}>
        {letto.isPending ? (
          <span role="status">{t("register.loading")}</span>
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
        <div className="al-stat__centro-1" data-formato="desktop">
          <CurvaDiLuce key={o.id} curve={curves} banda={o.band} />
          <Carta colonne={5} padding="s-6 s-5" gap="s-4" etichetta={t("register.data")}>
            <dl className="al-ric__cit al-testo al-testo--testo">
              {datiDellOggetto(letto.data).map(({ k, v }) => (
                <Fragment key={k}>
                  <dt>{t(k)}</dt>
                  <dd>{v}</dd>
                </Fragment>
              ))}
            </dl>
          </Carta>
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

// The user's note and the names they know it by, saved on leaving the field and on closing. What is
// not being written follows the register: a union adds the other object's.
function Appunti({ o }: { o: OggettoMisurato }) {
  const scrivi = useScriviParole(o.id)
  const [scritto, setScritto] = useState<{ note?: string; own_names?: string }>({})
  const mandato = useRef<string | null>(null)
  const salva = () => {
    const parole = {
      note: (scritto.note ?? o.note).trim(),
      own_names: (scritto.own_names ?? o.own_names).trim(),
    }
    const firma = JSON.stringify(parole)
    const uguale = parole.note === o.note && parole.own_names === o.own_names
    if (uguale || firma === mandato.current) return
    mandato.current = firma
    scrivi.mutate(parole, {
      onSuccess: () => setScritto((ora) => (ora === scritto ? {} : ora)),
      onSettled: () => (mandato.current = null),
    })
  }
  const ultimo = useRef(salva)
  useEffect(() => {
    ultimo.current = salva
  })
  // Esc takes the window away without a blur
  useEffect(() => () => ultimo.current(), [])
  return (
    <div className="al-ric__blocco">
      <h3 className="al-ric__blocco-t al-testo al-testo--nota al-testo--forte al-testo--tenue">
        {t("register.words")}
      </h3>
      <div className="al-riga al-riga--estesa al-riga--in-alto al-spazio-3">
        <textarea
          rows={2}
          value={scritto.note ?? o.note}
          onChange={(e) => setScritto({ ...scritto, note: e.target.value })}
          onBlur={salva}
          aria-label={t("register.words.note")}
          placeholder={t("register.words.note")}
          maxLength={4000}
          className="al-campo al-flessibile al-riducibile"
        />
        <input
          value={scritto.own_names ?? o.own_names}
          onChange={(e) => setScritto({ ...scritto, own_names: e.target.value })}
          onBlur={salva}
          onKeyDown={(e) => e.key === "Enter" && salva()}
          aria-label={t("register.words.names")}
          placeholder={t("register.words.names")}
          maxLength={300}
          className="al-campo"
        />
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
      <h3 className="al-ric__blocco-t al-testo al-testo--nota al-testo--forte al-testo--tenue">
        {t("register.join")}
      </h3>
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
        <div className="al-riga al-a-capo al-spazio-3" role="status">
          <span className="al-testo al-testo--piccolo al-flessibile">
            {t("register.join.why", { uno: o.name, altro: altro.name })}
          </span>
          <a
            href="#"
            role="button"
            aria-disabled={unisci.isPending ? "true" : undefined}
            onClick={gesto(() => {
              if (!unisci.isPending) unisci.mutate(altro.id)
            })}
            className="al-bottone al-bottone--contorno"
          >
            {t("register.join.do")}
          </a>
        </div>
      )}
      {unisci.isError && <Avviso tipo="riga" titolo={t("register.join.failed")} />}
    </div>
  )
}
