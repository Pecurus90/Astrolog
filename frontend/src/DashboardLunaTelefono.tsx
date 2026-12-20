import type { CSSProperties } from "react"
import { Link } from "react-router"

import { Avviso } from "./componenti/Avviso"
import { Carta } from "./componenti/Carta"
import { Luna } from "./componenti/Luna"
import { PillolaScelta } from "./componenti/PillolaScelta"
import { Ripresa } from "./componenti/Ripresa"
import { useLunaDellaDashboard } from "./DashboardLuna"
import type { TonightOut as Stanotte, WeatherOut as Meteo } from "./api/tipi"
import { t } from "./i18n"

// board v76 inline grid of the chosen night: title, open, close, then what was shot
const RIGA_SCELTA: CSSProperties = {
  display: "grid",
  gridTemplateColumns: "minmax(0,1fr) auto auto",
  alignItems: "center",
  gap: "4px 8px",
}

/**
 * The Dashboard's Moon card on the phone (board v76): the same worked-out Moon as the desktop's,
 * drawn on the v58 sheet until step 48 redraws the phone.
 */
export function DashboardLunaTelefono({
  stanotte: s,
  meteo,
}: {
  stanotte: Stanotte
  meteo: Meteo | undefined
}) {
  const m = useLunaDellaDashboard(s, meteo, "telefono")
  const luna = m.luna
  return (
    <Carta
      formato="telefono"
      etichetta={t("dashboard.moon.card")}
      ritardo={60}
      padding="20px"
      gap="14"
    >
      <span className="al-dash__riga-34">
        <PillolaScelta
          forma="segmentato"
          classe="al-scelta--sottili"
          misura="piccola"
          opzioni={m.scelta}
          etichetta={t("dashboard.moon.choice")}
          formato="telefono"
        />
      </span>
      <div className="al-dash__centro-2">
        <div className="al-dash__colonna-19">
          {luna && (
            <div className="al-dash__riga-35">
              <span className="al-dash__blocco-12">
                <Luna
                  percento={luna.illumination_pct}
                  lato={luna.lit_side === "right" ? "destra" : "sinistra"}
                  misura={60}
                  piena
                />
              </span>
              <div className="al-dash__colonna-20">
                <span className="al-dash__testo-29">{t(`moon.${luna.phase_key}`)}</span>
                <span className="al-dash__testo-19">{m.quando}</span>
              </div>
              <span className="al-dash__colonna-6">
                <a
                  className="al-dash__tondo-3"
                  href="#"
                  onClick={m.apri}
                  aria-expanded={m.aperto}
                  aria-label={t("dashboard.moon.detail.open")}
                >
                  {"\u2197"}
                </a>
                <span className="al-dash__testo-33">{m.pct}</span>
              </span>
            </div>
          )}
          {!luna && (
            <Avviso tipo="riga" formato="telefono" segno="?" titolo={t("dashboard.moon.noZone")} />
          )}
          <div className="al-dash__riga-12">
            {m.pillole.map((p) => (
              <span key={p} className="al-dash__pillola-3">
                {p}
              </span>
            ))}
          </div>
          {m.lati.length > 0 && (
            <div className="al-dash__griglia-17">
              {m.lati.map((r) => (
                <span key={r.tipo} className="al-dash__colonna-21">
                  <Ripresa tipo={r.tipo} testo={r.nome} />
                  <b className="al-dash__testo-34">{r.v}</b>
                  <span className="al-dash__testo-17">{r.sotto}</span>
                </span>
              ))}
            </div>
          )}
          {m.dettaglio && (
            <div
              className="al-dash__colonna-8"
              role="region"
              aria-label={t("dashboard.moon.detail")}
            >
              <span className="al-dash__riga-13">
                <b className="al-dash__testo-14">{t("dashboard.moon.detail")}</b>
                <a
                  className="al-dash__tondo-4"
                  href="#"
                  onClick={m.chiudi}
                  aria-label={t("dashboard.moon.detail.close")}
                  style={{ width: "44px", height: "44px" }}
                >
                  {"\u00d7"}
                </a>
              </span>
              <div className="al-dash__griglia-4">
                {m.dettagli.map((v) => (
                  <span key={v.l} className="al-dash__colonna-1">
                    <span className="al-dash__testo-13">{v.l}</span>
                    <b className="al-dash__testo-15">{v.v}</b>
                    <span className="al-dash__testo-13">{v.s}</span>
                  </span>
                ))}
              </div>
              {m.legenda && <span className="al-dash__testo-16">{m.legenda}</span>}
            </div>
          )}
          <div className="al-dash__colonna-22">
            {m.cal}
            {m.notte && (
              <div className="al-dash__colonna-23" style={RIGA_SCELTA}>
                <b className="al-dash__testo-7">{m.notte.titolo}</b>
                <Link
                  className="al-dash__tondo-3"
                  to={m.notte.a}
                  aria-label={t("dashboard.moon.shot.open")}
                  title={t("nav.nights")}
                >
                  {"\u2197"}
                </Link>
                <a
                  className="al-dash__tondo-5"
                  href="#"
                  onClick={m.notte.chiudi}
                  aria-label={t("action.close")}
                >
                  {"\u00d7"}
                </a>
                <span className="al-dash__testo-2" style={{ gridColumn: "1 / -1" }}>
                  {m.notte.cosa}
                </span>
              </div>
            )}
          </div>
        </div>
      </div>
    </Carta>
  )
}
