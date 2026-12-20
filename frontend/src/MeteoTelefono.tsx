import { useState } from "react"

import { Avviso } from "./componenti/Avviso"
import { Carta } from "./componenti/Carta"
import type { CartaScheletro } from "./componenti/Scheletro"
import { gesto } from "./componenti/gesto"
import { useMenuAperto } from "./componenti/menuAperto"
import { Striscia } from "./componenti/Striscia"
import { type Chiave, t } from "./i18n"
import type { TestaDelMeteo } from "./Meteo"
import type { WeatherOut as Previsione } from "./api/tipi"

// Loading skeleton of the Weather page on phone (board `SK.tel`): its cards stacked in one column.
export const SCHELETRO_TEL: CartaScheletro[] = [
  {
    h: "var(--z-230)",
    blocchi: [{ h: "var(--z-30)", w: "70%" }, t("state.loading"), { flex: "1" }],
  },
  { h: "var(--z-440)", blocchi: [{ h: "var(--s-8)", w: "55%" }, { flex: "1" }] },
  {
    h: "var(--z-300)",
    gap: "var(--s-3)",
    griglia: "1fr 1fr",
    blocchi: [1, 2, 3, 4].map(() => ({})),
  },
]

/** The head card on the phone (v76, until step 48): the same data as the desktop's. */
export function LeNottiTelefono({ d, detto }: { d: TestaDelMeteo; detto: Previsione }) {
  const [lungo, setLungo] = useState(false)
  const { quando, stato, conModello, conAggiorna, occupato, aggiorna } = d
  return (
    <Carta formato="telefono" etichetta={t("meteo.title")} ritardo={0} padding="20px 0" gap="14">
      <div className="al-meteo__colonna-15">
        <div className="al-meteo__riga-17">
          <span className="al-meteo__blocco-11">{t("meteo.title")}</span>
          <span className="al-meteo__riga-18">
            {conModello && <MenuDelModelloTelefono detto={detto} scegli={d.scegliModello} />}
            {conAggiorna && (
              <a
                className="al-meteo__centro-1"
                href="#"
                role="button"
                aria-label={t("meteo.refresh.label")}
                title={t("weather.refresh")}
                aria-disabled={occupato || undefined}
                onClick={gesto(() => !occupato && aggiorna())}
              >
                <span className="al-meteo__tondo-2" aria-hidden="true">
                  {"\u21bb"}
                </span>
              </a>
            )}
          </span>
        </div>
        {quando.lungo && (
          <a
            className="al-meteo__riga-23"
            href="#"
            role="button"
            aria-expanded={lungo}
            aria-label={quando.lungo}
            onClick={gesto(() => setLungo(!lungo))}
          >
            <span className="al-meteo__blocco-12">{lungo ? quando.lungo : quando.corto}</span>
            <svg
              className="al-meteo__grafico-1"
              width="14"
              height="14"
              viewBox="0 0 24 24"
              fill="none"
              stroke="currentColor"
              strokeWidth="2"
              strokeLinecap="round"
              strokeLinejoin="round"
              aria-hidden="true"
            >
              <path d={lungo ? "M6 15l6-6 6 6" : "M6 9l6 6 6-6"} />
            </svg>
          </a>
        )}
      </div>
      {stato && (
        <Avviso
          tipo="riga"
          formato="telefono"
          segno="!"
          titolo={stato.t}
          azione={stato.a}
          onAzione={stato.on}
        />
      )}
      {d.striscia && (
        <Striscia
          formato="telefono"
          notti={d.tessere}
          etichetta={t("ui.strip.label")}
          intestazione={false}
        />
      )}
    </Carta>
  )
}

/** The model on the phone, chosen from a list where each entry says what it is (v76). */
function MenuDelModelloTelefono({
  detto,
  scegli,
}: {
  detto: Previsione
  scegli: (m: string) => void
}) {
  const { aperto, setAperto, qui } = useMenuAperto<HTMLSpanElement>()
  const nome = t(`weather.model.${detto.model}` as Chiave)
  return (
    <span className="al-meteo__riga-19" ref={qui}>
      <a
        className="al-meteo__riga-20"
        href="#"
        role="button"
        aria-haspopup="menu"
        aria-expanded={aperto}
        aria-label={t("meteo.model.label", { m: nome })}
        onClick={gesto(() => setAperto(!aperto))}
      >
        <span className="al-meteo__riga-21">
          {nome}
          <span className="al-meteo__testo-12" aria-hidden="true">
            {"\u25be"}
          </span>
        </span>
      </a>
      {aperto && (
        <div className="al-meteo__strato-3" role="menu">
          {detto.models.map((m) => {
            const sel = m === detto.model
            return (
              <a
                key={m}
                className="al-meteo__riga-22"
                href="#"
                role="menuitemradio"
                aria-checked={sel}
                style={{ background: sel ? "var(--carta-2)" : "transparent" }}
                onClick={gesto(() => {
                  setAperto(false)
                  if (!sel) scegli(m)
                })}
              >
                <span className="al-meteo__colonna-5">
                  <span className="al-meteo__testo-23">{t(`weather.model.${m}` as Chiave)}</span>
                  <span className="al-meteo__testo-14">
                    {t(`weather.model.${m}.what` as Chiave)}
                  </span>
                </span>
                <span aria-hidden="true">{sel ? "\u2713" : ""}</span>
              </a>
            )
          })}
        </div>
      )}
    </span>
  )
}

/** The sources on the phone, in one line (v76). */
export function PiedeTelefono({ righe, copernicus }: { righe: string[]; copernicus?: string }) {
  return (
    <footer className="al-meteo__colonna-29">
      <span>{righe.join(" \u00b7 ")}</span>
      {copernicus && <span>{copernicus}</span>}
    </footer>
  )
}
