/**
 * Tre sezioni delle misure di una notte (tavola v139, `componenti/MisureFrame.dc.html` 64-96): il
 * frame scelto, gli oggetti a confronto sulla stessa scala, le mediane per filtro. Scrivono e
 * basta: valori, quartili, estremi e giudizi arrivano dall'API.
 */
import type { CSSProperties, ReactNode } from "react"
import { Link } from "react-router"

import { Carta } from "./componenti/Carta"
import type { PillolaMeteo } from "./componenti/CardMeteo"
import { Icona } from "./componenti/Icona"
import { PallinoDelFiltro } from "./componenti/PallinoDelFiltro"
import { Pillola } from "./componenti/Pillola"
import { Quartili } from "./componenti/Quartili"
import { gesto } from "./componenti/gesto"
import type { Formato } from "./componenti/Tema"
import { nomeDelFiltro } from "./FiltriUsati"
import { numero, oraDelSito, t, maiuscola } from "./i18n"
import { MISURATO, frameMostrato } from "./FramePerFrameDati"
import {
  type EsitoDelGruppo,
  type FrameMisurato,
  type Misure,
  PILASTRO,
  type Scelta,
  type Tipo,
  chiaveIn,
  curvatura,
  filtriDi,
  giudizio,
  insieme,
  bortleDelSito,
  latoDelPilastro,
  nomeDelGruppo,
  nomeDi,
  posizione,
  scritto,
  statistica,
} from "./MisureDati"

// the FWHM sampling verdict in words (ideal, under, over), or empty
function campionamento(s: string | null | undefined): string {
  return s ? t(`measures.sampling.${s as "ideal"}`) : ""
}

// a frame's measure in arcseconds and pixels, or pixels only when there is no scale
function due(f: FrameMisurato, arc: string, px: string): string {
  const a = f.values[arc]
  return a === undefined
    ? scritto(px, f.values[px])
    : `${scritto(arc, a)} \u00B7 ${scritto(px, f.values[px])}`
}

// One tile of the open frame: name, value, subline, tag, tilt or sky pill, big for the FWHM.
interface Riquadro {
  k: string
  v: string
  sub?: string
  tag?: string
  pillola?: PillolaMeteo | undefined
  grande?: boolean
  link?: { testo: string; a: string }
}

/** Le tessere di un frame misurato, quelle che il frame ha (tavola, `FX.tiles`). `sito`: la classe
 *  del sito della notte, `null` se non ne ha; nella finestra dell'oggetto `undefined`, e tace. */
function riquadri(
  f: FrameMisurato,
  tipo: Tipo,
  sito?: number | null,
  senzaBias = false,
): Riquadro[] {
  const v = f.values
  const stimata = f.state === "estimated"
  const r: Riquadro[] = [
    {
      k: nomeDi("fwhm"),
      v: due(f, "fwhm_arcsec", "fwhm_px"),
      tag: stimata ? t("shot.estimated") : campionamento(f.sampling),
      grande: true,
    },
    { k: nomeDi("hfd"), v: due(f, "hfd_arcsec", "hfd_px") },
    {
      k: nomeDi("stars"),
      v: scritto("stars", v.stars),
      ...(v.saturated !== undefined
        ? { sub: t("measures.saturated", { n: numero(v.saturated) }) }
        : {}),
    },
  ]
  if (v.eccentricity !== undefined) {
    r.push({
      k: nomeDi("eccentricity"),
      v: scritto("eccentricity", v.eccentricity),
      ...(f.angle_axis ? { sub: t(`measures.axis.${f.angle_axis}`) } : {}),
      ...(stimata ? { tag: t("shot.estimated") } : {}),
    })
  }
  if (v.snr !== undefined)
    r.push({
      k: nomeDi("snr"),
      v: scritto("snr", v.snr),
      sub: t(tipo === "oggetto" ? "shot.snr.sub.object" : "shot.snr.sub"),
    })
  r.push({
    k: nomeDi("background"),
    v: scritto("background_adu", v.background_adu),
    ...(v.noise_adu !== undefined
      ? { sub: t("shot.noise", { n: numero(Math.round(v.noise_adu)) }) }
      : {}),
  })
  if (v.airmass !== undefined)
    r.push({
      k: nomeDi("airmass"),
      v: scritto("airmass", v.airmass),
      ...(v.altitude_deg !== undefined
        ? { sub: `${nomeDi("altitude_deg")} ${scritto("altitude_deg", v.altitude_deg)}` }
        : {}),
    })
  if (v.gradient_noise !== undefined)
    r.push({
      k: nomeDi("gradient"),
      v: scritto("gradient_noise", v.gradient_noise),
      ...(f.gradient_side ? { sub: t(`measures.brighter.${f.gradient_side}`) } : {}),
    })
  if (v.hfd_tilt_pct !== undefined)
    r.push({
      k: nomeDi("tilt"),
      v: scritto("hfd_tilt_pct", v.hfd_tilt_pct),
      sub: t("shot.tilt.sub"),
      pillola: giudizio("tilt", f.tilt_level),
    })
  if (v.off_axis_px !== undefined) {
    const arc =
      v.off_axis_arcsec === undefined
        ? ""
        : ` \u00B7 ${scritto("off_axis_arcsec", v.off_axis_arcsec)}`
    r.push({
      k: nomeDi("curvature"),
      v: `${scritto("off_axis_px", v.off_axis_px)}${arc}`,
      sub: t("shot.curvature.sub"),
    })
  }
  if (v.fwhm_tilt !== undefined && v.fwhm_curvature !== undefined) {
    r.push({
      k: `${nomeDi("tilt")} \u00B7 ${nomeDi("curvature")} (FWHM)`,
      v: `${scritto("fwhm_tilt", v.fwhm_tilt)} \u00B7 ${scritto("fwhm_curvature", v.fwhm_curvature)}`,
      sub: t("shot.fwhm.field.sub"),
    })
  }
  const cielo = tesseraDelCielo(f, sito, senzaBias)
  if (cielo) r.push(cielo)
  return r
}

