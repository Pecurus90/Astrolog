/**
 * **Tutto della notte** (tavola v139, `componenti/FinestraRiepilogo.dc.html` e
 * `componenti/Riepilogo.dc.html`, tipo `notte`): il riepilogo di una notte in una finestra sopra
 * le Notti, larga 1180 sul desktop, pagina intera sul telefono. Si chiude con x, Esc o fuori;
 * le frecce vanno alla notte prima e dopo. Formatta e basta: la notte, i setup e il catalogo da
 * `GET /api/v1/nights/{id}`, le misure da `GET /api/v1/nights/{id}/measures`.
 */
import { useQuery } from "@tanstack/react-query"
import { Fragment } from "react"
import { Link } from "react-router"

import { useDiarioDellaNotte } from "./api/torre"
import { useApriOggetto } from "./apriOggetto"
import {
  inCatalogo,
  type Fatti,
  FiltriInTesta,
  FinestraRiepilogo,
  type Gesti,
  MisureNelRiepilogo,
  Setups,
  type Stato,
  TestaDelRiepilogo,
  useMisure,
} from "./RiepilogoComune"
import { api } from "./api/client"
import { gesto } from "./componenti/gesto"
import type { components } from "./api/schema"
import { Carta } from "./componenti/Carta"
import { Pillola } from "./componenti/Pillola"
import type { Formato } from "./componenti/Tema"
import { dataLunga, nessunaDurata, numero, oraDelSito, oreEMinuti, t } from "./i18n"
import { MisureDeiFrame } from "./MisureDeiFrame"
import { cielo, segnoDi } from "./NottiDati"
import { tipoDi } from "./RigaDellArchivio"
import { costellazione } from "./costellazioni"
import { RigheDelDiario } from "./TorreDiario"

// Answer of `GET /nights/{id}`: the night's row, first and last frame, rigs, objects' facts.
type Dettaglio = components["schemas"]["NightDetail"]

// Thrown on a 404 for the night: not retried, the window says the night is not there.
class NonTrovata extends Error {}

// fetches a night's detail from the API; a missing night throws NonTrovata
async function dettaglio(id: number): Promise<Dettaglio> {
  const { data, error, response } = await api.GET("/api/v1/nights/{night_id}", {
    params: { path: { night_id: id } },
  })
  if (response.status === 404) throw new NonTrovata()
  if (error) throw new Error(t("state.unreachable"))
  return data
}

// fetches a night's frame measures from the API
async function misure(id: number) {
  const { data, error } = await api.GET("/api/v1/nights/{night_id}/measures", {
    params: { path: { night_id: id } },
  })
  if (error) throw new Error(t("state.unreachable"))
  return data
}

// night summary window: head, setups, objects shot and frame measures; gone or failed notices
export function TuttoDellaNotte({
  id,
  formato,
  ...gesti
}: { id: number; formato: Formato } & Gesti) {
  const notte = useQuery({
    queryKey: ["nights", "detail", id],
    queryFn: () => dettaglio(id),
    retry: (n, e) => !(e instanceof NonTrovata) && n < 2,
  })
  const mis = useMisure(["nights", "measures", id], () => misure(id))
  const stato: Stato = notte.isPending
    ? "attesa"
    : notte.error instanceof NonTrovata
      ? "assente"
      : notte.isError
        ? "errore"
        : "pronto"
  return (
    <FinestraRiepilogo
      aria={t("window.night")}
      formato={formato}
      stato={stato}
      assente={{ titolo: t("window.gone"), testo: t("window.gone.text") }}
      onRiprova={() => void notte.refetch()}
      onChiudi={gesti.onChiudi}
    >
      {() => {
        const d = notte.data as Dettaglio
        return (
          <>
            <Testa d={d} misure={mis.data} formato={formato} gesti={gesti} />
            <Setups setups={d.rigs} formato={formato} />
            <Oggetti d={d} formato={formato} onChiudi={gesti.onChiudi} />
            <MisureNelRiepilogo formato={formato} misure={mis}>
              {(m) => (
                <MisureDeiFrame
                  key={id}
                  misure={m}
                  formato={formato}
                  selezione={`/selezione-dei-frame?notte=${d.night.night_date}`}
                />
              )}
            </MisureNelRiepilogo>
            <Diario notte={id} formato={formato} />
          </>
        )
      }}
    </FinestraRiepilogo>
  )
}

// what the N.I.N.A. plugin told of the night; shot without it, no card
function Diario({ notte, formato }: { notte: number; formato: Formato }) {
  const { data } = useDiarioDellaNotte(notte)
  if (!data || data.entries.length === 0) return null
  return (
    <Carta formato={formato} etichetta={t("tower.diary")} colonne={12} gap="var(--s-5)">
      <span className="al-testo al-testo--titolo al-testo--forte">{t("tower.diary")}</span>
      <RigheDelDiario
        righe={data.entries}
        nomi={new Map(data.setups.map((s) => [s.setup_id, s.name]))}
      />
    </Carta>
  )
}

