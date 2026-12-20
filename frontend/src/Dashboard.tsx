import { useQuery } from "@tanstack/react-query"
import { type CSSProperties } from "react"
import { useNavigate } from "react-router"
import { Link } from "react-router"

import { AnnoDellaDashboard } from "./Anno"
import { api } from "./api/client"
import { useProgetti } from "./api/progetti"
import { useRevisione } from "./api/revisione"
import { Avviso, NonDisponibile } from "./componenti/Avviso"
import { Carta } from "./componenti/Carta"
import { useFormato } from "./componenti/formato"
import { Pagina } from "./componenti/Pagina"
import { Pillola } from "./componenti/Pillola"
import { type CartaScheletro, Scheletro } from "./componenti/Scheletro"
import { Tema } from "./componenti/Tema"
import { DashboardLuna } from "./DashboardLuna"
import { DashboardLunaTelefono } from "./DashboardLunaTelefono"
import { MeteoDellaNotte, ProssimeNotti } from "./DashboardMeteo"
import { DashboardNotte } from "./DashboardNotte"
import { DashboardNotteTelefono } from "./DashboardNotteTelefono"
import {
  ColonnaTelefono,
  DaRiprendereTelefono,
  type Passo,
  MeteoTelefono,
  PerCominciareTelefono,
  ProgettiTelefono,
  ProssimeTelefono,
  type Riga,
  SCHELETRO_TEL,
} from "./DashboardTelefono"
import { CartaPrimaLettura } from "./CartaPrimaLettura"
import { DashboardProgetti } from "./DashboardProgetti"
import { mesiBrevi, mesiIniziali, numero, oreEMinuti, t, annoIso } from "./i18n"
import { usePrevisione } from "./api/previsione"
import { MENTRE_LEGGE_MS } from "./api/rilettura"
import { useStato } from "./Scansiona"
import { useStanotte } from "./Stanotte"

/**
 * The **Dashboard** on board v139: tonight's big card (Night and Solar System), the Moon with its
 * calendar, the night's weather in six cards, the running projects, the next three nights, what
 * is left to answer, and the year with its filters. The phone keeps board v76
 * (`DashboardTelefono`) until step 48.
 * Nothing is computed here: the numbers arrive written by `/tonight`, `/weather`, `/projects` and
 * the archive.
 *
 * - **Out until their step**: the chart's Progetti view, the Sun and Kp (46.10-46.12).
 */

// the skeleton's cards at the real ones' sizes (board v139, `SK.desk`)
const SCHELETRO_DESK: CartaScheletro[] = [
  {
    col: "span 7",
    h: "var(--z-606)",
    blocchi: [
      { riga: [{ h: "var(--z-36)", w: "var(--z-300)" }, t("state.loading")], tra: true },
      { h: "var(--s-5)", w: "var(--z-180)" },
      { h: "var(--s-9)", w: "var(--z-260)" },
      { h: "var(--s-5)", w: "62%" },
      { flex: "1", w: "100%" },
      { h: "var(--s-6)", w: "48%" },
    ],
  },
  {
    col: "span 5",
    h: "var(--z-606)",
    blocchi: [
      { h: "var(--z-36)", w: "var(--z-150)" },
      {
        riga: [
          { h: "var(--z-76)", w: "var(--z-76)", r: "50%", flex: "none" },
          {
            figli: [
              { h: "var(--z-14)", w: "40%" },
              { h: "var(--z-22)", w: "65%" },
              { h: "var(--z-14)", w: "55%" },
            ],
            gap: "var(--s-3)",
            flex: "1",
          },
        ],
        gap: "var(--s-5)",
      },
      { h: "var(--s-6)", w: "100%" },
      { flex: "1", w: "100%" },
    ],
  },
  {
    col: "span 12",
    h: "var(--z-348)",
    blocchi: [
      { h: "var(--s-6)", w: "var(--z-220)" },
      {
        griglia: "repeat(6,minmax(0,1fr))",
        gap: "var(--s-4)",
        flex: "1",
        figli: [1, 2, 3, 4, 5, 6].map(() => ({ h: "100%" })),
      },
    ],
  },
  {
    col: "span 8",
    h: "var(--z-742)",
    blocchi: [
      { h: "var(--s-6)", w: "var(--z-200)" },
      {
        colonna: [1, 2, 3, 4, 5].map(() => ({ h: "var(--z-56)", w: "100%" })),
        attorno: true,
        flex: "1",
      },
    ],
  },
  {
    col: "span 4",
    h: "var(--z-742)",
    blocchi: [
      { h: "var(--s-6)", w: "var(--z-190)" },
      { colonna: [{ flex: "1" }, { flex: "1" }, { flex: "1" }], gap: "var(--s-4)", flex: "1" },
    ],
  },
  {
    col: "span 8",
    h: "var(--z-308)",
    blocchi: [
      { h: "var(--s-6)", w: "var(--z-200)" },
      { flex: "1", w: "100%" },
    ],
  },
  {
    col: "span 4",
    h: "var(--z-308)",
    blocchi: [
      { h: "var(--s-6)", w: "var(--z-160)" },
      {
        riga: [
          { h: "var(--z-150)", w: "var(--z-150)", r: "50%", flex: "none" },
          {
            figli: [1, 2, 3, 4, 5].map(() => ({ h: "var(--z-14)", w: "100%" })),
            gap: "var(--s-3)",
            flex: "1",
          },
        ],
        gap: "var(--s-5)",
        flex: "1",
      },
    ],
  },
]

