import { type CSSProperties, useEffect, useRef } from "react"

import type { GruppoDelCielo, OggettoSotto } from "./api/cielo"
import { Avviso, NonDisponibile } from "./componenti/Avviso"
import { Filtri, type GruppoFiltri } from "./componenti/Filtri"
import {
  type Chiave,
  gradi,
  maiuscola,
  numero,
  oraDelSito,
  oreEMinuti,
  oreOSenzaDurata,
  t,
} from "./i18n"
import { datiDelCatalogo, tipoECostellazione } from "./PlannerDati"
import { GRUPPI, type Oggetti, type Scelte } from "./PlannerInquadraOggetti"
import type { Disegnato } from "./PlannerInquadraSegni"

/** Each group's colour, for its shapes, labels and legend. */
export const tinta = (g: GruppoDelCielo) => `var(--oggetti-${g})`

/** How many switches are off their start: the button's count. */
export const filtriAccesi = (s: Scelte): number =>
  s.acceso ? s.spenti.length + [s.mai, s.buoni, s.adatti].filter(Boolean).length : 0

// One object: its region or its dot, and its label.
function Oggetto({ o, scelto }: { o: Disegnato; scelto: boolean }) {
  return (
    <g
      className="al-plan__oggetto"
      data-gruppo={o.gruppo}
      data-scelto={scelto}
      style={
        { "--oggetto-colore": tinta(o.gruppo), "--opacita": o.tenue ? 0.3 : 1 } as CSSProperties
      }
    >
      {o.forma ? (
        <ellipse
          rx={o.forma.a}
          ry={o.forma.b}
          transform={`translate(${o.x.toFixed(1)} ${o.y.toFixed(1)}) rotate(${o.forma.giro.toFixed(1)})`}
        />
      ) : (
        <circle cx={o.x} cy={o.y} r={3} className="al-plan__oggetto-punto" />
      )}
      {o.sigla && (
        <text x={o.sigla.x} y={o.sigla.y} textAnchor="middle">
          {o.sigla.testo}
        </text>
      )}
    </g>
  )
}

/** The catalogue's objects over the photo, under the field (carta.md, "Cosa c'e' qui"): regions
 *  only indicative, dark nebulae dashed. */
export function OggettiSulCielo({ o }: { o: Oggetti }) {
  return (
    <g data-oggetti="cielo">
      {/* the first in front: drawn last */}
      {[...o.segnati].reverse().map((x) => (
        <Oggetto key={x.key} o={x} scelto={x.key === o.scelto?.key} />
      ))}
    </g>
  )
}

/** Why a switch of "Mostra solo" is off or what it does, a line each. */
function note(o: Oggetti): string {
  return [
    o.archivioVuoto && t("planner.sky.keep.never.empty"),
    o.stato === "no_site" && t("planner.sky.keep.good.noSite"),
    o.stato === "pending" && t("planner.sky.keep.good.pending"),
    o.scelte.buoni && conStanotte(o) && t("planner.sky.keep.good.note"),
    !o.conSetup && t("planner.sky.keep.fits.noSetup"),
    o.scelte.adatti && o.conSetup && t("planner.sky.keep.fits.note"),
  ]
    .filter(Boolean)
    .join(" ")
}

// tonight's sky is written, for home
const conStanotte = (o: Oggetti) => o.stato !== "no_site" && o.stato !== "pending"

/** What the legends of the photo and of the dome share: the switches, and how to change them. */
type ConScelte = Pick<Oggetti, "scelte" | "cambia">

/** How many objects on the sky: from few and large to all that fit. */
export function Quanti({ o }: { o: ConScelte }) {
  const detto = `${numero(o.scelte.quanti)}%`
  return (
    <label className="al-colonna al-spazio-2">
      <span className="al-riga al-riga--estesa al-tra al-testo al-testo--piccolo">
        <span className="al-testo al-testo--tenue">{t("planner.sky.objects.many")}</span>
        <span className="al-testo--di-fila">{detto}</span>
      </span>
      <input
        type="range"
        className="al-cursore"
        aria-label={t("planner.sky.objects.many")}
        aria-valuetext={detto}
        min={10}
        max={100}
        step={10}
        value={o.scelte.quanti}
        onChange={(e) => o.cambia({ quanti: Number(e.target.value) })}
      />
    </label>
  )
}

/** The groups of catalogues with their colours, each one a switch. */
export const vociDeiGruppi = ({ scelte: s, cambia }: ConScelte): GruppoFiltri => ({
  l: t("planner.sky.group"),
  forma: "spunta",
  opz: GRUPPI.map((g) => ({
    l: t(`planner.sky.group.${g}` as Chiave),
    colore: tinta(g),
    sel: !s.spenti.includes(g),
    on: () =>
      cambia({
        spenti: s.spenti.includes(g) ? s.spenti.filter((x) => x !== g) : [...s.spenti, g],
      }),
  })),
})

/** The legend, that is the filter too: everything on or off, a group each, and the three
 *  "Mostra solo". */
