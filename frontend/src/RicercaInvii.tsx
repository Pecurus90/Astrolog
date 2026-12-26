import { useState } from "react"
import { Link } from "react-router"

import {
  type Ente,
  type Invii,
  type Invio,
  useControllaEnte,
  useInvii,
  useMisureDellInvio,
  useSegnaPubblicato,
} from "./api/registro"
import { Avviso } from "./componenti/Avviso"
import { Carta } from "./componenti/Carta"
import { Finestra } from "./componenti/Finestra"
import { gesto } from "./componenti/gesto"
import { type Esito, Pillola } from "./componenti/Pillola"
import { type Chiave, giorno, giornoIso, minuscola, notte, numero, orario, t } from "./i18n"
import { Attesa, Stato } from "./RicercaMisure"
import { istante } from "./RicercaMisureDati"
import { nomiInBreve } from "./RicercaOggettiDati"
import { Registro } from "./RicercaRegistro"
import { Sfoglia } from "./RicercaSfoglia"

// The agencies' names, not translated.
const NOMI: Record<Invio["agency"] | Ente["agency"], string> = {
  mpc: "Minor Planet Center",
  jpl: "JPL Horizons",
  aavso: "AAVSO",
}
// What each agency asked is asked for.
const PER: Record<Ente["agency"], Chiave> = {
  mpc: "research.kind.moving",
  jpl: "research.sent.for.jpl",
}
// The look of what became of a sending.
const ESITI: Record<Invio["outcome"], Esito> = {
  confirmed: "buona",
  partial: "buona",
  provisional: "incerta",
  rejected: "non adatta",
}

// "12 di 14".
const quante = (i: Invio) =>
  t("research.sent.count", { n: numero(i.confirmed), tutte: numero(i.count) })
// The day a sending reached its agency, or its file came in.
const quando = (i: Invio) => (i.at === null ? "\u2014" : notte(giornoIso(i.at)))

// What became of a sending, in a pill.
const EsitoDellInvio = ({ invio }: { invio: Invio }) => (
  <Pillola
    esito={ESITI[invio.outcome]}
    testo={t(`research.sent.outcome.${invio.outcome}`)}
    dimensione="piccola"
  />
)

/** The tab **Invii** of Ricerca (board `Ricerca`, `inv`): the agencies asked, and what was sent to
 *  each with what became of it. The user sends, from their own program. */
export function RicercaInvii() {
  return (
    <Registro vuoto={{ titolo: t("research.sent.none"), testo: t("research.sent.none.why") }}>
      {({ stazione }) => <Contenuto stazione={stazione} />}
    </Registro>
  )
}

// The two cards, once read.
function Contenuto({ stazione }: { stazione: string | null }) {
  const letti = useInvii(stazione)
  if (!letti.data) return <Attesa fallita={letti.isError} riprova={() => void letti.refetch()} />
  return (
    <>
      <Enti letti={letti.data} />
      <Inviate letti={letti.data} stazione={stazione} />
    </>
  )
}

// Who is asked, by which codes, and how the last time went.
function Enti({ letti }: { letti: Invii }) {
  const controlla = useControllaEnte()
  const senza = letti.codes.length === 0
  return (
    <Carta gap="s-4" etichetta={t("research.sent.agencies")}>
      <div className="al-riga al-a-capo al-tra al-spazio-4">
        <span className="al-colonna al-spazio-1">
          <h2 className="al-testo al-testo--grande al-testo--forte">
            {t("research.sent.agencies")}
          </h2>
          <span className="al-testo al-testo--piccolo al-testo--tenue">
            {t("research.sent.agencies.what")}
          </span>
        </span>
        {!senza && (
          <button
            type="button"
            aria-disabled={controlla.isPending ? "true" : undefined}
            onClick={() => !controlla.isPending && controlla.mutate()}
            className="al-bottone al-bottone--contorno"
          >
            {t(controlla.isPending ? "research.sent.checking" : "research.sent.check")}
          </button>
        )}
      </div>
      <table className="al-ric__tabella al-testo al-testo--piccolo">
        <thead>
          <tr>
            <th scope="col">{t("research.sent.agency")}</th>
            <th scope="col">{t("research.sent.code")}</th>
            <th scope="col">{t("research.sent.last")}</th>
            <th scope="col">{t("research.sent.outcome")}</th>
          </tr>
        </thead>
        <tbody>
          {letti.checks.map((e) => (
            <tr key={e.agency}>
              <td>
                <b>{NOMI[e.agency]}</b>
                <span className="al-testo al-testo--tenue">{`, ${minuscola(t(PER[e.agency]))}`}</span>
              </td>
              <td>{senza ? "\u2014" : letti.codes.join(", ")}</td>
              <td>
                {e.attempted_at === null
                  ? "\u2014"
                  : `${giorno(e.attempted_at)}, ${orario(e.attempted_at)}`}
              </td>
              <td>
                {e.status === null ? (
                  t("research.sent.never")
                ) : (
                  <Pillola
                    esito={e.status === "ok" ? "buona" : "incerta"}
                    testo={t(e.status === "ok" ? "research.sent.read" : "research.sent.silent")}
                    dimensione="piccola"
                  />
                )}
              </td>
            </tr>
          ))}
          <tr>
            <td>
              <b>{NOMI.aavso}</b>
              <span className="al-testo al-testo--tenue">{`, ${t("research.sent.for.aavso")}`}</span>
            </td>
            <td>{"\u2014"}</td>
            <td>{"\u2014"}</td>
            <td>{t("research.sent.byHand")}</td>
          </tr>
        </tbody>
      </table>
      {controlla.isError && <Avviso tipo="riga" titolo={t("research.sent.checkFailed")} />}
      <Link to="/impostazioni/siti" className="al-bottone al-bottone--testo al-bottone--a-sinistra">
        {t(senza ? "research.sent.writeCode" : "research.sent.codes")}
      </Link>
    </Carta>
  )
}

