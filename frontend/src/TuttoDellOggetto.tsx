/**
 * La **finestra dell'oggetto** (tavola v76, `componenti/FinestraRiepilogo.dc.html` e
 * `componenti/Riepilogo.dc.html`, tipo `oggetto`): il riepilogo di una riga dell'Archivio sopra
 * la pagina, coi pezzi della notte. Formatta e basta: tutto da `GET /api/v1/objects/{key}`, una
 * produzione alla volta quando sono piu' d'una.
 */
import { useQuery } from "@tanstack/react-query"
import { useState } from "react"
import { Link } from "react-router"

import { api } from "./api/client"
import type { components } from "./api/schema"
import { Avviso } from "./componenti/Avviso"
import { Carta } from "./componenti/Carta"
import { gesto } from "./componenti/gesto"
import { Luna } from "./componenti/Luna"
import { Pillola } from "./componenti/Pillola"
import { Scheletro } from "./componenti/Scheletro"
import type { Formato } from "./componenti/Tema"
import { costellazione } from "./costellazioni"
import {
  dataLunga,
  decimali,
  estremi,
  giornoMeseAnno,
  maiuscola,
  nessunaDurata,
  numero,
  oreEMinuti,
  oreOSenzaDurata,
  t,
} from "./i18n"
import { MisureDeiFrame } from "./MisureDeiFrame"
import { MENTRE_LEGGE_MS } from "./api/rilettura"
import { type EsitoDelGruppo, type Misure, medianeInTesta } from "./MisureDati"
import { cielo, luna, segnoDi } from "./NottiDati"
import {
  CroceDegliStati,
  FiltriInTesta,
  FinestraRiepilogo,
  NumeriInTesta,
  inCatalogo,
  MISURE,
  RigaDiTesta,
  SCHELETRO,
  Setups,
} from "./RiepilogoComune"
import { ProgettoDelSetup } from "./ArchivioProgetto"
import { tipoDi } from "./RigaDellArchivio"
import { distanza, estensione } from "./TuttoDellaNotte"

// Answer of `GET /objects/{key}`: the Archive row, nights, sites, rigs, whether plannable.
type Dettaglio = components["schemas"]["ObjectDetail"]
// The object shot with one optics and one camera: one tab of the window.
type Produzione = components["schemas"]["ArchiveProduction"]
// Which part of the object the window asks for: a production, or a mosaic's panel.
type Domanda = { production?: string; panel?: number }

/** Una linguetta in testa: una produzione, o in un mosaico il tutto e i suoi pannelli. */
type Linguetta = { chiave: string; domanda: Domanda; titolo: string; sotto: string }

// Thrown on a 404 for the object: not retried, the window says the object is gone.
class NonTrovato extends Error {}

// fetches an object's detail for one production from the API; a missing object throws NonTrovato
async function dettaglio(key: string, query: Domanda): Promise<Dettaglio> {
  const { data, error, response } = await api.GET("/api/v1/objects/{key}", {
    params: { path: { key }, query },
  })
  if (response.status === 404) throw new NonTrovato()
  if (error) throw new Error(t("state.unreachable"))
  return data
}

// fetches an object's frame measures for one production from the API
async function misure(key: string, query: Domanda) {
  const { data, error } = await api.GET("/api/v1/objects/{key}/measures", {
    params: { path: { key }, query },
  })
  if (error) throw new Error(t("state.unreachable"))
  return data
}

/** La produzione come la chiede la rotta: `ottica:camera`, `none` per uno strumento che non si sa. */
function chiaveDi(p: Produzione): string {
  return `${p.optics_id ?? "none"}:${p.camera_id ?? "none"}`
}

/** Le linguette della riga intera: i pannelli di un mosaico (tavola 116), o le produzioni se
 *  piu' d'una; null: nessuna. */