/** A step of Per cominciare (board v139 `passi`): the first ringed and current, the next plain. */
function PassoDelVia({ passo: p, n }: { passo: Passo; n: number }) {
  const primo = n === 1
  return (
    <li className="al-passi__passo al-dash__griglia-8" aria-current={primo ? "step" : undefined}>
      <span
        className={
          primo ? "al-segno al-segno--neutra al-segno--anello" : "al-segno al-segno--neutra"
        }
        aria-hidden="true"
      >
        {numero(n)}
      </span>
      <span className="al-colonna al-spazio-2 al-riducibile">
        <b className="al-testo al-testo--forte">{p.titolo}</b>
        <span className="al-testo al-testo--testo al-testo--tenue">{p.testo}</span>
        {p.barra && (
          <span className="al-dash__colonna-14">
            <span
              className="al-barra al-barra--spessa"
              role="progressbar"
              aria-label={t("dashboard.scan.bar")}
              aria-valuenow={p.barra.pct}
              aria-valuemin={0}
              aria-valuemax={100}
            >
              <span
                className="al-barra__pieno"
                style={{ "--barra-parte": `${p.barra.pct}%` } as CSSProperties}
              />
            </span>
            <span className="al-riga al-riga--estesa al-a-capo al-spazio-2">
              {p.barra.righe.map((r) => (
                <Pillola key={r} esito="neutra" testo={r} />
              ))}
            </span>
          </span>
        )}
      </span>
      {p.azione && (
        <Link
          className={`al-bottone ${primo ? "al-bottone--pieno" : "al-bottone--contorno"}`}
          to={p.azione.a}
        >
          {p.azione.l}
        </Link>
      )}
    </li>
  )
}

/** "Per cominciare" (board v139): the numbered first steps still to do. */
function PerCominciare({ passi }: { passi: Passo[] }) {
  return (
    <Carta padding="s-6 s-7" gap="s-5">
      <span className="al-testo al-testo--titolo al-testo--forte">
        {t("dashboard.start.title")}
      </span>
      <ol className="al-passi">
        {passi.map((p, i) => (
          <PassoDelVia key={p.titolo} passo={p} n={i + 1} />
        ))}
      </ol>
    </Carta>
  )
}

