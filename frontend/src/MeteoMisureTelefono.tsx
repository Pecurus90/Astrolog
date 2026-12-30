import { type ReactNode, useState } from "react"
import { Link } from "react-router"

import { CardMeteo, tintaDellaBarretta } from "./componenti/CardMeteo"
import { Carta } from "./componenti/Carta"
import { gesto } from "./componenti/gesto"
import { Pillola } from "./componenti/Pillola"
import type { Formato } from "./componenti/Tema"
import { type Chiave, decimali, oraDelSito, t } from "./i18n"
import type { Sguardo } from "./Meteo"
import { PX } from "./contiDelSetup"
import { limite, nome, ottimo, Pillole } from "./MeteoCampionamento"
import { RaccontoDellaNotte } from "./MeteoEventi"
import { type CartaDellaNotte, disegnate, type Notte } from "./MeteoDati"
import { dice, eGiorno, type Periodo } from "./MeteoPeriodo"
import {
  altriFattori,
  type Carta9,
  datiDelleMisure,
  datiDiComeVa,
  type Fattore,
} from "./MeteoMisure"
import type { WeatherOut as Meteo } from "./api/tipi"

/** The card beside the night on the phone (v76, until step 48): the same data as the desktop. */
export function ComeVaTelefono({ detto, notte: n, prima, formato, sguardo: g }: CartaDellaNotte) {
  const [altri, setAltri] = useState(false)
  const { vista, resto, fatti, racconto, etichetta, vuoto, giorno } = datiDiComeVa(n, detto, prima)
  const riga = (f: Fattore, aperta: boolean) => {
    const dentro = (
      <>
        <span className="al-meteo__riga-12">
          <b className="al-meteo__testo-29">{f.n}</b>
          <Pillola esito={f.esito} testo={f.parola} dimensione="minima" />
        </span>
        <span className="al-meteo__testo-14">{f.testo}</span>
      </>
    )
    return f.mette ? (
      <a
        key={f.code}
        className={aperta ? "al-meteo__colonna-19" : "al-meteo__colonna-20"}
        href="#"
        role="button"
        title={t("meteo.card.plot")}
        style={{ cursor: "pointer" }}
        onClick={gesto(() => {
          if (!g.accese.includes(f.code)) g.accendi(f.code)
        })}
      >
        {dentro}
      </a>
    ) : (
      <span key={f.code} className={aperta ? "al-meteo__colonna-19" : "al-meteo__colonna-20"}>
        {dentro}
      </span>
    )
  }
  const titolo = (
    <div className="al-meteo__riga-30">
      <span className="al-meteo__testo-28">{t("meteo.weighs.title")}</span>
      <span className="al-meteo__testo-14">{giorno}</span>
    </div>
  )
  const bottone = resto.length > 0 && (
    <a
      href="#"
      role="button"
      aria-expanded={altri}
      onClick={gesto(() => setAltri(!altri))}
      className={
        "al-bottone al-bottone--tenue al-bottone--blocco al-bottone--a-sinistra al-meteo__blocco-7"
      }
    >
      {altriFattori(resto.length)}
      <span className="al-meteo__testo-12" aria-hidden="true">
        {altri ? "\u25b4" : "\u25be"}
      </span>
    </a>
  )
  const elenco = (
    <>
      {vista.map((f) => riga(f, true))}
      {vuoto && <span className="al-meteo__blocco-14">{vuoto}</span>}
    </>
  )
  const fattiEl = (
    <div className="al-meteo__griglia-6">
      {fatti.map((f) => (
        <span key={f.k} className="al-meteo__colonna-22">
          <span className="al-meteo__testo-32">{f.k}</span>
          <b className="al-meteo__testo-33">{f.v}</b>
          <span className="al-meteo__testo-32">{f.s}</span>
        </span>
      ))}
    </div>
  )
  return (
    <Carta
      formato="telefono"
      etichetta={t("meteo.weighs.card")}
      ritardo={120}
      padding="20px"
      gap="10"
    >
      {titolo}
      {etichetta && <span className="al-meteo__testo-14">{etichetta}</span>}
      {elenco}
      {altri && resto.map((f) => riga(f, false))}
      {bottone}
      {racconto && !eGiorno(n) && <RaccontoDellaNotte notte={n} formato={formato} sguardo={g} />}
      {fattiEl}
    </Carta>
  )
}

