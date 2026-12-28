import { type CSSProperties, Fragment } from "react"

import type { Statistiche } from "./api/statistiche"
import { coloreDelFiltro } from "./componenti/BarraFiltri"
import { Carta } from "./componenti/Carta"
import { decimali, maiuscola, mesiBrevi, nomeDelMese, numero, oreEMinuti, t } from "./i18n"
import { nomeDelFiltro } from "./PianoDellaNotteDati"
import type { ConDati } from "./StatisticheAnno"
import {
  altoDelPezzo,
  type ContenutoDelRiquadro,
  oreIntere,
  oreSullaPila,
  periodo,
  type RigaDelRiquadro,
  type SetupPerId,
} from "./StatisticheDati"
import { ConRiquadro, NessunaRipresa, Testa } from "./StatisticheGrafico"

// The hours per filter, as the backend sends them.
type OrePerFiltro = NonNullable<Statistiche["filters"]>
// A filter of the period.
type FiltroUsato = OrePerFiltro["rows"][number]

// A filter's colour, as every page paints it.
const coloreDi = (r: FiltroUsato | undefined) => coloreDelFiltro(r?.passband ?? undefined)

/** The hours per filter: a stack per month (per year when all show), and the table. */
export function PerFiltro({ dati, colonne }: ConDati & { colonne: number }) {
  const f = dati.filters
  if (!f) return null
  const mensili = dati.chosen?.year !== null
  const mesi = mesiBrevi()
  const detto = (voce: string): ContenutoDelRiquadro | null => {
    const b = f.bars.find((x) => String(x.at) === voce)
    if (!b) return null
    const righe: RigaDelRiquadro[] = b.parts.map((p) => [
      nomeDelFiltro(f.rows[p.row]?.name ?? null),
      oreEMinuti(p.integration_s),
    ])
    if (righe.length > 1) righe.push([t("stats.total"), oreEMinuti(b.integration_s)])
    return { titolo: mensili ? maiuscola(nomeDelMese(b.at)) : String(b.at), righe }
  }
  return (
    <Carta
      colonne={colonne}
      ritardo={280}
      padding="s-6 s-7"
      gap="s-5"
      etichetta={t("stats.filters")}
    >
      <Testa
        titolo={t("stats.filters")}
        sotto={t(mensili ? "stats.filters.monthly" : "stats.filters.yearly")}
      />
      {f.rows.length === 0 ? (
        <NessunaRipresa />
      ) : (
        <div className="al-stat__centro-14">
          <ConRiquadro classe="al-stat__colonna-13" detto={detto}>
            {(accesa) => (
              <>
                <Pile f={f} accesa={accesa} />
                <div
                  className="al-riga al-riga--estesa al-testo al-testo--nota al-testo--tenue al-stat__mesi-filtri"
                  aria-hidden="true"
                >
                  {f.bars.map((b) => (
                    <span key={b.at} className="al-stat__blocco-17 al-testo--centro">
                      {mensili ? mesi[b.at - 1] : b.at}
                    </span>
                  ))}
                </div>
              </>
            )}
          </ConRiquadro>
          <TabellaDeiFiltri righe={f.rows} />
        </div>
      )}
    </Carta>
  )
}

// The stacks, the most used filter at the bottom, with their hours on top.
function Pile({ f, accesa }: { f: OrePerFiltro; accesa: string | null }) {
  const filtri = f.rows
    .map((r) => `${nomeDelFiltro(r.name)} ${oreEMinuti(r.integration_s)}`)
    .join(", ")
  return (
    <div
      className="al-stat__riga-25"
      role="group"
      tabIndex={0}
      aria-label={t("stats.filters.aria", { filtri })}
    >
      {f.bars.map((b) => (
        <span
          key={b.at}
          className="al-stat__colonna-14 al-angolo-2 al-sfondo"
          data-voce={b.parts.length > 0 ? String(b.at) : undefined}
          style={
            {
              "--sfondo": accesa === String(b.at) ? "var(--carta-2)" : "transparent",
            } as CSSProperties
          }
        >
          <span className="al-testo--centro al-testo al-testo--nota al-testo--tenue">
            {oreSullaPila(b.integration_s)}
          </span>
          <span className="al-stat__riga-26 al-cresce">
            {b.parts.map((p) => {
              const { c, vuoto } = coloreDi(f.rows[p.row])
              return (
                <span
                  key={p.row}
                  className="al-comune__blocco-7 al-stat__blocco-31 al-sfondo"
                  data-vuoto={String(vuoto)}
                  style={
                    { "--stat-height": altoDelPezzo(p.height), "--sfondo": c } as CSSProperties
                  }
                />
              )
            })}
          </span>
        </span>
      ))}
    </div>
  )
}

