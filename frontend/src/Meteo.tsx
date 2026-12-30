import { useMutation } from "@tanstack/react-query"
import { useState } from "react"
import { useNavigate } from "react-router"

import { api } from "./api/client"
import { useAggiorna, usePrevisione, useRileggi } from "./api/previsione"
import { Avviso, NonDisponibile } from "./componenti/Avviso"
import { Carta } from "./componenti/Carta"
import { useFormato } from "./componenti/formato"
import { gesto } from "./componenti/gesto"
import { useMenuAperto } from "./componenti/menuAperto"
import { Icona } from "./componenti/Icona"
import { Pagina } from "./componenti/Pagina"
import { PillolaScelta } from "./componenti/PillolaScelta"
import { type CartaScheletro, Scheletro } from "./componenti/Scheletro"
import { Striscia } from "./componenti/Striscia"
import { type Formato, Tema } from "./componenti/Tema"
import { t, annoIso } from "./i18n"
import type { Accesa } from "./MeteoCielo"
import {
  arrivo,
  avvisoDellaPagina,
  cosaDelModello,
  nomeDelModello,
  rigaDelServizio,
  tessera,
} from "./MeteoDati"
import { tesseraDelGiorno } from "./MeteoGiorno"
import { dataDi, dice, eGiorno, type Periodo } from "./MeteoPeriodo"
import type { WeatherOut as Previsione } from "./api/tipi"
import { ComeVa, LeMisure } from "./MeteoMisure"
import { LaNotte, type Obiettivo } from "./MeteoNotte"
import { ColonnaTelefono } from "./DashboardTelefono"
import { LeNottiTelefono, PiedeTelefono, SCHELETRO_TEL } from "./MeteoTelefono"

/**
 * The **Weather** on board v139: the next nights of the home site, one at a time, or for the Sun
 * the next days. On top the strip of seven with the model and Aggiorna; then the night with its Ore
 * di posa (the day with its good hours) and the sky, what weighs beside the verdict, the measures
 * always in their place, the other measures. Nothing is computed here: verdict, judgements, hours,
 * order and scales arrive written for each model, and changing model reads another row.
 */

// the skeleton's cards at the real ones' sizes (board v139, `SK.desk`)
const SCHELETRO_DESK: CartaScheletro[] = [
  {
    col: "span 12",
    h: "var(--z-262)",
    blocchi: [
      { riga: [{ h: "var(--z-34)", w: "var(--z-320)" }, t("state.loading")], tra: true },
      {
        griglia: "repeat(7,minmax(0,1fr))",
        gap: "var(--s-3)",
        flex: "1",
        figli: [1, 2, 3, 4, 5, 6, 7].map(() => ({})),
      },
    ],
  },
  {
    col: "span 8",
    h: "var(--z-640)",
    blocchi: [
      { h: "var(--s-5)", w: "var(--z-240)" },
      { h: "var(--s-9)", w: "var(--z-280)" },
      { flex: "1" },
      { h: "var(--z-36)", w: "70%" },
    ],
  },
  {
    col: "span 4",
    h: "var(--z-640)",
    gap: "var(--s-4)",
    blocchi: [
      { h: "var(--s-6)", w: "60%" },
      { h: "var(--z-70)" },
      { h: "var(--z-70)" },
      { flex: "1" },
    ],
  },
  {
    col: "span 12",
    h: "var(--z-560)",
    gap: "var(--s-4)",
    griglia: "repeat(4,minmax(0,1fr))",
    blocchi: [1, 2, 3, 4, 5, 6, 7, 8].map(() => ({})),
  },
]

/** What the page keeps while it is open: the chosen night and how its parts are looked at. */
export type Sguardo = {
  /** The thread of the chart, as an index of the drawn hours. */
  ora: number | null
  scegliOra: (i: number | null) => void
  accese: Accesa[]
  accendi: (a: Accesa) => void
  /** Cards fixed to an hour by their bars. */
  fisse: Partial<Record<string, number>>
  fissa: (code: string, i: number | null) => void
  /** The phone card open below its pair. */
  aperta: string | null
  apri: (code: string | null) => void
}

