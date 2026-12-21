import type { CSSProperties } from "react"

import { gesto } from "./componenti/gesto"
import { Pillola } from "./componenti/Pillola"
import { PillolaScelta } from "./componenti/PillolaScelta"
import type { components } from "./api/schema"
import { type Chiave, numero, oreEMinuti, t, maiuscola } from "./i18n"
import { type Icona, SPRITE } from "./iconeDeiPezzi"

// Every OpenAPI schema; the gear index picks GearList and InstrumentOnPage from it.
type Schema = components["schemas"]
// Answer of `GET /gear` that the index counts its groups and rigs from.
type Pagina = Schema["GearList"]
// A piece of gear, counted into its kind's group in the index.
type Pezzo = Schema["InstrumentOnPage"]

/** What the detail shows: a rig by id, or a group by kind (`filter` for the filters). */
export type Scelta = { setup: number } | { gruppo: Gruppo }
/** A group of the gear index: one per piece kind, plus the filters. */
export type Gruppo = Pezzo["kind"] | "filter"

// [T] Attrezzatura.dc.html `GRUPPI` (426) and `ICT` (423): order, title and icon of each group
export const GRUPPI: { kind: Gruppo; titolo: Chiave; icona: Icona }[] = [
  { kind: "optics", titolo: "gear.kind.optics", icona: "ottica" },
  { kind: "camera", titolo: "ui.word.cameras", icona: "camera" },
  { kind: "mount", titolo: "gear.kind.mount", icona: "montatura" },
  { kind: "reducer", titolo: "gear.kind.reducer", icona: "riduttore" },
  { kind: "filter_wheel", titolo: "gear.kind.filter_wheel", icona: "ruota" },
  { kind: "guide_scope", titolo: "gear.kind.guide_scope", icona: "guida" },
  { kind: "oag", titolo: "gear.kind.oag", icona: "oag" },
  { kind: "guide_camera", titolo: "gear.kind.guide_camera", icona: "camguida" },
  { kind: "focuser", titolo: "gear.kind.focuser", icona: "focheggiatore" },
  { kind: "spacer", titolo: "gear.slot.spacer", icona: "dist" },
  { kind: "filter", titolo: "ui.word.filters", icona: "filtro" },
]

/** The groups that have something, in board order; an empty group is not drawn. */
export function gruppiDi(
  pagina: Pagina,
): { kind: Gruppo; titolo: Chiave; icona: Icona; quanti: number }[] {
  return GRUPPI.map((g) => ({
    ...g,
    quanti:
      g.kind === "filter"
        ? pagina.filters.length
        : pagina.instruments.filter((p) => p.kind === g.kind).length,
  })).filter((g) => g.quanti > 0)
}

/** The first thing the detail shows: the most used rig, else the first group (board `preset`). */
export function primaScelta(pagina: Pagina): Scelta | null {
  const rig = pagina.rigs[0]
  if (rig) return { setup: rig.id }
  const g = gruppiDi(pagina)[0]
  return g ? { gruppo: g.kind } : null
}

/** Is `scelta` still on the page (a rig merged away, a group emptied)? */
export function esiste(pagina: Pagina, scelta: Scelta): boolean {
  if ("setup" in scelta) return pagina.rigs.some((r) => r.id === scelta.setup)
  return gruppiDi(pagina).some((g) => g.kind === scelta.gruppo)
}

export const DA_INDICARE = "○" // glifo-ok: the board's "to say" sign (riga-11, riga-21, riga-23)

/** A setup's parts still to say, in the index and in the setup's own card. */
export function PartiDaIndicare({
  n,
  classe,
  dimensione,
}: {
  n: number
  classe: string
  dimensione?: "micro"
}) {
  return (
    <Pillola esito="contorno" classe={classe} {...(dimensione ? { dimensione } : {})}>
      <span aria-hidden="true">{DA_INDICARE}</span>
      {t("gear.slotsMissing", { n: numero(n) })}
    </Pillola>
  )
}

/**
 * The index of the Gear page (board v139): *Setup* as cards, with hours, focal, bar and the ten
 * parts as ticks, and *Componenti* as pills, one per group. On the phone nothing is marked chosen:
 * the detail opens full page.
 */