// The filters with their hours, frames and nights.
function TabellaDeiFiltri({ righe }: { righe: readonly FiltroUsato[] }) {
  const testa = "al-stat__blocco-19 al-testo al-testo--nota al-testo--tenue"
  const cella = "al-stat__riga-30 al-testo--tenue al-separato al-separato--riga"
  return (
    <div
      className="al-stat__griglia-4 al-testo al-testo--testo"
      role="group"
      aria-label={t("stats.filters")}
    >
      <span className="al-comune__blocco-11 al-testo al-testo--nota al-testo--tenue">
        {t("stats.filter")}
      </span>
      <span className={`${testa}`}>{t("stats.hours")}</span>
      <span className={`${testa}`}>{t("stats.frames")}</span>
      <span className={`${testa}`}>{t("stats.nights")}</span>
      {righe.map((r) => {
        const { c, vuoto } = coloreDi(r)
        return (
          <Fragment key={nomeDelFiltro(r.name)}>
            <span className="al-stat__riga-28 al-separato al-separato--riga">
              <i
                className="al-stat__blocco-20 al-angolo-1 al-stat__blocco-32 al-sfondo"
                data-vuoto={String(vuoto)}
                style={{ "--sfondo": c } as CSSProperties}
              />
              <span className="al-comune__blocco-10 al-puntini">{nomeDelFiltro(r.name)}</span>
            </span>
            <span className="al-stat__riga-29 al-separato al-separato--riga">
              {oreEMinuti(r.integration_s)}
            </span>
            <span className={`${cella}`}>{numero(r.frames)}</span>
            <span className={`${cella}`}>{numero(r.nights)}</span>
          </Fragment>
        )
      })}
    </div>
  )
}

/** The setups of the period: hours, frames, objects, nights, and the median FWHM. */
export function PerSetup({ dati, setup }: ConDati & { setup: SetupPerId }) {
  const scale = new Map(dati.choices.rigs.map((r) => [r.id, r.scale]))
  return (
    <Carta colonne={5} ritardo={320} padding="s-6 s-7" gap="s-4" etichetta={t("stats.rigs")}>
      <Testa titolo={t("stats.rigs")} sotto={periodo(dati).scritto} />
      {dati.rigs.length === 0 ? (
        <NessunaRipresa />
      ) : (
        <>
          <div className="al-colonna">
            {dati.rigs.map((r) => (
              <UnSetup
                key={r.rig}
                r={r}
                nome={setup(r.rig).nome}
                scala={scale.get(r.rig) ?? null}
              />
            ))}
          </div>
          <span className="al-separato al-testo al-testo--nota al-testo--tenue">
            {t("stats.rigs.sizes")}
          </span>
        </>
      )}
    </Carta>
  )
}

// A setup: how much it was used, and its FWHM in arcseconds, in pixels beside.
function UnSetup({
  r,
  nome,
  scala,
}: {
  r: Statistiche["rigs"][number]
  nome: string
  scala: number | null
}) {
  const usato = [
    t("unit.frames", { n: numero(r.frames) }),
    t("unit.objects", { n: numero(r.objects) }),
    t("unit.nights", { n: numero(r.nights) }),
  ].join(" · ") // glifo-ok: board separator
  const fwhm = r.fwhm === null ? t("stats.rigs.unmeasured") : `${decimali(r.fwhm, 1)}″` // glifo-ok: arcseconds
  return (
    <div className="al-stat__colonna-15 al-separato al-separato--riga">
      <span className="al-riga al-riga--base al-tra al-spazio-4">
        <b className="al-riducibile al-testo al-testo--testo al-testo--forte">{nome}</b>
        <span className="al-testo al-testo--titolo al-testo--di-fila">
          {oreIntere(r.integration_s)}
        </span>
      </span>
      <span className="al-testo al-testo--piccolo al-testo--tenue">{usato}</span>
      <span className="al-stat__riga-32">
        <span className="al-testo al-testo--piccolo al-testo--tenue">
          {t("stats.measure.fwhm")}
        </span>
        <b className="al-testo al-testo--medio al-testo--forte al-testo--di-fila">{fwhm}</b>
        {r.fwhm_in_px !== null && scala !== null && (
          <span className="al-testo al-testo--piccolo al-testo--tenue al-testo--di-fila">
            {t("stats.rigs.scale", { px: decimali(r.fwhm_in_px, 1), scala: decimali(scala, 2) })}
          </span>
        )}
      </span>
    </div>
  )
}
