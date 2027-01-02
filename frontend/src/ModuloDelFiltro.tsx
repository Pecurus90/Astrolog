import { useState } from "react"

import {
  CampoDelModulo,
  TendinaDelModulo,
  TestoDelModulo,
  type TipoDelModulo,
} from "./componenti/Modulo"
import { PillolaScelta } from "./componenti/PillolaScelta"
import type { Formato } from "./componenti/Tema"
import { ALTRA, type DaPagina, ModuloDellaRiga, useUnione } from "./ModuloDellaRiga"
import { tintaDi } from "./MisureDati"
import { BANDE, MISURE_DEL_FILTRO } from "./bande"
import { rifiutoDetto, useScrittura } from "./ModuloDelGesto"
import { api, datiOppureRifiuto } from "./api/client"
import { codiceDi } from "./api/motivo"
import type { components } from "./api/schema"
import type { Band as Banda, FilterOnPage as Filtro, GearList as Pagina } from "./api/tipi"
import { type Chiave, numeroNelCampo, t, maiuscola } from "./i18n"
import { type Limiti, percheNo, useLimitiDellaScheda } from "./limitiDellaScheda"
import { misuraConVirgola, testo } from "./scritto"

// Body of `PATCH /gear/filters/{id}`: only the changed card fields, or a merge (`merge_into`).
type Scritta = components["schemas"]["FilterCorrection"]

// the bands and the filter sizes are the app's one lists (`bande.ts`)
// yes and no pills of the filter form's boolean fields
const SI_NO: { v: string; l: Chiave }[] = [
  { v: "si", l: "state.yes" },
  { v: "no", l: "state.no" },
]

// The filter form's fields as typed, all strings until `scritta` reads them.
interface Bozza {
  name: string
  brand: string
  newBrand: string
  model: string
  bande: [string, string][]
  filter_size: string
  mounted: string
  fast_optics: string
  thickness_mm: string
}

/** A filter not written yet: one band to choose. */
const VUOTO: Bozza = {
  name: "",
  brand: "",
  newBrand: "",
  model: "",
  bande: [["", ""]],
  filter_size: "",
  mounted: "",
  fast_optics: "",
  thickness_mm: "",
}

// a stored yes/no as the pill's value, empty when unknown
const siNo = (v: boolean | null) => (v === null ? "" : v ? "si" : "no")
// a yes/no pill's value back to a boolean, undefined when unset
const daSiNo = (s: string) => (s === "si" ? true : s === "no" ? false : undefined)
// the error code in an API refusal's detail, undefined when there is none
// the message for a refused filter write; a taken name is said as a filter's (board ERR, name
// taken by a filter)
const rifiutoDelFiltro = (e: unknown) =>
  codiceDi(e) === "name_taken" ? t("gear.write.spellingTaken") : rifiutoDetto(e)

// the filter form's starting draft from the stored filter, numbers as the fields write them
function iniziale(f: Filtro): Bozza {
  return {
    name: f.name,
    brand: f.brand ?? "",
    newBrand: "",
    model: f.model ?? "",
    bande: f.bands.length
      ? f.bands.map((x) => [x.band, x.width_nm === null ? "" : numeroNelCampo(x.width_nm)])
      : // a band the name gives, not yet written: the form starts on it, sent only if changed
        [[BANDE.includes(f.passband as Banda) ? (f.passband as string) : "", ""]],
    filter_size: f.filter_size ?? "",
    mounted: siNo(f.mounted),
    fast_optics: siNo(f.fast_optics),
    thickness_mm: f.thickness_mm === null ? "" : numeroNelCampo(f.thickness_mm),
  }
}

/** The bands written, a band without its name left out (board `bandeV`). */
function bande(b: Bozza): { band: Banda; width_nm: number | null }[] {
  return b.bande.flatMap(([band, nm]) =>
    BANDE.includes(band as Banda)
      ? [{ band: band as Banda, width_nm: misuraConVirgola(nm) ?? null }]
      : [],
  )
}

/** Only what changed leaves, as for a piece. */
function scritta(prima: Bozza, b: Bozza): Scritta {
  const out: Scritta = {}
  if (b.name !== prima.name && b.name.trim()) out.name = b.name.trim()
  const marca = b.brand === ALTRA ? testo(b.newBrand) : b.brand
  if (marca !== undefined && marca !== prima.brand) out.brand = marca || null
  const modello = b.model.trim()
  if (modello !== prima.model) out.model = modello || null
  if (JSON.stringify(b.bande) !== JSON.stringify(prima.bande)) out.bands = bande(b)
  if (b.filter_size !== prima.filter_size && b.filter_size) {
    out.filter_size = b.filter_size as NonNullable<Scritta["filter_size"]>
  }
  if (b.mounted !== prima.mounted) out.mounted = daSiNo(b.mounted) ?? null
  if (b.fast_optics !== prima.fast_optics) out.fast_optics = daSiNo(b.fast_optics) ?? null
  if (b.thickness_mm !== prima.thickness_mm)
    out.thickness_mm = misuraConVirgola(b.thickness_mm) ?? null
  return out
}