/** The measures on the phone (v76, until step 48): small tiles that open below their pair. */
export function LeMisureTelefono({
  detto,
  notte: n,
  sguardo: g,
  aggiorna,
}: {
  detto: Meteo
  notte: Periodo
  formato: Formato
  sguardo: Sguardo
  aggiorna: () => void
}) {
  const { carte, qui, altre, visto } = datiDelleMisure(n, detto, g)
  const titolo = (
    <div className="al-meteo__colonna-23">
      <span className="al-meteo__testo-28">{dice(n, "meteo.cards.title")}</span>
      <span className="al-meteo__testo-14">
        {qui ? t("unit.at", { ora: oraDelSito(qui.at) }) : dice(n, "meteo.cards.sub.tel")}
      </span>
    </div>
  )
  const pezzi: ReactNode[] = []
  carte.forEach((k, i) => {
    pezzi.push(
      <CardMeteo
        key={k.code}
        formato="telefono"
        compatta
        stato={k.stato.stato}
        dette={k.stato.parole}
        nome={k.nome}
        valore={k.valore}
        unita={k.unita}
        celle={k.celle}
        esito={k.esito}
        giudizio={k.breve}
        anello={k.sulGrafico ? "var(--barretta)" : undefined}
        aperto={g.aperta === k.code}
        onClick={() => {
          g.fissa(k.code, null)
          g.apri(g.aperta === k.code ? null : k.code)
        }}
      />,
    )
    const aperta = carte.findIndex((x) => x.code === g.aperta)
    if (
      (i % 2 === 1 || i === carte.length - 1) &&
      aperta >= 0 &&
      Math.floor(aperta / 2) === Math.floor(i / 2)
    ) {
      const a = carte[aperta]
      if (a)
        pezzi.push(
          <Dettaglio key={`d${a.code}`} carta={a} notte={n} sguardo={g} aggiorna={aggiorna} />,
        )
    }
  })
  return (
    <Carta
      formato="telefono"
      etichetta={t("ui.word.theMeasures")}
      ritardo={180}
      padding="20px 16px"
      gap="12"
    >
      {titolo}
      <div className="al-meteo__griglia-7">{pezzi}</div>
      <div className="al-meteo__colonna-26">
        {altre.map((e) => (
          <span key={e.code} className="al-meteo__riga-37">
            <span className="al-meteo__colonna-5">
              <span className="al-meteo__testo-13">{e.k}</span>
              <span className="al-meteo__testo-32">{e.n}</span>
            </span>
            <span className="al-meteo__testo-37">
              <span className="al-meteo__testo-38">{e.v}</span>{" "}
              <span className="al-meteo__testo-14">{e.u}</span>
            </span>
          </span>
        ))}
      </div>
      {visto != null && !eGiorno(n) && <CampionamentoTel notte={n} seeing={visto} />}
    </Carta>
  )
}

