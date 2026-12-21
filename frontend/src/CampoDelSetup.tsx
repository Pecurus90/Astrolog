import type { CSSProperties } from "react"

import { Pillola } from "./componenti/Pillola"
import { anello } from "./anelloDeiFiltri"
import type { GearList as Pagina, RigOnPage as Setup } from "./api/tipi"
import { contiDelSetup } from "./contiDelSetup"
import { decimali, numero, t, maiuscola } from "./i18n"
import { tintaDi, vuotoDi } from "./MisureDati"

// [T] Attrezzatura.dc.html `anello` (443): the paper thread between two slices, in percent
const FILO = 0.8
// [T] Attrezzatura.dc.html `stretto` (330): the comparison frame's width, about, in px
const RIQUADRO_PX = 340
// [T] Attrezzatura.dc.html `stretto` (330): one letter of a name, about, in px
const LETTERA_PX = 6.3
// [T] Attrezzatura.dc.html `stretto` (330): the box's margin around its name, in px
const MARGINE_PX = 14
// the frame's height: the sheet's `al-attr__riquadro-2` is 3/2
const ALTO_PX = (RIQUADRO_PX * 2) / 3
// one line of a name in the frame (`al-testo--nota`), about, in px: closer names overlap
const LINEA_PX = 14

/** One rig's box in the comparison, in percent of the frame, from the API. */
type Riquadro = Pagina["fields"][number]

/** Two names on the same side (the board alternates top and bottom) that fall on each other. */
function accavallate(riquadri: Riquadro[], titolo: (id: number) => string) {
  const x = (b: Riquadro) => ((100 - b.width_pct) / 200) * RIQUADRO_PX
  return riquadri.some((a, i) =>
    riquadri.slice(i + 2).some((b, j) => {
      if (j % 2 !== 0) return false
      const dy = (Math.abs(a.height_pct - b.height_pct) / 200) * ALTO_PX
      const [prima, poi] = x(a) <= x(b) ? [a, b] : [b, a]
      return dy < LINEA_PX && x(poi) - x(prima) < titolo(prima.rig_id).length * LETTERA_PX
    }),
  )
}

/**
 * La colonna destra del dettaglio di un setup (tavola v139, 77-97): il **Campo** misurato sul cielo
 * col confronto fra i setup e la Luna, i **Dati del setup** dalle schede, l'anello dei **Filtri**.
 * Riquadri, Luna e fette arrivano in percento dall'API: qui si disegnano.
 */
export function CampoDelSetup({ pagina, setup }: { pagina: Pagina; setup: Setup }) {
  return (
    <>
      <Campo pagina={pagina} setup={setup} />
      {setup.numbers && <Dati setup={setup} conti={setup.numbers} />}
      <Filtri setup={setup} />
    </>
  )
}

// Field of view of a setup: sides and sky-measured scale, its frame beside the others and the Moon.
function Campo({ pagina, setup: r }: { pagina: Pagina; setup: Setup }) {
  const misurato = r.scale_arcsec_px !== null
  const suCornice = pagina.fields.some((b) => b.rig_id === r.id)
  return (
    <section
      className="al-attr__colonna-14 al-fondo--carta al-angolo-5"
      aria-label={maiuscola(t("gear.field.word"))}
    >
      {misurato ? (
        <>
          <span className="al-testo al-testo--testo al-testo--tenue">{t("gear.field.word")}</span>
          {r.width_deg !== null && r.height_deg !== null && (
            <span
              className="al-testo al-testo--leggero al-testo--compatto al-testo--numero"
              data-an="big"
            >
              {t("gear.field.sides", {
                larghezza: decimali(r.width_deg, 2),
                altezza: decimali(r.height_deg, 2),
              })}
            </span>
          )}
          <span className="al-testo al-testo--testo">
            <b className="al-testo al-testo--forte">{decimali(r.scale_arcsec_px ?? 0, 2)}</b>{" "}
            <span className="al-testo al-testo--tenue">
              {t("gear.field.scaleFromSky", { n: r.scale_arcsec_px ?? 0 })}
            </span>
          </span>
        </>
      ) : (
        <span className="al-attr__riga-25 al-testo al-testo--testo al-testo--tenue">
          <span
            className="al-attr__tondo-7 al-bordo--tenue-tratteggio al-tondo"
            aria-hidden="true"
          />
          {t("gear.noScale")}
        </span>
      )}
      {suCornice && pagina.moon_width_pct !== null && (
        <Confronto pagina={pagina} setup={r} luna={pagina.moon_width_pct} />
      )}
    </section>
  )
}