// the frame's SQM tile; a colour camera without bias says so, with the way to Attrezzatura
function tesseraDelCielo(
  f: FrameMisurato,
  sito: number | null | undefined,
  senzaBias: boolean,
): Riquadro | null {
  if (f.values.sqm !== undefined)
    return {
      k: nomeDi("sqm"),
      v: scritto("sqm", f.values.sqm),
      // [T] MisureFrame.dc.html 358
      sub: t(sito === null ? "measures.sqm.unit.noSite" : "measures.sqm.unit"),
      pillola: giudizio("sqm", f.sky_verdict),
    }
  // [T] MisureFrame.dc.html 345
  if (senzaBias)
    return {
      k: nomeDi("sqm"),
      v: scritto("sqm", null),
      sub: t("chart.sqm.needsBias"),
      link: { testo: t("shot.bias.gear"), a: "/attrezzatura" },
    }
  return null
}

/** La nota sopra le tessere: forma stimata, senza scala del cielo, senza sito. */
function nota(
  f: FrameMisurato,
): { testo: string; segno: string; esito: "incerta" | "mancante" } | null {
  if (f.state === "estimated")
    return { testo: t("shot.estimated.note"), segno: "!", esito: "incerta" }
  if (f.values.fwhm_px !== undefined && f.values.fwhm_arcsec === undefined)
    return { testo: t("shot.no.scale"), segno: "?", esito: "mancante" }
  if (f.values.fwhm_arcsec !== undefined && f.values.fwhm_zenith_arcsec === undefined)
    return { testo: t("shot.no.site"), segno: "?", esito: "mancante" }
  return null
}