function lingueDi(r: Dettaglio["row"]): Linguetta[] | null {
  if (r.panels && r.panel_list.length) {
    const tutto = {
      chiave: "",
      domanda: {},
      titolo: t("object.mosaic.all"),
      sotto: t("unit.panels", { n: numero(r.panel_list.length) }),
    }
    return [
      tutto,
      ...r.panel_list.map((p, i) => ({
        chiave: `p${p.id}`,
        domanda: { panel: p.id },
        titolo: t("object.panel", { n: numero(i + 1) }),
        sotto: p.object ?? t("object.panel.none"),
      })),
    ]
  }
  if (r.productions.length < 2) return null
  return r.productions.map((p) => ({
    chiave: chiaveDi(p),
    domanda: { production: chiaveDi(p) },
    // v77: the tab says optics and camera, the hours below
    titolo: t("object.production.title", {
      ottica: p.optics ?? t("gear.rig.noOptics"),
      camera: p.camera ?? t("gear.rig.noCamera"),
    }),
    sotto: !nessunaDurata(p.integration_s, p.untimed)
      ? oreEMinuti(p.integration_s)
      : t("unit.frames", { n: numero(p.frames) }),
  }))
}

/** Sotto il nome di un mosaico, col pannello scelto: quale, e il suo oggetto (tavola 141).
 *  La riga e' gia' ristretta: la sua panel_list porta il solo pannello scelto. */
function nomeDelPannello(r: Dettaglio["row"], i: number): string {
  const oggetto = r.panel_list[0]?.object
  return oggetto
    ? t("object.panel.of", { n: numero(i), oggetto })
    : t("object.panel.empty", { n: numero(i) })
}

// object summary window: head, setups and projects, sky facts, frame measures, its nights
export function TuttoDellOggetto({
  chiave,
  nome,
  formato,
  onChiudi,
  onPrima,
  onDopo,
  progetti = false,
}: {
  chiave: string
  nome: string
  formato: Formato
  onChiudi: () => void
  onPrima?: (() => void) | undefined
  onDopo?: (() => void) | undefined
  /** Il piede del progetto in fondo ai setup: solo dall'Archivio (tavola v83, Riepilogo 177-182). */
  progetti?: boolean
}) {
  const [scelta, setScelta] = useState(0)
  const intera = useQuery({
    queryKey: ["objects", "detail", chiave, ""],
    queryFn: () => dettaglio(chiave, {}),
    retry: (n, e) => !(e instanceof NonTrovato) && n < 2,
  })
  // Le linguette vengono dalla riga intera: una ristretta ne avrebbe una sola.
  const lingue = intera.data ? lingueDi(intera.data.row) : null
  const indice = lingue ? Math.min(scelta, lingue.length - 1) : 0
  const scelta1 = lingue?.[indice]
  const quale = scelta1?.chiave ?? ""
  const una = useQuery({
    queryKey: ["objects", "detail", chiave, quale],
    queryFn: () => dettaglio(chiave, scelta1?.domanda ?? {}),
    enabled: quale !== "",
  })
  const dati = quale !== "" ? una : intera
  // Aspetta l'intera: con piu' produzioni le misure sono di una sola, mai di tutte insieme.
  const mis = useQuery({
    queryKey: ["objects", "measures", chiave, quale],
    queryFn: () => misure(chiave, scelta1?.domanda ?? {}),
    enabled: !!intera.data,
    refetchInterval: (q) => ((q.state.data?.pending ?? 0) > 0 ? MENTRE_LEGGE_MS : false),
  })
  const mosaico = !!intera.data?.row.panels
  const L = MISURE[formato]

  let pronto = false
  let corpo
  if (intera.isPending || (dati.isPending && !dati.data)) {
    corpo = (
      <Scheletro
        formato={formato}
        carte={SCHELETRO}
        griglia="minmax(0,1fr)"
        gap={L.gap}
        testo={t("state.loading")}
      />
    )
  } else if (intera.error instanceof NonTrovato) {
    corpo = (
      <Avviso
        tipo="pagina"
        formato={formato}
        segno="?"
        titolo={t("object.gone")}
        testo={t("object.gone.text")}
      />
    )
  } else if (dati.isError || !dati.data) {
    corpo = (
      <Avviso
        tipo="pagina"
        formato={formato}
        segno="!"
        titolo={t("state.unreachable")}
        testo={t("window.failed.text")}
        azione={t("action.retry")}
        onAzione={() => void dati.refetch()}
      />
    )
  } else {
    pronto = true
    const d = dati.data
    corpo = (
      <div className="al-c-riepilogo__centro-1">
        <Testa
          d={d}
          misure={mis.data}
          formato={formato}
          lingue={lingue}
          scelta={indice}
          mosaico={mosaico}
          onScegli={setScelta}
          onChiudi={onChiudi}
          onPrima={onPrima}
          onDopo={onDopo}
        />
        <Setups
          setups={d.rigs}
          formato={formato}
          piede={
            progetti
              ? (s) => (
                  <ProgettoDelSetup
                    setup={s}
                    nome={d.row.name ?? d.row.key}
                    nomeSetup={s.title}
                    slug={d.row.slug}
                    pianificabile={d.plannable}
                  />
                )
              : undefined
          }
        />
        <InCielo f={d.facts} formato={formato} />
        <div className="al-c-riepilogo__blocco-4">
          {mis.data && (
            <MisureDeiFrame
              key={`${chiave}|${quale}`}
              misure={mis.data}
              formato={formato}
              tipo="oggetto"
              esiti={esitiDelleNotti(d)}
            />
          )}
          {mis.isError && !mis.data && (
            <Avviso
              formato={formato}
              segno="!"
              titolo={t("state.unreachable")}
              azione={t("action.retry")}
              onAzione={() => void mis.refetch()}
            />
          )}
        </div>
        <div className="al-c-riepilogo__colonna-12">
          <LeNotti d={d} formato={formato} />
        </div>
      </div>
    )
  }

  return (
    <FinestraRiepilogo aria={t("object.window", { nome })} formato={formato} onChiudi={onChiudi}>
      {!pronto && <CroceDegliStati onChiudi={onChiudi} />}
      {corpo}
    </FinestraRiepilogo>
  )
}