export function LegendaDegliOggetti({ o, stretto }: { o: Oggetti; stretto: boolean }) {
  const { scelte: s, cambia } = o
  if (!o.attivo) return null
  const interruttore: GruppoFiltri[] = [
    {
      l: t("planner.sky.objects"),
      forma: "interruttore",
      opz: [
        {
          l: t("planner.sky.objects.on"),
          sel: s.acceso,
          on: () => cambia({ acceso: !s.acceso }),
        },
      ],
    },
  ]
  const gruppi: GruppoFiltri[] = [
    vociDeiGruppi(o),
    {
      l: t("planner.sky.keep"),
      misura: "piccola",
      opz: [
        {
          l: t("planner.sky.keep.never"),
          sel: s.mai,
          no: o.archivioVuoto,
          on: () => cambia({ mai: !s.mai }),
        },
        {
          l: t("planner.sky.keep.good"),
          sel: s.buoni,
          no: !conStanotte(o),
          on: () => cambia({ buoni: !s.buoni }),
        },
        {
          l: t("planner.sky.keep.fits"),
          sel: s.adatti,
          no: !o.conSetup,
          on: () => cambia({ adatti: !s.adatti }),
        },
      ],
      nota: note(o),
    },
  ]
  return (
    <section
      aria-label={t("planner.sky.objects")}
      data-stretto={stretto}
      className="al-pannello al-pannello--sopra al-plan__legenda-cielo al-entra"
    >
      <Filtri gruppi={interruttore} />
      {s.acceso && (
        <>
          <Quanti o={o} />
          <Filtri gruppi={gruppi} />
        </>
      )}
    </section>
  )
}

/** The setup in use: its name, and the largest mosaic a side. */
interface SetupDelCielo {
  nome: string
  massimo: number
}

/** How it sits in the setup's field: "entra", "mosaico 2 x 3", "oltre 6 x 6 pannelli". */
function nelCampo(o: OggettoSotto, massimo: number): string {
  const griglia = (c: number, r: number) => t("planner.frame.mosaic.grid", { c, r })
  if (!o.mosaic) return t("planner.sky.here.tooLarge", { m: griglia(massimo, massimo) })
  const { cols, rows } = o.mosaic
  if (cols * rows === 1) return t("planner.frame.fitShort.fits")
  return t("planner.sky.here.mosaic", { m: griglia(cols, rows) })
}

/** What stands for a number of tonight that is not there: why, when it is known. */
function senzaStanotte(stato: Oggetti["stato"]): string {
  if (stato === "no_site") return t("state.noSite.word")
  return stato === "pending" ? t("planner.sky.here.pending") : "\u{2014}"
}

/** The night's highest: "45 deg alle 23:10", under the horizon, or why it is not known. */
function altezzaDiStanotte(o: OggettoSotto, senza: string): string {
  const { highest_alt: alt, highest_at: at } = o.row
  if (alt === null || at === null) return senza
  if (alt <= 0) return t("planner.card.below")
  return t("planner.card.highest.v", { alt: gradi(alt), ora: oraDelSito(at) })
}

// One object's card: what it is, tonight, the archive, the field, and the way to frame it.
function Scheda({
  o,
  stato,
  setup,
  onInquadra,
}: {
  o: OggettoSotto
  /** Tonight's sky, for home. */
  stato: Oggetti["stato"]
  setup: SetupDelCielo | null
  /** Null: it is the one framed. */
  onInquadra: (() => void) | null
}) {
  const r = o.row
  const senza = senzaStanotte(stato)
  const righe = [
    { l: t("planner.card.highest"), v: altezzaDiStanotte(o, senza) },
    {
      l: t("planner.criteria.order.hours"),
      v: r.visible_min === null ? senza : oreEMinuti(r.visible_min * 60),
    },
    {
      l: t("planner.list.shots"),
      v: r.shot
        ? oreOSenzaDurata(r.shot.integration_s, r.shot.untimed)
        : t("planner.sky.here.never"),
    },
    ...(setup && o.size_major_arcmin !== null
      ? [{ l: setup.nome, v: nelCampo(o, setup.massimo) }]
      : []),
  ]
  return (
    <>
      <div className="al-colonna al-spazio-2">
        <span className="al-legenda__voce al-testo al-testo--nota al-testo--tenue">
          <i
            aria-hidden="true"
            className="al-legenda__pallino"
            style={{ "--legenda-colore": tinta(o.group) } as CSSProperties}
          />
          {tipoECostellazione(r)}
        </span>
        <b className="al-testo al-testo--titolo-grande al-testo--normale">{o.label}</b>
        {r.common_name && <span className="al-testo al-testo--testo">{r.common_name}</span>}
        <span className="al-testo al-testo--nota al-testo--tenue">
          {[
            r.name !== o.label && t("planner.sky.here.also", { sigla: r.name }),
            datiDelCatalogo(r.magnitude, r.size_arcmin),
          ]
            .filter(Boolean)
            .join(" \u{00b7} ")}
        </span>
      </div>
      {righe.map((x) => (
        <span
          key={x.l}
          className="al-riga al-riga--estesa al-tra al-spazio-4 al-testo al-testo--piccolo"
        >
          <span className="al-testo al-testo--tenue">{x.l}</span>
          <span className="al-comune__testo-34 al-testo--di-fila">{x.v}</span>
        </span>
      ))}
      {onInquadra && (
        <button type="button" className="al-bottone al-bottone--pieno" onClick={onInquadra}>
          {t("planner.sky.here.frame")}
        </button>
      )}
    </>
  )
}