// "The frame" section: one measured frame's tiles, with previous and next to step through
export function IlFrame({
  misure,
  scelta,
  sel,
  onSel,
  tipo,
  formato,
}: {
  misure: Misure
  scelta: Scelta
  sel: number | null
  onSel: (id: number) => void
  tipo: Tipo
  formato: Formato
}) {
  const tel = formato === "telefono"
  const nomi = new Map(misure.groups.map((o) => [o.key, nomeDelGruppo(o)]))
  const { vista, f } = frameMostrato(misure, scelta, sel)
  const i = f ? vista.indexOf(f) : -1
  const vai = (d: number) => () => {
    const n = vista[(i + d + vista.length) % vista.length]
    if (n) onSel(n.frame_id)
  }
  const dove = f
    ? [
        f.group ? (nomi.get(f.group) ?? f.group) : null,
        f.start ? oraDelSito(f.start) : null,
        f.values.altitude_deg !== undefined
          ? `${nomeDi("altitude_deg")} ${scritto("altitude_deg", f.values.altitude_deg)}`
          : null,
        f.values.airmass !== undefined
          ? `${nomeDi("airmass")} ${scritto("airmass", f.values.airmass)}`
          : null,
      ].filter(Boolean)
    : []
  const n = f && MISURATO.has(f.state) ? nota(f) : null
  // the frame's own set says why its SQM is missing; the frame row carries no reason
  const senzaBias =
    !!f && statistica(insieme(misure, f.group, f.filter), "sqm")?.silent === "needs_camera_bias"
  return (
    <Carta etichetta={t("shot.section")} padding={tel ? 0 : "s-6 s-7"} gap="s-4" formato={formato}>
      <div className="al-c-misure-frame__riga-28">
        <div className="al-c-misure-frame__colonna-7">
          <h2 className="al-testo al-testo--titolo al-testo--forte">
            {f
              ? t("shot.title", {
                  i: numero(i + 1),
                  n: numero(vista.length),
                  f: nomeDelFiltro(f.filter),
                })
              : t("shot.none")}
          </h2>
          <span className="al-testo al-testo--testo al-testo--tenue">{dove.join(" \u00B7 ")}</span>
        </div>
        <div className="al-riga al-riga--estesa al-spazio-2">
          <button
            type="button"
            className="al-bottone al-bottone--tenue al-bottone--icona"
            aria-label={t("shot.prev")}
            onClick={vai(-1)}
            disabled={vista.length < 2}
          >
            <Icona nome="sinistra" />
          </button>
          <button
            type="button"
            className="al-bottone al-bottone--tenue al-bottone--icona"
            aria-label={t("shot.next")}
            onClick={vai(1)}
            disabled={vista.length < 2}
          >
            <Icona nome="destra" />
          </button>
        </div>
      </div>
      {f?.state === "pending" && (
        <div className="al-c-misure-frame__riga-30 al-interno al-testo al-testo--grande al-testo--tenue">
          <span className="al-in-corso--punto" aria-hidden="true" />
          {t("measures.pending")}
        </div>
      )}
      {f?.state === "too_few_stars" && (
        <div className="al-c-misure-frame__riga-31 al-interno al-testo al-testo--medio al-testo--forte">
          <span className="al-segno al-segno--mancante" aria-hidden="true">
            ?
          </span>
          {t("shot.few")}
        </div>
      )}
      {n && (
        <div className="al-riga al-spazio-3 al-testo al-testo--testo">
          <Pillola forma="segno" esito={n.esito} segno={n.segno} fondo="carta2" />
          {n.testo}
        </div>
      )}
      {f && MISURATO.has(f.state) && (
        <div className="al-tessere">
          {riquadri(f, tipo, bortleDelSito(misure), senzaBias).map((x) => (
            <div key={x.k} className="al-tessera al-tessera--fissa">
              <span className="al-tessera__nome">{x.k}</span>
              <span
                className={
                  x.grande
                    ? "al-testo al-testo--grande al-testo--compatto al-testo--titolo-grande"
                    : "al-testo al-testo--grande al-testo--compatto"
                }
              >
                {x.v}
              </span>
              {x.sub && <span className="al-tessera__sotto">{x.sub}</span>}
              {x.pillola && (
                <span className="al-tessera__pillola">
                  <Pillola
                    esito={x.pillola.esito}
                    testo={x.pillola.testo}
                    dimensione="micro"
                    fondo="carta"
                  />
                </span>
              )}
              {x.link && (
                <Link
                  className="al-c-misure-frame__riga-33 al-sottolinea al-testo al-testo--piccolo al-testo--forte"
                  to={x.link.a}
                >
                  {x.link.testo}
                </Link>
              )}
              {x.tag && <span className="al-tessera__etichetta">{x.tag}</span>}
            </div>
          ))}
        </div>
      )}
    </Carta>
  )
}

