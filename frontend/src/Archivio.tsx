import { keepPreviousData, useInfiniteQuery } from "@tanstack/react-query"
import { type ReactNode, useCallback, useEffect, useRef, useState } from "react"
import { Link, useNavigate, useSearchParams } from "react-router"

import {
  CRITERI,
  type ChiaveCriterio,
  type Criterio,
  type Elenco,
  ORDINI,
  type Ordine,
  mostra,
  nomeCriterio,
  nomeVoce,
  parolaOrdine,
  sintesi,
  testa,
} from "./ArchivioDati"
import { CarteArchivio, ElencoArchivio } from "./ArchivioRighe"
import { Avviso, NonDisponibile } from "./componenti/Avviso"
import { Carta } from "./componenti/Carta"
import { Filtri, type GruppoFiltri } from "./componenti/Filtri"
import { useFormato } from "./componenti/formato"
import { gesto } from "./componenti/gesto"
import { Pagina } from "./componenti/Pagina"
import { PillolaScelta } from "./componenti/PillolaScelta"
import { type CartaScheletro, Scheletro } from "./componenti/Scheletro"
import { Tema } from "./componenti/Tema"
import { paginaDopo } from "./Elenco"
import { tintaDi } from "./MisureDati"
import { TuttoDellOggetto } from "./TuttoDellOggetto"
import { api } from "./api/client"
import { ATTESA_DELLA_PAROLA_MS } from "./api/rilettura"
import { numero, t } from "./i18n"
import { PER_VOLTA } from "./dati"

// The archive's two views: cards or list.
const VISTE = ["carte", "elenco"] as const
// The view shown, kept in the address: cards or list.
type Vista = (typeof VISTE)[number]
// The sprite icons of the two views (board `visS`).
const ICONA: Record<Vista, string> = { carte: "griglia", elenco: "elenco" }

// Lo scheletro della tavola (`SK`): la testa, poi le carte.
const scheletro = (tel: boolean): CartaScheletro[] => [
  {
    col: "1 / -1",
    h: "150px",
    pad: "24px",
    gap: "14px",
    blocchi: [t("state.loading"), { flex: "1", w: "40%" }],
  },
  ...Array.from({ length: tel ? 4 : 10 }, () => ({
    h: tel ? "300px" : "320px",
    pad: "12px",
    blocchi: [{ h: "100%", r: "20px" }],
  })),
]

// Le forme che la rotta accetta; un valore storto nell'indirizzo non stringe.
const CHIAVE = /^.{1,200}$/s
// A numeric id, the only form the criteria chosen by id accept.
const ID = /^\d+$/
// Archive criteria whose address values are ids: site, optics, camera.
const PER_ID: ReadonlySet<ChiaveCriterio> = new Set(["site", "optics", "camera"])

// The values chosen for each archive criterion, read from the address.
type Scelte = Record<ChiaveCriterio, string[]>

// The archive criteria chosen in the address; ids must be numeric, empty values dropped.
function scelteDa(indirizzo: URLSearchParams): Scelte {
  return Object.fromEntries(
    CRITERI.map((k) => [
      k,
      indirizzo.getAll(k).filter((v) => (PER_ID.has(k) ? ID.test(v) : v !== "")),
    ]),
  ) as Scelte
}

// One page of the archive from /api/v1/archive for the given filters and search.
async function chiedi(query: Record<string, unknown>): Promise<Elenco> {
  const { data, error } = await api.GET("/api/v1/archive", { params: { query } })
  if (error) throw new Error(t("archive.failed"))
  return data
}

/**
 * L'**Archivio** (tavola v139, `docs/domini/archivio.md`): cosa hai ripreso, a carte o in elenco,
 * con la testa di tutto l'archivio, la ricerca e i nove criteri. Qui non si calcola: righe,
 * conte di ogni voce, ordine, totali e frame senza oggetto arrivano dal backend. Cio' che stai
 * guardando sta nell'indirizzo: un archivio ristretto si manda a qualcuno, e il tasto indietro
 * torna alla scelta di prima.
 */
