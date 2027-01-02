import { MISURE_DEL_FILTRO } from "./bande"
import { useState } from "react"

import {
  CalcolatoDelModulo,
  CampoDelModulo,
  TestoDelModulo,
  type TipoDelModulo,
} from "./componenti/Modulo"
import { PillolaScelta } from "./componenti/PillolaScelta"
import type { Formato } from "./componenti/Tema"
import { ALTRA, type DaPagina, ModuloDellaRiga, useUnione } from "./ModuloDellaRiga"
import { rifiutoDetto, useScrittura } from "./ModuloDelGesto"
import type { CampoScheda } from "./SchedaDelPezzo"
import { api, datiOppureRifiuto } from "./api/client"
import type { components } from "./api/schema"
import type { GearList as Pagina, InstrumentOnPage as Pezzo } from "./api/tipi"
import { type Chiave, alPiu, numero, numeroNelCampo, t, maiuscola } from "./i18n"
import { type Limiti, percheNo, useLimitiDellaScheda } from "./limitiDellaScheda"
import { misuraConVirgola, numeroScritto, testo } from "./scritto"

// Body of `PATCH /gear/instruments/{id}`: only the changed card fields, or a merge.
type Scritta = components["schemas"]["InstrumentCorrection"]
// The piece form's fields as typed, by card field name, all strings.
export type Bozza = Record<string, string>

// [T] Attrezzatura.dc.html `SCHEMI` (427): the pills, in the board's order
const SCHEMI = ["refractor", "newtonian", "sct", "rc", "maksutov", "camera_lens", "other"] as const
// gear-form fields answered with pills (design, mono or colour, cooled, size) and their choices
const PILLOLE: Partial<Record<CampoScheda, { v: string; l: Chiave }[]>> = {
  optical_design: SCHEMI.map((v) => ({
    v,
    l: v === "other" ? "ui.word.other" : (`gear.design.${v}` as const),
  })),
  camera_type: [
    { v: "mono", l: "ui.word.mono" },
    { v: "color", l: "ui.word.colour" },
  ],
  cooled: [
    { v: "si", l: "state.yes" },
    { v: "no", l: "state.no" },
  ],
  filter_size: MISURE_DEL_FILTRO.map((v) => ({ v, l: `gear.size.${v}` as const })),
}
// gear-form fields laid out full width
const LARGHI: CampoScheda[] = ["optical_design", "camera_type", "filter_size"]
// gear-form fields that take whole numbers only
const INTERI: CampoScheda[] = ["adc_bits", "slots", "total_steps"]
// gear-form fields sent as free text, not numbers
const TESTI: CampoScheda[] = ["brand", "model", "notes", "sensor"]
// the first block's fields; the API sends them in every kind's card
const CHI: CampoScheda[] = ["brand", "model", "notes"]

// fields whose label is a word other pages say too
const PAROLA_COMUNE: Partial<Record<CampoScheda, Chiave>> = {
  width_px: "gear.f.resolution",
  sensor: "ui.word.sensor",
  model: "ui.word.model",
  cooled: "gear.spec.cooled",
}

// a gear-form field's label, worded for the piece's kind where it differs
function etichetta(kind: Pezzo["kind"], campo: CampoScheda): string {
  const comune = PAROLA_COMUNE[campo]
  if (comune) return maiuscola(t(comune))
  if (campo === "focal_mm" && kind === "guide_scope") return t("ui.word.focalMm")
  if (campo === "filter_size" && kind === "filter_wheel") return t("gear.f.filter_size.wheel")
  if (campo === "thickness_mm" && (kind === "camera" || kind === "guide_camera")) {
    return t("gear.f.thickness_mm.camera")
  }
  return t(`gear.f.${campo}` as Chiave)
}

