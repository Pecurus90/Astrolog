import { type CSSProperties, Fragment, useState } from "react"

import type { AzionePiano, PianoPagina } from "./api/pianoDellaNotte"
import { Avviso } from "./componenti/Avviso"
import { Carta } from "./componenti/Carta"
import { gesto } from "./componenti/gesto"
import { IconaATratto } from "./componenti/IconaATratto"
import { PallinoDelFiltro } from "./componenti/PallinoDelFiltro"
import { Pillola } from "./componenti/Pillola"
import { numero, oraDelSito, oreEMinuti, t } from "./i18n"
import {
  AGGIUNTA,
  coloreDelProgetto,
  type Proposta,
  lunaDellaProposta,
  nelPiano,
  nomeDelFiltro,
  oreDellaProposta,
  siChiude,
} from "./PianoDellaNotteDati"
import { usePreferenze } from "./preferenze"
import { ApriIlPlanner } from "./ProgettiPezzi"

/** The dragged proposal's type on the timeline: its project and panel. */
export const TRASCINATA = "application/x-astrolog-proposta"

// [T] Piano della notte v100 `IC.ds`: the deep-sky object's ring
export const ICONA_DEEP_SKY = "M12 4a8 8 0 1 0 .01 0M12 10a2 2 0 1 0 .01 0"

/**
 * "Cosa si fa stanotte" (board v100): the open projects of the setup, in the backend's order
 * (si chiude, Ore di posa, ore da riprendere), each with its Moon, the hours still to shoot and
 * Aggiungi, which places it where "Completa il piano" would (`add`).
 */
export function PianoDellaNotteProposte({
  piano,
  fai,
  rifiuto,
  trascina,
  setup,
}: {
  piano: PianoPagina
  fai: (d: AzionePiano) => void
  /** The code of the last refused action, null when none was. */
  rifiuto: string | null
  /** The proposal being dragged, for the timeline's ghost; null when it is let go. */
  trascina: (p: Proposta | null) => void
  /** The plan's setup, beside each name (board v100 `set: POS.set`). */
  setup: string
}) {
  const valori = usePreferenze().data?.values
  const [chiesta, setChiesta] = useState<Proposta | null>(null)
  const prop = piano.proposals
  return (
    <Carta formato="desktop" padding="s-6 s-5" gap="s-4" etichetta={t("plan.proposals")}>
      <div className="al-comune__colonna-21">
        <span className="al-testo al-testo--grande al-testo--forte">
          {prop.length ? t("plan.proposals.n", { n: numero(prop.length) }) : t("plan.proposals")}
        </span>
        <span className="al-testo al-testo--nota al-testo--tenue">
          {t("plan.proposals.how", { pct: numero(Number(valori?.planner_margin_pct)) })}
        </span>
      </div>
      {prop.map((r) => (
        <Fragment key={r.project_id}>
          <RigaProposta
            r={r}
            piano={piano}
            setup={setup}
            trascina={trascina}
            aggiungi={() => {
              setChiesta(r)
              fai({ action: "add", project_id: r.project_id, panel: 0 })
            }}
          />
          {chiesta?.project_id === r.project_id && rifiuto !== null && AGGIUNTA[rifiuto] && (
            <Avviso tipo="riga" segno="!" titolo={t(AGGIUNTA[rifiuto], { nome: r.name })} />
          )}
        </Fragment>
      ))}
      {/* a project left out, or shot without its filter: why (Marco 21/12) */}
      {piano.left_out.map((x) => (
        <Avviso
          key={x.project_id}
          tipo="riga"
          segno="?"
          titolo={t(`plan.left.${x.kind}`, { nome: x.name })}
        />
      ))}
      {prop.length === 0 && (piano.idle || !piano.has_projects || !piano.has_dark) && (
        <NessunaProposta
          progetti={piano.has_projects}
          motivo={piano.has_dark ? piano.idle : "no_dark"}
          altezza={Number(valori?.planner_alt_deg)}
        />
      )}
    </Carta>
  )
}