// Weather page: the chosen night's sky chart, its verdict, the measure cards, model and source.
export function Meteo() {
  const formato = useFormato()
  const tel = formato === "telefono"
  const vai = useNavigate()
  const meteo = usePrevisione()
  const rileggi = useRileggi()
  const aggiorna = useAggiorna()
  const modello = useMutation({
    mutationFn: async (scelto: string) => {
      const { error } = await api.PATCH("/api/v1/settings", {
        body: { values: { weather_model: scelto } },
      })
      if (error) throw new Error(scelto)
    },
    onSuccess: rileggi,
  })
  const [scelta, setScelta] = useState(0)
  const [ora, setOra] = useState<number | null>(null)
  const [accese, setAccese] = useState<Accesa[]>([])
  const [fisse, setFisse] = useState<Partial<Record<string, number>>>({})
  const [aperta, setAperta] = useState<string | null>(null)
  // null until switched by hand: the page opens on what the settings say (`opens`)
  const [scelto, setScelto] = useState<Obiettivo | null>(null)
  const detto = meteo.data

  const sguardo: Sguardo = {
    ora,
    scegliOra: setOra,
    accese,
    // humidity adds; a measure on the right replaces the one there (board `toggleM`)
    accendi: (a) =>
      setAccese((ora) =>
        ora.includes(a)
          ? ora.filter((x) => x !== a)
          : a === "humidity"
            ? [...ora, a]
            : [...ora.filter((x) => x === "humidity"), a],
      ),
    fisse,
    fissa: (code, i) =>
      setFisse((ora) => {
        const dopo = { ...ora }
        if (i === null) delete dopo[code]
        else dopo[code] = i
        return dopo
      }),
    aperta,
    apri: setAperta,
  }
  const scegliNotte = (i: number) => {
    setScelta(i)
    setOra(null)
    setFisse({})
    setAperta(null)
  }

  let corpo
  if (meteo.isPending) {
    corpo = <Scheletro formato={formato} carte={tel ? SCHELETRO_TEL : SCHELETRO_DESK} />
  } else if (!detto) {
    corpo = (
      <NonDisponibile
        formato={formato}
        titolo={t("weather.failed")}
        riprova={() => void meteo.refetch()}
      />
    )
  } else {
    const av = avvisoDellaPagina(detto)
    const { obiettivo, elenco } = cosaSiGuarda(detto, scelto)
    const notte = av ? undefined : (elenco[scelta] ?? elenco[0])
    const prima = notte === elenco[0]
    // no hour to judge: no Come va, no measures, the card on the whole row
    const senzaOre = notte !== undefined && nienteOre(notte)
    const testa = (
      <LeNotti
        detto={detto}
        elenco={elenco}
        formato={formato}
        scelta={notte}
        scegli={scegliNotte}
        striscia={!av && (obiettivo === "sole" || !senzaOre)}
        aggiorna={() => aggiorna.mutate()}
        occupato={aggiorna.isPending}
        modello={modello.variables ?? null}
        fallito={modello.isError}
        scegliModello={(m) => {
          setAperta(null)
          modello.mutate(m)
        }}
      />
    )
    const avviso = av && (
      <Avviso
        tipo="pagina"
        formato={formato}
        segno={av.segno}
        titolo={av.titolo}
        {...(av.testo ? { testo: av.testo } : {})}
        {...(av.azione
          ? {
              azione: av.azione.l,
              onAzione: () => {
                if (av.azione?.aggiorna) aggiorna.mutate()
                else if (av.azione?.a) void vai(av.azione.a)
              },
            }
          : {})}
      />
    )
    const pezzi = notte && (
      <>
        <LaNotte
          detto={detto}
          notte={notte}
          prima={prima}
          formato={formato}
          sguardo={sguardo}
          obiettivo={obiettivo}
          scegliObiettivo={(o) => {
            setScelto(o)
            scegliNotte(0)
          }}
          intera={senzaOre}
        />
        {!senzaOre && (
          <ComeVa
            key={`${obiettivo}${dataDi(notte)}`}
            detto={detto}
            notte={notte}
            prima={prima}
            formato={formato}
            sguardo={sguardo}
          />
        )}
        {!senzaOre && !notte.trend && (
          <LeMisure
            detto={detto}
            notte={notte}
            formato={formato}
            sguardo={sguardo}
            aggiorna={() => aggiorna.mutate()}
          />
        )}
      </>
    )
    corpo = (
      <>
        {tel ? (
          <ColonnaTelefono>
            {testa}
            {avviso}
            {pezzi}
          </ColonnaTelefono>
        ) : (
          <div className="al-comune__griglia-3">
            {testa}
            {avviso}
            {pezzi}
          </div>
        )}
        {detto.fetched_at !== null && <Piede detto={detto} formato={formato} />}
      </>
    )
  }
  return <Pagina formato={formato}>{tel ? corpo : <Tema foglio="nuovo">{corpo}</Tema>}</Pagina>
}

