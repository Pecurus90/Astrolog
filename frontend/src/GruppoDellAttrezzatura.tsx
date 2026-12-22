import type { CSSProperties, ReactNode } from "react"

import { GRUPPI, type Gruppo } from "./AttrezzaturaIndice"
import { gesto } from "./componenti/gesto"
import { Icona } from "./componenti/Icona"
import { Pillola } from "./componenti/Pillola"
import type { TintaDelFiltro } from "./componenti/PillolaScelta"
import type { Formato } from "./componenti/Tema"
import { elencoDeiDati } from "./datiDelPiano"
import { SPRITE } from "./iconeDeiPezzi"
import { tintaDi, vuotoDi } from "./MisureDati"
import { ModuloDelFiltro } from "./ModuloDelFiltro"
import { ModuloDelPezzo } from "./ModuloDelPezzo"
import { type Voce, vociDellaScheda } from "./vociDellaScheda"
import type {
  FilterOnPage as Filtro,
  GearList as Pagina,
  InstrumentOnPage as Pezzo,
} from "./api/tipi"
import { type Chiave, alPiu, maiuscola, numero, oreEMinuti, t } from "./i18n"

/** "Nessun setup lo porta", per genere: l'aggettivo segue lo strumento. */
const SENZA_SETUP: Partial<Record<Pezzo["kind"], Chiave>> = {
  mount: "state.noRig.feminine",
  reducer: "state.noRig.masculine",
  guide_scope: "state.noRig.feminine",
  oag: "state.noRig.feminine",
  spacer: "state.noRig.masculine",
}

// only a real band is shown as one: UNKNOWN, OSC, DUO_HAOIII are codes, not words
const BANDE_VERE = ["L", "R", "G", "B", "HA", "HB", "OIII", "SII"]

// A filter card entry, with the band's colour dot when the entry is a band.
interface VoceConPallino extends Voce {
  pallino?: TintaDelFiltro
}

/** The filter's card in one row: the bands with their colour, then its sheet (board `voce`). */
function vociDelFiltro(f: Filtro): VoceConPallino[] {
  // no band written: the one its name gives, as the board shows every filter with its band
  const nome = f.passband && BANDE_VERE.includes(f.passband) ? f.passband : null
  const scritte = f.bands.length || !nome ? f.bands : [{ band: nome, width_nm: null }]
  const voci: VoceConPallino[] = scritte.map((b) => ({
    v:
      b.width_nm === null
        ? t("gear.band.noWidth", { banda: b.band })
        : t("gear.band", { banda: b.band, nm: alPiu(b.width_nm, 2) }),
    calc: false,
    pallino: tintaDi(b.band),
  }))
  const sp = (v: string) => voci.push({ v, calc: false })
  if (f.filter_size) sp(t(`gear.size.${f.filter_size}`))
  if (f.mounted !== null) sp(t(f.mounted ? "gear.spec.mounted" : "gear.spec.unmounted"))
  if (f.fast_optics) sp(t("gear.spec.fast"))
  if (f.thickness_mm !== null) sp(t("gear.spec.thickness", { mm: alPiu(f.thickness_mm, 2) }))
  return voci
}

/** How much it served (board `usoT`): hours with the bar, or why there are none. */
function Uso({ cosa, onMontatura }: { cosa: Pezzo | Filtro; onMontatura?: () => void }) {
  if (!cosa.counted)
    return (
      <span className="al-riga al-spazio-3 al-testo al-testo--testo al-testo--tenue">
        <span className="al-in-corso--punto" aria-hidden="true" />
        {t("gear.counting")}
      </span>
    )
  const perche = "no_hours" in cosa ? cosa.no_hours : null
  if (perche === "no_rig" && "kind" in cosa) {
    return (
      <>
        <Segno testo={t(SENZA_SETUP[cosa.kind] ?? "gear.noHours")} />
        {onMontatura && (
          <a
            href="#"
            role="button"
            onClick={gesto(onMontatura)}
            className="al-bottone al-bottone--testo al-bottone--a-filo al-attr__blocco-9"
          >
            {t("gear.mount.select")}
          </a>
        )}
      </>
    )
  }
  // no frame yet is not an hour (board `ore: 'file'` for a piece written by hand)
  if (perche !== null || cosa.integration_s === null || cosa.frames === 0) {
    return <Segno testo={t("gear.noHours")} nonIndicato />
  }
  return (
    <>
      <span className="al-testo al-testo--titolo-grande al-testo--di-fila">
        {oreEMinuti(cosa.integration_s)}
      </span>
      {cosa.bar_pct !== null && (
        <span className="al-attr__riga-33 al-fondo--traccia al-angolo-1" aria-hidden="true">
          <span
            className="al-attr__riquadro-3 al-fondo--accento al-angolo-1 al-attr__blocco-1"
            data-an="barra"
            style={{ "--attr-width": `${cosa.bar_pct}%` } as CSSProperties}
          />
        </span>
      )}
    </>
  )
}