/** Why the first width or the thickness cannot go; empty: they can. */
function numeroSbagliato(b: Bozza, limiti: Limiti): string {
  const larghezze = b.bande.map(([, nm]) => percheNo("width_nm", t("gear.f.width_nm"), nm, limiti))
  const spessore = percheNo("thickness_mm", t("gear.f.thickness_mm"), b.thickness_mm, limiti)
  return [...larghezze, spessore].find(Boolean) ?? ""
}

/** What a filter's form shell takes from its draft, new or not: name and brand, the two counts,
 *  the bands rule, model, and the technical fields. */
function gusciDelFiltro(
  base: string,
  b: Bozza,
  metti: (o: Partial<Bozza>) => void,
  formato: Formato,
  limiti: Limiti,
) {
  const metteBanda = (i: number, j: 0 | 1, v: string) =>
    metti({
      bande: b.bande.map((y, k) => {
        const z: [string, string] = [...y]
        if (k === i) z[j] = v
        return z
      }),
    })
  const quante = (n: number) =>
    metti({ bande: Array.from({ length: n }, (_, i) => b.bande[i] ?? ["", ""]) })
  const scritte = bande(b).length
  const marca = b.brand === ALTRA ? b.newBrand : b.brand
  const inserito = (v: string) => (v ? t("gear.form.declared") : undefined)
  const pillole = (chiave: keyof Bozza, voci: { v: string; l: string }[], lab: string) => (
    <PillolaScelta
      forma="risposta"
      fondo="vuoto"
      etichetta={lab}
      formato={formato}
      opzioni={voci.map((s) => ({
        l: s.l,
        sel: b[chiave] === s.v,
        on: () => metti({ [chiave]: s.v }),
      }))}
    />
  )
  const siNoVoci = SI_NO.map((s) => ({ v: s.v, l: t(s.l) }))
  const tec = [b.filter_size, b.mounted, b.fast_optics, b.thickness_mm].filter(Boolean).length
  return {
    base,
    formato,
    nome: b.name,
    onNome: (v: string) => metti({ name: v }),
    marca: b.brand,
    nuovaMarca: b.newBrand,
    origineMarca: inserito(b.brand),
    onMarca: (v: string) => metti({ brand: v }),
    onNuovaMarca: (v: string) => metti({ newBrand: v }),
    chi: { scritti: [b.name, marca, b.model].filter((x) => x.trim()).length, di: 3 },
    tecnici: { scritti: scritte + tec, di: b.bande.length + 4 },
    manca: scritte === 0 ? t("gear.write.needBand") : numeroSbagliato(b, limiti),
    campiChi: (
      <CampoDelModulo
        id={`${base}-model`}
        etichetta={t("ui.word.model")}
        origine={inserito(b.model)}
      >
        <TestoDelModulo
          id={`${base}-model`}
          valore={b.model}
          onValore={(v) => metti({ model: v })}
        />
      </CampoDelModulo>
    ),
    campiTecnici: (
      <>
        <CampoDelModulo id={`${base}-nb`} etichetta={t("gear.f.bands")} largo>
          <PillolaScelta
            forma="risposta"
            fondo="vuoto"
            etichetta={t("gear.f.bands")}
            formato={formato}
            opzioni={[1, 2, 3, 4].map((n) => ({
              l: String(n),
              sel: b.bande.length === n,
              on: () => quante(n),
            }))}
          />
        </CampoDelModulo>
        {b.bande.flatMap(([band, nm], i) => [
          <CampoDelModulo
            key={`b${i}`}
            id={`${base}-b${i}`}
            etichetta={
              b.bande.length > 1 ? t("gear.f.bandN", { n: String(i + 1) }) : t("gear.f.band")
            }
          >
            <TendinaDelModulo
              id={`${base}-b${i}`}
              valore={band}
              voci={[{ valore: "", l: "--" }, ...BANDE.map((x) => ({ valore: x, l: x }))]}
              onValore={(v) => metteBanda(i, 0, v)}
            />
          </CampoDelModulo>,
          <CampoDelModulo key={`nm${i}`} id={`${base}-nm${i}`} etichetta={t("gear.f.width_nm")}>
            <TestoDelModulo
              id={`${base}-nm${i}`}
              valore={nm}
              onValore={(v) => metteBanda(i, 1, v)}
            />
          </CampoDelModulo>,
        ])}
        <CampoDelModulo
          id={`${base}-size`}
          etichetta={t("gear.f.filter_size")}
          largo
          origine={inserito(b.filter_size)}
        >
          {pillole(
            "filter_size",
            MISURE_DEL_FILTRO.map((v) => ({ v, l: t(`gear.size.${v}`) })),
            t("gear.f.filter_size"),
          )}
        </CampoDelModulo>
        <CampoDelModulo
          id={`${base}-mounted`}
          etichetta={maiuscola(t("gear.spec.mounted"))}
          origine={inserito(b.mounted)}
        >
          {pillole("mounted", siNoVoci, maiuscola(t("gear.spec.mounted")))}
        </CampoDelModulo>
        <CampoDelModulo
          id={`${base}-fast`}
          etichetta={maiuscola(t("gear.spec.fast"))}
          origine={inserito(b.fast_optics)}
        >
          {pillole("fast_optics", siNoVoci, maiuscola(t("gear.spec.fast")))}
        </CampoDelModulo>
        <CampoDelModulo
          id={`${base}-thickness`}
          etichetta={t("gear.f.thickness_mm")}
          origine={inserito(b.thickness_mm)}
        >
          <TestoDelModulo
            id={`${base}-thickness`}
            valore={b.thickness_mm}
            onValore={(v) => metti({ thickness_mm: v })}
          />
        </CampoDelModulo>
      </>
    ),
  }
}