/** The year before the first scan: twelve empty months (board v139 `monthsEmpty`). */
function AnnoVuoto({ anno }: { anno: string }) {
  const mesi = mesiBrevi()
  const iniziali = mesiIniziali()
  return (
    <Carta padding="s-6 s-7" gap="s-5" flex="1">
      <div className="al-comune__riga-27">
        <span className="al-testo al-testo--titolo al-testo--forte">
          {t("dashboard.year.empty.title", { anno })}
        </span>
        <span className="al-testo al-testo--piccolo al-testo--tenue">
          {t("dashboard.year.empty.sub")}
        </span>
      </div>
      <div className="al-dash__griglia-9" aria-hidden="true">
        {mesi.map((m) => (
          <span key={m} className="al-dash__pillola-8" />
        ))}
      </div>
      <div
        className="al-dash__griglia-10 al-testo al-testo--nota al-testo--tenue"
        aria-hidden="true"
      >
        {mesi.map((m, i) => (
          <span key={m}>
            <span className="al-dash__mese-lungo">{m}</span>
            <span className="al-dash__mese-corto">{iniziali[i]}</span>
          </span>
        ))}
      </div>
    </Carta>
  )
}

/** What is left half answered (board v139): the cases to confirm, the frames outside every night. */
function DaRiprendere({ righe, errore }: { righe: Riga[]; errore: string | null }) {
  return (
    <Carta colonne={12} ritardo={0} padding="s-6" gap="s-4" etichetta={t("dashboard.redo.title")}>
      <div className="al-riga al-riga--base al-a-capo al-tra al-spazio-4">
        <span className="al-testo al-testo--titolo al-testo--forte">
          {t("dashboard.redo.title")}
        </span>
        <span className="al-testo al-testo--piccolo al-testo--tenue">
          {t("dashboard.redo.sub")}
        </span>
      </div>
      {errore && <Avviso tipo="riga" segno="!" titolo={errore} />}
      {righe.map((r) => (
        <div key={r.titolo} className="al-dash__griglia-2 al-interno">
          <Pillola forma="segno" esito={r.segno === "!" ? "avviso" : "mancante"} segno={r.segno} />
          <span className="al-colonna al-spazio-1 al-riducibile">
            <b className="al-testo al-testo--testo al-testo--forte">{r.titolo}</b>
            {r.testo && (
              <span className="al-testo al-testo--piccolo al-testo--tenue">{r.testo}</span>
            )}
          </span>
          {r.vai ? (
            <Link
              className="al-bottone al-bottone--tenue al-bottone--icona"
              to={r.a}
              aria-label={r.azione}
              title={r.azione}
            >
              {"\u2197"}
            </Link>
          ) : (
            <Link className="al-bottone al-bottone--pieno" to={r.a}>
              {r.azione}
            </Link>
          )}
        </div>
      ))}
    </Carta>
  )
}

/** The archive in one line: the latest night and the totals. While the spine reads, it rereads. */
function useArchivio(leggendo: boolean) {
  return useQuery({
    queryKey: ["nights", "ultima"],
    refetchInterval: (q) => (leggendo || q.state.data?.still_reading ? MENTRE_LEGGE_MS : false),
    queryFn: async () => {
      const { data, error } = await api.GET("/api/v1/nights", { params: { query: { limit: 1 } } })
      if (error) throw new Error(t("nights.failed"))
      return data
    },
  })
}

/** The archive folders chosen: the same query as the Settings. */
function useCartelle() {
  return useQuery({
    queryKey: ["folders"],
    queryFn: async () => {
      const { data, error } = await api.GET("/api/v1/folders")
      if (error) throw new Error(t("settings.folders.failed"))
      return data
    },
  })
}