// What was sent, the last first; what does not show as sent, above.
function Inviate({ letti, stazione }: { letti: Invii; stazione: string | null }) {
  const segna = useSegnaPubblicato()
  const [aperto, setAperto] = useState<Invio | null>(null)
  const { sendings, unsent } = letti
  return (
    <Carta gap="s-4" etichetta={t("research.tab.sent")}>
      <span className="al-colonna al-spazio-1">
        <h2 className="al-testo al-testo--grande al-testo--forte">{t("research.tab.sent")}</h2>
        <span className="al-testo al-testo--piccolo al-testo--tenue">
          {t("research.sent.what")}
        </span>
      </span>
      {unsent.count > 0 && (
        <Avviso
          segno="?"
          titolo={t("research.sent.unsent", {
            n: numero(unsent.count),
            oggetti: nomiInBreve(unsent.objects),
          })}
          testo={t("research.sent.unsent.why")}
        />
      )}
      {segna.isError && <Avviso tipo="riga" titolo={t("research.sent.markFailed")} />}
      {sendings.length === 0 ? (
        <span className="al-testo al-testo--testo al-testo--tenue">
          {t("research.sent.nothing")}
        </span>
      ) : (
        <Sfoglia righe={sendings} scelta={stazione ?? ""}>
          {(visibili) => (
            <table className="al-ric__tabella al-testo al-testo--piccolo">
              <thead>
                <tr>
                  <th scope="col">{t("research.sent.when")}</th>
                  <th scope="col">{t("research.sent.agency")}</th>
                  <th scope="col">{t("research.tab.objects")}</th>
                  <th scope="col">{t("register.state.confirmed.many")}</th>
                  <th scope="col">{t("register.data.published")}</th>
                  <th scope="col">{t("register.state")}</th>
                  <th scope="col">
                    <span className="al-solo-voce">{t("research.sent.mark")}</span>
                  </th>
                </tr>
              </thead>
              <tbody>
                {visibili.map((i) => (
                  <tr key={`${i.agency}.${i.key}`}>
                    <td>
                      {i.agency === "mpc" ? (
                        <a href="#" aria-haspopup="dialog" onClick={gesto(() => setAperto(i))}>
                          <b>{quando(i)}</b>
                        </a>
                      ) : (
                        <span>{i.file}</span>
                      )}
                    </td>
                    <td>{NOMI[i.agency]}</td>
                    <td>{nomiInBreve(i.objects)}</td>
                    <td>{quante(i)}</td>
                    <td>{i.published_in.join(", ") || "\u2014"}</td>
                    <td>
                      <EsitoDellInvio invio={i} />
                    </td>
                    <td>
                      {i.agency === "aavso" && (
                        <a
                          href="#"
                          role="button"
                          aria-label={t(
                            i.by_hand ? "research.sent.unmark.file" : "research.sent.mark.file",
                            { file: i.file ?? "" },
                          )}
                          onClick={gesto(() => segna.mutate({ id: Number(i.key), si: !i.by_hand }))}
                        >
                          {t(i.by_hand ? "research.sent.unmark" : "research.sent.mark")}
                        </a>
                      )}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          )}
        </Sfoglia>
      )}
      {aperto && (
        <FinestraInvio invio={aperto} stazione={stazione} onChiudi={() => setAperto(null)} />
      )}
    </Carta>
  )
}

// A sending to the Center, measure by measure.
function FinestraInvio({
  invio,
  stazione,
  onChiudi,
}: {
  invio: Invio
  /** The one the list shows alone; null: all. */
  stazione: string | null
  onChiudi: () => void
}) {
  const letti = useMisureDellInvio(invio.key, stazione)
  return (
    <Finestra
      titolo={t("research.sent.of", { giorno: quando(invio) })}
      sottotitolo={`${NOMI[invio.agency]} \u00b7 ${nomiInBreve(invio.objects)}`}
      onChiudi={onChiudi}
    >
      <div className="al-ric__dettaglio">
        <dl className="al-ric__cit al-testo al-testo--testo">
          <dt>{t("research.sent.number")}</dt>
          <dd>{invio.key}</dd>
          <dt>{t("register.state.confirmed.many")}</dt>
          <dd>{quante(invio)}</dd>
          <dt>{t("register.data.published")}</dt>
          <dd>{invio.published_in.join(", ") || "\u2014"}</dd>
        </dl>
        {letti.data ? (
          <Sfoglia righe={letti.data}>
            {(visibili) => (
              <table className="al-ric__tabella al-testo al-testo--piccolo">
                <tbody>
                  {visibili.map((m) => (
                    <tr key={m.id}>
                      <td>
                        <b>{m.name}</b>
                      </td>
                      <td>
                        {istante(m.at_utc)}
                        {m.state !== "confirmed" && m.said !== null && (
                          <span
                            className="al-esteso al-testo al-testo--nota al-testo--tenue"
                            lang="en"
                          >
                            {m.said}
                          </span>
                        )}
                      </td>
                      <td>
                        <Stato stato={m.state} />
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            )}
          </Sfoglia>
        ) : (
          <Attesa fallita={letti.isError} riprova={() => void letti.refetch()} />
        )}
      </div>
    </Finestra>
  )
}
