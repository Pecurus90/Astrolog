import type { CSSProperties } from "react"

import { Avviso } from "./componenti/Avviso"
import { Pillola } from "./componenti/Pillola"
import { useModificaDelProgetto } from "./ProgettiAzioni"
import { BottoniSiNo } from "./ProgettiPezzi"
import type { Riga, Scheda } from "./ProgettiDati"
import { tintaDi } from "./MisureDati"
import { oreEMinuti, t } from "./i18n"

/**
 * Modifica (`ed`, 280-289): the name, the rig, a goal per filter. A rig that drops hours asks
 * first with the hours the backend counted; one project per object and rig.
 */
export function ProgettiModifica({
  riga,
  scheda,
  tutti,
  onChiudi,
}: {
  riga: Riga
  scheda: Scheda
  tutti: Riga[]
  onChiudi: () => void
}) {
  const m = useModificaDelProgetto(riga, scheda, tutti, onChiudi)
  return (
    <div
      className="al-prog__colonna-7 al-entra al-interno"
      role="form"
      aria-label={t("projects.edit.aria")}
    >
      <b className="al-testo al-testo--medio al-testo--forte">{t("action.edit")}</b>
      <span className="al-testo al-testo--nota al-testo--tenue">{t("projects.edit.note")}</span>
      <label className="al-colonna al-spazio-2">
        <span className="al-testo al-testo--piccolo al-testo--tenue">
          {t("projects.edit.name")}
        </span>
        <input value={m.nome} onChange={(e) => m.setNome(e.target.value)} className="al-campo" />
      </label>
      <div className="al-colonna al-spazio-2">
        <span className="al-testo al-testo--piccolo al-testo--tenue">{t("projects.edit.rig")}</span>
        <select
          value={m.rig ?? ""}
          onChange={(e) => m.scegliRig(e.target.value)}
          aria-label={t("projects.edit.rig")}
          className="al-tendina al-tendina--tondo al-prog__setup"
        >
          {m.setup.map(({ id, title }) => (
            <option key={id} value={id}>
              {title}
            </option>
          ))}
        </select>
        {m.doppioL && <Avviso tipo="riga" segno="!" titolo={m.doppioL} />}
      </div>
      <div className="al-colonna al-spazio-2">
        <span className="al-testo al-testo--piccolo al-testo--tenue">
          {t("projects.edit.goals")}
        </span>
        {riga.bar.map((b) => {
          const nomeF = b.filter_name ?? t("projects.noFilter")
          const v = m.ob[b.filter_key] ?? 0
          return (
            <Pillola key={b.filter_key} esito="neutra" classe="al-prog__riga-17">
              <i
                className="al-legenda__pallino"
                aria-hidden="true"
                style={
                  { "--legenda-colore": tintaDi(b.passband ?? undefined).fondo } as CSSProperties
                }
              />
              <span className="al-prog__colonna-9">
                <b className="al-testo al-testo--testo al-testo--forte">{nomeF}</b>
                <span className="al-testo al-testo--nota al-testo--tenue al-testo--di-fila">
                  {b.done_s > 0
                    ? t("projects.edit.done", { ore: oreEMinuti(b.done_s) })
                    : t("projects.edit.nothing")}
                </span>
              </span>
              <span className="al-contatore">
                <button
                  type="button"
                  className="al-bottone al-bottone--tenue al-bottone--icona"
                  onClick={() => {
                    if (v > 0) m.metti(b.filter_key, v - m.passo)
                  }}
                  aria-label={t("projects.edit.less", { filtro: nomeF })}
                >
                  {"−" /* glifo-ok: meno della tavola */}
                </button>
                <b className="al-contatore__valore" aria-live="polite">
                  {oreEMinuti(v)}
                </b>
                <button
                  type="button"
                  className="al-bottone al-bottone--tenue al-bottone--icona"
                  onClick={() => m.metti(b.filter_key, v + m.passo)}
                  aria-label={t("projects.edit.more", { filtro: nomeF })}
                >
                  +
                </button>
              </span>
            </Pillola>
          )
        })}
      </div>
      <button
        type="button"
        className="al-interruttore al-prog__stelle"
        role="switch"
        aria-checked={m.stelle}
        onClick={m.cambiaStelle}
      >
        <span className="al-prog__stelle-testo">
          <b className="al-testo al-testo--testo al-testo--forte">{t("projects.edit.stars")}</b>
          <span className="al-testo al-testo--nota al-testo--tenue al-testo--di-fila">
            {t("projects.edit.stars.note")}
          </span>
        </span>
        <span className="al-interruttore__binario">
          <span className="al-interruttore__pomello" />
        </span>
      </button>
      {m.chiediL && (
        <Avviso tipo="blocco" segno="!" titolo={t("planner.save.ask.title")} testo={m.chiediL} />
      )}
      {m.errore && <Avviso tipo="riga" segno="!" titolo={t("projects.edit.failed")} />}
      <BottoniSiNo
        classe="al-riga al-riga--estesa al-spazio-3"
        salvaL={m.salvaL}
        spento={m.spento}
        onSalva={m.salva}
        onAnnulla={onChiudi}
      />
    </div>
  )
}
