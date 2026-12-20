import { type ReactNode, useState } from "react"
import { Link } from "react-router"

import { Avviso } from "./componenti/Avviso"
import { CardMeteo } from "./componenti/CardMeteo"
import { Carta } from "./componenti/Carta"
import { VIA } from "./componenti/disegno"
import { gesto } from "./componenti/gesto"
import { Pillola } from "./componenti/Pillola"
import { Ripresa } from "./componenti/Ripresa"
import type { CartaScheletro } from "./componenti/Scheletro"
import type { WeatherOut as Meteo } from "./api/tipi"
import { useAggiorna } from "./api/previsione"
import {
  type NotteMeteo,
  cieloDellaNotte,
  esitoDellaNotte,
  oreDellaNotte,
  ripresaDellaNotte,
} from "./DashboardDati"
import type { Codice } from "./MeteoDati"
import {
  cartaDi,
  Curva,
  mancanzaDelMeteo,
  SEI,
  sottotitolo,
  useProssimeNotti,
} from "./DashboardMeteo"
import { stanotteDi, useOrdineDeiProgetti } from "./DashboardProgetti"
import {
  type Chiave,
  giornoENumero,
  maiuscola,
  numero,
  oreEMinuti,
  oreOSenzaDurata,
  t,
} from "./i18n"
import { tintaDi } from "./MisureDati"
import {
  type Riga as RigaDelProgetto,
  anelloDi,
  nomeDi,
  riempimento,
  sottoDi,
} from "./ProgettiDati"

/**
 * The Dashboard's phone (board v76), until step 48 redraws it: the cards of the desktop's data in
 * one column, on the old sheet. The desktop is in `Dashboard`, on board v139.
 */

// A step of Per cominciare (site, folder, project): title, text, link, scan progress bar.
export type Passo = {
  titolo: string
  testo: string
  azione?: { l: string; a: string }
  barra?: { pct: number; righe: string[] }
}

// A Da riprendere row: cases to confirm or frames outside every night, with where to go.
export type Riga = {
  segno: "!" | "?"
  titolo: string
  testo: string
  azione: string
  a: string
  vai: boolean
}

// Loading skeleton of the Dashboard on phone: its cards stacked in one column.
export const SCHELETRO_TEL: CartaScheletro[] = [
  {
    h: "470px",
    blocchi: [
      { h: "36px", w: "80%" },
      t("state.loading"),
      { h: "48px", w: "55%" },
      { flex: "1", w: "100%" },
    ],
  },
  {
    h: "260px",
    blocchi: [
      { h: "36px", w: "45%" },
      { flex: "1", w: "100%" },
    ],
  },
  {
    h: "230px",
    blocchi: [
      { h: "22px", w: "50%" },
      { flex: "1", w: "100%" },
    ],
  },
]

/** A step of Per cominciare on the phone: the first one full, the second in outline (v55.4). */
function PassoTelefono({ passo: p, n }: { passo: Passo; n: number }) {
  const primo = n === 1
  const tondo = {
    background: primo ? "var(--accento)" : "transparent",
    color: primo ? "var(--giorno-su-testo)" : "var(--tenue)",
    boxShadow: primo ? "none" : "inset 0 0 0 1.5px var(--linea)",
  }
  return (
    <div
      className="al-dash__colonna-28"
      style={{
        background: primo ? "var(--carta-2)" : "transparent",
        padding: primo ? "16px" : "0 16px",
      }}
    >
      <span className="al-dash__riga-41">
        <span className="al-dash__tondo-14" style={tondo}>
          {numero(n)}
        </span>
        <b className="al-dash__testo-38" style={{ fontWeight: primo ? 600 : 500 }}>
          {p.titolo}
        </b>
      </span>
      <span className="al-dash__testo-39">{p.testo}</span>
      {p.barra && (
        <>
          <span
            className="al-dash__riga-23"
            role="progressbar"
            aria-label={t("dashboard.scan.bar")}
            aria-valuenow={p.barra.pct}
            aria-valuemin={0}
            aria-valuemax={100}
          >
            <span className="al-dash__pillola-5" style={{ width: `${p.barra.pct}%` }} />
          </span>
          <span className="al-dash__colonna-18">
            {p.barra.righe.map((r) => (
              <span key={r} className="al-dash__testo-40">
                {r}
              </span>
            ))}
          </span>
        </>
      )}
      {p.azione && (
        <Link
          className={`al-bottone ${primo ? "al-bottone--pieno" : "al-bottone--contorno"} al-bottone--blocco`}
          to={p.azione.a}
        >
          {p.azione.l}
        </Link>
      )}
    </div>
  )
}

