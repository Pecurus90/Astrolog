import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query"
import { type ReactNode, useContext, useState } from "react"
import { useNavigate, useSearchParams } from "react-router"

import { api } from "./api/client"
import type { components } from "./api/schema"
import { Avviso } from "./componenti/Avviso"
import { NIENTE } from "./componenti/CampoIntero"
import { useFormato } from "./componenti/formato"
import { PillolaScelta } from "./componenti/PillolaScelta"
import { Scheletro } from "./componenti/Scheletro"
import { CartaImpostazioni, Errore } from "./ImpostazioniComune"
import { SalvataggioFallito } from "./ImpostazioniGenerale"
import { type Chiave, maiuscola, numero, numeroNelCampo, t } from "./i18n"
import { numeroScritto } from "./scritto"

// Answer of `/settings/setup/night`: every setup, each number's bounds, what empty stands for.
type Elenco = components["schemas"]["NightSetups"]
// A setup's night as written; null where nothing is.
type Notte = components["schemas"]["NightSetupOut"]
// What the PUT takes: the night whole.
type Corpo = components["schemas"]["NightSetupIn"]
// A number's bounds as the PUT checks them.
type Limite = components["schemas"]["NightLimit"]
// A step's time as the plugin has measured it.
type Misurato = components["schemas"]["NightStepTime"]
// The night's number fields.
type Numero = {
  [K in keyof Corpo]-?: NonNullable<Corpo[K]> extends number ? K : never
}[keyof Corpo]
// A unit: short beside the field, long for who listens ("min", "minuti").
type Unita = { u: Chiave; a: Chiave }
// A number row: field, label, unit, the help at its right, where its automatic value comes from,
// what an automatic value still to come waits for.
type Riga = { k: Numero; l: Chiave; u: Unita; s?: Chiave; a?: Chiave; m?: Chiave }

// Query key of the setups' list.
const ELENCO = ["settings", "night"] as const
// Minutes: from the Sun's event, and the meridian's three as N.I.N.A. shows them.
const MIN: Unita = { u: "settings.night.unit.min", a: "settings.night.unit.min.long" }
// Seconds: every step the setup takes.
const SEC: Unita = { u: "settings.night.unit.s", a: "settings.night.unit.s.long" }
// Hours: an autofocus every.
const ORE: Unita = { u: "settings.night.unit.h", a: "settings.night.unit.h.long" }
// Degrees: the Sun of the sky flats.
const GRADI: Unita = { u: "settings.night.unit.deg", a: "settings.night.unit.deg.long" }
// Pixels: the streak of a NEO.
const PX: Unita = { u: "settings.night.unit.px", a: "settings.night.unit.px.long" }
// Per cent: the part of the field.
const PCT: Unita = { u: "settings.night.unit.pct", a: "settings.night.unit.pct.long" }
// Seconds of arc: the guiding.
const ARCSEC: Unita = { u: "settings.night.unit.arcsec", a: "settings.night.unit.arcsec.long" }
// Degrees Celsius: the camera's temperature.
const C: Unita = { u: "settings.night.unit.c", a: "settings.night.unit.c" }

