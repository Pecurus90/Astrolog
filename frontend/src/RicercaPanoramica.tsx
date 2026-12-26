import {
  type Novita,
  type OggettoMisurato,
  type Panoramica,
  usePanoramica,
  useSegnaLette,
} from "./api/registro"
import { Avviso } from "./componenti/Avviso"
import { Carta } from "./componenti/Carta"
import { gesto } from "./componenti/gesto"
import { Pillola } from "./componenti/Pillola"
import { RigaElenco } from "./componenti/RigaElenco"
import { TesseraMisura } from "./componenti/TesseraMisura"
import { type Chiave, giorno, maiuscola, notte, numero, orario, t } from "./i18n"
import { Attesa } from "./RicercaMisure"
import { nomiInBreve } from "./RicercaOggettiDati"
import { Registro, useVaiAllaScheda } from "./RicercaRegistro"

/** The tab **Panoramica** of Ricerca (board `Ricerca`, `pan`): how much was measured and what became
 *  of it, what the agencies said, the objects to be observed, the last nights. */
export function RicercaPanoramica() {
  return (
    <Registro vuoto={{ titolo: t("research.overview.none"), testo: t("register.none.why") }}>
      {({ stazione, apri }) => <Contenuto stazione={stazione} apri={apri} />}
    </Registro>
  )
}

// The four cards, once read.
function Contenuto({ stazione, apri }: { stazione: string | null; apri: (id: number) => void }) {
  const letti = usePanoramica(stazione)
  if (!letti.data) return <Attesa fallita={letti.isError} riprova={() => void letti.refetch()} />
  const { counts, news, checked_at, watched, nights } = letti.data
  return (
    <div className="al-stat__centro-1" data-formato="desktop">
      <Conti conti={counts} />
      <NovitaDagliEnti novita={news} chiesto={checked_at} stazione={stazione} apri={apri} />
      <DaOsservare oggetti={watched} apri={apri} />
      <UltimeNotti notti={nights} />
    </div>
  )
}

// How many measures are confirmed, and the tiles that lead to the tab of each count.
function Conti({ conti: c }: { conti: Panoramica["counts"] }) {
  const vai = useVaiAllaScheda()
  const tessere: { n: Chiave; v: number; s: Chiave; scheda: string }[] = [
    {
      n: "register.state.provisional.many",
      v: c.provisional,
      s: "research.overview.waiting",
      scheda: "invii",
    },
    {
      n: "register.state.rejected.many",
      v: c.rejected,
      s: "research.overview.rejected",
      scheda: "misure",
    },
    { n: "research.tab.objects", v: c.objects, s: "research.overview.objects", scheda: "oggetti" },
    { n: "nav.nights", v: c.nights, s: "research.overview.nights", scheda: "misure" },
  ]
  const circolari =
    c.circulars > 0 ? ` \u00b7 ${t("research.overview.circulars", { n: numero(c.circulars) })}` : ""
  return (
    <Carta colonne={12} padding="s-7" gap="s-5" etichetta={maiuscola(t("register.curve.seen"))}>
      <span className="al-riga al-riga--in-basso al-a-capo al-spazio-4">
        <span className="al-testo al-testo--numero-enorme">{numero(c.confirmed)}</span>
        <span className="al-colonna al-spazio-1">
          <span className="al-testo al-testo--medio">
            {t(
              c.confirmed === 1
                ? "research.overview.confirmed.one"
                : "research.overview.confirmed.many",
            )}
          </span>
          <span className="al-testo al-testo--piccolo al-testo--tenue">
            {t("research.overview.of", { n: numero(c.measures) }) + circolari}
          </span>
        </span>
      </span>
      <div className="al-tessere">
        {tessere.map((x) => (
          <TesseraMisura
            key={x.n}
            nome={t(x.n)}
            valore={numero(x.v)}
            sotto={t(x.s)}
            onPremi={vai(x.scheda)}
          />
        ))}
      </div>
    </Carta>
  )
}

// "5 misure confermate, MPEC 2026-Y914", "1 misura rifiutata".
const cosa = (n: Novita) =>
  n.state === "rejected" || n.published_in === null
    ? t("research.news.rejected", { n: numero(n.count) })
    : t("research.news.confirmed", { n: numero(n.count), dove: n.published_in })