// The rigs' frames one over the other and the Moon; names too long for a frame go to a legend.
function Confronto({ pagina, setup: r, luna }: { pagina: Pagina; setup: Setup; luna: number }) {
  const setup = new Map(pagina.rigs.map((x) => [x.id, x]))
  const titolo = (id: number) => setup.get(id)?.title ?? ""
  const stretto =
    pagina.fields.some(
      (b) => titolo(b.rig_id).length * LETTERA_PX + MARGINE_PX > (b.width_pct / 100) * RIQUADRO_PX,
    ) || accavallate(pagina.fields, titolo)
  const confronto = t(
    pagina.fields.length > 1 ? "gear.field.compare" : "gear.field.compare.alone",
    { nome: r.title },
  )
  return (
    <>
      <div className="al-attr__riquadro-2 al-interno" role="img" aria-label={confronto}>
        {pagina.fields.map((b, k) => (
          <span
            key={b.rig_id}
            className="al-attr__strato-1 al-angolo-1 al-attr__blocco-12"
            title={titolo(b.rig_id)}
            data-on={b.rig_id === r.id ? "true" : "false"}
            style={
              {
                "--attr-width": `${b.width_pct}%`,
                "--attr-height": `${b.height_pct}%`,
              } as CSSProperties
            }
          >
            <span
              className="al-attr__strato-2 al-testo al-testo--nota al-attr__blocco-13"
              style={
                {
                  "--attr-top": k % 2 ? "auto" : "var(--s-2)",
                  "--attr-bottom": k % 2 ? "var(--s-2)" : "auto",
                } as CSSProperties
              }
            >
              {stretto ? numero(k + 1) : titolo(b.rig_id)}
            </span>
          </span>
        ))}
        <span
          className="al-attr__strato-3 al-attr__blocco-1"
          style={{ "--attr-width": `${luna}%` } as CSSProperties}
        >
          <span className="al-attr__tondo-8 al-tondo" />
          <span className="al-attr__strato-4 al-testo al-testo--nota al-testo--forte al-testo--di-fila">
            {t("gear.field.moon")}
          </span>
        </span>
      </div>
      {stretto && (
        <ul
          aria-label={t("gear.field.legend")}
          className="al-attr__legenda al-testo al-testo--nota"
        >
          {pagina.fields.map((b, k) => {
            const x = setup.get(b.rig_id)
            return (
              <li
                key={b.rig_id}
                className="al-attr__legenda-riga al-testo al-testo--tenue"
                data-on={b.rig_id === r.id ? "true" : "false"}
              >
                <span
                  aria-hidden="true"
                  className="al-attr__legenda-n al-tondo al-testo al-testo--nota al-testo--forte"
                >
                  {numero(k + 1)}
                </span>
                <span className="al-attr__legenda-nome al-puntini">{titolo(b.rig_id)}</span>
                {x && x.width_deg !== null && x.height_deg !== null && (
                  <span className="al-attr__legenda-dim al-comune__testo-72">
                    {t("gear.field.sides", {
                      larghezza: decimali(x.width_deg, 2),
                      altezza: decimali(x.height_deg, 2),
                    })}
                  </span>
                )}
              </li>
            )
          })}
        </ul>
      )}
    </>
  )
}

