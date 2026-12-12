/**
 * **Le soglie** della Selezione per il gruppo che guardi (tavola v82, righe 158-188): una riga per
 * misura con interruttore, confronto e valore, la formula, Applica. Ogni modifica e' una bozza
 * scritta dall'API (`PUT /group/draft`), che risponde coi conti; i frame cambiano dopo Applica.
 */
import { useState } from "react"
import { Link } from "react-router"

import { Pillola } from "./componenti/Pillola"
import { PillolaScelta } from "./componenti/PillolaScelta"
import { gesto } from "./componenti/gesto"
import { useTestoInAttesa } from "./componenti/testoInAttesa"
import type { Formato } from "./componenti/Tema"
import type { components } from "./api/schema"
import type { RuleIn as RigaIn } from "./api/tipi"
import { type Chiave, alPiu, decimali, numero, t } from "./i18n"
import {
  type Dettaglio,
  type Regola,
  SEGNO,
  cifre,
  confrontiDi,
  nomeGruppo,
  nomeMisura,
  unitaDi,
  valore,
} from "./SelezioneDati"

// A group's draft as sent when a threshold changes: its rows and, if sent, its formula.
export type Bozza = components["schemas"]["DraftIn"]

/** Il valore nel campo: la soglia calcolata per una riga dalla mediana (tavola v56.31), il valore
 *  scritto per una a valore. */
function nelCampo(r: Regola): string {
  const v = r.kind === "relative" ? r.bound : r.amount
  if (v === null) return ""
  if (r.kind === "value") return alPiu(v, 2)
  return decimali(v, cifre(r.measure, v))
}

// a threshold rule as the API takes it back, with the given changes applied
const riga = (r: Regola, cambia: Partial<RigaIn> = {}): RigaIn => ({
  measure: r.measure,
  enabled: r.enabled,
  kind: r.kind,
  comparison: r.comparison,
  amount: r.amount,
  ...cambia,
})

// a threshold rule's comparison sign, opening a list of the comparisons it allows
function Confronto({
  r,
  aperto,
  apri,
  scegli,
}: {
  r: Regola
  aperto: boolean
  apri: (si: boolean) => void
  scegli: (c: string) => void
}) {
  const aria = t("settings.selection.cmp", { misura: nomeMisura(r.measure) })
  return (
    <div className="al-sel__blocco-15">
      <a
        href="#"
        onClick={gesto(() => apri(!aperto))}
        aria-haspopup="listbox"
        aria-expanded={aperto ? "true" : "false"}
        aria-label={aria}
        className="al-tendina al-tendina--piccolo al-sel__riga-27"
      >
        {SEGNO[r.comparison]}
        <span className="al-sel__testo-28" aria-hidden="true">
          {"\u25be"}
        </span>
      </a>
      {aperto && (
        <>
          <div className="al-sel__strato-1" onClick={() => apri(false)} />
          <div className="al-sel__strato-11" role="listbox" aria-label={aria}>
            {confrontiDi(r.measure).map(([c, w]) => (
              <a
                key={c}
                className="al-sel__riga-28"
                href="#"
                role="option"
                aria-selected={c === r.comparison ? "true" : "false"}
                onClick={gesto(() => scegli(c))}
              >
                <b className="al-sel__blocco-16">{SEGNO[c]}</b>
                <span className="al-sel__testo-29">{t(w)}</span>
              </a>
            ))}
          </div>
        </>
      )}
    </div>
  )
}

/** L'interruttore di una riga: il nome della misura, "Accendi ..." / "Spegni ..." per chi ascolta. */
export function Accensione({
  nome,
  misura = nome,
  acceso,
  cambia,
  formato,
}: {
  nome: string
  /** La parola dopo "Accendi", quando non e' il nome. */
  misura?: string
  acceso: boolean
  cambia: () => void
  formato: Formato
}) {
  return (
    <PillolaScelta
      forma="interruttore"
      formato={formato}
      opzioni={[
        {
          l: nome,
          sel: acceso,
          titolo: t(acceso ? "selection.rules.switchOff" : "selection.rules.switchOn", { misura }),
          on: cambia,
        },
      ]}
    />
  )
}