/** "Per cominciare" on the phone: the numbered first steps still to do. */
export function PerCominciareTelefono({ passi }: { passi: Passo[] }) {
  const titolo = t("dashboard.start.title")
  return (
    <Carta formato="telefono" etichetta={titolo} ritardo={240} padding="20px" gap="14">
      <span className="al-dash__testo-29">{titolo}</span>
      {passi.map((p, i) => (
        <PassoTelefono key={p.titolo} passo={p} n={i + 1} />
      ))}
    </Carta>
  )
}

/** "Da riprendere" on the phone: the cases to confirm and the frames outside every night. */
export function DaRiprendereTelefono({ righe, errore }: { righe: Riga[]; errore: string | null }) {
  const titolo = t("dashboard.redo.title")
  return (
    <Carta formato="telefono" etichetta={titolo} ritardo={0} padding="20px" gap="10">
      <span className="al-dash__testo-29">{titolo}</span>
      {errore && <Avviso tipo="riga" formato="telefono" segno="!" titolo={errore} />}
      {righe.map((r) => (
        <div key={r.titolo} className="al-dash__griglia-16">
          <span
            className="al-dash__tondo-1"
            aria-hidden="true"
            style={
              r.segno === "!"
                ? { background: "var(--avviso)", color: "var(--avviso-testo)" }
                : {
                    background: "var(--carta)",
                    color: "var(--testo)",
                    boxShadow: "inset 0 0 0 1.5px var(--linea)",
                  }
            }
          >
            {r.segno}
          </span>
          <span className="al-dash__colonna-1">
            <b className="al-dash__testo-3">{r.titolo}</b>
            {r.testo && <span className="al-dash__testo-4">{r.testo}</span>}
          </span>
          {r.vai ? (
            <Link className="al-dash__tondo-3" to={r.a} aria-label={r.azione} title={r.azione}>
              {"\u2197"}
            </Link>
          ) : (
            <Link
              className="al-bottone al-bottone--pieno al-bottone--blocco al-dash__riga-29"
              to={r.a}
            >
              {r.azione}
            </Link>
          )}
        </div>
      ))}
    </Carta>
  )
}

/** The phone's column of cards. */
export function ColonnaTelefono({ children }: { children: ReactNode }) {
  return <div className="al-dash__colonna-17">{children}</div>
}

// Progress ring of a running project, filled by its done hours, its figure in the middle.
function AnelloTelefono({ p }: { p: RigaDelProgetto }) {
  return (
    <span className="al-dash__tondo-6" data-anim="1" style={{ ...VIA, background: riempimento(p) }}>
      <span className="al-dash__tondo-7">{anelloDi(p)}</span>
    </span>
  )
}

// Bar of a project's hours by filter in band colours, the missing hours left empty.
function Barra({ p }: { p: RigaDelProgetto }) {
  if (p.bar.length === 0 || p.done_s === 0)
    return <span className={"al-dash__riga-40"} aria-hidden="true" />
  return (
    // pieces weigh their hours, the missing hours an empty piece (as the Progetti list)
    <span className={"al-dash__riga-40"} aria-hidden="true">
      {p.bar.map((b) => (
        <span
          key={b.filter_key}
          style={{ flex: b.done_s, background: tintaDi(b.passband ?? undefined).fondo }}
        />
      ))}
      {(p.missing_s ?? 0) > 0 && (
        <span style={{ flex: p.missing_s ?? 0, background: "transparent" }} />
      )}
    </span>
  )
}

// Phone row of a running project: ring, name, tonight's exposure, bar, one line of the rest.
function RigaTelefono({ p }: { p: RigaDelProgetto }) {
  const s = stanotteDi(p)
  return (
    <Link className="al-dash__griglia-18" to={`/progetti?p=${p.id}`}>
      <AnelloTelefono p={p} />
      <span className="al-dash__colonna-27">
        <span className="al-dash__riga-39">
          <b className="al-dash__testo-36">{nomeDi(p)}</b>
          <span className="al-dash__testo-37">{s.posa}</span>
        </span>
        <Barra p={p} />
        <span className="al-dash__testo-13">
          {t("dashboard.projects.phone", {
            fatte: oreOSenzaDurata(p.done_s, p.untimed),
            obiettivo: sottoDi(p),
            transito: s.transito,
            luna: s.luna,
            sotto: s.sotto,
          })}
        </span>
      </span>
    </Link>
  )
}

/** "Progetti in corso" on the phone: ring, name, tonight's exposure, bar, one line of the rest. */
export function ProgettiTelefono({ righe }: { righe: RigaDelProgetto[] }) {
  const { scelta, ordinate } = useOrdineDeiProgetti(righe, "telefono")
  return (
    <Carta
      formato="telefono"
      etichetta={t("dashboard.projects.title")}
      ritardo={180}
      padding="20px"
      gap={14}
    >
      <div className="al-dash__colonna-26">
        <span className="al-dash__testo-29">{t("dashboard.projects.title")}</span>
        {scelta}
      </div>
      {ordinate.map((p) => (
        <RigaTelefono key={p.id} p={p} />
      ))}
    </Carta>
  )
}