export function Indice({
  pagina,
  scelta,
  telefono,
  onScegli,
}: {
  pagina: Pagina
  scelta: Scelta | null
  telefono: boolean
  onScegli: (s: Scelta) => void
}) {
  const gruppi = gruppiDi(pagina)
  const suSetup = (id: number) =>
    !telefono && scelta !== null && "setup" in scelta && scelta.setup === id
  const suGruppo = (k: Gruppo) =>
    !telefono && scelta !== null && "gruppo" in scelta && scelta.gruppo === k
  return (
    <nav className="al-attr__colonna-1" aria-label={t("gear.index")}>
      {pagina.rigs.length > 0 && (
        <section className="al-conf__fin" aria-labelledby="ix-cor">
          <header className="al-attr__riga-4">
            <h2 className="al-testo al-testo--grande al-testo--forte" id="ix-cor">
              {t("gear.rigs")}
            </h2>
            <span className="al-testo al-testo--testo al-testo--tenue">
              {numero(pagina.rigs.length)}
            </span>
          </header>
          <ul className="al-attr__centro-1">
            {pagina.rigs.map((r) => (
              <li key={r.id} className="al-riga al-riga--estesa al-riducibile">
                <CartaSetup
                  setup={r}
                  su={suSetup(r.id)}
                  onScegli={() => onScegli({ setup: r.id })}
                />
              </li>
            ))}
          </ul>
        </section>
      )}
      {gruppi.length > 0 && (
        <section className="al-conf__fin" aria-labelledby="ix-comp">
          <header className="al-attr__riga-4">
            <h2 className="al-testo al-testo--grande al-testo--forte" id="ix-comp">
              {t("gear.components")}
            </h2>
            <span className="al-testo al-testo--testo al-testo--tenue">
              {numero(pagina.instruments.length + pagina.filters.length)}
            </span>
          </header>
          <PillolaScelta
            forma="pillole"
            classe="al-a-capo"
            etichetta={t("gear.components")}
            opzioni={gruppi.map((g) => ({
              l: maiuscola(t(g.titolo)),
              icona: SPRITE[g.icona],
              c: numero(g.quanti),
              sel: suGruppo(g.kind),
              on: () => onScegli({ gruppo: g.kind }),
            }))}
          />
        </section>
      )}
    </nav>
  )
}

// Card of a setup in the Gear index: title, optics and camera, integration, focal length, bar.
function CartaSetup({
  setup: r,
  su,
  onScegli,
}: {
  setup: Schema["RigOnPage"]
  su: boolean
  onScegli: () => void
}) {
  const contato = r.counted && r.integration_s !== null
  const titolo = r.title
  return (
    <a
      className="al-tessera al-attr__setup"
      href="#"
      onClick={gesto(onScegli)}
      aria-current={su ? "true" : undefined}
    >
      <span className="al-colonna al-spazio-2 al-riducibile">
        <span className="al-attr__blocco-4 al-testo al-testo--medio al-testo--forte" title={titolo}>
          {titolo}
        </span>
        <ul className="al-attr__colonna-5">
          {[r.optics ?? t("gear.rig.noOptics"), r.camera ?? t("gear.rig.noCamera")].map((x, i) => (
            <li
              key={i}
              className="al-attr__riga-6 al-testo--tenue al-testo al-testo--piccolo"
              title={x}
            >
              <span className="al-attr__tondo-2 al-tondo" aria-hidden="true" />
              <span className="al-attr__blocco-5 al-puntini">{x}</span>
            </li>
          ))}
        </ul>
      </span>
      <span className="al-flessibile" />
      <span className="al-attr__riga-7">
        <span
          className={
            contato
              ? "al-testo al-testo--leggero al-testo--compatto al-testo--di-fila al-testo--numero"
              : "al-testo al-testo--leggero al-testo--compatto al-testo--di-fila al-testo--testo"
          }
        >
          {contato ? oreEMinuti(r.integration_s ?? 0) : t("gear.counting")}
        </span>
        {r.focal_mm !== null && (
          <span className="al-testo al-testo--piccolo al-testo--di-fila al-testo--tenue">
            {t("gear.focal", { mm: numero(r.focal_mm) })}
          </span>
        )}
      </span>
      {contato && r.bar_pct !== null && (
        <span className="al-attr__riga-8 al-fondo--traccia al-angolo-1" aria-hidden="true">
          <span
            className="al-attr__blocco-6 al-fondo--accento al-angolo-1 al-attr__blocco-1"
            data-an="barra"
            style={{ "--attr-width": `${r.bar_pct}%` } as CSSProperties}
          />
        </span>
      )}
      <span className="al-attr__riga-9">
        <span className="al-riga al-riga--estesa al-spazio-1" aria-hidden="true">
          {r.slots.map((s) => (
            <span
              key={s.kind}
              className="al-attr__blocco-7 al-angolo-1"
              data-vuoto={s.filled ? "false" : "true"}
            />
          ))}
        </span>
        {r.slots_missing > 0 && (
          <PartiDaIndicare n={r.slots_missing} classe="al-attr__riga-11" dimensione="micro" />
        )}
      </span>
    </a>
  )
}