// one threshold row: on/off switch, comparison, value, errors or silence, and frames it discards
function RigaSoglia({
  r,
  arcsec,
  floor,
  n,
  scritto,
  setScritto,
  aperto,
  apri,
  manda,
  formato,
}: {
  r: Regola
  arcsec: boolean
  floor: number | null
  /** I frame misurati del gruppo per la misura, per "tace: 8 frame". */
  n: number
  scritto: string | undefined
  setScritto: (s: string | undefined) => void
  aperto: boolean
  apri: (si: boolean) => void
  manda: (cambia: Partial<RigaIn>) => void
  formato: Formato
}) {
  const nome = nomeMisura(r.measure)
  const testo = scritto ?? nelCampo(r)
  const cattivo = scritto !== undefined && Number.isNaN(Number(scritto.replace(",", ".")))
  const errore = cattivo
    ? t("selection.rules.notNumber")
    : r.below_floor && floor !== null
      ? t("selection.rules.belowFloor", { f: valore("fwhm", floor, arcsec) })
      : ""
  const tace =
    r.enabled && r.silent === "few_frames"
      ? t("selection.rules.silent.few", { n: numero(n) })
      : r.enabled && r.silent === "no_dispersion"
        ? t("selection.rules.silent.equal")
        : ""
  const conta = !r.enabled
    ? t("selection.rules.count.off")
    : r.silent
      ? t("selection.rules.count.silent")
      : t("selection.rules.count", { n: numero(r.discards) })
  return (
    <div className="al-sel__centro-5">
      <Accensione
        nome={nome}
        acceso={r.enabled}
        cambia={() => manda({ enabled: !r.enabled })}
        formato={formato}
      />
      <span className={r.enabled ? "al-sel__riga-26" : "al-sel__riga-26 al-sel__riga-26--spenta"}>
        <Confronto
          r={r}
          aperto={aperto}
          apri={apri}
          scegli={(c) => {
            apri(false)
            manda({ comparison: c as RigaIn["comparison"] })
          }}
        />
        <input
          type="text"
          inputMode="decimal"
          value={testo}
          onChange={(e) => setScritto(e.target.value)}
          onBlur={() => {
            if (scritto === undefined) return
            const v = Number(scritto.replace(",", "."))
            if (scritto.trim() === "" || Number.isNaN(v)) return
            setScritto(undefined)
            manda({ kind: "value", amount: v })
          }}
          aria-label={t("settings.selection.value", { misura: nome })}
          aria-invalid={cattivo ? "true" : "false"}
          className="al-campo al-campo--piccolo al-campo--numero al-sel__blocco-17"
        />
        <span className="al-sel__testo-30">{unitaDi(r.measure, arcsec)}</span>
        {r.changed && (
          <span
            style={{
              display: "flex",
              alignItems: "center",
              gap: 6,
              fontSize: 12,
              color: "var(--tenue)",
              whiteSpace: "nowrap",
            }}
          >
            <span aria-hidden="true">{"\u270e"}</span>
            {t("selection.rules.changed")}
            <button
              type="button"
              className="al-bottone al-bottone--testo al-bottone--piccolo"
              onClick={() => manda({ ...r.setup })}
              aria-label={t("selection.rules.restore.aria", { misura: nome })}
              style={{ minHeight: 44 }}
            >
              {t("selection.rules.restore")}
            </button>
          </span>
        )}
        {errore && (
          <span className="al-sel__testo-31" aria-live="assertive">
            {`\u2715 ${errore}`}
          </span>
        )}
        {tace && <span className="al-sel__testo-8">{`? ${tace}`}</span>}
      </span>
      <b className="al-sel__testo-32">{conta}</b>
    </div>
  )
}