/** L'esito di ogni notte, lo stesso di *Le notti*, accanto alla sua riga in *Le notti a confronto*. */
function esitiDelleNotti(d: Dettaglio): Map<string, EsitoDelGruppo> {
  return new Map(
    d.nights.map(({ night: n }) => {
      const c = cielo(n)
      return [
        String(n.id),
        { esito: c.esito === -1 ? "mancante" : c.esito, testo: c.pillola, segno: segnoDi(c.esito) },
      ]
    }),
  )
}

// the object's shooting period: first to last night, how many nights, and sites if several
function periodo(d: Dettaglio): string {
  if (!d.first_night || !d.last_night) return ""
  // Due siti la stessa notte sono due notti con la stessa data.
  const n = d.nights.length
  const notti =
    d.first_night !== d.last_night
      ? t("object.period", { ...estremi(d.first_night, d.last_night), n })
      : n > 1
        ? t("object.period.day", { data: giornoMeseAnno(d.first_night), n })
        : t("object.period.one", { data: giornoMeseAnno(d.first_night) })
  return d.sites.length > 1
    ? t("object.period.sites", { periodo: notti, n: d.sites.length })
    : notti
}

// object summary head card: name, production tabs, period, hours or frames, filters, numbers
function Testa({
  d,
  misure: m,
  formato,
  lingue,
  scelta,
  mosaico,
  onScegli,
  onChiudi,
  onPrima,
  onDopo,
}: {
  d: Dettaglio
  misure: Misure | undefined
  formato: Formato
  lingue: Linguetta[] | null
  scelta: number
  mosaico: boolean
  onScegli: (i: number) => void
  onChiudi: () => void
  onPrima?: (() => void) | undefined
  onDopo?: (() => void) | undefined
}) {
  const r = d.row
  const conOre = !nessunaDurata(r.integration_s, r.untimed)
  const frame = t("unit.frames", { n: numero(r.frames) })
  const grande = conOre ? oreEMinuti(r.integration_s) : frame
  const sotto = !conOre
    ? t("state.untimed")
    : r.untimed > 0
      ? t("unit.untimed.after", { testo: frame, n: numero(r.untimed) })
      : frame
  const nome =
    mosaico && scelta > 0
      ? nomeDelPannello(r, scelta)
      : (d.facts.common_name ?? (inCatalogo(d.facts) ? "" : t("object.outside")))
  const gruppo = t(mosaico ? "object.mosaic" : "object.productions")
  const filtri = r.filters.length ? (
    <FiltriInTesta filtri={r.filters} />
  ) : (
    <span className="al-c-riepilogo__testo-3">{t("archive.unknown.filters")}</span>
  )
  return (
    <Carta formato={formato} etichetta={t("window.summary")} colonne={7} ritardo={0} gap={16}>
      <RigaDiTesta
        siti={d.sites}
        prima="object.prev"
        dopo="object.next"
        onChiudi={onChiudi}
        onPrima={onPrima}
        onDopo={onDopo}
      />
      <div className="al-c-riepilogo__colonna-1">
        <span className="al-c-riepilogo__testo-1">{t("object.above")}</span>
        <span className="al-c-riepilogo__riga-5">
          <b className="al-c-riepilogo__testo-2">{r.name ?? r.key}</b>
          {nome && <span className="al-c-riepilogo__testo-3 al-c-riepilogo__nome">{nome}</span>}
        </span>
        <span className="al-c-riepilogo__testo-4">{periodo(d)}</span>
      </div>
      {lingue && (
        <div className="al-c-riepilogo__riga-6" role="tablist" aria-label={gruppo}>
          <span className="al-c-riepilogo__blocco-2">{gruppo}</span>
          {lingue.map((p, i) => {
            const sel = i === scelta
            return (
              <a
                key={p.chiave || "tutto"}
                className="al-c-riepilogo__colonna-2"
                href="#"
                role="tab"
                aria-selected={sel ? "true" : "false"}
                onClick={gesto(() => onScegli(i))}
                style={{
                  background: "transparent",
                  color: sel ? "var(--testo)" : "var(--tenue)",
                  boxShadow: sel ? "inset 0 -2px 0 var(--accento)" : "inset 0 -1px 0 var(--linea)",
                  borderRadius: 0,
                }}
              >
                <b className="al-c-riepilogo__testo-5">{p.titolo}</b>
                <span className="al-c-riepilogo__testo-6" style={{ color: "var(--tenue)" }}>
                  {p.sotto}
                </span>
              </a>
            )
          })}
        </div>
      )}
      <NumeriInTesta
        formato={formato}
        grande={grande}
        sotto={sotto}
        conOre={conOre}
        kpi={medianeInTesta(m)}
        filtri={filtri}
      />
    </Carta>
  )
}