export function Archivio() {
  const formato = useFormato()
  const tel = formato === "telefono"
  const vai = useNavigate()
  const [indirizzo, cambiaIndirizzo] = useSearchParams()
  const [aperta, setAperta] = useState<string | null>(null)
  const [criteriAperti, setCriteriAperti] = useState(false)

  const vista: Vista = indirizzo.get("vista") === "elenco" ? "elenco" : "carte"
  const scritto = indirizzo.get("sort")
  const ordine: Ordine = ORDINI.includes(scritto as Ordine) ? (scritto as Ordine) : "name"
  const q = indirizzo.get("q") ?? ""
  const chiaveScritta = indirizzo.get("key")
  const chiave = chiaveScritta !== null && CHIAVE.test(chiaveScritta) ? chiaveScritta : ""
  const scelte = scelteDa(indirizzo)
  const attivi = (q.trim() ? 1 : 0) + CRITERI.reduce((a, k) => a + scelte[k].length, 0)

  // Una scelta lascia la sua traccia; scrivere sostituisce, o il tasto indietro disfarebbe lettere.
  const cambia = useCallback(
    (fai: (p: URLSearchParams) => void, sostituisci = false) => {
      const dopo = new URLSearchParams(indirizzo)
      fai(dopo)
      if (dopo.toString() !== indirizzo.toString()) cambiaIndirizzo(dopo, { replace: sostituisci })
    },
    [indirizzo, cambiaIndirizzo],
  )
  const [scrive, setScrive] = useState(q)
  const ultimo = useRef(q)
  useEffect(() => {
    if (q !== ultimo.current) setScrive(q)
    ultimo.current = q
  }, [q])
  useEffect(() => {
    if (scrive === q) return
    const via = setTimeout(
      () => cambia((p) => (scrive.trim() ? p.set("q", scrive) : p.delete("q")), true),
      ATTESA_DELLA_PAROLA_MS,
    )
    return () => clearTimeout(via)
  }, [scrive, q, cambia])

  const query = {
    sort: ordine,
    ...(chiave ? { key: chiave } : q.trim() ? { q: q.trim() } : {}),
    ...Object.fromEntries(CRITERI.filter((k) => scelte[k].length).map((k) => [k, scelte[k]])),
  }
  const elenco = useInfiniteQuery({
    queryKey: ["archive", query],
    initialPageParam: 0,
    queryFn: ({ pageParam }) => chiedi({ limit: PER_VOLTA, offset: pageParam, ...query }),
    getNextPageParam: paginaDopo,
    // le righe di prima restano mentre arrivano le nuove: il campo non si smonta a meta' parola
    placeholderData: keepPreviousData,
  })
  // Dalla prima risposta in poi la testa e i criteri restano in mano: se la rete cade dopo una
  // scelta, il modo di toglierla resta a schermo (archivio.md).
  const visto = useRef<Elenco | undefined>(undefined)
  if (elenco.data?.pages[0]) visto.current = elenco.data.pages[0]
  const prima = elenco.data?.pages[0] ?? visto.current
  const caduto = elenco.isError && prima !== undefined
  const righe = elenco.data?.pages.flatMap((p) => p.items) ?? []

  const qui = aperta === null ? -1 : righe.findIndex((r) => r.key === aperta)
  const vicina = (d: number) => {
    const r = qui < 0 ? undefined : righe[qui + d]
    return r ? () => setAperta(r.key) : undefined
  }
  const finestra = aperta !== null && (
    <TuttoDellOggetto
      key={aperta}
      chiave={aperta}
      nome={righe[qui]?.name ?? aperta}
      formato={formato}
      onChiudi={() => setAperta(null)}
      onPrima={vicina(-1)}
      onDopo={vicina(1)}
      progetti
    />
  )

  let corpo: ReactNode
  if (elenco.isPending && !prima) {
    corpo = (
      <Scheletro
        formato={formato}
        carte={scheletro(tel)}
        testo={t("state.loading")}
        griglia={tel ? "repeat(2,minmax(0,1fr))" : "repeat(5,minmax(0,1fr))"}
        gap={tel ? "10px" : "16px"}
      />
    )
  } else if (!prima) {
    corpo = (
      <NonDisponibile
        formato={formato}
        titolo={t("archive.failed")}
        riprova={() => void elenco.refetch()}
      />
    )
  } else if (prima.whole.rows === 0 && !prima.unresolved) {
    corpo = (
      <Avviso
        tipo="pagina"
        formato={formato}
        segno="?"
        titolo={t("archive.empty")}
        testo={t("archive.empty.why")}
        azione={t("action.addFolders")}
        onAzione={() => void vai("/impostazioni/cartelle")}
      />
    )
  } else {
    const togli = () => {
      setScrive("")
      cambia((p) => {
        for (const k of [...CRITERI, "q"]) p.delete(k)
      })
    }
    const gruppi: GruppoFiltri[] = prima.criteria.map((c: Criterio) => ({
      l: nomeCriterio(c.key),
      opz: c.options.map((o) => ({
        l: nomeVoce(c.key, o),
        c: numero(o.rows),
        sel: o.chosen,
        no: o.rows === 0 && !o.chosen,
        ...(c.key === "filter" ? { tinta: tintaDi(o.passband ?? undefined) } : {}),
        on: () =>
          cambia((p) => {
            const ora = p.getAll(c.key)
            p.delete(c.key)
            const dopo = ora.includes(o.value)
              ? ora.filter((v) => v !== o.value)
              : [...ora, o.value]
            for (const v of dopo) p.append(c.key, v)
          }),
      })),
    }))
    const intero = testa(prima.whole)
    // la carta dei frame senza oggetto sta in testa anche coi criteri (tavola 172), non sulla riga
    // aperta dalla Ricerca; l'avviso di nessun oggetto guarda le righe sole
    const fuori = prima.unresolved && !chiave ? prima.unresolved : null
    const nessuno = righe.length === 0
    const ordineVista = (
      <OrdineEVista
        ordine={ordine}
        vista={vista}
        onOrdine={(o) => cambia((p) => (o === "name" ? p.delete("sort") : p.set("sort", o)))}
        onVista={(v) => cambia((p) => (v === "carte" ? p.delete("vista") : p.set("vista", v)))}
      />
    )
    corpo = (
      <div className="al-colonna al-arch__pagina">
        <Carta
          formato={formato}
          etichetta={t("archive.head")}
          colonne={12}
          ritardo={0}
          padding={tel ? "var(--s-6)" : "var(--s-7)"}
          gap="var(--s-5)"
        >
          <div className="al-colonna al-spazio-5">
            <div className="al-riga al-riga--in-basso al-a-capo al-tra al-spazio-5">
              <span className="al-riga al-riga--in-basso al-a-capo al-spazio-4">
                <span className="al-testo al-testo--numero-enorme">{intero.n}</span>
                <span className="al-arch__colonna-4">
                  <span className="al-testo al-testo--medio">{intero.parola}</span>
                  <span className="al-testo al-testo--piccolo al-testo--tenue">{intero.sotto}</span>
                </span>
              </span>
              <span className="al-riga al-a-capo al-spazio-3">{ordineVista}</span>
            </div>
          </div>
          {chiave ? (
            // sulle righe di prima direbbe ristretto a un oggetto non chiesto: si aspetta la risposta
            !elenco.isPlaceholderData && (
              <div className="al-arch__riga-6 al-separato">
                <Link to="/archivio" className="al-bottone al-bottone--tenue al-bottone--rovescio">
                  {t("archive.all")}
                </Link>
                <span className="al-testo al-testo--piccolo al-testo--tenue">
                  {t("archive.only", { nome: righe[0]?.name ?? chiave })}
                </span>
              </div>
            )
          ) : (
            <div className="al-arch__riga-6 al-separato">
              <input
                value={scrive}
                onChange={(e) => setScrive(e.target.value)}
                aria-label={t("archive.search")}
                placeholder={t("archive.search.placeholder")}
                className="al-campo al-campo--tondo al-arch__blocco-5"
                aria-busy={elenco.isPlaceholderData ? "true" : "false"}
              />
              <Filtri
                parte="bottone"
                attivi={attivi}
                aperto={criteriAperti}
                onApri={() => setCriteriAperti(!criteriAperti)}
                formato={formato}
              />
              {!tel && <Filtri parte="togli" attivi={attivi} onTogli={togli} formato="desktop" />}
              <span
                className="al-a-destra al-testo al-testo--piccolo al-testo--tenue"
                aria-live="polite"
              >
                {sintesi(prima, righe.length, attivi, ordine)}
              </span>
            </div>
          )}
          {criteriAperti && !chiave && (
            <Filtri
              gruppi={gruppi}
              colonne={5}
              attivi={attivi}
              onTogli={togli}
              mostra={mostra(prima.total)}
              onMostra={() => setCriteriAperti(false)}
              formato={formato}
            />
          )}
        </Carta>

        {prima.unresolved?.solver_missing && (
          <Avviso
            tipo="riga"
            formato={formato}
            segno="!"
            titolo={t("archive.solver.missing", { n: numero(prima.unresolved.frames) })}
            azione={t("action.openSettings")}
            onAzione={() => void vai("/impostazioni/astap")}
          />
        )}

        {caduto && (
          <Avviso
            tipo="riga"
            formato={formato}
            segno="!"
            titolo={t("archive.failed")}
            azione={t("action.retry")}
            onAzione={() => void elenco.refetch()}
          />
        )}

        {nessuno && !caduto && (
          <div className="al-foglio__carta--larga">
            <Avviso
              tipo="blocco"
              formato={formato}
              segno="?"
              titolo={chiave ? t("object.gone") : t("archive.nothing")}
              testo={chiave ? t("archive.gone.why") : t("archive.nothing.why")}
            />
          </div>
        )}

        {(!nessuno || fuori) &&
          (vista === "carte" ? (
            <CarteArchivio righe={righe} fuori={fuori} formato={formato} onApri={setAperta} />
          ) : (
            <ElencoArchivio righe={righe} fuori={fuori} formato={formato} onApri={setAperta} />
          ))}

        {elenco.hasNextPage && (
          <div className="al-arch__riga-9">
            <a
              href="#"
              onClick={gesto(() => void elenco.fetchNextPage())}
              className="al-bottone al-bottone--tenue al-bottone--rovescio al-bottone--blocco al-bottone--a-sinistra"
              aria-busy={elenco.isFetchingNextPage ? "true" : "false"}
            >
              {t("archive.more", { n: numero(Math.min(PER_VOLTA, prima.total - righe.length)) })}
            </a>
            <span className="al-testo al-testo--piccolo al-testo--tenue">
              {t("unit.ofTotal", { n: numero(righe.length), tot: numero(prima.total) })}
            </span>
          </div>
        )}
      </div>
    )
  }

  return (
    <>
      {finestra}
      <Pagina formato={formato}>
        <Tema foglio="nuovo">{corpo}</Tema>
      </Pagina>
    </>
  )
}

/** Ordine in tendina e vista a due icone (tavola v139, `ordT` e `visS`), desktop e telefono. */
function OrdineEVista({
  ordine,
  vista,
  onOrdine,
  onVista,
}: {
  ordine: Ordine
  vista: Vista
  onOrdine: (o: Ordine) => void
  onVista: (v: Vista) => void
}) {
  return (
    <div role="group" aria-label={t("archive.order.view")} className="al-riga al-spazio-3 al-fisso">
      <select
        value={ordine}
        onChange={(e) => onOrdine(e.target.value as Ordine)}
        aria-label={t("archive.order")}
        className="al-tendina al-tendina--tondo al-arch__ordine"
      >
        {ORDINI.map((o) => (
          <option key={o} value={o}>
            {parolaOrdine(o)}
          </option>
        ))}
      </select>
      <PillolaScelta
        forma="segmentato"
        ruolo="radio"
        etichetta={t("archive.view")}
        opzioni={VISTE.map((v) => ({
          l: t(v === "carte" ? "archive.view.cards" : "archive.view.list"),
          icona: ICONA[v],
          sel: vista === v,
          on: () => onVista(v),
        }))}
      />
    </div>
  )
}
