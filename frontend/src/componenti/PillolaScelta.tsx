import type { CSSProperties, KeyboardEvent, MouseEvent, ReactNode } from "react"

import { t } from "../i18n"
import { Icona } from "./Icona"
import { type Formato, Tema, useTema } from "./Tema"

/** A filter's colour: its ground, the thread of unknown and no filter, and which thread it is
 *  (`vuoto` dashed, `anello` solid: the choice dot draws them). */
export interface TintaDelFiltro {
  fondo: string
  bordo?: string
  vuoto?: boolean
  anello?: boolean
}

/** One option of a choice control as the caller fills it: word, chosen, click, extras per form. */
export interface OpzioneScelta {
  /** The word of the option. */
  l: string
  /** Answers only: the line below. */
  sub?: string
  sel?: boolean
  on?: () => void
  /** Pills only: the count beside the word. */
  c?: string
  /** Switched off: shown, not answering. */
  no?: boolean
  /** Pills only: the dot's colour. */
  tinta?: TintaDelFiltro
  /** Pills only: the colour of the curve this option draws. */
  linea?: string
  /** Ticks only: the colour of the measure (`--voce-colore`). */
  colore?: string
  /** The name for who listens (the switch's aria-label), or a hint. */
  titolo?: string
  /** Tabs that lead to another page. */
  href?: string
  /** Pills only: a sprite icon before the word (its name, without `ico-`). */
  icona?: string
  /** Counter only (v110): one step down and up, each with its name; absent means stopped. */
  meno?: (() => void) | undefined
  piu?: (() => void) | undefined
  menoL?: string
  piuL?: string
}

/** How a choice is drawn: pills, segmented bar, tabs, ticks, answer cards, a switch, a counter. */
export type FormaScelta =
  "pillole" | "segmentato" | "linguette" | "spunta" | "risposta" | "interruttore" | "contatore"

// Classes stay literal in these maps; className={`${...}`} below only lets the sheet guard read it.
const FORME: Record<Exclude<FormaScelta, "interruttore" | "contatore">, string> = {
  pillole: "al-scelta al-scelta--pillole",
  segmentato: "al-scelta al-scelta--segmentato",
  linguette: "al-scelta al-scelta--linguette",
  spunta: "al-scelta al-scelta--spunta",
  risposta: "al-scelta al-scelta--risposta",
}

// Extra class of a choice for the background it sits on.
const FONDI = {
  carta: "",
  carta2: " al-scelta--fondo-carta-2",
  vuoto: " al-scelta--fondo-vuoto",
  protagonista: " al-scelta--su-protagonista",
} as const

// Extra class of a choice for its size.
const MISURE = { normale: "", piccola: " al-scelta--piccola" } as const
// Extra class of a choice whose row scrolls sideways.
const SCORRE = { true: " al-scelta--scorre", false: "" } as const

// An option prepared by `voce`: ARIA chosen and disabled strings plus its guarded click.
interface Voce {
  o: OpzioneScelta
  sel: "true" | "false"
  no: "true" | undefined
  clic: (e: MouseEvent) => void
  /** Space on a link said as a button, checkbox or radio: it acts as Enter, it does not scroll. */
  tasto: (e: KeyboardEvent) => void
}

// An option ready to draw: chosen and disabled as ARIA strings, and its click (none if disabled).
const voce = (o: OpzioneScelta): Voce => {
  const sel = o.sel === true
  const no = o.no === true && !sel
  return {
    o,
    sel: sel ? "true" : "false",
    no: no ? "true" : undefined,
    clic: (e) => {
      if (!o.href) e.preventDefault()
      if (!no) o.on?.()
    },
    tasto: (e) => {
      if (e.key !== " ") return
      e.preventDefault()
      if (!no) o.on?.()
    },
  }
}