// What the agencies said lately, the unread marked.
function NovitaDagliEnti({
  novita,
  chiesto,
  stazione,
  apri,
}: {
  novita: readonly Novita[]
  chiesto: string | null
  stazione: string | null
  apri: (id: number) => void
}) {
  const lette = useSegnaLette()
  return (
    <Carta colonne={7} gap="s-4" etichetta={t("research.news")}>
      <div className="al-riga al-a-capo al-tra al-spazio-4">
        <span className="al-colonna al-spazio-1">
          <h2 className="al-testo al-testo--grande al-testo--forte">{t("research.news")}</h2>
          <span className="al-testo al-testo--piccolo al-testo--tenue">
            {chiesto === null
              ? t("research.news.never")
              : t("research.news.checked", { giorno: giorno(chiesto), ora: orario(chiesto) })}
          </span>
        </span>
        {novita.some((n) => n.fresh) && (
          <button
            type="button"
            onClick={() => lette.mutate({ up_to: novita[0]?.at ?? "", station: stazione })}
            className="al-bottone al-bottone--testo"
          >
            {t("research.news.read")}
          </button>
        )}
      </div>
      {lette.isError && <Avviso tipo="riga" titolo={t("state.serviceFailed")} />}
      {novita.length === 0 ? (
        <span className="al-testo al-testo--testo al-testo--tenue">{t("research.news.none")}</span>
      ) : (
        <div className="al-colonna al-spazio-4">
          {novita.map((n) => (
            <div
              key={`${n.object_id}.${n.at}.${n.state}.${n.published_in}`}
              className="al-riga al-riga--in-alto al-separato al-spazio-4"
            >
              <span className="al-colonna al-spazio-1 al-flessibile al-riducibile">
                <a
                  href="#"
                  aria-haspopup="dialog"
                  onClick={gesto(() => apri(n.object_id))}
                  className="al-testo al-testo--testo al-testo--forte"
                >
                  {n.name}
                </a>
                <span className="al-testo al-testo--piccolo al-testo--tenue">{cosa(n)}</span>
              </span>
              {n.fresh && (
                <Pillola esito="scelta" testo={t("research.news.fresh")} dimensione="piccola" />
              )}
              <span className="al-testo al-testo--piccolo al-testo--tenue al-testo--di-fila">
                {giorno(n.at)}
              </span>
            </div>
          ))}
        </div>
      )}
    </Carta>
  )
}

// The icon of each kind, from the delivery's sprite.
const ICONE: Record<OggettoMisurato["kind"], string> = {
  asteroid: "neo",
  comet: "cometa",
  star: "variabile",
}

// The objects the user marked, the pressing first, with the last night of each.
function DaOsservare({
  oggetti,
  apri,
}: {
  oggetti: readonly OggettoMisurato[]
  apri: (id: number) => void
}) {
  return (
    <Carta colonne={5} gap="s-4" etichetta={t("research.watched")}>
      <span className="al-colonna al-spazio-1">
        <h2 className="al-testo al-testo--grande al-testo--forte">{t("research.watched")}</h2>
        <span className="al-testo al-testo--piccolo al-testo--tenue">
          {t(oggetti.length === 0 ? "research.watched.none" : "research.watched.what")}
        </span>
      </span>
      <div className="al-colonna">
        {oggetti.map((o) => (
          <RigaElenco
            key={o.id}
            icona={ICONE[o.kind]}
            titolo={o.name}
            info={
              t(`register.kind.${o.kind}`) +
              (o.marks.priority ? ` \u00b7 ${t("research.watched.priority")}` : "")
            }
            valore={o.last_night === null ? "\u2014" : notte(o.last_night)}
            sotto={t("research.watched.last")}
            onScegli={() => apri(o.id)}
          />
        ))}
      </div>
    </Carta>
  )
}

// The last nights measured, a row a station.
function UltimeNotti({ notti }: { notti: Panoramica["nights"] }) {
  return (
    <Carta colonne={12} gap="s-4" etichetta={t("research.lastNights")}>
      <h2 className="al-testo al-testo--grande al-testo--forte">{t("research.lastNights")}</h2>
      <table className="al-ric__tabella al-testo al-testo--piccolo">
        <thead>
          <tr>
            <th scope="col">{t("research.measures.night")}</th>
            <th scope="col">{t("register.station")}</th>
            <th scope="col">{t("research.tab.objects")}</th>
            <th scope="col">{t("research.tab.measures")}</th>
          </tr>
        </thead>
        <tbody>
          {notti.map((n) => (
            <tr key={`${n.night}.${n.station}`}>
              <td>
                <b>{notte(n.night)}</b>
              </td>
              <td>{n.station}</td>
              <td>{nomiInBreve(n.objects)}</td>
              <td>{numero(n.count)}</td>
            </tr>
          ))}
        </tbody>
      </table>
    </Carta>
  )
}