/** What the card holds now, as the fields write it: the comma, yes/no, "W x H". */
function iniziale(p: Pezzo): Bozza {
  const b: Bozza = { name: p.name }
  for (const c of Object.keys(p) as (keyof Pezzo)[]) {
    const v = p[c]
    if (typeof v === "number") b[c] = numeroNelCampo(v)
    else if (typeof v === "string") b[c] = v
    else if (typeof v === "boolean" && c === "cooled") b[c] = v ? "si" : "no"
  }
  b.width_px = p.width_px && p.height_px ? `${p.width_px} × ${p.height_px}` : "" // glifo-ok: board glyph
  for (const x of p.biases)
    b[`bias:${x.offset}`] = x.bias_adu === null ? "" : numeroNelCampo(x.bias_adu)
  return b
}

/** A changed field as the API takes it; undefined: nothing to send (empty, or not a number). */
function valore(campo: CampoScheda, s: string): unknown {
  if (TESTI.includes(campo)) return testo(s)
  if (campo === "cooled") return s === "si" ? true : s === "no" ? false : undefined
  if (PILLOLE[campo]) return s || undefined
  // the one measure a zero answers: nothing in front of the mirror
  if (campo === "obstruction_pct" && numeroScritto(s) === 0) return 0
  return misuraConVirgola(s, INTERI.includes(campo))
}

/** The fields of a kind's card that go in "dati tecnici", cooling only for a cooled camera. */
function tecniciDi(campi: CampoScheda[], b: Bozza): CampoScheda[] {
  return campi.filter(
    (c) => !CHI.includes(c) && c !== "height_px" && (c !== "cooling_c" || b.cooled === "si"),
  )
}

/** One field of a piece's form: pills for a closed choice, else text. */
function CampoDelPezzo({
  base,
  kind,
  campo: c,
  valore: v,
  onValore,
  origine,
  formato,
}: {
  base: string
  kind: Pezzo["kind"]
  campo: CampoScheda
  valore: string
  onValore: (v: string) => void
  origine: string | undefined
  formato: Formato
}) {
  const id = `${base}-${c}`
  const scelte = PILLOLE[c]
  const lab = etichetta(kind, c)
  return (
    <CampoDelModulo id={id} etichetta={lab} largo={LARGHI.includes(c)} origine={origine}>
      {scelte ? (
        <PillolaScelta
          forma="risposta"
          fondo="vuoto"
          etichetta={lab}
          formato={formato}
          opzioni={scelte.map((s) => ({ l: t(s.l), sel: v === s.v, on: () => onValore(s.v) }))}
        />
      ) : (
        <TestoDelModulo id={id} valore={v} onValore={onValore} />
      )}
    </CampoDelModulo>
  )
}

/** "6248 x 4176" as its two sides; null: not written so. */
function latiScritti(s: string): [string, string] | null {
  const m = /^\s*(\d+)\s*[x×]\s*(\d+)\s*$/i.exec(s) // glifo-ok: board glyph
  return m?.[1] && m[2] ? [m[1], m[2]] : null
}

/** Why the number written in one field cannot go; a resolution is two numbers. */
function percheIlCampo(campo: CampoScheda, lab: string, s: string, limiti: Limiti): string {
  if (campo !== "width_px") return percheNo(campo, lab, s, limiti, INTERI.includes(campo))
  const lati = latiScritti(s)
  if (!lati) return t("gear.form.needSides", { campo: lab })
  return percheNo("width_px", lab, lati[0], limiti) || percheNo("height_px", lab, lati[1], limiti)
}

/** Why the first changed number cannot go, in words; empty: every one can. */
function numeroSbagliato(
  kind: Pezzo["kind"],
  campi: CampoScheda[],
  prima: Bozza,
  b: Bozza,
  limiti: Limiti,
): string {
  for (const c of campi) {
    const s = b[c] ?? ""
    if (s === (prima[c] ?? "") || TESTI.includes(c) || PILLOLE[c] || !s.trim()) continue
    const perche = percheIlCampo(c, etichetta(kind, c), s, limiti)
    if (perche) return perche
  }
  return ""
}