// The list of what is under the point, the largest first: each opens its card.
function Elenco({ trovati, apri }: { trovati: OggettoSotto[]; apri: (key: string) => void }) {
  return (
    <>
      <span className="al-testo al-testo--nota al-testo--tenue">
        {t("planner.sky.here.count", { n: numero(trovati.length) })}
      </span>
      {trovati.map((o) => (
        <button
          key={o.key}
          type="button"
          className="al-bottone al-bottone--riga al-colonna al-colonna--a-sinistra al-spazio-1 al-testo--pieno"
          onClick={() => apri(o.key)}
        >
          <span className="al-legenda__voce al-testo al-testo--testo">
            <i
              aria-hidden="true"
              className="al-legenda__pallino"
              style={{ "--legenda-colore": tinta(o.group) } as CSSProperties}
            />
            <b className="al-testo--di-fila">{o.label}</b>
            {o.row.common_name}
          </span>
          <span className="al-testo al-testo--nota al-testo--tenue">
            {[tipoECostellazione(o.row), datiDelCatalogo(null, o.row.size_arcmin)]
              .filter(Boolean)
              .join(" \u{00b7} ")}
          </span>
        </button>
      ))}
    </>
  )
}

/** What is found, and what its cards need. */
interface DaMostrare {
  o: Oggetti
  setup: SetupDelCielo | null
  /** The object framed now. */
  inquadrato: string
  onInquadra: ((key: string) => void) | undefined
}

// What is under the point: the error, one card, the list, or nothing and it says so.
function Trovati({ o, setup, inquadrato, onInquadra }: DaMostrare) {
  const { errore, scelto, trovati = [] } = o
  if (errore) return <Avviso segno="!" titolo={maiuscola(t("state.unreachable"))} />
  if (scelto)
    return (
      <Scheda
        o={scelto}
        stato={o.stato}
        setup={setup}
        onInquadra={onInquadra && scelto.key !== inquadrato ? () => onInquadra(scelto.key) : null}
      />
    )
  if (trovati.length > 0) return <Elenco trovati={trovati} apri={o.apri} />
  return <Avviso segno="?" titolo={t("planner.sky.here.none")} />
}

// The head: the way back to the list, when the card came from one, and the close button.
function Testa({ o, onChiudi }: { o: Oggetti; onChiudi: () => void }) {
  return (
    <div className="al-riga al-tra al-spazio-3">
      {o.scelto && (o.trovati?.length ?? 0) > 1 ? (
        <button type="button" className="al-bottone al-bottone--testo" onClick={() => o.apri(null)}>
          {t("planner.sky.here.all")}
        </button>
      ) : (
        <b className="al-testo al-testo--testo">{t("planner.sky.here")}</b>
      )}
      <button
        type="button"
        className="al-bottone al-bottone--icona al-bottone--tenue al-fisso"
        onClick={onChiudi}
        aria-label={t("action.close")}
      >
        {"\u00d7"}
      </button>
    </div>
  )
}

/** "Cosa c'e' qui": what is under the point tapped, one card or the list; nothing until asked. */
export function CosaCeQui({
  o,
  setup,
  inquadrato,
  stretto,
  onChiudi,
  onInquadra,
}: DaMostrare & {
  /** The commands take two rows: under them. */
  stretto: boolean
  onChiudi: () => void
}) {
  const riquadro = useRef<HTMLElement>(null)
  const tasti = o.qui?.tasti === true
  const pronto = o.trovati !== undefined
  useEffect(() => {
    if (tasti && pronto) riquadro.current?.focus()
  }, [tasti, pronto])
  if (!o.qui && o.riprova)
    return (
      <div data-stretto={stretto} className="al-plan__qui al-entra">
        <NonDisponibile
          tipo="blocco"
          formato="telefono"
          titolo={t("planner.sky.objects.failed")}
          riprova={o.riprova}
        />
      </div>
    )
  if (!o.qui || (!pronto && !o.errore)) return null
  return (
    <aside
      ref={riquadro}
      tabIndex={-1}
      aria-label={t("planner.sky.here")}
      data-stretto={stretto}
      className="al-pannello al-pannello--sopra al-plan__qui al-entra"
    >
      <Testa o={o} onChiudi={onChiudi} />
      <Trovati o={o} setup={setup} inquadrato={inquadrato} onInquadra={onInquadra} />
    </aside>
  )
}
