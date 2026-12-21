import type { CSSProperties, ReactNode } from "react"

import { IconaATratto } from "./componenti/IconaATratto"
import { gradi, t, maiuscola } from "./i18n"
import { GIRO, useRighello } from "./PlannerInquadraComandi"

/** The phone's ruler (tavola v84 373), on the v76 rules until step 48: above the access bar,
 *  withdrawn while the sheet is open; `onFine` folds it back into the pill. */
export function RigaDellaRotazioneTelefono({
  rot,
  onRuota,
  mosaico,
  mosaicoAperto,
  onMosaico,
  visibile,
  onFine,
}: {
  rot: number
  onRuota: (gradi: number) => void
  mosaico: string
  mosaicoAperto: boolean
  onMosaico: () => void
  visibile: boolean
  onFine: () => void
}) {
  const righello = useRighello(rot, onRuota, onFine)
  return (
    <div
      role="group"
      aria-label={t("planner.frame.rotation.group")}
      className="al-vetro al-vetro--alto al-plan__rotazione app-righello-tel"
      data-visibile={visibile}
    >
      <span className="al-plan__colonna-17">
        <span className="al-plan__testo-27">{t("planner.frame.rotation")}</span>
        <b className="al-plan__testo-35">{gradi(rot)}</b>
        <span className="al-plan__testo-36">{t("planner.frame.rotation.sub.short")}</span>
      </span>
      <div
        role="slider"
        tabIndex={0}
        aria-label={t("planner.frame.rotation.ruler")}
        aria-valuemin={0}
        aria-valuemax={GIRO - 1}
        aria-valuenow={Math.round(rot)}
        {...righello.gesti}
        className="al-plan__blocco-15"
      >
        <span
          aria-hidden="true"
          className="al-plan__strato-37 al-righello"
          style={{ "--plan-background-position": righello.posizione } as CSSProperties}
        />
        <span aria-hidden="true" className="al-plan__strato-38" />
      </div>
      <button
        type="button"
        className="al-bottone al-bottone--cielo al-bottone--tessera al-plan__colonna-18"
        onClick={onMosaico}
        aria-haspopup="dialog"
        aria-expanded={mosaicoAperto}
        aria-label={t("planner.frame.mosaic.aria", { m: mosaico })}
      >
        <span className="al-plan__testo-36">{maiuscola(t("ui.word.mosaic"))}</span>
        <b className="al-plan__testo-37">{mosaico}</b>
      </button>
    </div>
  )
}

/** The phone's folded ruler (tavola v84 369-372): the angle, which opens the ruler, and the mosaic. */
export function RotazioneMini({
  rot,
  mosaico,
  visibile,
  onApri,
  onMosaico,
}: {
  rot: number
  mosaico: string
  visibile: boolean
  onApri: () => void
  onMosaico: () => void
}) {
  return (
    <div className="al-plan__strato-66 app-mini-tel" data-visibile={visibile}>
      <BottoneMini
        onClick={onApri}
        aria={t("planner.frame.rotation.open", { rot: gradi(rot) })}
        d="M20 12a8 8 0 1 1-2.3-5.6M20 4v5h-5"
      >
        {gradi(rot)}
      </BottoneMini>
      <BottoneMini
        onClick={onMosaico}
        aria={t("planner.frame.mosaic.aria", { m: mosaico })}
        d="M3 3h8v8H3zM13 3h8v8h-8zM3 13h8v8H3zM13 13h8v8h-8z"
      >
        {mosaico}
      </BottoneMini>
    </div>
  )
}

/** One glass pill of the folded ruler: a 16 px icon and its value. */
function BottoneMini({
  onClick,
  aria,
  d,
  children,
}: {
  onClick: () => void
  aria: string
  d: string
  children: ReactNode
}) {
  return (
    <button
      type="button"
      className="al-bottone al-bottone--vetro al-plan__riga-67"
      onClick={onClick}
      aria-label={aria}
    >
      <IconaATratto d={d} lato={16} spessore={2} />
      {children}
    </button>
  )
}