// "A confronto" section: one measure's median and quartiles per object or night on a shared scale
export function AConfronto({
  misure,
  scelta,
  misura,
  scelte,
  onMisura,
  onOggetto,
  tipo,
  esiti,
  formato,
}: {
  misure: Misure
  scelta: Scelta
  misura: string
  scelte: string[]
  onMisura: (id: string) => void
  onOggetto: (o: string | null) => void
  tipo: Tipo
  esiti?: ReadonlyMap<string, EsitoDelGruppo> | undefined
  formato: Formato
}) {
  const tel = formato === "telefono"
  const titolo = t(tipo === "oggetto" ? "compare.nights" : "compare.objects")
  const tutta = insieme(misure, null, scelta.filtro)
  const chiave = chiaveIn(misura, tutta)
  const scala = statistica(tutta, chiave)
  const basso = scala?.low ?? 0
  const alto = scala?.high ?? 1
  const passband = new Map(misure.filters.map((f) => [f.name, f.passband]))
  return (
    <Carta etichetta={titolo} padding={tel ? 0 : "s-6 s-7"} gap="s-4" formato={formato}>
      <div className="al-comune__riga-9">
        <h2 className="al-testo al-testo--titolo al-testo--forte al-flessibile">{titolo}</h2>
        <select
          key={misura}
          defaultValue={misura}
          onChange={(e) => onMisura(e.target.value)}
          aria-label={t("ui.word.measure")}
          className="al-tendina al-tendina--tondo al-fisso"
        >
          {scelte.map((k) => (
            <option key={k} value={k}>
              {nomeDi(k)}
            </option>
          ))}
        </select>
      </div>
      <div className="al-colonna al-spazio-2 al-riducibile">
        {misure.groups.map((o) => {
          const set = insieme(misure, o.key, scelta.filtro)
          const s = statistica(set, chiave)
          const acceso = scelta.gruppo === o.key
          const ha = s?.median != null && s.q1 != null && s.q3 != null
          const es = esiti?.get(o.key)
          return (
            <a
              key={o.key}
              className="al-tessera al-c-misure-frame__centro-2"
              href="#"
              onClick={gesto(() => onOggetto(acceso ? null : o.key))}
              aria-pressed={acceso ? "true" : "false"}
            >
              <span className="al-c-misure-frame__colonna-11">
                <span className="al-testo al-testo--testo al-testo--forte">{nomeDelGruppo(o)}</span>
                <span className="al-riga al-a-capo al-spazio-2 al-testo al-testo--nota al-testo--tenue">
                  {filtriDi(misure, o.key).map((f) => (
                    <PallinoDelFiltro key={f.name} passband={passband.get(f.name)} />
                  ))}
                  {t("measures.of", { m: numero(s?.measured ?? 0), n: numero(set?.frames ?? 0) })}
                </span>
              </span>
              <span className="al-colonna al-spazio-2 al-riducibile">
                <Quartili
                  misura="piccola"
                  scelto={acceso}
                  q1={ha ? posizione(s.q1 ?? 0, basso, alto) : "0%"}
                  qw={ha ? posizione((s.q3 ?? 0) - (s.q1 ?? 0) + basso, basso, alto) : "0%"}
                  m={ha ? posizione(s.median ?? 0, basso, alto) : "-10%"}
                />
              </span>
              <span className="al-colonna al-colonna--a-destra al-spazio-2 al-riducibile">
                <span className="al-testo al-testo--grande al-testo--di-fila">
                  {scritto(chiave, s?.median)}
                </span>
                {es && (
                  <Pillola
                    esito={es.esito}
                    testo={es.testo}
                    segno={es.segno}
                    dimensione="micro"
                    fondo="carta"
                  />
                )}
              </span>
            </a>
          )
        })}
      </div>
      <span className="al-riga al-riga--estesa al-tra al-spazio-4 al-testo al-testo--nota al-testo--tenue">
        <span>{scritto(chiave, scala?.low)}</span>
        <span>{t("compare.scale")}</span>
        <span>{scritto(chiave, scala?.high)}</span>
      </span>
    </Carta>
  )
}

// Le colonne della tabella, come la tavola (`PFK`).
const COLONNE = ["fwhm", "hfd", "eccentricity", "snr", "background", "tilt", "curvature", "sqm"]