/** The phone's open card, below its pair: bars to tap for an hour, the pill, and the chart. */
function Dettaglio({
  carta: k,
  notte: n,
  sguardo: g,
  aggiorna,
}: {
  carta: Carta9
  notte: Periodo
  sguardo: Sguardo
  aggiorna: () => void
}) {
  const ore = disegnate(n)
  const tacche = [0, 0.25, 0.5, 0.75, 1].map((f) => {
    const i = Math.round(f * (ore.length - 1))
    return { i, l: ore[i] ? oraDelSito(ore[i].at).slice(0, 2) : "" }
  })
  const ok = k.stato.stato === "normale"
  const sk = k.stato.stato.replaceAll(" ", "-")
  return (
    <div className="al-meteo__colonna-24">
      <span className="al-meteo__riga-33">
        <b className="al-meteo__testo-7">{k.nome}</b>
        <a
          className="al-meteo__tondo-3"
          href="#"
          role="button"
          aria-label={t("action.close")}
          onClick={gesto(() => g.apri(null))}
        >
          {"\u00d7"}
        </a>
      </span>
      {ok ? (
        <div className="al-meteo__colonna-17">
          <span className="al-meteo__testo-34">
            {[k.nota, k.picco].filter(Boolean).join(" \u00b7 ")}
          </span>
          <div
            className="al-meteo__riga-34"
            role="group"
            aria-label={t("ui.weather.bars", { nome: k.nome })}
          >
            {k.celle.map((c, i) => (
              <span
                key={ore[i]?.at ?? i}
                className="al-meteo__riga-35"
                title={c.title}
                onClick={() => g.fissa(k.code, i)}
              >
                <span
                  className="al-meteo__pillola-5"
                  style={{
                    height: `${c.h}%`,
                    background: tintaDellaBarretta(c),
                    opacity: c.op,
                  }}
                />
              </span>
            ))}
          </div>
          <div className="al-meteo__blocco-16">
            {tacche.map((x) => (
              <span
                key={x.i}
                style={{
                  position: "absolute",
                  left: `${(x.i / Math.max(1, ore.length - 1)) * 100}%`,
                  transform: "translateX(-50%)",
                }}
              >
                {x.l}
              </span>
            ))}
          </div>
          <Pillola
            esito={k.esito}
            testo={k.giudizio}
            fondo="carta"
            dimensione="piccola"
            allinea="flex-start"
          />
          {k.aggiornamento && (
            <span className="al-meteo__testo-35">
              ! {k.aggiornamento}{" "}
              <a href="#" className="al-bottone al-bottone--testo" onClick={gesto(aggiorna)}>
                {t("weather.refresh")}
              </a>
            </span>
          )}
          {k.mette && (
            <a
              href="#"
              role="button"
              className="al-bottone al-bottone--pieno al-bottone--blocco"
              onClick={gesto(() => g.accendi(k.code))}
            >
              {t(k.sulGrafico ? "meteo.card.unplot" : "meteo.card.plot")}
            </a>
          )}
        </div>
      ) : (
        <div className="al-meteo__colonna-17">
          <span className="al-meteo__riga-36">
            <span
              className="al-meteo__tondo-4"
              aria-hidden="true"
              style={{
                background:
                  k.stato.stato === "chiave non valida" ? "var(--avviso)" : "var(--carta-2)",
                color:
                  k.stato.stato === "chiave non valida" ? "var(--avviso-testo)" : "var(--testo)",
              }}
            >
              {k.stato.stato === "chiave non valida" ? "!" : "?"}
            </span>
            <span className="al-meteo__colonna-25">
              <b className="al-meteo__testo-36">
                {k.stato.parole?.titolo ?? t(`ui.weather.${sk}.title` as Chiave)}
              </b>
              {k.stato.parole?.testo !== "" && (
                <span className="al-meteo__testo-14">
                  {k.stato.parole?.testo ??
                    (sk === "non-si-misura" || sk === "in-arrivo"
                      ? t(`ui.weather.${sk}.text` as Chiave)
                      : "")}
                </span>
              )}
            </span>
          </span>
          {(k.stato.stato === "chiave" || k.stato.stato === "chiave non valida") && (
            <Link
              to="/impostazioni/servizi"
              className="al-bottone al-bottone--testo al-bottone--blocco"
            >
              {t("action.openSettings")}
            </Link>
          )}
        </div>
      )}
    </div>
  )
}

/** The phone's: at the bottom of the card of the other measures (board v82, line 152). */
function CampionamentoTel({ notte: n, seeing }: { notte: Notte; seeing: number }) {
  if (n.setups.length === 0) return null
  return (
    <div className="al-meteo__colonna-27">
      <span className="al-meteo__testo-23">{t("ui.word.sampling")}</span>
      <span className="al-meteo__testo-14">
        {t("meteo.sampling.sub.tel", { s: decimali(seeing, 1) })}
      </span>
      {n.setups.map((s) => (
        <span key={s.rig_id} className="al-meteo__riga-38">
          <span className="al-meteo__colonna-28">
            <span className="al-meteo__testo-13">{nome(s)}</span>
            <span className="al-meteo__testo-32">
              {PX(s.scale_arcsec_px)} · {ottimo(s) /* glifo-ok: board separator */}
            </span>
            <span className="al-meteo__testo-32">{limite(s)}</span>
          </span>
          <span className="al-meteo__riga-39">
            {/* one over the other: side by side they squeeze the setup's lines */}
            <span className="al-meteo__colonna-5">
              <Pillole s={s} tel />
            </span>
          </span>
        </span>
      ))}
    </div>
  )
}