/** Only what changed leaves: sending back what the files said would make it yours. An emptied field
 *  leaves as null, and the backend empties it. */
function scritta(campi: CampoScheda[], prima: Bozza, b: Bozza): Scritta {
  const out: Record<string, unknown> = {}
  const nome = b.name?.trim() ?? ""
  if (b.name !== prima.name && nome) out.name = nome
  for (const c of campi) {
    if (c === "height_px" || (b[c] ?? "") === (prima[c] ?? "")) continue
    if (!b[c]?.trim()) {
      out[c] = null
      if (c === "width_px") out.height_px = null
    } else if (c === "width_px") {
      const lati = latiScritti(b[c])
      if (lati) Object.assign(out, { width_px: Number(lati[0]), height_px: Number(lati[1]) })
    } else if (c === "brand") {
      const marca = b.brand === ALTRA ? testo(b.newBrand ?? "") : b.brand
      if (marca) out.brand = marca
    } else {
      const v = valore(c, b[c] ?? "")
      if (v !== undefined) out[c] = v
    }
  }
  return out as Scritta
}

// an instrument's who-fields: name, maker (or a new one) with where it comes from, and the count
function chiDelPezzo(b: Bozza, metti: (c: string, v: string) => void, origineMarca?: string) {
  const marca = b.brand === ALTRA ? b.newBrand : b.brand
  return {
    nome: b.name ?? "",
    onNome: (v: string) => metti("name", v),
    marca: b.brand ?? "",
    nuovaMarca: b.newBrand ?? "",
    origineMarca,
    onMarca: (v: string) => metti("brand", v),
    onNuovaMarca: (v: string) => metti("newBrand", v),
    chi: { scritti: [b.name, marca, b.model, b.notes].filter((x) => x?.trim()).length, di: 4 },
  }
}

/**
 * Il **modulo di uno strumento** (tavola v82 `modulo`, k `mod`): nome e modello, dati tecnici coi campi
 * che l'API chiede per il suo tipo, "dai file" o "inserito" accanto, i valori calcolati dal backend
 * (si aggiornano dopo Salva), il bias per offset, "Unisci a" ed Elimina.
 */
