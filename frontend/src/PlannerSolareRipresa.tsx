import { useState } from "react"

import type { Corpo, DatiDelCorpo, FiltroPlanetario } from "./api/solare"
import { Carta } from "./componenti/Carta"
import { Icona } from "./componenti/Icona"
import { Pillola } from "./componenti/Pillola"
import { type Chiave, decimali, numero, t } from "./i18n"
import { TendinaDeiSensori } from "./PlannerInquadraSetup"
import type { PianoSolare, ProvaSolare } from "./PlannerSolareStato"
import { noteDellaRipresa, vociDellaRipresa } from "./PlannerSolareTesti"

// [T] PlannerSolare2 `barlow`: from the shortest reducer to the longest Barlow, a tenth a step
const FATTORE = { da: 0.5, a: 5, passo: 0.1 }

/** The Barlow or the reducer: a number to write, a tenth at a time with the buttons. */
function Barlow({ fattore, onFattore }: { fattore: number; onFattore: (x: number) => void }) {
  const [scritto, setScritto] = useState<string | null>(null)
  const entro = (x: number) => x >= FATTORE.da && x <= FATTORE.a
  const muovi = (verso: 1 | -1) => () => {
    const x = Math.round((fattore + verso * FATTORE.passo) * 10) / 10
    setScritto(null)
    if (entro(x)) onFattore(x)
  }
  const tasto = (verso: 1 | -1) => (
    <button
      type="button"
      className="al-bottone al-bottone--tenue al-bottone--icona"
      onClick={muovi(verso)}
      aria-label={t(verso > 0 ? "solar.barlow.more" : "solar.barlow.less")}
    >
      <Icona nome={verso > 0 ? "piu" : "meno"} />
    </button>
  )
  return (
    <span className="al-colonna al-spazio-2 al-testo al-testo--nota al-testo--tenue">
      <span>
        {t(
          fattore === 1
            ? "solar.barlow.none"
            : fattore > 1
              ? "solar.barlow"
              : "solar.barlow.reducer",
        )}
      </span>
      <span className="al-riga al-spazio-2">
        {tasto(-1)}
        <input
          type="text"
          inputMode="decimal"
          className="al-campo al-campo--numero al-c-planner-solare__blocco-27"
          value={scritto ?? decimali(fattore, Number.isInteger(fattore * 10) ? 1 : 2)}
          aria-label={t("solar.barlow.aria")}
          onChange={(e) => {
            const s = e.target.value.replace(/[^0-9.,]/gu, "")
            setScritto(s)
            const x = Number(s.replace(",", "."))
            if (entro(x)) onFattore(x)
          }}
          onBlur={() => setScritto(null)}
        />
        <span className="al-fisso al-testo al-testo--testo al-testo--pieno" aria-hidden="true">
          {"\u00d7"}
        </span>
        {tasto(1)}
      </span>
    </span>
  )
}

/** **Setup virtuale**: focal, aperture and sensor, only to look. */
function ProvaDelSolare({
  prova,
  gruppi,
  onProva,
}: {
  prova: ProvaSolare
  gruppi: PianoSolare["setup"]["gruppi"]
  onProva: (p: ProvaSolare) => void
}) {
  const cifre = (s: string) => s.replace(/[^0-9]/gu, "")
  const campo = (l: Chiave, v: string, scrivi: (s: string) => void) => (
    <label className="al-colonna al-spazio-2 al-testo al-testo--nota al-testo--tenue">
      {t(l)}
      <input
        type="text"
        inputMode="numeric"
        value={v}
        onChange={(e) => scrivi(cifre(e.target.value))}
        className="al-campo al-campo--numero al-c-planner-solare__blocco-26"
      />
    </label>
  )
  return (
    <div className="al-c-planner-solare__colonna-29 al-interno">
      <span className="al-riga al-riga--base al-tra al-spazio-3">
        <b className="al-testo al-testo--testo al-testo--forte">{t("planner.trial.title")}</b>
        <span className="al-testo al-testo--nota al-testo--tenue">
          {t("planner.setup.trial.sub")}
        </span>
      </span>
      <div className="al-c-planner-solare__griglia-7">
        {campo("planner.trial.focal", prova.focale, (s) => onProva({ ...prova, focale: s }))}
        {campo("solar.trial.aperture", prova.apertura, (s) => onProva({ ...prova, apertura: s }))}
      </div>
      <TendinaDeiSensori
        gruppi={gruppi}
        scelto={prova.sensore}
        onScelto={(sensore) => onProva({ ...prova, sensore })}
      />
    </div>
  )
}

/**
 * **Ripresa** (tavola v139 PlannerSolare2 56-67): the body through the setup, Barlow and filter,
 * and what to be careful of. Without a setup it says so.
 */
export function CartaDellaRipresa({
  corpo,
  dati,
  piano,
}: {
  corpo: Corpo
  dati: DatiDelCorpo
  piano: PianoSolare
}) {
  const { campo, setup, filtro } = piano
  return (
    <Carta etichetta={t("solar.shot")} padding="s-5" gap="s-5">
      <b className="al-testo al-testo--testo al-testo--forte">{t("solar.shot")}</b>
      {setup.prova && (
        <ProvaDelSolare prova={setup.prova} gruppi={setup.gruppi} onProva={setup.setProva} />
      )}
      {!campo && <span className="al-testo al-testo--piccolo al-testo--tenue">{setup.vuota}</span>}
      {campo && dati.face && (
        <>
          <div className="al-c-planner-solare__griglia-8">
            {vociDellaRipresa(dati.face, campo).map((n) => (
              <span
                key={n.l}
                className="al-colonna al-colonna--a-sinistra al-spazio-1 al-riducibile"
              >
                <span className="al-testo al-testo--nota al-testo--tenue">{n.l}</span>
                <b className="al-testo al-testo--medio al-testo--forte">{n.v}</b>
                {n.g && <Pillola esito={n.g.esito} testo={n.g.testo} dimensione="piccola" />}
                {n.s && <span className="al-testo al-testo--nota al-testo--tenue">{n.s}</span>}
              </span>
            ))}
          </div>
          <div className="al-c-planner-solare__griglia-9 al-separato">
            <Barlow fattore={piano.fattore} onFattore={piano.setFattore} />
            <label className="al-colonna al-spazio-2 al-testo al-testo--nota al-testo--tenue">
              {t("solar.filter")}
              <select
                className="al-tendina al-c-planner-solare__blocco-28"
                value={filtro}
                onChange={(e) => piano.setFiltro(e.target.value as FiltroPlanetario)}
                aria-label={t("solar.filter.aria")}
              >
                {campo.filters.map((f) => (
                  <option key={f.key} value={f.key}>
                    {t("solar.filter.v", {
                      nome: t(`solar.filter.${f.key}`),
                      nm: numero(f.wavelength_nm),
                    })}
                  </option>
                ))}
              </select>
            </label>
          </div>
        </>
      )}
      {noteDellaRipresa(corpo, dati, filtro).map((n) => (
        <span key={n} className="al-testo al-testo--nota al-testo--tenue">
          {n}
        </span>
      ))}
    </Carta>
  )
}
