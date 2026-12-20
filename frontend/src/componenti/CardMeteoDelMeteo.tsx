import { Link } from "react-router"

import { type Chiave, t } from "../i18n"
import { CardMeteo, ferma, type PropsDellaCarta, vesteDellaCarta } from "./CardMeteo"
import { Pillola } from "./Pillola"

/**
 * The Weather page's own card, board v82, until the Weather page moves to board v139 (the next
 * page of 44.3.2.5): then it goes, and the page takes `CardMeteo`.
 * A weather measure over the night (v82 `CardMeteo`): name, number, an hour per bar in the
 * outcome's fixed colours, a note, the peak and the pill. Desktop, phone and the phone's compact
 * tile that opens; `mancante` is the dashed box of a forecast that did not come. The Weather adds
 * the ring and tag of a measure on the chart, the bars that fix the card to an hour and its \u00d7.
 */
export function CardMeteoDelMeteo(props: PropsDellaCarta) {
  const tel = props.formato === "telefono"
  // the phone's forms are the common card's, which hands them to CardMeteoTelefono
  if (props.stato === "mancante") return <Mancante nome={props.nome} tel={tel} />
  if (tel) return <CardMeteo {...props} />
  return <Desktop {...props} stato={props.stato ?? "normale"} />
}

/** The dashed box of a forecast that did not come (v82). */
function Mancante({ nome, tel }: { nome: string; tel: boolean }) {
  return (
    <div
      className="al-c-card-meteo__colonna-8"
      style={{
        borderRadius: tel ? "20px" : "22px",
        padding: tel ? "12px 14px" : "16px 18px",
        gap: tel ? "4px" : "6px",
      }}
    >
      <span className="al-c-card-meteo__testo-3" style={{ fontSize: tel ? "13px" : "14px" }}>
        {nome}
      </span>
      <span style={{ fontSize: tel ? "12px" : "13px" }}>{t("ui.weather.missing")}</span>
    </div>
  )
}

/** The desktop card of the Weather page (v82). */
function Desktop(
  props: PropsDellaCarta & { stato: Exclude<NonNullable<PropsDellaCarta["stato"]>, "mancante"> },
) {
  const { nome, valore = "", unita = "", celle = [], nota = "", picco, link } = props
  const { impostazioni = "/impostazioni/servizi", dette, etichetta, aggiornamento } = props
  const { onAggiorna, onClick, onTorna, onTasto, onLeave } = props
  const { av, pillola, barre, bordo } = vesteDellaCarta(props)
  const segnaOre = celle.some((c) => c.on || c.click)
  return (
    <div
      className="al-c-card-meteo__colonna-1"
      onClick={onClick}
      style={{ ...bordo, cursor: onClick ? "pointer" : "default" }}
    >
      <div className="al-c-card-meteo__riga-1">
        <span className="al-c-card-meteo__testo-1">{nome}</span>
        {etichetta && <span className="al-c-card-meteo__pillola-1">{etichetta}</span>}
        {onTorna && (
          <a
            className="al-c-card-meteo__tondo-1"
            href="#"
            onClick={(e) => {
              ferma(e)
              onTorna()
            }}
            aria-label={t("ui.weather.back")}
            title={t("ui.weather.back")}
          >
            {"\u00d7"}
          </a>
        )}
        {link && (
          <Link
            className="al-c-card-meteo__tondo-2"
            to={link}
            aria-label={t("ui.weather.open", { nome })}
          >
            {"\u2197"}
          </Link>
        )}
      </div>
      {av ? (
        <div className="al-c-card-meteo__colonna-4">
          <span className="al-c-card-meteo__riga-6">
            <span
              className="al-c-card-meteo__tondo-4"
              aria-hidden="true"
              style={{
                background: av.segno === "!" ? "var(--avviso)" : "var(--carta)",
                color: av.segno === "!" ? "var(--avviso-testo)" : "var(--testo)",
              }}
            >
              {av.segno}
            </span>
            <span className="al-c-card-meteo__colonna-5">
              <b className="al-c-card-meteo__testo-4">
                {dette?.titolo ?? t(`ui.weather.${av.k}.title` as Chiave)}
              </b>
              {(dette?.testo ?? (av.testo ? t(`ui.weather.${av.k}.text` as Chiave) : "")) && (
                <span className="al-c-card-meteo__testo-5">
                  {dette?.testo ?? t(`ui.weather.${av.k}.text` as Chiave)}
                </span>
              )}
            </span>
          </span>
          {av.azione && (
            <Link
              className="al-bottone al-bottone--testo al-bottone--piccolo al-c-card-meteo__blocco-4"
              to={impostazioni}
            >
              {t("action.openSettings")}
            </Link>
          )}
        </div>
      ) : (
        <div className="al-c-card-meteo__colonna-2">
          <span className="al-c-card-meteo__riga-2">
            <span className="al-c-card-meteo__testo-2">{valore}</span>
            <span className="al-c-card-meteo__testo-3">{unita}</span>
          </span>
          <div
            className="al-c-card-meteo__riga-3"
            aria-hidden={segnaOre ? undefined : "true"}
            aria-label={segnaOre ? t("ui.weather.bars", { nome }) : undefined}
            role={segnaOre ? "group" : undefined}
            tabIndex={onTasto ? 0 : undefined}
            onKeyDown={onTasto}
            onMouseLeave={onLeave}
            style={{ cursor: segnaOre ? "crosshair" : undefined }}
          >
            {barre.map((b) => (
              <span
                key={b.key}
                className="al-c-card-meteo__riga-4"
                title={b.c?.title}
                onMouseEnter={b.c?.on}
                onClick={
                  b.c?.click
                    ? (e) => {
                        ferma(e)
                        b.c?.click?.()
                      }
                    : undefined
                }
              >
                <span
                  className="al-c-card-meteo__pillola-2"
                  style={{ height: b.height, background: b.background, opacity: b.op }}
                />
              </span>
            ))}
          </div>
          <span
            className="al-c-card-meteo__colonna-3"
            style={{ minHeight: picco !== undefined ? "34px" : "32px" }}
          >
            <span className="al-c-card-meteo__testo-3">{nota}</span>
            {picco !== undefined && picco !== "" && <span>{picco}</span>}
          </span>
          <Pillola
            esito={pillola.esito}
            testo={pillola.testo}
            fondo="carta"
            dimensione="media"
            allinea="flex-start"
          />
          {aggiornamento && (
            <span className="al-c-card-meteo__riga-5">
              <span className="al-c-card-meteo__tondo-3" aria-hidden="true">
                !
              </span>
              <span className="al-c-card-meteo__blocco-3">{aggiornamento}</span>
              {onAggiorna && (
                <a
                  href="#"
                  className="al-bottone al-bottone--testo"
                  onClick={(e) => {
                    ferma(e)
                    onAggiorna()
                  }}
                >
                  {t("weather.refresh")}
                </a>
              )}
            </span>
          )}
        </div>
      )}
    </div>
  )
}