export function ModuloDelPezzo({
  pezzo: p,
  pagina,
  formato,
  scansione,
  onChiudi,
}: { pezzo: Pezzo } & DaPagina) {
  const [prima] = useState(() => iniziale(p))
  const [b, setB] = useState<Bozza>(prima)
  const metti = (c: string, v: string) => setB((x) => ({ ...x, [c]: v }))
  const campi = (pagina.cards[p.kind] ?? []) as CampoScheda[]
  const tecnici = tecniciDi(campi, b)
  const unibili = pagina.instruments.filter((o) => p.mergeable_into.includes(o.id))
  const { unione, campi: unisci } = useUnione(prima, setB, unibili)
  const base = `pezzo-${p.id}`
  const limiti = useLimitiDellaScheda()
  const sbagliato =
    numeroSbagliato(p.kind, campi, prima, b, limiti) ||
    p.biases
      .map((x) => `bias:${x.offset}`)
      .filter((k) => b[k] !== prima[k])
      .map((k) => percheNo("bias_adu", t("gear.f.bias"), b[k] ?? "", limiti))
      .find(Boolean) ||
    ""
  const scrivi = useScrittura(async () => {
    if (unione) {
      const { data, error } = await api.PATCH("/api/v1/gear/instruments/{instrument_id}", {
        params: { path: { instrument_id: p.id } },
        body: { merge_into: Number(unione) },
      })
      if (error) throw error
      return data
    }
    // the biases first: the card's PATCH may start the worker, and a bias then waits (409)
    for (const x of p.biases) {
      const k = `bias:${x.offset}`
      if (b[k] === prima[k]) continue
      const adu = misuraConVirgola(b[k] ?? "") ?? null // emptied: the bias is taken back
      const put = await api.PUT("/api/v1/gear/instruments/{camera_id}/biases", {
        params: { path: { camera_id: p.id } },
        body: { offset: x.offset, bias_adu: adu },
      })
      if (put.error) throw put.error
    }
    const { data, error } = await api.PATCH("/api/v1/gear/instruments/{instrument_id}", {
      params: { path: { instrument_id: p.id } },
      body: scritta(campi, prima, b),
    })
    if (error) throw error
    return data
  }, onChiudi)

  const origine = (c: string) =>
    !b[c]
      ? undefined
      : p.from_files.includes(c) && b[c] === prima[c]
        ? t("gear.form.fromFiles")
        : t("gear.form.declared")
  const campo = (c: CampoScheda) => (
    <CampoDelPezzo
      key={c}
      base={base}
      kind={p.kind}
      campo={c}
      valore={b[c] ?? ""}
      onValore={(v) => metti(c, v)}
      origine={origine(c)}
      formato={formato}
    />
  )
  const n = p.numbers
  const dopo = (c: CampoScheda) => {
    if (c === "focal_mm" && p.kind === "optics") {
      const rf = n.focal_ratio?.value
      const dw = n.dawes?.value
      return [
        <CalcolatoDelModulo
          key="rf"
          id={`${base}-rf`}
          etichetta={t("gear.n.focal_ratio")}
          valore={rf == null ? null : t("gear.rig.ratio", { n: alPiu(rf, 1) })}
          manca={t("gear.calc.needRatio")}
        />,
        <CalcolatoDelModulo
          key="pr"
          id={`${base}-pr`}
          etichetta={t("gear.calc.resolving")}
          valore={dw == null ? null : t("gear.calc.arcsec", { n: alPiu(dw, 2) })}
          manca={t("gear.calc.needAperture")}
        />,
      ]
    }
    if (c === "pixel_size_um") {
      const s = n.sensor_size
      const v =
        s?.width != null && s.height != null
          ? t("gear.n.sensor.value", { larghezza: alPiu(s.width, 1), altezza: alPiu(s.height, 1) })
          : null
      return [
        <CalcolatoDelModulo
          key="ds"
          id={`${base}-ds`}
          etichetta={t("gear.calc.sensor")}
          valore={v}
          manca={t("gear.calc.needSensor")}
        />,
      ]
    }
    if (c === "adc_bits") {
      return p.biases.map((x) => {
        const k = `bias:${x.offset}`
        const lab =
          p.biases.length === 1
            ? t("gear.f.bias")
            : x.offset === null
              ? t("gear.f.biasNoOffset")
              : t("gear.f.biasAt", { n: numero(x.offset) })
        return (
          <CampoDelModulo
            key={k}
            id={`${base}-${k}`}
            etichetta={lab}
            origine={b[k] ? t("gear.form.declared") : undefined}
          >
            <TestoDelModulo id={`${base}-${k}`} valore={b[k] ?? ""} onValore={(v) => metti(k, v)} />
          </CampoDelModulo>
        )
      })
    }
    return []
  }

  const bias = p.biases.map((x) => `bias:${x.offset}`)
  return (
    <ModuloDellaRiga
      base={base}
      titolo={p.name}
      formato={formato}
      pagina={pagina}
      scansione={scansione}
      {...chiDelPezzo(b, metti, origine("brand"))}
      tecnici={{
        scritti: [...tecnici, ...bias].filter((c) => b[c]?.trim()).length,
        di: tecnici.length + bias.length,
      }}
      manca={sbagliato}
      {...unisci}
      frame={p.frames}
      scrittura={{ onSalva: () => scrivi.mutate(), occupato: scrivi.isPending }}
      rifiuto={rifiutoDetto(scrivi.error)}
      elimina={{
        rifiuto: p.delete_refused,
        inSetup: p.in_rigs,
        manda: () =>
          api.DELETE("/api/v1/gear/instruments/{instrument_id}", {
            params: { path: { instrument_id: p.id } },
          }),
      }}
      onChiudi={onChiudi}
      campiChi={
        <>
          {campo("model")}
          <CampoDelModulo
            id={`${base}-notes`}
            etichetta={t("gear.f.notes")}
            largo
            origine={origine("notes")}
          >
            <TestoDelModulo
              id={`${base}-notes`}
              valore={b.notes ?? ""}
              onValore={(v) => metti("notes", v)}
            />
          </CampoDelModulo>
        </>
      }
      campiTecnici={tecnici.flatMap((c) => [campo(c), ...dopo(c)])}
    />
  )
}