// [T] Impostazioni v139 `planner.tempi` (soglie.js:51-61), groups in its order; the words are
// the Night plan's own (`plan.time.*`, `plan.step.*`), capitalised.
const AVVIO_CHIUSURA: Riga[] = [
  { k: "cool_s", l: "plan.time.cool", u: SEC },
  { k: "unpark_s", l: "plan.step.unpark", u: SEC },
  { k: "open_s", l: "plan.time.open", u: SEC, s: "settings.night.roof" },
  { k: "park_s", l: "plan.step.park", u: SEC },
  { k: "close_s", l: "plan.time.close", u: SEC, s: "settings.night.roof" },
  { k: "warm_s", l: "plan.time.warm", u: SEC },
]
// Per object: slew and centre, autofocus.
const PER_OGGETTO: Riga[] = [
  { k: "slew_s", l: "plan.step.slew", u: SEC, a: "settings.night.auto.frames" },
  { k: "focus_s", l: "plan.step.focus", u: SEC, a: "settings.night.auto.frames" },
]
// During the frames, then the flip's three numbers from N.I.N.A.'s profile.
const DURANTE: Riga[] = [
  { k: "filter_s", l: "plan.time.filter", u: SEC },
  { k: "dither_s", l: "plan.time.dither", u: SEC },
  { k: "download_s", l: "plan.time.download", u: SEC, a: "settings.night.auto.announced" },
  { k: "focus_every_h", l: "plan.time.focusEvery", u: ORE, s: "settings.night.focusEvery.hint" },
  { k: "flip_s", l: "plan.time.flip", u: SEC },
  { k: "panel_s", l: "settings.night.panel", u: SEC },
  { k: "flip_pause_min", l: "plan.legend.pause", u: MIN, s: "settings.night.fromProfile" },
  { k: "flip_after_min", l: "settings.night.flipAfter", u: MIN, s: "settings.night.fromProfile" },
  { k: "flip_max_min", l: "settings.night.flipMax", u: MIN, s: "settings.night.fromProfile" },
]
// When N.I.N.A. stops a frame for its guiding: the loss accepted, and the RMS it becomes.
const GUIDA: Riga[] = [
  { k: "guide_loss_pct", l: "settings.night.guideLoss", u: PCT, a: "settings.night.auto.loss" },
  {
    k: "guide_limit_arcsec",
    l: "settings.night.guideLimit",
    u: ARCSEC,
    a: "settings.night.auto.guide",
    m: "settings.night.auto.guide.wait",
  },
]
// Shown with "Flat a fine notte" yes: minutes per filter, the Sun of the sky flats.
const FLAT: Riga[] = [
  { k: "flat_s", l: "settings.night.flatEach", u: SEC, s: "settings.night.flatEach.hint" },
  { k: "sky_flat_sun_deg", l: "settings.night.skySun", u: GRADI, s: "settings.night.skySun.hint" },
]
// NEOs and comets: how far one may trail, how much of the field it may cross.
const RICERCA: Riga[] = [
  { k: "streak_px", l: "settings.night.streak", u: PX, a: "settings.night.auto.streak" },
  { k: "field_pct", l: "settings.night.field", u: PCT, a: "settings.night.auto.field" },
]
// Camera temperature per meteorological season; empty is N.I.N.A.'s profile.
const STAGIONI: Riga[] = [
  { k: "winter_temp_c", l: "settings.night.winter", u: C },
  { k: "spring_temp_c", l: "settings.night.spring", u: C },
  { k: "summer_temp_c", l: "settings.night.summer", u: C },
  { k: "autumn_temp_c", l: "settings.night.autumn", u: C },
]
// Every time of the night: all empty says "nothing written" (board `tempi-nota`).
const TEMPI = [...AVVIO_CHIUSURA, ...PER_OGGETTO, ...DURANTE].map((r) => r.k)

// Start events, lightest first as the API lists them, with their words.
const AVVII = {
  sunset: "settings.night.start.sunset",
  civil: "settings.night.start.civil",
  nautical: "settings.night.start.nautical",
  astronomical: "settings.night.start.astronomical",
} as const satisfies Record<NonNullable<Corpo["start_event"]>, Chiave>
// End events, darkest first as the API lists them, with their words.
const FINI = {
  astronomical: "settings.night.end.astronomical",
  nautical: "settings.night.end.nautical",
  civil: "settings.night.end.civil",
  sunrise: "settings.night.end.sunrise",
} as const satisfies Record<NonNullable<Corpo["end_event"]>, Chiave>

/** A number's bounds in words: "da 0 in su", "da -20 a meno di 0". */
function limiteDetto(l: Limite): string {
  const a = l.min === null ? "" : numero(l.min)
  const b = l.max === null ? "" : numero(l.max)
  if (l.max === null)
    return t(l.min_in ? "settings.night.range.from" : "settings.night.range.over", { a })
  return t(l.max_in ? "settings.night.range.both" : "settings.night.range.below", { a, b })
}