// words the selection formula can insert, grouped: measures, stars, signal, pixels, sky, signs
const AGGIUNGI: [Chiave, string[]][] = [
  [
    "selection.add.g.rules",
    [
      "FWHM",
      "HFD",
      "Eccentricit\u00e0",
      "Stelle",
      "SNR",
      "Fondo",
      "Gradiente",
      "Altezza",
      "Peso",
      "Scie",
      "SkyRate",
      "LunaAltezza",
      "LunaDistanza",
      "LunaIlluminata",
    ],
  ],
  ["measure.group.stars_shape", ["PSFResidual", "FWHMSigma", "EccentricitySigma", "StelleSature"]],
  ["measure.group.signal", ["PSFFlux", "PSFMeanFlux", "PSFCount"]],
  [
    "measure.group.background",
    [
      "Median",
      "Sigma",
      "Entropia",
      "NoiseRatio",
      "MStar",
      "NStar",
      "BandeRighe",
      "BandeColonne",
      "LatoChiaro",
    ],
  ],
  ["selection.add.g.sky", ["Azimut", "AngoloOrario", "LatoPilastro", "PuntoZero", "SoleAltezza"]],
  ["selection.add.g.group", ["_mediana", "_dispersione", "_min", "_max"]],
  [
    "selection.add.g.signs",
    ["+", "\u2212", "\u00d7", "\u00f7", "(", ")", "<", ">", "\u2264", "\u2265", "e", "o"],
  ],
]

// The check of a formula while typed: why it does not read and the word at fault, or none.
type Lettura = components["schemas"]["ExpressionCheckOut"]
// a formula that does not read: the check's answer with its problem
export type ErroreFormula = Lettura & { problem: NonNullable<Lettura["problem"]> }

// the selection formula row: switch, text field, insert menu, frames it discards and its error
function Formula({
  dettaglio,
  errore,
  scrivi,
  formato,
}: {
  dettaglio: Dettaglio
  errore: ErroreFormula | null
  scrivi: (text: string, enabled: boolean) => void
  formato: Formato
}) {
  const ex = dettaglio.expression
  const acceso = ex?.enabled ?? false
  const { testo, cambia } = useTestoInAttesa(ex?.text ?? "", (s) => scrivi(s, acceso))
  const bozza = ex?.origin === "draft"
  const es = errore
    ? t(`selection.formula.err.${errore.problem}` as Chiave, { parola: errore.word })
    : bozza
      ? t("selection.formula.reads")
      : acceso
        ? t("selection.formula.inUse")
        : t("selection.formula.ready")
  const segno = errore ? "\u2715" : bozza ? "!" : "\u2713"
  const conta = !acceso
    ? t("selection.rules.count.off")
    : errore
      ? "\u2014"
      : t("selection.rules.count", { n: numero(dettaglio.expression_discards) })
  return (
    <div className="al-sel__colonna-17">
      <div className="al-sel__centro-6">
        <Accensione
          nome={t("selection.formula")}
          misura={t("selection.formula.switch")}
          acceso={acceso}
          cambia={() => scrivi(testo, !acceso)}
          formato={formato}
        />
        <span className="al-sel__riga-26">
          <input
            type="text"
            value={testo}
            onChange={(e) => cambia(e.target.value)}
            aria-label={t("selection.formula")}
            aria-invalid={errore ? "true" : "false"}
            placeholder={t("selection.formula.placeholder")}
            spellCheck={false}
            className="al-campo al-campo--piccolo al-sel__blocco-19"
          />
          <select
            className="al-tendina al-tendina--piccolo al-sel__blocco-20"
            aria-label={t("selection.formula.add.aria")}
            value=""
            onChange={(e) => {
              const tok = e.target.value
              if (!tok) return
              const v = testo.replace(/\s+$/, "")
              cambia(tok.startsWith("_") ? v + tok : (v ? `${v} ` : "") + tok)
            }}
          >
            <option value="">{t("selection.formula.add")}</option>
            {AGGIUNGI.map(([g, voci]) => (
              <optgroup key={g} label={t(g)}>
                {voci.map((v) => (
                  <option key={v} value={v}>
                    {t(`selection.add.${v}` as Chiave)}
                  </option>
                ))}
              </optgroup>
            ))}
          </select>
        </span>
        <b className="al-sel__testo-32">{conta}</b>
      </div>
      <div className="al-sel__riga-29">
        <span
          className={errore ? "al-sel__riga-30 al-sel__riga-30--errore" : "al-sel__riga-30"}
          aria-live="polite"
        >
          <span
            aria-hidden="true"
            className={
              errore
                ? "al-segno al-sel__blocco-21 al-segno--non-adatta"
                : bozza
                  ? "al-segno al-sel__blocco-21 al-segno--avviso"
                  : "al-segno al-sel__blocco-21 al-segno--buona"
            }
          >
            {segno}
          </span>
          <span className="al-sel__blocco-22">{es}</span>
        </span>
      </div>
    </div>
  )
}