/**
 * Uno **strumento nuovo** (tavola v82 `modulo`, k `nuovo` col tipo scelto): "Tipo: ... Cambia", nome e
 * modello, i dati tecnici che l'API chiede per il tipo. Niente calcolati: li da' l'API dopo Salva.
 * La bozza la tiene chi lo apre, perche' sopravviva a "Cambia".
 */
export function NuovoPezzo({
  kind,
  pagina,
  formato,
  scansione,
  tipo,
  bozza: b,
  onBozza,
  onChiudi,
}: {
  kind: Pezzo["kind"]
  pagina: Pagina
  formato: Formato
  scansione: boolean
  tipo: TipoDelModulo & { onCambia: () => void }
  bozza: Bozza
  onBozza: (b: Bozza) => void
  onChiudi: () => void
}) {
  const metti = (c: string, v: string) => onBozza({ ...b, [c]: v })
  const campi = (pagina.cards[kind] ?? []) as CampoScheda[]
  const tecnici = tecniciDi(campi, b)
  const base = "aggiungi"
  const limiti = useLimitiDellaScheda()
  const scrivi = useScrittura(
    () =>
      datiOppureRifiuto(
        api.POST("/api/v1/gear/instruments", {
          // only the fields on screen: one the form hid since (cooling, cooled "no") stays home
          body: {
            ...scritta([...CHI, ...tecnici], { name: "" }, b),
            kind,
            name: b.name?.trim() ?? "",
          },
        }),
      ),
    onChiudi,
  )
  const inserito = (c: string) => (b[c] ? t("gear.form.declared") : undefined)
  return (
    <ModuloDellaRiga
      base={base}
      titolo={t("gear.write.add.title")}
      formato={formato}
      pagina={pagina}
      scansione={scansione}
      tipo={tipo}
      {...chiDelPezzo(b, metti, inserito("brand"))}
      tecnici={{ scritti: tecnici.filter((c) => b[c]?.trim()).length, di: tecnici.length }}
      manca={numeroSbagliato(kind, tecnici, {}, b, limiti)}
      scrittura={{ onSalva: () => scrivi.mutate(), occupato: scrivi.isPending }}
      rifiuto={rifiutoDetto(scrivi.error)}
      onChiudi={onChiudi}
      campiChi={
        <>
          {(["model", "notes"] as const).map((c) => (
            <CampoDelModulo
              key={c}
              id={`${base}-${c}`}
              etichetta={c === "model" ? t("ui.word.model") : t("gear.f.notes")}
              largo={c === "notes"}
              origine={inserito(c)}
            >
              <TestoDelModulo
                id={`${base}-${c}`}
                valore={b[c] ?? ""}
                onValore={(v) => metti(c, v)}
              />
            </CampoDelModulo>
          ))}
        </>
      }
      campiTecnici={tecnici.map((c) => (
        <CampoDelPezzo
          key={c}
          base={base}
          kind={kind}
          campo={c}
          valore={b[c] ?? ""}
          onValore={(v) => metti(c, v)}
          origine={inserito(c)}
          formato={formato}
        />
      ))}
    />
  )
}