/** Whether a number sits inside its bounds. */
function dentro(n: number, l: Limite | undefined): boolean {
  if (!l) return true
  const sopra = l.min === null || (l.min_in ? n >= l.min : n > l.min)
  const sotto = l.max === null || (l.max_in ? n <= l.max : n < l.max)
  return sopra && sotto
}

/**
 * **Piano della notte** (passo 44.4.2.2, Marco 21/12: in Impostazioni > N.I.N.A.): per setup,
 * tutto cio' che entra nel piano. Carta "Tempi della notte" della tavola v139 (Impostazioni:209-214)
 * con avvio e fine, flat al cielo e temperatura per stagione aggiunti. Ogni campo scrive la notte
 * intera: il PUT azzera cio' che non riceve.
 */
export function CartaNotte() {
  const formato = useFormato()
  const vai = useNavigate()
  const elenco = useQuery({
    queryKey: ELENCO,
    queryFn: async () => {
      const { data, error } = await api.GET("/api/v1/settings/setup/night")
      if (error) throw new Error(t("settings.night.failed"))
      return data
    },
  })
  return (
    <CartaImpostazioni formato={formato} colonne={12} gap={0} etichetta={t("nav.plan")}>
      {elenco.isPending && <Scheletro formato={formato} griglia="minmax(0,1fr)" carte={ATTESA} />}
      {elenco.isError && (
        <Avviso
          tipo="blocco"
          formato={formato}
          segno="!"
          titolo={t("settings.night.failed")}
          testo={t("settings.night.failed.why")}
          azione={t("action.retry")}
          onAzione={() => void elenco.refetch()}
        />
      )}
      {elenco.data?.setups.length === 0 && (
        <Avviso
          tipo="blocco"
          formato={formato}
          segno="?"
          titolo={t("settings.night.empty")}
          testo={t("settings.night.empty.why")}
          azione={t("settings.nina.empty.gear")}
          onAzione={() => void vai("/attrezzatura")}
        />
      )}
      {!!elenco.data?.setups.length && <NotteDelSetup elenco={elenco.data} />}
    </CartaImpostazioni>
  )
}

// The card's skeleton while the setups come.
const ATTESA = [
  { h: "220px", pad: "8px 0", gap: "14px", blocchi: [{ h: "14px", w: "40%" }, { h: "36px", w: "100%" }, { h: "36px", w: "100%" }] },
] // prettier-ignore

/** The chosen setup's night: from `?setup=`, else the first by name. */
function NotteDelSetup({ elenco }: { elenco: Elenco }) {
  const [indirizzo, cambia] = useSearchParams()
  const chiesto = Number(indirizzo.get("setup"))
  const setup = elenco.setups.find((s) => s.id === chiesto) ?? elenco.setups[0]
  const notte = useQuery({
    queryKey: [...ELENCO, setup?.id],
    queryFn: async () => {
      const { data, error } = await api.GET("/api/v1/settings/setup/{rig_id}/night", {
        params: { path: { rig_id: setup?.id ?? 0 } },
      })
      if (error) throw new Error(t("settings.night.failed"))
      return data
    },
    enabled: setup !== undefined,
  })
  if (!setup) return null
  const scegli = (id: number) =>
    cambia(
      (p) => {
        p.set("setup", String(id))
        return p
      },
      { replace: true },
    )
  return (
    <>
      <span className="al-imp__riga-9">
        <span className="al-testo al-testo--titolo al-testo--forte">{t("nav.plan")}</span>
        <span className="al-testo al-testo--piccolo al-testo--tenue">
          {t("settings.night.sub", { setup: setup.name, riga: setup.sub_line })}
        </span>
      </span>
      {elenco.setups.length > 1 && (
        <PillolaScelta
          forma="segmentato"
          ruolo="radio"
          etichetta={t("settings.night.setup")}
          classe="al-scelta--sottili al-imp__tempi-setup"
          opzioni={elenco.setups.map((s) => ({
            l: s.name,
            sel: s.id === setup.id,
            on: () => scegli(s.id),
          }))}
        />
      )}
      {notte.data && <Campi key={setup.id} notte={notte.data} elenco={elenco} nome={setup.name} />}
    </>
  )
}