// thresholds card of a selection group: setup choice, rule rows, formula, apply
export function Soglie({
  dettaglio,
  totale,
  setup,
  errore,
  manda,
  applica,
  formato,
}: {
  dettaglio: Dettaglio
  /** "L - 4 da scartare per le soglie applicate", gia' scritto. */
  totale: string
  /** La tendina dei setup quando la linguetta ne ha piu' d'uno. */
  setup: { voci: { k: string; l: string }[]; scelto: string; scegli: (k: string) => void } | null
  errore: ErroreFormula | null
  manda: (b: Bozza) => void
  applica: () => void
  formato: Formato
}) {
  const [scritti, setScritti] = useState<Record<string, string | undefined>>({})
  const [aperto, setAperto] = useState<string | null>(null)
  const g = dettaglio.group
  const n = new Map(dettaglio.stats.map((s) => [s.measure, s.n]))
  const cambiate = dettaglio.rules.filter((r) => r.changed).length
  const pronta = g.has_draft && errore === null
  const appL = cambiate
    ? t(cambiate === 1 ? "selection.rules.apply.one" : "selection.rules.apply.many", {
        n: numero(cambiate),
      })
    : t("action.apply")
  // la bozza porta solo le righe gia' in bozza e quella toccata (tavola, `upd`): le altre seguono il setup
  const inBozza = dettaglio.rules.filter((x) => x.origin === "draft")
  const mandaRiga = (r: Regola) => (cambia: Partial<RigaIn>) =>
    manda({
      rules: [
        ...inBozza.filter((x) => x.measure !== r.measure).map((x) => riga(x)),
        riga(r, cambia),
      ],
      expression: null,
    })
  const mandaFormula = (text: string, enabled: boolean) =>
    manda({ rules: inBozza.map((x) => riga(x)), expression: { text, enabled } })
  return (
    <div className="al-sel__colonna-16" role="group" aria-label={t("selection.rules")}>
      <div className="al-sel__riga-22">
        <span className="al-sel__riga-23">
          <b className="al-sel__testo-26">{t("selection.rules.title")}</b>
          <span className="al-sel__testo-4">{totale}</span>
        </span>
        <span className="al-sel__riga-24">
          {setup && (
            <select
              value={setup.scelto}
              onChange={(e) => setup.scegli(e.target.value)}
              aria-label={t("selection.rules.setup")}
              className="al-tendina al-tendina--tondo"
              style={{
                flex: "none",
                alignSelf: "flex-start",
                maxWidth: "100%",
                minHeight: 44,
                boxSizing: "border-box",
                fontFamily: "var(--carattere)",
              }}
            >
              {setup.voci.map((v) => (
                <option key={v.k} value={v.k}>
                  {v.l}
                </option>
              ))}
            </select>
          )}
          {g.has_draft && (
            <Pillola
              esito="avviso"
              segno="!"
              testo={t("review.inHand.word")}
              classe="al-sel__pillola-3"
            />
          )}
          <button
            type="button"
            onClick={() => pronta && applica()}
            aria-disabled={pronta ? "false" : "true"}
            className="al-bottone al-bottone--pieno al-bottone--piccolo"
          >
            {appL}
          </button>
        </span>
      </div>
      {dettaglio.rules.map((r) => (
        <RigaSoglia
          key={r.measure}
          r={r}
          arcsec={g.arcsec}
          floor={g.floor_arcsec}
          n={n.get(r.measure) ?? 0}
          scritto={scritti[r.measure]}
          setScritto={(s) => setScritti({ ...scritti, [r.measure]: s })}
          aperto={aperto === r.measure}
          apri={(si) => setAperto(si ? r.measure : null)}
          manda={mandaRiga(r)}
          formato={formato}
        />
      ))}
      <Formula
        key={g.key}
        dettaglio={dettaglio}
        errore={errore}
        scrivi={mandaFormula}
        formato={formato}
      />
      <span className="al-sel__testo-25">
        {`${t("selection.rules.group", { gruppo: nomeGruppo(g) })} `}
        <Link to="/impostazioni/selezione" className="al-sel__collega">
          {t("selection.rules.settingsLink")}
        </Link>
        .
      </span>
    </div>
  )
}