// A status round followed by its words: no rig carries it, or not named in the files.
function Segno({ testo, nonIndicato = false }: { testo: string; nonIndicato?: boolean }) {
  return (
    <span className="al-riga al-spazio-3 al-testo al-testo--testo al-testo--tenue">
      <span
        className={
          nonIndicato
            ? "al-attr__tondo-18 al-bordo--tenue al-tondo al-attr__tondo-18--non-indicato"
            : "al-attr__tondo-18 al-bordo--tenue al-tondo"
        }
        aria-hidden="true"
      />
      {testo}
    </span>
  )
}

/** One row of the group (board `grp.voci`): the sign, Modifica, name, card, use, and its form. */
function Riga({
  chiave,
  nome,
  sub,
  aMano,
  manca = [],
  segno,
  voci,
  uso,
  aperto,
  cercato,
  onApri,
  modulo,
}: {
  /** What its card lacks for the night plans of its setups. */
  manca?: string[]
  chiave: string
  nome: string
  sub: string
  aMano: boolean
  segno: ReactNode
  voci: VoceConPallino[]
  uso: ReactNode
  aperto: boolean
  cercato: string | null
  onApri: () => void
  modulo: ReactNode
}) {
  return (
    <li
      className="al-attr__colonna-24 al-interno al-attr__blocco-15"
      data-an="riga"
      data-aperto={aperto ? "true" : "false"}
      id={`pezzo-${chiave}`}
      aria-current={chiave === cercato ? "true" : undefined}
    >
      <span className="al-riga al-spazio-4 al-riducibile">
        {segno}
        <span className="al-flessibile" />
        <a
          className="al-bottone al-bottone--contorno"
          href="#"
          role="button"
          aria-expanded={aperto ? "true" : "false"}
          aria-label={t("gear.edit.label", { nome })}
          onClick={gesto(onApri)}
          data-pieno={aperto ? "true" : "false"}
        >
          {t("action.edit")}
        </a>
      </span>
      <span className="al-colonna al-colonna--a-sinistra al-spazio-2 al-riducibile">
        <span className="al-testo al-testo--medio al-testo--forte">{nome}</span>
        {sub && <span className="al-testo al-testo--piccolo al-testo--tenue">{sub}</span>}
        {aMano && (
          <Pillola esito="contorno" classe="al-attr__pillola-1" testo={t("gear.declared")} />
        )}
        {manca.length > 0 && (
          // a line, not a pill: the list wraps, a pill would cut it
          <span className="al-riga al-riga--in-alto al-spazio-3 al-testo al-testo--piccolo">
            <Pillola forma="segno" esito="mancante" />
            {t("gear.plan.piece", {
              elenco: elencoDeiDati(manca.map((what) => ({ what, position: null }))),
            })}
          </span>
        )}
      </span>
      <span className="al-riga al-riga--estesa al-a-capo al-spazio-2 al-riducibile">
        {voci.map((x) => (
          <span
            key={x.v}
            className="al-attr__riga-32 al-fondo--carta al-angolo-pillola al-testo al-testo--piccolo"
          >
            {x.pallino && (
              <span
                className="al-legenda__pallino"
                aria-hidden="true"
                data-vuoto={vuotoDi(x.pallino)}
                style={{ "--legenda-colore": x.pallino.fondo } as CSSProperties}
              />
            )}
            <span
              className="al-sottolinea al-attr__testo-2"
              data-calcolato={x.calc ? "true" : "false"}
            >
              {x.v}
            </span>
            {x.calc && <span className="al-testo al-testo--tenue">{t("gear.rig.computed")}</span>}
          </span>
        ))}
      </span>
      <span className="al-attr__colonna-26">{uso}</span>
      {modulo}
    </li>
  )
}