/** The nights or the days, by the switch or the settings; the nights while no day has come. */
function cosaSiGuarda(
  detto: Previsione,
  scelto: Obiettivo | null,
): { obiettivo: Obiettivo; elenco: Periodo[] } {
  const obiettivo = scelto ?? (detto.opens === "sun" ? "sole" : "deep")
  return obiettivo === "sole" && detto.days.length > 0
    ? { obiettivo, elenco: detto.days }
    : { obiettivo: "deep", elenco: detto.nights }
}

/** The Sun never sets on the night, or never rises on the day. */
const nienteOre = (p: Periodo): boolean => (eGiorno(p) ? p.window_hours === 0 : p.window === null)

/** What the head card says, worked out once for both forms. */
export type TestaDelMeteo = ReturnType<typeof testaDelMeteo>

// the head card's words, pills and actions from the forecast and the chosen night
function testaDelMeteo(p: {
  detto: Previsione
  elenco: Periodo[]
  scelta: Periodo | undefined
  scegli: (i: number) => void
  striscia: boolean
  aggiorna: () => void
  occupato: boolean
  modello: string | null
  fallito: boolean
  scegliModello: (m: string) => void
}) {
  const { detto, modello, fallito, scegliModello, aggiorna } = p
  const servizio = rigaDelServizio(detto)
  const conModello = detto.site !== null
  return {
    ...p,
    quando: arrivo(detto),
    // a model that would not change stays the one there: the row says which
    stato: fallito
      ? {
          t: t("meteo.model.failed", { m: nomeDelModello(detto.model) }),
          a: t("action.retry"),
          on: () => modello && scegliModello(modello),
        }
      : servizio
        ? { t: servizio, a: t("weather.refresh"), on: aggiorna }
        : null,
    conModello,
    // Aggiorna lives in the row when the service is silent, nowhere without a site or a zone
    conAggiorna:
      conModello &&
      detto.missing === null &&
      !servizio &&
      !(detto.last_request && detto.last_request.status !== "ok"),
    titolo: dice(p.elenco[0], "ui.nights.next"),
    fila: dice(p.elenco[0], "ui.strip.label"),
    tessere: p.elenco.map((n, i) => {
      const scegli = () => p.scegli(i)
      return eGiorno(n)
        ? tesseraDelGiorno(n, n === p.scelta, scegli)
        : tessera(n, i === 0, n === p.scelta, scegli)
    }),
    striscia: p.striscia && p.elenco.length > 0,
  }
}

/** The head card: title, when the forecast arrived, the model, Aggiorna, the service's row and
 *  the strip of the seven nights (board v139, `Le notti`). */