// night summary head card: time span, hours or frames, sky pill, filters and key numbers
function Testa({
  d,
  misure: m,
  formato,
  gesti,
}: {
  d: Dettaglio
  misure: components["schemas"]["NightMeasures"] | undefined
  formato: Formato
  gesti: Gesti
}) {
  const n = d.night
  const conOre = !nessunaDurata(n.integration_s, n.untimed)
  const quando = `\u00a0\u00b7 ${
    d.first_start && d.last_end
      ? t("unit.span", { da: oraDelSito(d.first_start), a: oraDelSito(d.last_end) })
      : t("window.span.untimed")
  }`
  const grande = conOre ? oreEMinuti(n.integration_s) : t("unit.frames", { n: numero(n.frames) })
  const sotto = conOre
    ? `${t("unit.frames", { n: numero(n.frames) })} \u00B7 ${t("unit.objects", { n: n.objects.length })}`
    : t("state.untimed")
  const c = cielo(n)
  return (
    <TestaDelRiepilogo
      formato={formato}
      gesti={gesti}
      misure={m}
      siti={[n.site]}
      frecce={["nights.prev", "nights.next"]}
      titolo={{
        sopra: t("ui.word.theNight"),
        titolo: dataLunga(n.night_date),
        nome: "",
        periodo: { sito: n.site, quando },
      }}
      numeri={{
        grande,
        sotto,
        conOre,
        esito: (
          <Pillola
            esito={c.esito === -1 ? "mancante" : c.esito}
            testo={c.pillola}
            segno={segnoDi(c.esito)}
            dimensione="piccola"
            allinea="flex-start"
          />
        ),
        filtri: <FiltriInTesta filtri={n.filters} />,
      }}
    />
  )
}

// an object's distance in light years or millions of them, or "unknown"
export function distanza(f: Fatti): string {
  if (!f.distance) return t("window.fact.distance.none")
  return t(f.distance.unit === "ly" ? "window.fact.ly" : "window.fact.mly", {
    n: numero(f.distance.value),
  })
}

// an object's real size in light years, or "unknown"
export function estensione(f: Fatti): string {
  return f.extent_ly != null
    ? t("window.fact.extent.value", { n: numero(f.extent_ly) })
    : t("state.unavailable.word")
}

// the night's objects card: each with type, constellation, distance, size, frames and link
function Oggetti({
  d,
  formato,
  onChiudi,
}: {
  d: Dettaglio
  formato: Formato
  onChiudi: () => void
}) {
  const fatti = new Map(d.objects.map((f) => [f.key, f]))
  const apriOggetto = useApriOggetto()
  return (
    <Carta
      formato={formato}
      etichetta={t("window.objects.title")}
      colonne={12}
      ritardo={60}
      gap="var(--s-5)"
    >
      <span className="al-riga al-riga--base al-a-capo al-tra al-spazio-4">
        <span className="al-testo al-testo--titolo al-testo--forte">
          {t("window.objects.title")}
        </span>
        <span className="al-testo al-testo--nota al-testo--tenue">{t("window.objects.sub")}</span>
      </span>
      <div className="al-c-riepilogo__griglia-3">
        {d.night.objects.map((o) => {
          const f = fatti.get(o.key)
          const dentro = !!f && inCatalogo(f)
          const tipo = f && tipoDi(f)
          const dati =
            dentro && f
              ? [
                  { l: t("ui.word.type"), v: tipo ? t(tipo) : "\u2014" },
                  {
                    l: t("ui.word.constellation"),
                    v: f.constellation ? costellazione(f.constellation) : "\u2014",
                  },
                  { l: t("ui.word.distance"), v: distanza(f) },
                  { l: t("window.fact.extent"), v: estensione(f) },
                ]
              : []
          const nome = !dentro ? t("window.objects.outside") : (f?.common_name ?? "")
          return (
            <span key={o.key} className="al-c-riepilogo__colonna-10 al-interno">
              <span className="al-riga al-riga--base al-tra al-spazio-3">
                <span className="al-colonna al-spazio-1 al-riducibile">
                  {apriOggetto ? (
                    // one window at a time: two would close together on the same Esc
                    <a
                      className="al-cliccabile"
                      href="#"
                      aria-haspopup="dialog"
                      onClick={gesto(() => {
                        onChiudi()
                        apriOggetto(o.key, o.name ?? o.key)
                      })}
                    >
                      <b className="al-testo al-testo--grande al-testo--forte">{o.name ?? o.key}</b>
                    </a>
                  ) : (
                    <b className="al-testo al-testo--grande al-testo--forte">{o.name ?? o.key}</b>
                  )}
                  {nome && (
                    <span className="al-testo al-testo--piccolo al-testo--tenue">{nome}</span>
                  )}
                </span>
                <span className="al-riga al-spazio-3 al-fisso">
                  <span className="al-testo al-testo--testo al-testo--di-fila">
                    {!nessunaDurata(o.integration_s, o.untimed)
                      ? oreEMinuti(o.integration_s)
                      : t("unit.frames", { n: numero(o.frames) })}
                  </span>
                  {f?.project_id != null && (
                    <Link
                      className="al-bottone al-bottone--tenue al-bottone--icona"
                      to={`/progetti?p=${f.project_id}`}
                      aria-label={t("window.objects.project", { nome: o.name ?? o.key })}
                      title={t("nav.projects")}
                    >
                      {"↗" /* glifo-ok: freccia della tavola */}
                    </Link>
                  )}
                </span>
              </span>
              {dati.length > 0 && (
                <span className="al-c-riepilogo__griglia-4 al-testo al-testo--piccolo">
                  {dati.map((x) => (
                    <Fragment key={x.l}>
                      <span className="al-testo al-testo--tenue">{x.l}</span>
                      <span className="al-comune__testo-34">{x.v}</span>
                    </Fragment>
                  ))}
                </span>
              )}
            </span>
          )
        })}
      </div>
    </Carta>
  )
}