// "Per filter" table: the main measures' medians, one row per filter
export function PerFiltro({
  misure,
  scelta,
  altra,
  onFiltro,
  formato,
}: {
  misure: Misure
  scelta: Scelta
  altra: string | null
  onFiltro: (f: string | null) => void
  formato: Formato
}) {
  const tel = formato === "telefono"
  const colonne = [
    ...COLONNE.map((id) => ({ id, testa: nomeDi(id) })),
    ...(altra ? [{ id: altra, testa: nomeDi(altra) }] : []),
  ]
  const griglia = `minmax(var(--z-92),1.1fr) ${colonne.map((c) => (c.id === "sqm" || c.id === "fwhm" ? "minmax(var(--z-84),1.3fr)" : "minmax(var(--s-9),1fr)")).join(" ")}`
  return (
    <Carta
      etichetta={t("perfilter.title")}
      padding={tel ? 0 : "s-6 s-7"}
      gap="s-4"
      formato={formato}
    >
      <h2 className="al-testo al-testo--titolo al-testo--forte">{t("perfilter.title")}</h2>
      <div className="al-c-misure-frame__blocco-9">
        <div
          className="al-c-misure-frame__centro-3 al-c-misure-frame__blocco-14"
          role="table"
          aria-label={t("perfilter.table")}
          style={
            {
              "--misure-frame-grid-template-columns": griglia,
              "--misure-frame-min-width": `calc(var(--z-100) + ${colonne.length} * var(--z-72))`,
            } as CSSProperties
          }
        >
          <div className="al-riquadro__riga" role="row">
            <span
              className="al-c-misure-frame__blocco-10 al-testo al-testo--nota al-testo--tenue al-c-misure-frame__testo-1"
              role="columnheader"
              data-lato="inizio"
            >
              {maiuscola(t("kind.filter"))}
            </span>
            {colonne.map((c) => (
              <span
                key={c.id}
                className="al-c-misure-frame__blocco-10 al-testo al-testo--nota al-testo--tenue al-c-misure-frame__testo-1"
                role="columnheader"
                data-lato="fine"
              >
                {c.testa}
              </span>
            ))}
          </div>
          {filtriDi(misure, scelta.gruppo).map((f) => {
            const set = insieme(misure, scelta.gruppo, f.name)
            const acceso = scelta.filtro === f.name
            return (
              <a
                key={f.name}
                className="al-riquadro__riga"
                href="#"
                role="row"
                onClick={gesto(() => onFiltro(acceso ? null : f.name))}
                aria-pressed={acceso ? "true" : "false"}
              >
                <Casella lato="inizio">
                  <span className="al-c-misure-frame__riga-36" data-peso="forte">
                    <PallinoDelFiltro passband={f.passband} />
                    {nomeDelFiltro(f.name)}
                  </span>
                  <span className="al-testo al-testo--nota al-testo--tenue">
                    {t("perfilter.frames", {
                      m: numero(statistica(set, "hfd_px")?.measured ?? 0),
                      n: numero(set?.frames ?? 0),
                    })}
                  </span>
                </Casella>
                {colonne.map((c) => (
                  <Cella key={c.id} id={c.id} set={set} />
                ))}
              </a>
            )
          })}
        </div>
      </div>
    </Carta>
  )
}

// one cell of the table: its column's side, the board's two nested boxes
function Casella({ lato, children }: { lato: "inizio" | "fine"; children: ReactNode }) {
  return (
    <span
      className="al-c-misure-frame__colonna-14 al-testo al-testo--testo al-c-misure-frame__blocco-15"
      role="cell"
      data-lato={lato}
    >
      <span className="al-c-misure-frame__colonna-15 al-c-misure-frame__blocco-16" data-lato={lato}>
        {children}
      </span>
    </span>
  )
}

// one cell of the per-filter table: median with sampling, noise or verdict pill
function Cella({ id, set }: { id: string; set: ReturnType<typeof insieme> }) {
  const chiave = chiaveIn(id, set)
  const s = statistica(set, chiave)
  let sotto = ""
  if (id === "fwhm") sotto = campionamento(statistica(set, "fwhm_px")?.verdict)
  const rumore = statistica(set, "noise_adu")?.median
  if (id === "background" && s?.median != null && rumore != null)
    sotto = t("perfilter.noise", { n: numero(Math.round(rumore)) })
  const pillola =
    id === "tilt"
      ? giudizio("tilt", s?.verdict)
      : id === "sqm"
        ? giudizio("sqm", s?.sky_verdict)
        : undefined
  return (
    <Casella lato="fine">
      <span className="al-c-misure-frame__riga-36" data-peso="normale">
        {id === PILASTRO
          ? latoDelPilastro(set).v
          : id === "curvature"
            ? curvatura(set, "median")
            : scritto(chiave, s?.median)}
      </span>
      {pillola && (
        <Pillola
          esito={pillola.esito}
          testo={pillola.testo}
          acapo
          allinea="flex-end"
          dimensione="micro"
          fondo="carta"
        />
      )}
      {sotto && <span className="al-testo al-testo--nota al-testo--tenue">{sotto}</span>}
    </Casella>
  )
}