/** The groups of one setup's night; a change writes the night whole and reads it back. */
function Campi({ notte, elenco, nome }: { notte: Notte; elenco: Elenco; nome: string }) {
  const cache = useQueryClient()
  const fallito = useContext(SalvataggioFallito)
  const tel = useFormato() === "telefono"
  const chiave = [...ELENCO, notte.rig_id]
  const scrivi = useMutation({
    mutationKey: chiave,
    // one PUT at a time, in order: each carries the night with the ones before it
    scope: { id: `night-${notte.rig_id}` },
    onMutate: (body) => cache.setQueryData<Notte>(chiave, { ...notte, ...body }),
    mutationFn: async (body: Corpo) => {
      const { data, error } = await api.PUT("/api/v1/settings/setup/{rig_id}/night", {
        params: { path: { rig_id: notte.rig_id } },
        body,
      })
      if (error) throw new Error(t("settings.saveFailed"))
      return data
    },
    onSuccess: (data) => {
      // the last PUT in line reads back; an older answer would hide the newer values
      if (cache.isMutating({ mutationKey: chiave }) === 1) cache.setQueryData(chiave, data)
      void cache.invalidateQueries({ queryKey: ["planner"] })
      void cache.invalidateQueries({ queryKey: ["night-plan"] }) // the plan reads these times
      fallito(null)
    },
    onError: (_e, body) => {
      void cache.invalidateQueries({ queryKey: chiave })
      fallito(() => scrivi.mutate(body))
    },
  })
  const manda = (cambio: Partial<Corpo>) => {
    const {
      rig_id: _,
      auto: _a,
      from_profile: _p,
      guide_at_least: _g,
      measured: _m,
      ...corpo
    } = cache.getQueryData<Notte>(chiave) ?? notte
    scrivi.mutate({ ...corpo, ...cambio })
  }
  // what an empty field stands for, in words; null: it stands for nothing
  const auto = (k: Numero): string | null => {
    if (k === "sky_flat_sun_deg") return numero(elenco.auto.sky_flat_sun_deg)
    const v = notte.auto[k]
    return v === undefined ? null : numero(v)
  }
  const riga = (r: Riga) => {
    const letto = notte.from_profile[r.k]
    if (typeof letto === "number")
      return (
        <Fila key={r.k} tel={tel} etichetta={maiuscola(t(r.l))} nota={t("settings.night.profile")}>
          <span className="al-testo al-testo--testo">{`${numero(letto)} ${t(r.u.u)}`}</span>
        </Fila>
      )
    return (
      <RigaNumero
        key={r.k}
        riga={r}
        tel={tel}
        valore={notte[r.k] ?? null}
        auto={auto(r.k)}
        limite={elenco.limits[r.k]}
        misurato={notte.measured[r.k]}
        onNumero={(n) => manda({ [r.k]: n })}
      />
    )
  }
  const vuota = TEMPI.every(
    (k) => notte[k] == null && notte.auto[k] == null && notte.from_profile[k] == null,
  )
  return (
    <>
      {vuota && (
        <span className="al-imp__tempi-nota al-testo al-testo--piccolo al-testo--tenue">
          {t("settings.night.none", { setup: nome })}
        </span>
      )}
      <Gruppo t="settings.night.group.window" u="settings.night.group.window.u" />
      <RigaEvento
        tipo="start"
        tel={tel}
        voci={AVVII}
        evento={notte.start_event ?? null}
        scarto={notte.start_offset_min ?? null}
        auto={t(AVVII[elenco.auto.start_event])}
        limite={elenco.limits.start_offset_min}
        manda={(e, s) =>
          manda({ start_event: e as keyof typeof AVVII | null, start_offset_min: s })
        }
      />
      <RigaEvento
        tipo="end"
        tel={tel}
        voci={FINI}
        evento={notte.end_event ?? null}
        scarto={notte.end_offset_min ?? null}
        auto={t(FINI[elenco.auto.end_event])}
        limite={elenco.limits.end_offset_min}
        manda={(e, s) => manda({ end_event: e as keyof typeof FINI | null, end_offset_min: s })}
      />
      <Gruppo t="settings.night.group.startStop" u="settings.night.group.seconds" />
      {AVVIO_CHIUSURA.map(riga)}
      <Gruppo t="settings.night.group.object" u="settings.night.group.seconds" />
      {PER_OGGETTO.map(riga)}
      <Gruppo t="settings.night.group.frames" u="settings.night.group.frames.u" />
      {DURANTE.map(riga)}
      <SiNoDeiFlat notte={notte} tel={tel} manda={manda} />
      {notte.flat_on && FLAT.map(riga)}
      <Gruppo t="settings.night.group.guide" u="settings.night.group.guide.u" />
      {GUIDA.map((r) =>
        riga(
          r.k === "guide_limit_arcsec" && notte.guide_at_least
            ? { ...r, a: "settings.night.auto.guide.least" }
            : r,
        ),
      )}
      <Gruppo t="nav.research" u="settings.night.group.research.u" />
      {RICERCA.map(riga)}
      <RigaSiNo
        tel={tel}
        l="settings.night.researchFlip"
        nota={t("settings.night.researchFlip.hint")}
        // unwritten is a No (piano-della-notte.md, "Il flip nelle serie")
        valore={notte.research_flip ?? false}
        onScelta={(v) => manda({ research_flip: v })}
      />
      <Gruppo t="settings.night.group.temp" u="settings.night.group.temp.u" />
      {STAGIONI.map(riga)}
    </>
  )
}

