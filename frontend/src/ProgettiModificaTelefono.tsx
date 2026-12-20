import { Avviso } from "./componenti/Avviso"
import { gesto } from "./componenti/gesto"
import { useModificaDelProgetto } from "./ProgettiAzioni"
import { BottoniSiNo } from "./ProgettiPezzi"
import type { Riga, Scheda } from "./ProgettiDati"
import { tintaDi } from "./MisureDati"
import { oreEMinuti, t } from "./i18n"

/** Modifica on the phone (`ed`, 280-289, board v82 until step 48): name, rig, goal per filter. */
export function ProgettiModificaTelefono({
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
    <div className="al-prog__colonna-7" role="form" aria-label={t("projects.edit.aria")}>
      <span className="al-prog__riga-16">
        <b className="al-prog__testo-15">{t("action.edit")}</b>
        <span className="al-prog__testo-7">{t("projects.edit.note")}</span>
      </span>
      <label className="al-prog__colonna-8">
        <span className="al-prog__testo-16">{t("projects.edit.name")}</span>
        <input
          value={m.nome}
          onChange={(e) => m.setNome(e.target.value)}
          className="al-campo al-campo--rovescio al-campo--piccolo al-prog__testo-5"
        />
      </label>
      <div className="al-prog__colonna-8">
        <span className="al-prog__testo-16">{t("projects.edit.rig")}</span>
        <select
          value={m.rig ?? ""}
          onChange={(e) => m.scegliRig(e.target.value)}
          aria-label={t("projects.edit.rig")}
          className="al-tendina al-tendina--tondo"
          // [T] Progetti.dc.html:63, inline in the board
          style={{
            alignSelf: "flex-start",
            maxWidth: "100%",
            minHeight: "44px",
            boxSizing: "border-box",
            fontFamily: "var(--carattere)",
          }}
        >
          {m.setup.map((r) => (
            <option key={r.id} value={r.id}>
              {r.title}
            </option>
          ))}
        </select>
        {m.doppioL && <Avviso tipo="riga" formato="telefono" titolo={m.doppioL} />}
      </div>
      <div className="al-prog__colonna-8">
        <span className="al-prog__testo-16">{t("projects.edit.goals")}</span>
        {riga.bar.map((b) => {
          const nomeF = b.filter_name ?? t("projects.noFilter")
          const v = m.ob[b.filter_key] ?? 0
          return (
            <span key={b.filter_key} className="al-prog__riga-17">
              <span
                className="al-prog__tondo-8"
                aria-hidden="true"
                style={{ background: tintaDi(b.passband ?? undefined).fondo }}
              />
              <span className="al-prog__colonna-9">
                <b className="al-prog__testo-17">{nomeF}</b>
                <span className="al-prog__testo-18">
                  {b.done_s > 0
                    ? t("projects.edit.done", { ore: oreEMinuti(b.done_s) })
                    : t("projects.edit.nothing")}
                </span>
              </span>
              <span className="al-prog__blocco-12">{oreEMinuti(v)}</span>
              <a
                className="al-prog__tondo-9"
                style={{ width: "44px", height: "44px" }}
                href="#"
                onClick={gesto(() => {
                  if (v > 0) m.metti(b.filter_key, v - m.passo)
                })}
                aria-label={t("projects.edit.less", { filtro: nomeF })}
              >
                {"−" /* glifo-ok: meno della tavola */}
              </a>
              <a
                className="al-prog__tondo-9"
                style={{ width: "44px", height: "44px" }}
                href="#"
                onClick={gesto(() => m.metti(b.filter_key, v + m.passo))}
                aria-label={t("projects.edit.more", { filtro: nomeF })}
              >
                +
              </a>
            </span>
          )
        })}
      </div>
      {m.chiediL && (
        <div
          role="alertdialog"
          aria-label={t("projects.edit.ask")}
          style={{
            display: "flex",
            flexDirection: "column",
            gap: "6px",
            padding: "12px 14px",
            borderRadius: "16px",
            boxShadow: "inset 0 0 0 1.5px var(--linea)",
          }}
        >
          <b style={{ fontSize: "14px", fontWeight: 600 }}>{t("projects.edit.ask")}</b>
          <span style={{ fontSize: "13px", lineHeight: 1.4, textWrap: "pretty" }}>{m.chiediL}</span>
        </div>
      )}
      {m.errore && <Avviso tipo="riga" formato="telefono" titolo={t("projects.edit.failed")} />}
      <BottoniSiNo
        classe="al-prog__riga-14"
        salvaL={m.salvaL}
        spento={m.spento}
        onSalva={m.salva}
        onAnnulla={onChiudi}
      />
    </div>
  )
}