/** "Meteo della notte" on the phone (board v76): six small cards, or why the forecast is missing. */
export function MeteoTelefono({ meteo }: { meteo: Meteo }) {
  const riprova = useAggiorna()
  const manca = mancanzaDelMeteo(meteo)
  const notte = manca ? undefined : meteo.nights[0]
  const titolo = t("dashboard.weather.title")
  const sub = sottotitolo(meteo, manca)
  const freccia = (
    <Link
      className="al-dash__tondo-3"
      to="/meteo"
      aria-label={t("dashboard.weather.open")}
      title={t("nav.weather")}
    >
      {"\u2197"}
    </Link>
  )
  const avviso = manca && (
    <Avviso
      tipo="blocco"
      formato="telefono"
      segno={manca.segno}
      titolo={manca.titolo}
      testo={manca.testo}
      {...(manca.riprova
        ? { azione: t("dashboard.weather.down.how"), onAzione: () => riprova.mutate() }
        : {})}
    />
  )
  const carte = notte ? SEI.map((c) => cartaDi(c, notte, meteo)) : []
  const nome = (c: Codice) => t(`weather.measure.${c}` as Chiave)
  return (
    <Carta formato="telefono" etichetta={titolo} ritardo={120} padding="20px 0" gap="14">
      <div className="al-dash__riga-37">
        <span className="al-dash__testo-29">{titolo}</span>
        {freccia}
      </div>
      <span className="al-dash__blocco-13">{sub}</span>
      {notte ? (
        <div className="al-dash__riga-38">
          {carte.map((c) => (
            <CardMeteo
              key={c.codice}
              formato="telefono"
              stato={c.stato}
              nome={nome(c.codice)}
              valore={c.valore}
              unita={c.unita}
              celle={c.celle}
              esito={c.esito}
              giudizio={c.giudizio}
            />
          ))}
        </div>
      ) : (
        avviso
      )}
    </Carta>
  )
}

/** "Le prossime 3 notti" on the phone (board v76): the first night, the others on request. */
export function ProssimeTelefono({ meteo }: { meteo: Meteo }) {
  const [aperte, setAperte] = useState(false)
  const { notti, buie } = useProssimeNotti(meteo)
  if (!notti.length && !buie.length) return null
  const titolo = t("dashboard.next.title")
  const senzaMeteo = (g: { date: string; dark_s: number }) => (
    <div key={g.date} className="al-dash__colonna-29">
      <span className="al-dash__riga-15">
        <b className="al-dash__testo-7">{maiuscola(giornoENumero(g.date))}</b>
        <Pillola esito="mancante" testo={t("state.noWeather")} fondo="carta" dimensione="minima" />
      </span>
      <span className="al-dash__testo-41">
        {t("dashboard.next.dark", { ore: oreEMinuti(g.dark_s) })}
      </span>
      <span className="al-dash__testo-13">{t("dashboard.next.needsForecast")}</span>
    </div>
  )
  const voce = (n: NotteMeteo) => {
    const rip = ripresaDellaNotte(n)
    const es = esitoDellaNotte(n)
    return (
      <div key={n.night} className="al-dash__colonna-29">
        <span className="al-dash__riga-15">
          <b className="al-dash__testo-7">{maiuscola(giornoENumero(n.night))}</b>
          <Pillola esito={es.esito} testo={es.testo} fondo="carta" dimensione="minima" />
        </span>
        {rip && (
          <span className="al-dash__riga-43">
            <Ripresa tipo={rip.tipo} testo={rip.testo} />
          </span>
        )}
        <span className="al-dash__testo-41">{oreDellaNotte(n)}</span>
        <span className="al-dash__testo-13">{cieloDellaNotte(n)}</span>
        <span className="al-dash__blocco-14">
          <Curva notte={n} />
        </span>
      </div>
    )
  }
  const righe = notti.length ? notti.map(voce) : buie.map(senzaMeteo)
  const altre = righe.length - 1
  return (
    <Carta formato="telefono" etichetta={titolo} ritardo={300} padding="20px" gap="14">
      <span className="al-dash__testo-29">{titolo}</span>
      {aperte ? righe : righe.slice(0, 1)}
      {altre > 0 && (
        <a
          className="al-bottone al-bottone--testo al-bottone--a-filo"
          style={{ alignSelf: "flex-start" }}
          href="#"
          role="button"
          aria-expanded={aperte}
          onClick={gesto(() => setAperte(!aperte))}
        >
          {aperte
            ? t("action.showLess")
            : t(altre === 1 ? "dashboard.next.more.one" : "dashboard.next.more", {
                n: numero(altre),
              })}
          <span aria-hidden="true">{aperte ? "\u25b4" : "\u25be"}</span>
        </a>
      )}
    </Carta>
  )
}