// Numbers card of a setup: each measured value with its verdict pill, note or what is missing.
function Dati({ setup, conti }: { setup: Setup; conti: NonNullable<Setup["numbers"]> }) {
  return (
    <section className="al-attr__colonna-15 al-fondo--carta al-angolo-5" aria-labelledby="dt-num">
      <div className="al-attr__colonna-16">
        <h3 className="al-testo al-testo--grande al-testo--forte" id="dt-num">
          {t("gear.numbers")}
        </h3>
      </div>
      <ul className="al-attr__colonna-17" aria-labelledby="dt-num">
        {contiDelSetup(setup, conti).map((k) => (
          <li
            key={k.chiave}
            className="al-attr__colonna-18 al-separato al-separato--riga"
            data-an="riga"
            data-conto={k.chiave}
          >
            <span className="al-attr__riga-26">
              <span className="al-testo al-testo--testo al-testo--tenue">{k.l}</span>
              {k.v && <span className="al-testo al-testo--grande al-testo--di-fila">{k.v}</span>}
            </span>
            {k.pillola && k.esito !== null && (
              <Pillola
                esito={k.esito}
                testo={k.pillola}
                fondo="carta2"
                dimensione="piccola"
                allinea="flex-start"
              />
            )}
            {k.sub && <span className="al-testo al-testo--nota al-testo--tenue">{k.sub}</span>}
            {k.manca && (
              <span className="al-riga al-riga--in-alto al-spazio-3 al-testo al-testo--piccolo al-testo--tenue">
                <span
                  className="al-attr__tondo-9 al-fondo--carta-2 al-tondo al-testo al-testo--nota al-testo--forte al-testo--pieno"
                  aria-hidden="true"
                >
                  ?
                </span>
                <span className="al-comune__blocco-5">{k.manca}</span>
              </span>
            )}
          </li>
        ))}
      </ul>
    </section>
  )
}

// Filters card of a setup: the filters with their band colour and a ring of their share.
function Filtri({ setup }: { setup: Setup }) {
  const fette = setup.parts.flatMap((p) =>
    p.kind === "filter" && p.ring_from !== null && p.ring_to !== null && p.passband !== null
      ? [{ nome: p.name, ring_from: p.ring_from, ring_to: p.ring_to, passband: p.passband }]
      : [],
  )
  if (fette.length === 0) return null
  const nomi = fette.map((f) => f.nome).join(", ")
  return (
    <section
      className="al-attr__colonna-19 al-fondo--carta al-angolo-5"
      aria-labelledby="dt-filtri"
    >
      <div className="al-attr__griglia-2">
        <div className="al-colonna al-spazio-4 al-riducibile">
          <div className="al-colonna al-spazio-2">
            <h3 className="al-testo al-testo--grande al-testo--forte" id="dt-filtri">
              {maiuscola(t("ui.word.filters"))}
            </h3>
            <span className="al-testo al-testo--piccolo al-testo--tenue">{t("gear.ring")}</span>
          </div>
          <ul className="al-attr__colonna-22">
            {fette.map((f) => {
              const tinta = tintaDi(f.passband)
              return (
                <li
                  key={f.nome}
                  className="al-riga al-spazio-3 al-testo al-testo--testo al-testo--forte"
                >
                  <span
                    className="al-comune__tondo-7 al-attr__blocco-2 al-sfondo"
                    aria-hidden="true"
                    data-vuoto={vuotoDi(tinta)}
                    style={{ "--sfondo": tinta.fondo } as CSSProperties}
                  />
                  {f.nome}
                </li>
              )
            })}
          </ul>
        </div>
        <div
          className="al-attr__tondo-11 al-tondo al-attr__blocco-14 al-sfondo"
          role="img"
          aria-label={t("gear.ring.label", { nomi })}
          style={{ "--sfondo": anello(fette, FILO) } as CSSProperties}
        >
          <span className="al-attr__tondo-12 al-fondo--carta al-tondo">
            <span className="al-testo al-testo--numero">{numero(fette.length)}</span>
            <span className="al-testo al-testo--piccolo al-testo--tenue">
              {t(fette.length === 1 ? "kind.filter" : "ui.word.filters")}
            </span>
          </span>
        </div>
      </div>
    </section>
  )
}