/** Flats at the end of the night, and with them the panel, read only once the profile says it. */
function SiNoDeiFlat({
  notte,
  tel,
  manda,
}: {
  notte: Notte
  tel: boolean
  manda: (cambio: Partial<Corpo>) => void
}) {
  const dalProfilo = notte.from_profile.flat_panel !== undefined
  return (
    <>
      <RigaSiNo
        tel={tel}
        l="settings.night.flat"
        nota={t("settings.night.flat.hint")}
        valore={notte.flat_on ?? null}
        onScelta={(v) => manda({ flat_on: v })}
      />
      {notte.flat_on && (
        <RigaSiNo
          tel={tel}
          l="settings.night.flatPanel"
          nota={dalProfilo ? t("settings.night.profile") : ""}
          valore={notte.flat_panel ?? null}
          {...(dalProfilo ? {} : { onScelta: (v: boolean) => manda({ flat_panel: v }) })}
        />
      )}
    </>
  )
}

/** A yes or no of the night; without `onScelta` it is the profile's, read only. */
function RigaSiNo({
  tel,
  l,
  nota,
  valore,
  onScelta,
}: {
  tel: boolean
  l: Chiave
  nota: string
  valore: boolean | null
  onScelta?: (v: boolean) => void
}) {
  const parola = (v: boolean) => t(v ? "settings.night.flat.yes" : "settings.night.flat.no")
  return (
    <Fila tel={tel} etichetta={t(l)} nota={nota}>
      {onScelta ? (
        <PillolaScelta
          forma="segmentato"
          ruolo="radio"
          etichetta={t(l)}
          classe="al-scelta--sottili"
          opzioni={[true, false].map((v) => ({
            l: parola(v),
            sel: valore === v,
            on: () => onScelta(v),
          }))}
        />
      ) : (
        <span className="al-testo al-testo--testo">{parola(valore ?? false)}</span>
      )}
    </Fila>
  )
}

/** A group's head: its name, its units at the right (board `al-imp__riga-25`). */
function Gruppo({ t: nome, u }: { t: Chiave; u: Chiave }) {
  return (
    <span className="al-imp__riga-25 al-separato al-testo al-testo--medio al-testo--forte">
      {t(nome)}
      <span className="al-testo al-testo--nota al-testo--tenue">{t(u)}</span>
    </span>
  )
}

/** What a written number field holds: the comma as the point, the true minus as the dash. */
const letto = (s: string): number | null | undefined =>
  s.trim() === "" ? null : numeroScritto(s.replace("−", "-")) // glifo-ok: the true minus