// a filter's draft, and the gesture that writes some of its fields
function useBozza(prima: Bozza) {
  const [b, setB] = useState<Bozza>(prima)
  const metti = (o: Partial<Bozza>) => setB((x) => ({ ...x, ...o }))
  return { b, setB, metti }
}

/**
 * Il **modulo di un filtro** (tavola v82 `modulo`, k `mod` su un filtro): il disco del suo colore,
 * nome e modello, le bande con la larghezza, misura, montato, per ottiche veloci, spessore;
 * "Unisci a" ed Elimina come per uno strumento.
 */
export function ModuloDelFiltro({
  filtro: f,
  pagina,
  formato,
  scansione,
  onChiudi,
}: { filtro: Filtro } & DaPagina) {
  const [prima] = useState(() => iniziale(f))
  const { b, setB, metti } = useBozza(prima)
  const limiti = useLimitiDellaScheda()
  const unibili = pagina.filters.filter((o) => f.mergeable_into.includes(o.id))
  const { unione, campi: unisci } = useUnione(prima, setB, unibili)
  const verso = unibili.find((o) => String(o.id) === unione)
  const base = `filtro-${f.id}`
  const scrivi = useScrittura(
    () =>
      datiOppureRifiuto(
        api.PATCH("/api/v1/gear/filters/{filter_id}", {
          params: { path: { filter_id: f.id } },
          body: verso ? { merge_into: verso.id } : scritta(prima, b),
        }),
      ),
    onChiudi,
  )
  return (
    <ModuloDellaRiga
      {...gusciDelFiltro(base, b, metti, formato, limiti)}
      titolo={f.name}
      disco={tintaDi(f.passband ?? undefined)}
      pagina={pagina}
      scansione={scansione}
      {...unisci}
      frame={f.frames}
      scrittura={{ onSalva: () => scrivi.mutate(), occupato: scrivi.isPending }}
      rifiuto={rifiutoDelFiltro(scrivi.error)}
      elimina={{
        rifiuto: f.delete_refused,
        inSetup: f.in_rigs,
        manda: () =>
          api.DELETE("/api/v1/gear/filters/{filter_id}", { params: { path: { filter_id: f.id } } }),
      }}
      onChiudi={onChiudi}
    />
  )
}

/**
 * Un **filtro nuovo** (tavola v82 `modulo`, k `nuovo` col tipo Filtro): "Tipo: Filtro ... Cambia",
 * gli stessi campi del modulo di un filtro, il disco quando la banda c'e'. La banda e' cio' che
 * sblocca i frame: senza, Salva resta spento.
 */
export function NuovoFiltro({
  pagina,
  formato,
  scansione,
  tipo,
  onChiudi,
}: {
  pagina: Pagina
  formato: Formato
  scansione: boolean
  tipo: TipoDelModulo & { onCambia: () => void }
  onChiudi: () => void
}) {
  const { b, metti } = useBozza(VUOTO)
  const limiti = useLimitiDellaScheda()
  const scrivi = useScrittura(
    () =>
      datiOppureRifiuto(
        api.POST("/api/v1/gear/filters", {
          body: { ...scritta(VUOTO, b), name: b.name.trim(), bands: bande(b) },
        }),
      ),
    onChiudi,
  )
  // the bands' passband from the API's table, the rule the write takes; none written: unknown
  const chiave = [...new Set(bande(b).map((x) => x.band))].sort().join("+")
  return (
    <ModuloDellaRiga
      {...gusciDelFiltro("aggiungi", b, metti, formato, limiti)}
      titolo={t("gear.write.add.title")}
      disco={tintaDi(pagina.band_passbands[chiave])}
      pagina={pagina}
      scansione={scansione}
      tipo={tipo}
      scrittura={{ onSalva: () => scrivi.mutate(), occupato: scrivi.isPending }}
      rifiuto={rifiutoDelFiltro(scrivi.error)}
      onChiudi={onChiudi}
    />
  )
}