// [T] PillolaScelta v139 `sw` and `ln`: the option's colour dot, and its line sample when asked.
function Tinta({ o, linea = true }: { o: OpzioneScelta; linea?: boolean }) {
  return (
    <>
      {o.tinta && (
        <i
          className="al-scelta__tinta al-scelta__blocco-2"
          style={{ "--scelta-background": o.tinta.fondo } as CSSProperties}
          data-vuoto={o.tinta.vuoto ? "true" : undefined}
          data-anello={o.tinta.anello ? "true" : undefined}
        />
      )}
      {linea && o.linea && (
        <i
          className="al-scelta__linea al-scelta__blocco-3"
          style={{ "--scelta-border-top-color": o.linea } as CSSProperties}
        />
      )}
    </>
  )
}

/**
 * The choices (v139 `PillolaScelta`): pills, segmented, tabs, ticks, answers, switch. The roles
 * follow the form: pills pressed, segmented tabs selected, `ruolo="radio"` a radiogroup.
 */
export function PillolaScelta({
  opzioni,
  forma = "pillole",
  misura = "normale",
  fondo = "carta",
  scorre = false,
  allinea,
  etichetta,
  ruolo,
  classe,
  formato = "desktop",
  multipla = false,
}: {
  opzioni: OpzioneScelta[]
  forma?: FormaScelta
  misura?: "normale" | "piccola"
  fondo?: keyof typeof FONDI
  scorre?: boolean
  /** Segmented and radio forms: where the group sits in its column (v139 `data-allinea`). */
  allinea?: "inizio" | "centro" | "fine"
  /** The group's name; without it, the dictionary's word. */
  etichetta?: string
  ruolo?: "radio"
  /** A class of the place, from the page's own section of the sheet. */
  classe?: string
  formato?: Formato
  /** Answers only: more than one can be chosen (checkboxes, not radios). */
  multipla?: boolean
}) {
  const { modo, accento } = useTema()
  const nome = etichetta || t("ui.choice")
  const voci = opzioni.map(voce)
  const piu = classe ? ` ${classe}` : ""
  const radio = ruolo === "radio"
  const gruppo =
    forma === "interruttore" || forma === "contatore"
      ? ""
      : `${FORME[forma]}${FONDI[fondo]}${MISURE[misura]}${SCORRE[`${scorre}`]}${piu}`

  let corpo: ReactNode
  if (forma === "contatore") {
    // [T] PillolaScelta v110 `con`: one option, its value between minus and plus
    corpo = opzioni.map((o, i) => (
      <span
        key={i}
        className={classe ? `al-contatore ${classe}` : "al-contatore"}
        role="group"
        aria-label={nome}
      >
        <button
          type="button"
          className="al-bottone al-bottone--tenue al-bottone--icona"
          onClick={() => o.meno?.()}
          aria-disabled={o.meno ? undefined : "true"}
          aria-label={o.menoL ?? t("ui.less")}
        >
          {"\u2212"}
        </button>
        <b className="al-contatore__valore" aria-live="polite">
          {o.l}
        </b>
        <button
          type="button"
          className="al-bottone al-bottone--tenue al-bottone--icona"
          onClick={() => o.piu?.()}
          aria-disabled={o.piu ? undefined : "true"}
          aria-label={o.piuL ?? t("ui.more")}
        >
          +
        </button>
      </span>
    ))
  } else if (forma === "interruttore") {
    corpo = voci.map(({ o, sel, no, clic }, i) => (
      <button
        key={i}
        type="button"
        role="switch"
        aria-checked={sel}
        aria-label={o.titolo}
        aria-disabled={no}
        onClick={clic}
        className={classe ? `al-interruttore ${classe}` : "al-interruttore"}
      >
        <span className="al-interruttore__binario" aria-hidden="true">
          <span className="al-interruttore__pomello" />
        </span>
        <span className="al-interruttore__nome">{o.l}</span>
      </button>
    ))
  } else if (forma === "spunta") {
    corpo = (
      <span role="group" aria-label={nome} className={`${gruppo}`}>
        {voci.map(({ o, sel, no, clic, tasto }, i) => (
          <a
            key={i}
            href="#"
            role="checkbox"
            aria-checked={sel}
            aria-disabled={no}
            title={o.titolo}
            onClick={clic}
            onKeyDown={tasto}
            className="al-scelta__voce"
            style={{ "--voce-colore": o.colore } as CSSProperties}
          >
            <i className="al-scelta__pallino" />
            {o.l}
          </a>
        ))}
      </span>
    )
  } else if (forma === "risposta") {
    corpo = (
      <div role={multipla ? "group" : "radiogroup"} aria-label={nome} className={`${gruppo}`}>
        {voci.map(({ o, sel, no, clic, tasto }, i) => (
          <a
            key={i}
            href="#"
            role={multipla ? "checkbox" : "radio"}
            aria-checked={sel}
            aria-disabled={no}
            onClick={clic}
            onKeyDown={tasto}
            className="al-scelta__voce"
          >
            <span aria-hidden="true" className="al-scelta__tondo" />
            <span className="al-scelta__testi">
              <span>{o.l}</span>
              {o.sub && <span className="al-scelta__riga">{o.sub}</span>}
            </span>
          </a>
        ))}
      </div>
    )
  } else if (radio) {
    // segmented, tabs and pills alike: one choice, said as a radiogroup
    corpo = (
      <div
        role="radiogroup"
        aria-label={nome}
        className={`${gruppo} al-scelta__blocco-1`}
        data-allinea={allinea}
      >
        {voci.map(({ o, sel, no, clic, tasto }, i) => (
          <a
            key={i}
            href="#"
            role="radio"
            aria-checked={sel}
            aria-disabled={no}
            aria-label={o.icona ? o.l : undefined}
            title={o.titolo}
            onClick={clic}
            onKeyDown={tasto}
            className="al-scelta__voce"
          >
            {forma === "pillole" && <Tinta o={o} linea={false} />}
            {/* v112: the segmented radio holds its icon and its word in a span */}
            {o.icona && <Icona nome={o.icona} classe="al-scelta__icona" />}
            {forma === "pillole" ? o.l : <span>{o.l}</span>}
            {forma === "pillole" && o.c && <span className="al-scelta__conto">{o.c}</span>}
          </a>
        ))}
      </div>
    )
  } else if (forma === "segmentato" || forma === "linguette") {
    corpo = (
      <span
        role="tablist"
        aria-label={nome}
        className={`${gruppo} al-scelta__blocco-1`}
        data-allinea={allinea}
      >
        {voci.map(({ o, sel, clic }, i) => (
          <a
            key={i}
            href={o.href ?? "#"}
            role="tab"
            aria-selected={sel}
            title={o.titolo}
            onClick={clic}
            className="al-scelta__voce"
          >
            {o.l}
          </a>
        ))}
      </span>
    )
  } else {
    corpo = (
      <span role="group" aria-label={nome} className={`${gruppo}`}>
        {voci.map(({ o, sel, no, clic, tasto }, i) => (
          // a toggle, not a way out: aria-pressed belongs to a button (axe `aria-allowed-attr`)
          <a
            key={i}
            href="#"
            role="button"
            onClick={clic}
            onKeyDown={tasto}
            aria-pressed={sel}
            aria-disabled={no}
            className="al-scelta__voce"
          >
            <Tinta o={o} />
            {o.icona && <Icona nome={o.icona} classe="al-scelta__icona" />}
            {o.l}
            {o.c && <span className="al-scelta__conto">{o.c}</span>}
          </a>
        ))}
      </span>
    )
  }

  return (
    // used by pages still on the old sheet too: its own ground is the new one
    <Tema foglio="nuovo">
      <div
        className="al-riquadro__riga"
        data-modo={modo}
        data-accento={accento}
        data-formato={formato}
      >
        {corpo}
      </div>
    </Tema>
  )
}