// Dashboard page: tonight, Moon, weather, running work, first steps, next nights, the year.
export function Dashboard() {
  const formato = useFormato()
  const tel = formato === "telefono"
  const vai = useNavigate()
  const stanotte = useStanotte()
  const meteo = usePrevisione()
  const pipeline = useStato().data
  const scan = pipeline?.scan
  // the first read ends when `group` gave every frame its night, not with the scan stage
  const primaInCorso = scan?.first === true && pipeline?.worker.state === "running"
  const cartelle = useCartelle().data
  const archivio = useArchivio(primaInCorso).data
  const primaLettura =
    (scan?.first === true && scan.state === "running") ||
    (scan?.first === true && (archivio ? archivio.still_reading > 0 : primaInCorso))
  const revisione = useRevisione()
  const progetti = useProgetti().data
  const s = stanotte.data
  const m = meteo.data

  let corpo
  if (stanotte.isPending || (meteo.isPending && !meteo.isError)) {
    corpo = (
      <Scheletro
        formato={formato}
        carte={tel ? SCHELETRO_TEL : SCHELETRO_DESK}
        testo={t("state.loading")}
      />
    )
  } else if (!s) {
    corpo = (
      <NonDisponibile
        formato={formato}
        titolo={t("tonight.failed")}
        riprova={() => void stanotte.refetch()}
      />
    )
  } else {
    const sito = s.site !== null
    const vuoto = cartelle?.total === 0 && archivio?.totals?.frames === 0
    // the archive does not hang on the site: without a site its answers still wait
    const senzaArchivio = vuoto || primaLettura
    const anno = annoIso(s.night ?? new Date().toISOString())
    const cartella: Passo = {
      titolo: t("dashboard.start.folder.title"),
      testo: t("dashboard.start.folder.text"),
      azione: { l: t("action.selectFolder"), a: "/impostazioni/cartelle" },
    }
    const passi: Passo[] = !sito
      ? [
          {
            titolo: t("dashboard.start.site.title"),
            testo: t("dashboard.start.site.text"),
            azione: { l: t("dashboard.start.site.how"), a: "/impostazioni/siti" },
          },
          ...(vuoto ? [cartella] : []),
        ]
      : !senzaArchivio
        ? []
        : primaLettura
          ? [
              {
                titolo: t("dashboard.start.scan.title"),
                testo: scan?.folder_path
                  ? t("dashboard.start.scan.textFolder", { cartella: scan.folder_path })
                  : t("dashboard.start.scan.text"),
                barra: {
                  pct: scan?.last_event?.total
                    ? Math.round((scan.last_event.current / scan.last_event.total) * 100)
                    : 0,
                  righe: [
                    scan?.last_event
                      ? scan.remaining_s
                        ? t("dashboard.start.scan.files.eta", {
                            fatti: numero(scan.last_event.current),
                            su: numero(scan.last_event.total),
                            quanto: oreEMinuti(scan.remaining_s),
                          })
                        : t("dashboard.start.scan.files", {
                            fatti: numero(scan.last_event.current),
                            su: numero(scan.last_event.total),
                          })
                      : t("dashboard.start.scan.starting"),
                    t("dashboard.start.scan.later"),
                  ],
                },
              },
              {
                titolo: t("dashboard.start.project.title"),
                testo: t("dashboard.start.project.sofar", {
                  n: numero(archivio?.totals?.objects ?? 0),
                }),
                azione: { l: t("dashboard.start.project.how"), a: "/planner" },
              },
            ]
          : [
              cartella,
              {
                titolo: t("dashboard.start.project.title"),
                testo: t("dashboard.start.project.text"),
              },
            ]
    const righe: Riga[] = []
    const daConfermare = revisione.data?.to_confirm ?? 0
    if (!senzaArchivio && daConfermare > 0) {
      righe.push({
        segno: "!",
        titolo: t("dashboard.redo.toConfirm", { n: numero(daConfermare) }),
        testo: "",
        azione: t("action.answer"),
        a: "/da-confermare",
        vai: false,
      })
    }
    if (!senzaArchivio && archivio && archivio.waiting_frames > 0) {
      righe.push({
        segno: "?",
        titolo: t(
          archivio.waiting_frames === 1 ? "dashboard.work.outside.one" : "dashboard.work.outside",
          { n: numero(archivio.waiting_frames) },
        ),
        testo: t("dashboard.redo.outside.text"),
        azione: t("dashboard.redo.outside.how"),
        a: "/notti",
        vai: true,
      })
    }
    const fuso = sito && s.night === null
    const avviso = fuso && (
      <Avviso
        tipo="pagina"
        formato={formato}
        segno="!"
        titolo={t("dashboard.noZone.title")}
        testo={t("dashboard.noZone.text", { sito: s.site?.name ?? "" })}
        azione={t("action.editSite")}
        onAzione={() => void vai("/impostazioni/siti")}
      />
    )
    const notte =
      sito &&
      (tel ? (
        <DashboardNotteTelefono stanotte={s} notte={m?.nights[0]} />
      ) : (
        <DashboardNotte stanotte={s} notte={m?.nights[0]} />
      ))
    const luna =
      sito &&
      (tel ? (
        <DashboardLunaTelefono stanotte={s} meteo={m} />
      ) : (
        <DashboardLuna stanotte={s} meteo={m} />
      ))
    const tempo = sito && m && (tel ? <MeteoTelefono meteo={m} /> : <MeteoDellaNotte meteo={m} />)
    // [T] Dashboard.dc.html:306: the card only with running projects, the next nights beside it
    const inCorso = senzaArchivio
      ? []
      : (progetti?.projects ?? []).filter((p) => p.group === "running")
    const lavori =
      inCorso.length > 0 &&
      (tel ? <ProgettiTelefono righe={inCorso} /> : <DashboardProgetti righe={inCorso} />)
    // [T] Dashboard.dc.html 21-24: la domanda della prima scansione, una volta, in testa
    const domanda = progetti?.offers
    // "18 430 file letti, 212 notti": i file dalla ricevuta della prima lettura, finche' e' l'ultima
    const fatto = scan?.first === true ? scan.last_event : null
    const letti =
      fatto && archivio?.totals
        ? { file: fatto.found ?? fatto.total, notti: archivio.totals.nights }
        : undefined
    const finiti = !senzaArchivio && domanda && domanda.asked > 0 && !domanda.later && (
      <CartaPrimaLettura dove="dashboard" asked={domanda.asked} totali={letti} formato={formato} />
    )
    const prossime =
      sito &&
      m &&
      (tel ? (
        <ProssimeTelefono meteo={m} />
      ) : (
        <ProssimeNotti meteo={m} colonne={senzaArchivio || inCorso.length > 0 ? 4 : 12} />
      ))
    // a zero on an archive that did not answer would be a reassuring lie: it is said
    const errore = senzaArchivio ? null : (revisione.error?.message ?? null)
    const daRiprendere = righe.length > 0 || errore !== null
    const annoFatto = !senzaArchivio && <AnnoDellaDashboard formato={formato} anno={anno} />
    if (tel) {
      corpo = (
        <ColonnaTelefono>
          {avviso}
          {finiti}
          {daRiprendere && <DaRiprendereTelefono righe={righe} errore={errore} />}
          {notte}
          {luna}
          {tempo}
          {lavori}
          {passi.length > 0 && <PerCominciareTelefono passi={passi} />}
          {prossime}
          {annoFatto}
        </ColonnaTelefono>
      )
    } else {
      // [T] Dashboard.dc.html 18-145
      corpo = (
        <Tema foglio="nuovo">
          <div className="al-comune__griglia-3">
            {avviso && <div className="al-dash__blocco-14">{avviso}</div>}
            {finiti}
            {daRiprendere && <DaRiprendere righe={righe} errore={errore} />}
            {notte}
            {luna}
            {tempo}
            {lavori}
            {(passi.length > 0 || senzaArchivio) && (
              <div className="al-dash__colonna-13" data-piena={String(!sito)}>
                {passi.length > 0 && <PerCominciare passi={passi} />}
                {senzaArchivio && <AnnoVuoto anno={anno} />}
              </div>
            )}
            {prossime}
            {annoFatto}
          </div>
        </Tema>
      )
    }
  }
  return <Pagina formato={formato}>{corpo}</Pagina>
}