/** Why a number read from a field cannot be sent; empty when it can (null: field emptied). */
function erroreDi(n: number | null | undefined, limite: Limite | undefined, intero: boolean) {
  if (n === undefined) return t("settings.night.notNumber")
  if (n === null) return ""
  if (intero && !Number.isInteger(n)) return t("settings.night.notWhole")
  return limite && !dentro(n, limite) ? limiteDetto(limite) : ""
}

/** A number being written: its text, why it cannot go, and `lascia` that sends it on leaving the
 *  field when it changed and fits, then shows the saved value again. */
function useScritto(valore: number | null, limite: Limite | undefined, intero = false) {
  const [scritto, setScritto] = useState<string | null>(null)
  const s = scritto ?? (valore === null ? "" : numeroNelCampo(valore))
  const n = letto(s)
  const errore = erroreDi(n, limite, intero)
  const lascia = (manda: (n: number | null) => void) => {
    if (scritto === null || errore || n === undefined) return
    if (n !== valore) manda(n)
    setScritto(null)
  }
  return { s, errore, setScritto, lascia }
}

/** The help at a number's right: the automatic value and where it comes from, the one a written
 *  field goes back to, or the row's own. */
function notaDi(
  riga: Riga,
  valore: number | null,
  auto: string | null,
  misurato: Misurato | undefined,
): string {
  const aiuto = riga.s ?? riga.m
  if (auto === null) return aiuto ? t(aiuto) : ""
  if (valore !== null) return t("settings.night.auto.empty", { v: auto })
  const notti = misurato?.nights ? "settings.night.auto.guide" : "settings.night.auto.trial"
  const da = misurato ? notti : (riga.s ?? riga.a ?? "settings.night.profile")
  return t("settings.night.auto.from", { v: auto, da: t(da) })
}

/** The measured time beside a written number far from it, and the press that writes it. */
function Proposta({
  misurato,
  unita,
  campo,
  onUsa,
}: {
  misurato: Misurato
  unita: string
  campo: string
  onUsa: () => void
}) {
  const v = numero(misurato.seconds)
  return (
    <span className="al-riga al-spazio-3">
      {t(misurato.nights ? "settings.night.measured" : "settings.night.measured.trial", {
        v,
        u: unita,
      })}
      <button
        type="button"
        className="al-bottone al-bottone--testo"
        aria-label={t("settings.night.measured.use.aria", { v, u: unita, campo })}
        onClick={onUsa}
      >
        {t("settings.night.measured.use")}
      </button>
    </span>
  )
}

/** A number of the night: written freely, sent on leaving the field when it changed and fits. */
function RigaNumero({
  riga,
  tel,
  valore,
  limite,
  auto,
  misurato,
  onNumero,
}: {
  riga: Riga
  tel: boolean
  valore: number | null
  limite: Limite | undefined
  /** What an empty field stands for; null: nothing. */
  auto: string | null
  /** How long the plugin has measured this step to take. */
  misurato: Misurato | undefined
  onNumero: (n: number | null) => void
}) {
  const { s, errore, setScritto, lascia } = useScritto(valore, limite)
  const salva = () => lascia(onNumero)
  const etichetta = maiuscola(t(riga.l))
  const unita = t(riga.u.u)
  const nota = misurato?.propose ? (
    <Proposta
      misurato={misurato}
      unita={unita}
      campo={etichetta}
      onUsa={() => {
        setScritto(null)
        onNumero(misurato.seconds)
      }}
    />
  ) : (
    notaDi(riga, valore, auto, misurato)
  )
  return (
    <Fila tel={tel} etichetta={etichetta} nota={nota} errore={errore}>
      <span className="al-riga al-spazio-3">
        <input
          type="text"
          inputMode="decimal"
          className="al-campo al-campo--numero al-imp__blocco-19"
          aria-label={t("settings.night.aria", { campo: etichetta, u: t(riga.u.a) })}
          aria-invalid={errore ? "true" : "false"}
          placeholder={auto ?? NIENTE}
          value={s}
          onChange={(e) => setScritto(e.target.value.slice(0, 7))}
          onBlur={salva}
          onKeyDown={(e) => {
            if (e.key === "Enter") e.currentTarget.blur()
          }}
        />
        <span className="al-testo al-testo--testo al-testo--tenue">{unita}</span>
      </span>
    </Fila>
  )
}