// Interi come la tavola; sotto i 10 primi un decimale, o una nebulosa planetaria direbbe zero.
function primi(x: number): string {
  return decimali(x, x < 10 ? 1 : 0)
}

// an object's apparent size against the Full Moon: more than n, like, or less
function lune(m: NonNullable<Dettaglio["facts"]["moon"]>): string {
  if (m.compare === "more")
    return m.moons === 1
      ? t("object.moon.more.one")
      : t("object.moon.more", { n: numero(m.moons ?? 0) })
  return t(m.compare === "like" ? "object.moon.like" : "object.moon.less")
}

// "In the sky" card: type, constellation, distance and size of the object, or why unknown
function InCielo({ f, formato }: { f: Dettaglio["facts"]; formato: Formato }) {
  const tipo = tipoDi(f)
  const tessere = !inCatalogo(f)
    ? [
        { l: t("window.fact.type"), v: t("archive.unknown.type"), s: t("object.type.none.sub") },
        { l: t("window.fact.constellation"), v: t("archive.unknown.constellation"), s: "" },
      ]
    : [
        { l: t("window.fact.type"), v: tipo ? maiuscola(t(tipo)) : "\u2014", s: "" },
        {
          l: t("window.fact.constellation"),
          v: f.constellation ? costellazione(f.constellation) : "\u2014",
          s: "",
        },
        {
          l: t("window.fact.distance"),
          v: distanza(f),
          s: f.distance_pc != null ? t("object.parsec", { n: numero(f.distance_pc) }) : "",
        },
        {
          l: t("window.fact.extent"),
          v: estensione(f),
          s:
            f.size_arcmin != null && f.moon
              ? t("object.size", { n: primi(f.size_arcmin), luna: lune(f.moon) })
              : "",
        },
      ]
  return (
    <Carta formato={formato} etichetta={t("object.sky")} colonne={12} ritardo={60} gap={14}>
      <span className="al-c-riepilogo__riga-10">
        <span className="al-c-riepilogo__testo-14">{t("object.sky")}</span>
        <span className="al-c-riepilogo__testo-8">{t("window.objects.sub")}</span>
      </span>
      <div className="al-c-riepilogo__griglia-2">
        {tessere.map((x) => (
          <span key={x.l} className="al-c-riepilogo__colonna-9">
            <span className="al-c-riepilogo__testo-12">{x.l}</span>
            <span
              className="al-c-riepilogo__testo-15"
              style={{ fontSize: formato === "telefono" ? "18px" : "24px" }}
            >
              {x.v}
            </span>
            <span className="al-c-riepilogo__testo-16">{x.s}</span>
          </span>
        ))}
      </div>
    </Carta>
  )
}