// Brand and model under a piece's name, the model left out when it is the name itself.
const sottotitolo = (brand: string | null, model: string | null, nome: string) =>
  [brand, model && model !== nome ? model : null].filter(Boolean).join(" · ") // glifo-ok: board separator

/**
 * Il **gruppo di un tipo** nell'Attrezzatura (tavola v139 `grp`): ogni strumento con la scheda
 * intera, le ore con la barra o perche' mancano, "inserito manualmente", e il suo modulo che si
 * apre nella riga; un modulo aperto alla volta.
 */
export function GruppoDellAttrezzatura({
  pagina,
  gruppo,
  formato,
  cercato,
  aperto,
  scansione,
  onApri,
  onMontatura,
}: {
  pagina: Pagina
  gruppo: Gruppo
  formato: Formato
  cercato: string | null
  /** The open row (`strumento-12`, `filtro-3`), null for none. */
  aperto: string | null
  scansione: boolean
  onApri: (riga: string | null) => void
  /** "Seleziona montatura": the rig to choose it on, and the mount. */
  onMontatura: (setup: number, montatura: number) => void
}) {
  const g = GRUPPI.find((x) => x.kind === gruppo)
  const chiudi = () => onApri(null)
  const apri = (k: string) => () => onApri(aperto === k ? null : k)
  const comune = (k: string) => ({ chiave: k, aperto: aperto === k, cercato, onApri: apri(k) })
  const delModulo = { pagina, formato, scansione, onChiudi: chiudi }
  const righe =
    gruppo === "filter"
      ? pagina.filters.map((f) => {
          const k = `filtro-${f.id}`
          const tinta = tintaDi(f.passband ?? undefined)
          return (
            <Riga
              key={k}
              {...comune(k)}
              nome={f.name}
              sub={sottotitolo(f.brand, f.model, f.name)}
              aMano={false}
              segno={
                <span
                  className="al-attr__tondo-13 al-tondo al-attr__blocco-2 al-sfondo"
                  aria-hidden="true"
                  data-vuoto={vuotoDi(tinta)}
                  style={{ "--sfondo": tinta.fondo } as CSSProperties}
                />
              }
              voci={vociDelFiltro(f)}
              uso={<Uso cosa={f} />}
              modulo={aperto === k && <ModuloDelFiltro filtro={f} {...delModulo} />}
            />
          )
        })
      : pagina.instruments
          .filter((p) => p.kind === gruppo)
          .map((p) => {
            const k = `strumento-${p.id}`
            const setup = p.rig_for_mount
            return (
              <Riga
                key={k}
                {...comune(k)}
                nome={p.name}
                sub={sottotitolo(p.brand, p.model, p.name)}
                aMano={!p.detected}
                manca={p.plan_missing}
                segno={
                  <span className="al-attr__tondo-14 al-fondo--carta al-tondo" aria-hidden="true">
                    {g && <Icona nome={SPRITE[g.icona]} classe="al-icona--grande" />}
                  </span>
                }
                voci={vociDellaScheda(p)}
                uso={
                  <Uso
                    cosa={p}
                    {...(setup !== null ? { onMontatura: () => onMontatura(setup, p.id) } : {})}
                  />
                }
                modulo={aperto === k && <ModuloDelPezzo pezzo={p} {...delModulo} />}
              />
            )
          })
  return (
    <section className="al-attr__colonna-23 al-fondo--carta al-angolo-5" aria-labelledby="dt-grp">
      <header className="al-riga al-riga--base al-spazio-4">
        <h2
          className={
            formato === "telefono"
              ? "al-testo al-testo--forte al-testo--titolo"
              : "al-testo al-testo--forte al-testo--titolo-grande"
          }
          id="dt-grp"
        >
          {maiuscola(t(g?.titolo ?? "gear.components"))}
        </h2>
        <span className="al-testo al-testo--medio al-testo--tenue">{numero(righe.length)}</span>
      </header>
      <ul
        className="al-attr__centro-4 al-attr__voci"
        aria-label={maiuscola(t(g?.titolo ?? "gear.components"))}
      >
        {righe}
      </ul>
    </section>
  )
}