/**
 * A row: label, control, note. Desktop: the board's three columns (`al-imp__griglia-9`), the error
 * under the control. Phone: label, note and error stacked, the control at the right (board
 * `al-imp__riga-41`), or under them when `sotto` (an event and its minutes do not fit beside).
 */
function Fila({
  tel,
  etichetta,
  nota,
  errore,
  sotto = false,
  children,
}: {
  tel: boolean
  etichetta: string
  nota: ReactNode
  errore?: string
  sotto?: boolean
  children: ReactNode
}) {
  if (!tel)
    return (
      <div className="al-imp__griglia-9 al-separato al-separato--riga">
        <span className="al-testo al-testo--testo al-testo--tenue">{etichetta}</span>
        {errore === undefined ? (
          children
        ) : (
          <span className="al-colonna al-spazio-2 al-riducibile">
            {children}
            <Errore tel={false} testo={errore} />
          </span>
        )}
        <span className="al-testo al-testo--piccolo al-testo--tenue">{nota}</span>
      </div>
    )
  const testi = (
    <span className="al-colonna al-spazio-1 al-riducibile">
      <span className="al-testo al-testo--testo">{etichetta}</span>
      {nota && <span className="al-testo al-testo--nota al-testo--tenue">{nota}</span>}
      <Errore tel testo={errore ?? ""} />
    </span>
  )
  return sotto ? (
    <div className="al-colonna al-spazio-2 al-separato">
      {testi}
      {children}
    </div>
  ) : (
    <div className="al-riga al-tra al-spazio-4 al-separato">
      {testi}
      <span className="al-fisso">{children}</span>
    </div>
  )
}

/** Start or end: a Sun event and minutes from it; "automatico" clears both. */
function RigaEvento({
  tipo,
  tel,
  voci,
  evento,
  scarto,
  auto,
  limite,
  manda,
}: {
  tipo: "start" | "end"
  tel: boolean
  voci: Record<string, Chiave>
  evento: string | null
  scarto: number | null
  auto: string
  limite: Limite | undefined
  manda: (evento: string | null, scarto: number | null) => void
}) {
  const { s, errore, setScritto, lascia } = useScritto(scarto, limite, true)
  const salva = () => lascia((n) => manda(evento, n ?? 0))
  const nome = t(tipo === "start" ? "settings.night.start" : "settings.night.end")
  return (
    <Fila tel={tel} etichetta={nome} nota={t("settings.night.offset.hint")} errore={errore} sotto>
      <span className="al-riga al-spazio-3">
        <select
          className="al-tendina al-tendina--freccia"
          aria-label={nome}
          value={evento ?? ""}
          onChange={(e) => {
            const v = e.target.value
            manda(v === "" ? null : v, v === "" ? null : (scarto ?? 0))
          }}
        >
          <option value="">{t("settings.night.auto", { v: auto })}</option>
          {Object.entries(voci).map(([k, l]) => (
            <option key={k} value={k}>
              {t(l)}
            </option>
          ))}
        </select>
        <input
          type="text"
          inputMode="numeric"
          className="al-campo al-campo--numero al-campo--stretto"
          aria-label={t("settings.night.offset.aria", { evento: nome })}
          aria-invalid={errore ? "true" : "false"}
          disabled={evento === null}
          placeholder={NIENTE}
          value={s}
          onChange={(e) => setScritto(e.target.value.slice(0, 4))}
          onBlur={salva}
          onKeyDown={(e) => {
            if (e.key === "Enter") e.currentTarget.blur()
          }}
        />
        <span className="al-testo al-testo--testo al-testo--tenue">{t(MIN.u)}</span>
      </span>
    </Fila>
  )
}