// the object's nights card: each night with its sky outcome, frames and hours
function LeNotti({ d, formato }: { d: Dettaglio; formato: Formato }) {
  return (
    <Carta formato={formato} etichetta={t("object.nights")} colonne={12} ritardo={300} gap={4}>
      <span className="al-c-riepilogo__riga-12">
        <span className="al-c-riepilogo__testo-14">{t("object.nights")}</span>
        <span className="al-c-riepilogo__testo-8">
          {t("object.nights.sub", { nome: d.row.name ?? d.row.key })}
        </span>
      </span>
      {d.nights.map(({ night: n, frames, integration_s, untimed }) => {
        const c = cielo(n)
        const l = luna(n)
        const data = dataLunga(n.night_date)
        return (
          <Link
            key={n.id}
            className="al-c-riepilogo__centro-2"
            to={`/notti?notte=${n.id}`}
            aria-label={t("object.night.open", { data })}
          >
            <span className="al-c-riepilogo__colonna-13">
              <b className="al-c-riepilogo__testo-20">{data}</b>
              <span className="al-c-riepilogo__testo-8">{n.site}</span>
            </span>
            <span className="al-c-riepilogo__testo-21">
              {oreOSenzaDurata(integration_s, untimed)}
            </span>
            <span className="al-c-riepilogo__testo-22 al-c-riepilogo__solo-desk">
              {t("unit.frames", { n: numero(frames) })}
            </span>
            <span className="al-c-riepilogo__blocco-5 al-c-riepilogo__solo-desk">
              {l && (
                <>
                  <Luna percento={l.pct} lato={l.lato} misura={20} />
                  {`${numero(l.pct)}%`}
                </>
              )}
            </span>
            <span className="al-c-riepilogo__colonna-14">
              <Pillola
                esito={c.esito === -1 ? "mancante" : c.esito}
                testo={c.pillola}
                segno={segnoDi(c.esito)}
                dimensione="minima"
              />
              <span className="al-c-riepilogo__testo-23 al-c-riepilogo__solo-desk">{c.corto}</span>
            </span>
            <span className="al-c-riepilogo__blocco-6" aria-hidden="true">
              {"\u2197"}
            </span>
          </Link>
        )
      })}
    </Carta>
  )
}