function LeNotti(props: Omit<Parameters<typeof testaDelMeteo>[0], never> & { formato: Formato }) {
  const d = testaDelMeteo(props)
  if (props.formato === "telefono") return <LeNottiTelefono d={d} detto={props.detto} />
  const { detto, quando, stato } = d
  // [T] Meteo.dc.html 21-32
  return (
    <Carta etichetta={d.titolo} colonne={12} ritardo={0} padding="s-6 s-7 s-7" gap="s-5">
      <div className="al-riga al-riga--in-basso al-tra al-spazio-6">
        <div className="al-colonna al-spazio-2 al-riducibile">
          <span className="al-testo al-testo--titolo-grande al-testo--forte">{d.titolo}</span>
          {quando.lungo && (
            <span className="al-testo al-testo--piccolo al-testo--tenue">{quando.lungo}</span>
          )}
        </div>
        <div className="al-riga al-spazio-3 al-fisso">
          <span className="al-meteo__riga-18 al-riga al-spazio-3">
            {d.conModello && <MenuDelModello detto={detto} scegli={d.scegliModello} />}
            {d.conAggiorna && (
              <a
                className="al-bottone al-bottone--tenue al-bottone--icona"
                href="#"
                role="button"
                aria-label={t("meteo.refresh.label")}
                title={t("weather.refresh")}
                aria-disabled={d.occupato || undefined}
                onClick={gesto(() => !d.occupato && d.aggiorna())}
              >
                <Icona nome="rotatore" />
              </a>
            )}
          </span>
        </div>
      </div>
      {stato && (
        <Avviso tipo="riga" segno="!" titolo={stato.t} azione={stato.a} onAzione={stato.on} />
      )}
      {d.striscia && <Striscia notti={d.tessere} etichetta={d.fila} intestazione />}
    </Carta>
  )
}

/** The model, chosen from answers that say what each is (board v139 `models`). */
function MenuDelModello({ detto, scegli }: { detto: Previsione; scegli: (m: string) => void }) {
  const { aperto, setAperto, qui } = useMenuAperto<HTMLSpanElement>()
  const nome = nomeDelModello(detto.model)
  return (
    <span className="al-comune__riga-34" data-menu="1" ref={qui}>
      <a
        className="al-bottone al-bottone--tenue"
        href="#"
        role="button"
        aria-haspopup="true"
        aria-expanded={aperto}
        aria-label={t("meteo.model.label", { m: nome })}
        onClick={gesto(() => setAperto(!aperto))}
      >
        {nome}
        <Icona nome="giu" piccola />
      </a>
      {aperto && (
        <div className="al-meteo__strato-3 al-ombra-2 al-fondo--carta">
          <PillolaScelta
            forma="risposta"
            etichetta={t("ui.word.model")}
            opzioni={detto.models.map((m) => ({
              l: nomeDelModello(m),
              sub: cosaDelModello(m),
              sel: m === detto.model,
              on: () => {
                setAperto(false)
                if (m !== detto.model) scegli(m)
              },
            }))}
          />
        </div>
      )}
    </span>
  )
}

/** The sources, with the words the services ask for: the board has no footer, the licences
 *  want it (Open-Meteo CC BY 4.0, Meteoblue, Copernicus). */
function Piede({ detto, formato }: { detto: Previsione; formato: Formato }) {
  const cams = detto.sources.find((f) => f.source === "cams")
  const seeing = detto.sources.some((f) => f.source === "meteoblue")
  const copernicus = cams && t("weather.attribution.cams", { anno: annoIso(cams.fetched_at) })
  if (formato === "telefono") {
    const righe = [
      `${t("weather.sources.forecast")} ${t("weather.attribution")}`,
      ...(seeing ? [t("weather.attribution.meteoblue")] : []),
      t("meteo.sources.siteTime"),
    ]
    return <PiedeTelefono righe={righe} {...(copernicus ? { copernicus } : {})} />
  }
  return (
    <footer className="al-riga al-a-capo al-spazio-4 al-testo al-testo--nota al-testo--tenue">
      <span>
        {t("weather.sources.forecast")}{" "}
        <a
          className="al-bottone al-bottone--testo"
          href="https://open-meteo.com/"
          target="_blank"
          rel="noopener"
        >
          {t("weather.attribution")}
        </a>
      </span>
      {seeing && (
        <span>
          <a
            className="al-bottone al-bottone--testo"
            href="https://www.meteoblue.com/"
            target="_blank"
            rel="noopener"
          >
            {t("weather.attribution.meteoblue")}
          </a>
        </span>
      )}
      <span>{t("meteo.sources.siteTime")}</span>
      {copernicus && <span>{copernicus}</span>}
    </footer>
  )
}