// No proposal: no project yet (with the way to the Planner), or the backend's reason (board v100
// `propVuote`).
function NessunaProposta({
  progetti,
  motivo,
  altezza,
}: {
  progetti: boolean
  motivo: PianoPagina["idle"]
  altezza: number
}) {
  const testo =
    progetti && motivo
      ? {
          no_dark: t("plan.noDark"),
          no_hours: t("plan.proposals.noHours"),
          none_high: t("plan.proposals.noneHigh", { n: numero(altezza) }),
          covered: t("plan.proposals.covered"),
          too_short: t("plan.proposals.tooShort"),
        }[motivo]
      : t("projects.empty")
  return (
    <div className="al-piano__colonna-11">
      <span className="al-testo al-testo--medio al-testo--forte">{testo}</span>
      {!progetti && <ApriIlPlanner />}
    </div>
  )
}

// One proposal: name, Ore di posa, Moon and closing pills, hours to shoot, its blocks.
function RigaProposta({
  r,
  piano,
  setup,
  trascina,
  aggiungi,
}: {
  r: Proposta
  piano: PianoPagina
  setup: string
  trascina: (p: Proposta | null) => void
  aggiungi: () => void
}) {
  const luna = lunaDellaProposta(r)
  const nel = nelPiano(r, piano.blocks)
  const chiude = siChiude(r)
  return (
    <div
      className="al-piano__colonna-9 al-interno"
      draggable="true"
      onDragStart={(e) => {
        e.dataTransfer.effectAllowed = "copy"
        e.dataTransfer.setData(TRASCINATA, String(r.project_id))
        e.dataTransfer.setData("text/plain", r.name)
        trascina(r)
      }}
      onDragEnd={() => trascina(null)}
    >
      <span className="al-riga al-riga--in-alto al-spazio-3">
        <span
          className="al-piano__tondo-4 al-colore"
          aria-hidden="true"
          style={{ "--colore": coloreDelProgetto(r.colour) } as CSSProperties}
        >
          <IconaATratto d={ICONA_DEEP_SKY} lato={15} spessore={1.8} />
        </span>
        <span className="al-colonna al-spazio-1 al-flessibile al-riducibile">
          <span className="al-piano__blocco-10">
            {/* the name never breaks inside ("M 31"): the line breaks before the setup */}
            <b className="al-testo al-testo--medio al-testo--forte">
              {/* glifo-ok: no-break space */ r.name.replaceAll(" ", " ")}
            </b>
            {setup && <span className="al-finestra__sottotitolo">{` \u00b7 ${setup}`}</span>}
          </span>
          <span className="al-testo al-testo--testo">{oreDellaProposta(r)}</span>
        </span>
        <a
          href="#"
          onClick={gesto(aggiungi)}
          aria-label={t("plan.add.aria", { nome: r.name })}
          className="al-bottone al-bottone--tenue al-bottone--rovescio al-bottone--piccolo al-bottone--blocco al-bottone--a-sinistra al-piano__blocco-11"
        >
          {t("plan.add")}
        </a>
      </span>
      {(luna || chiude) && (
        <span className="al-riga al-riga--estesa al-a-capo al-spazio-2">
          {luna && <Pillola esito={luna.ok ? 0 : 1} testo={luna.testo} dimensione="piccola" />}
          {chiude && <Pillola esito={1} segno={"\u25f7"} testo={chiude} dimensione="piccola" />}
        </span>
      )}
      <DaRiprendere r={r} />
      {r.panels > 1 && (
        <span className="al-testo al-testo--piccolo al-testo--tenue">
          {t("plan.proposal.mosaic", { n: numero(r.panels) })}
        </span>
      )}
      {nel && <span className="al-testo al-testo--nota al-testo--tenue">{`\u2713 ${nel}`}</span>}
    </div>
  )
}

// A proposal's hours left per filter and its narrowband note (board v100 `metr`).
function DaRiprendere({ r }: { r: Proposta }) {
  return (
    <>
      {r.to_shoot.length > 0 && (
        <span className="al-piano__riga-22 al-testo al-testo--piccolo">
          <span>{t("plan.proposal.toShoot")}</span>
          {r.to_shoot.map((f) => (
            <span key={f.filter_key} className="al-comune__riga-65">
              <PallinoDelFiltro passband={f.passband ?? undefined} />
              {nomeDelFiltro(f.filter)} {oreEMinuti(f.s)}
            </span>
          ))}
        </span>
      )}
      {r.narrow_from && (
        <span className="al-riga al-spazio-3 al-testo al-testo--piccolo">
          <span className="al-piano__pillola-1" aria-hidden="true" />
          {r.narrow_all_night
            ? t("plan.proposal.narrowAll")
            : t("plan.proposal.narrowFrom", { ora: oraDelSito(r.narrow_from) })}
        </span>
      )}
    </>
  )
}
