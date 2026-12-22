import { useState } from "react"

import { gesto } from "./componenti/gesto"
import { Icona } from "./componenti/Icona"
import { CampoDelModulo, Modulo, TendinaDelModulo } from "./componenti/Modulo"
import { Pillola } from "./componenti/Pillola"
import { PillolaScelta } from "./componenti/PillolaScelta"
import type { Formato } from "./componenti/Tema"
import { api } from "./api/client"
import type { components } from "./api/schema"
import { type Chiave, maiuscola, numero, t } from "./i18n"
import { DA_INDICARE } from "./AttrezzaturaIndice"
import { type Icona as NomeIcona, SPRITE } from "./iconeDeiPezzi"
import { type Scritto, rifiutoDetto, useScrittura } from "./ModuloDelGesto"

// The API shapes a rig's Parti read: gear page, rig, piece, the rig's named parts.
type Schema = components["schemas"]
// Answer of `GET /gear`, where a part's choices are looked up among the pieces.
type Pagina = Schema["GearList"]
// The rig whose parts are shown and edited.
type Setup = Schema["RigOnPage"]
// A piece that can fill a part, offered in the part's drop-down.
type Pezzo = Schema["InstrumentOnPage"]
// The kind of piece "Aggiungi" creates from a part; null for the guide, which has two.
type Genere = Pezzo["kind"]

/** One of the ten parts of a rig (board v82 `PARTI`). */
export type Parte = Setup["slots"][number]["kind"]
// The kind of a piece the files name or you chose in a rig: mount, wheel, focuser, spacer, ...
type Scelta = Schema["RigPart"]["kind"]
// The kinds `PUT /gear/rigs/{id}/parts/{kind}` takes: one piece each; spacers go apart.
type Sceglibile =
  "filter_wheel" | "focuser" | "guide_camera" | "mount" | "reducer" | "guide_scope" | "oag"

const APRI = "↗" // glifo-ok: the board's arrow to a detail
// "Senza ruota" in the wheel's drop-down: no piece has this id
const SENZA = -1

// [T] Attrezzatura.dc.html `PARTI`, `ICT`, `TPARTE` (423-427, 562): what each part holds and draws
// a part named as its kind reads the kind's word; guide, spacers and software have their own
const PARTI: Record<Parte, { icona: NomeIcona; generi: Scelta[]; nome: Chiave }> = {
  optics: { icona: "ottica", generi: [], nome: "kind.optics" },
  camera: { icona: "camera", generi: [], nome: "kind.camera" },
  reducer: { icona: "riduttore", generi: ["reducer"], nome: "kind.reducer" },
  filter_wheel: { icona: "ruota", generi: ["filter_wheel"], nome: "kind.filter_wheel" },
  spacer: { icona: "dist", generi: ["spacer"], nome: "gear.slot.spacer" },
  mount: { icona: "montatura", generi: ["mount"], nome: "kind.mount" },
  focuser: { icona: "focheggiatore", generi: ["focuser"], nome: "kind.focuser" },
  guide: { icona: "guida", generi: ["guide_scope", "oag"], nome: "gear.slot.guide" },
  guide_camera: { icona: "camguida", generi: ["guide_camera"], nome: "kind.guide_camera" },
  software: { icona: "programma", generi: ["software"], nome: "gear.slot.software" },
}

// the board writes "(vuoto: dai file)" where the files can name the part (`vociParte`, 242)
const SENZA_DAI_FILE: Parte[] = ["reducer", "guide"]

// A name a part holds: the piece's name, its frames or "chosen by hand", the piece to open.
interface Nome {
  n: string
  f: string
  vai: number | null
}

/** The names a part holds: the files' ones with their frames, the ones you chose said so. */
function nomiDi(r: Setup, parte: Parte): Nome[] {
  if (parte === "optics") return r.optics ? [{ n: r.optics, f: "", vai: r.optics_id }] : []
  if (parte === "camera") return r.camera ? [{ n: r.camera, f: "", vai: r.camera_id }] : []
  if (parte === "filter_wheel" && r.no_wheel) return [{ n: t("gear.noWheel"), f: "", vai: null }]
  return r.parts
    .filter((p) => PARTI[parte].generi.includes(p.kind))
    .map((p) => ({
      n: p.name,
      f: p.chosen
        ? t("gear.part.byHand")
        : p.frames
          ? t("unit.frames", { n: numero(p.frames) })
          : "",
      vai: p.kind === "software" ? null : p.id,
    }))
}

/**
 * Le **Parti** di un setup (tavola v82, 67-75): le dieci, ognuna con gli strumenti che i file nominano o
 * che hai scelto, "da indicare" se vuota. Ogni strumento si apre fra i componenti; "Seleziona" apre il
 * modulo nella riga. Il programma di ripresa lo dicono solo i file: non si seleziona.
 */
export function PartiDelSetup({
  pagina,
  setup: r,
  formato,
  aperto,
  onApri,
  onVai,
  onAggiungi,
  proposto,
}: {
  pagina: Pagina
  setup: Setup
  formato: Formato
  aperto: Parte | null
  onApri: (p: Parte | null) => void
  onVai: (pezzo: number) => void
  onAggiungi: (genere: Genere | null) => void
  /** The piece the open part starts on ("Seleziona montatura"). */
  proposto?: number
}) {
  const tel = formato === "telefono"
  return (
    <section className="al-attr__colonna-11 al-fondo--carta al-angolo-5" aria-labelledby="dt-parti">
      <header className="al-comune__riga-62">
        <h3 className="al-testo al-testo--grande al-testo--forte" id="dt-parti">
          {t("gear.parts")}
        </h3>
      </header>
      <ul className="al-attr__centro-4 al-attr__parti">
        {r.slots.map(({ kind: parte, filled }) => {
          const fisso = parte === "optics" || parte === "camera"
          const su = aperto === parte
          const vuoto = !filled
          const sceglibile = !fisso && parte !== "software"
          const etichetta = t(PARTI[parte].nome)
          return (
            <li
              key={parte}
              className="al-attr__colonna-12 al-angolo-4 al-attr__blocco-11"
              data-parte={parte}
              data-an="riga"
              data-vuoto={vuoto ? "true" : "false"}
              data-aperto={su ? "true" : "false"}
              data-largo={su || (tel && fisso) ? "intera" : fisso ? "doppia" : undefined}
            >
              <span className="al-riga al-spazio-3 al-riducibile">
                <span className="al-attr__tondo-6 al-tondo" aria-hidden="true">
                  <Icona nome={SPRITE[PARTI[parte].icona]} classe="al-icona--grande" />
                </span>
                <span className="al-testo al-testo--piccolo al-testo--tenue">{etichetta}</span>
              </span>
              <span className="al-colonna al-spazio-1 al-riducibile">
                {nomiDi(r, parte).map((x) => (
                  <span key={`${x.n}-${x.f}`} className="al-colonna al-spazio-1 al-riducibile">
                    {x.vai !== null ? (
                      <a
                        className={
                          fisso
                            ? "al-testo al-testo--forte al-testo--grande"
                            : "al-testo al-testo--forte al-testo--testo"
                        }
                        href="#"
                        onClick={gesto(() => onVai(x.vai ?? 0))}
                        aria-label={t("gear.part.open", { nome: x.n })}
                      >
                        {x.n}{" "}
                        <span className="al-testo al-testo--tenue" aria-hidden="true">
                          {APRI}
                        </span>
                      </a>
                    ) : (
                      <span
                        className={
                          fisso
                            ? "al-testo al-testo--forte al-testo--grande"
                            : "al-testo al-testo--forte al-testo--testo"
                        }
                      >
                        {x.n}
                      </span>
                    )}
                    {x.f && (
                      <span className="al-testo al-testo--piccolo al-testo--tenue">{x.f}</span>
                    )}
                  </span>
                ))}
                {vuoto && (
                  <Pillola esito="contorno" classe="al-attr__riga-23">
                    <span aria-hidden="true">{DA_INDICARE}</span>
                    {t(parte === "software" ? "gear.part.onlyFiles" : "gear.part.toSay")}
                  </Pillola>
                )}
              </span>
              {sceglibile && (
                <a
                  className="al-bottone al-bottone--contorno al-attr__riga-24"
                  href="#"
                  role="button"
                  aria-expanded={su ? "true" : "false"}
                  aria-label={t("gear.part.select.label", { parte: etichetta })}
                  onClick={gesto(() => onApri(su ? null : parte))}
                  data-pieno={su || vuoto ? "true" : "false"}
                >
                  {t("action.select")}
                </a>
              )}
              {su && sceglibile && (
                <Seleziona
                  pagina={pagina}
                  setup={r}
                  parte={parte}
                  formato={formato}
                  onChiudi={() => onApri(null)}
                  onAggiungi={onAggiungi}
                  {...(proposto !== undefined ? { proposto } : {})}
                />
              )}
            </li>
          )
        })}
      </ul>
    </section>
  )
}

/** The pieces you own that fit a part: a guide is a guide scope or an OAG. */
function vociDi(pagina: Pagina, parte: Parte): Pezzo[] {
  const generi: readonly string[] = PARTI[parte].generi
  return pagina.instruments.filter((p) => generi.includes(p.kind))
}

/** The pieces you chose for the part, by id. */
function sceltiDi(r: Setup, parte: Parte): Schema["RigPart"][] {
  return r.parts.filter((p) => p.chosen && p.id !== null && PARTI[parte].generi.includes(p.kind))
}

/** What the form opens on: the pieces chosen, or "Senza ruota" said of the wheel. */
const ids = (r: Setup, parte: Parte, prima: Schema["RigPart"][]): number[] =>
  parte === "filter_wheel" && r.no_wheel ? [SENZA] : prima.map((p) => p.id ?? 0)

/** The wheel's one more voice: a setup may have none. */
const senzaRuota = (parte: Parte) =>
  parte === "filter_wheel" ? [{ valore: String(SENZA), l: t("gear.noWheel") }] : []

/** Nothing of that kind to choose: the way to write one (board `soloAnnulla`, 243). */
function Aggiungine({
  id,
  parte,
  onAggiungi,
}: {
  id: string
  parte: Parte
  onAggiungi: (genere: Genere | null) => void
}) {
  const genere: Genere | null = parte === "guide" ? null : (parte as Genere)
  return (
    <CampoDelModulo id={id} etichetta="" largo>
      <a
        href="#"
        role="button"
        onClick={gesto(() => onAggiungi(genere))}
        className="al-bottone al-bottone--contorno al-c-modulo__blocco-5 al-c-modulo__blocco-6"
      >
        <Icona nome="piu" />
        {t("gear.part.addOne")}
      </a>
    </CampoDelModulo>
  )
}

// dialog to choose a setup part's pieces, or the way to add one when none exists
function Seleziona({
  pagina,
  setup: r,
  parte,
  formato,
  onChiudi,
  onAggiungi,
  proposto,
}: {
  pagina: Pagina
  setup: Setup
  parte: Parte
  formato: Formato
  onChiudi: () => void
  onAggiungi: (genere: Genere | null) => void
  proposto?: number
}) {
  const voci = vociDi(pagina, parte)
  const prima = sceltiDi(r, parte)
  const ruota = parte === "filter_wheel"
  const gia = ids(r, parte, prima)
  const [scelti, setScelti] = useState<number[]>(proposto !== undefined ? [proposto] : gia)
  const cambiato = scelti.join(",") !== gia.join(",")
  const scrivi = useScrittura(() => manda(r, parte, scelti, prima, voci), onChiudi)
  const etichetta = maiuscola(t(PARTI[parte].nome))
  const titolo = t("gear.part.title", { parte: etichetta, nome: r.title })
  const id = `setup-${r.id}-${parte}`
  const aggiungine = voci.length === 0 && (
    <Aggiungine id={`${id}-nuovo`} parte={parte} onAggiungi={onAggiungi} />
  )
  // without a wheel to choose there is still "Senza ruota"
  if (aggiungine && !ruota) {
    return (
      <Modulo titolo={titolo} formato={formato} dentro salva={null} onAnnulla={onChiudi}>
        {aggiungine}
      </Modulo>
    )
  }
  return (
    <Modulo
      titolo={titolo}
      formato={formato}
      dentro
      errore={rifiutoDetto(scrivi.error)}
      // nothing changed: Salva closes, a write would send the frames back for nothing
      salva={{
        onSalva: () => (cambiato ? scrivi.mutate() : onChiudi()),
        occupato: scrivi.isPending,
        spento: false,
      }}
      onAnnulla={onChiudi}
    >
      {parte === "spacer" ? (
        <CampoDelModulo id={id} etichetta={etichetta} largo>
          <PillolaScelta
            forma="risposta"
            fondo="vuoto"
            multipla
            etichetta={etichetta}
            formato={formato}
            opzioni={voci.map((p) => ({
              l: p.name,
              sel: scelti.includes(p.id),
              on: () =>
                setScelti(
                  scelti.includes(p.id) ? scelti.filter((x) => x !== p.id) : [...scelti, p.id],
                ),
            }))}
          />
        </CampoDelModulo>
      ) : (
        <CampoDelModulo
          id={id}
          etichetta={
            SENZA_DAI_FILE.includes(parte)
              ? etichetta
              : t("gear.part.field.files", { parte: etichetta })
          }
          largo
        >
          <TendinaDelModulo
            id={id}
            valore={String(scelti[0] ?? "")}
            voci={[
              { valore: "", l: "--" },
              ...senzaRuota(parte),
              ...voci.map((p) => ({ valore: String(p.id), l: p.name })),
            ]}
            onValore={(v) => setScelti(v ? [Number(v)] : [])}
          />
        </CampoDelModulo>
      )}
      {aggiungine}
    </Modulo>
  )
}

/** The write: the spacers as a list, one kind for the others. A guide is one, scope or OAG: the
 *  backend takes off the other kind (`rigs.declare_part`). */
async function manda(
  r: Setup,
  parte: Parte,
  scelti: number[],
  prima: Schema["RigPart"][],
  voci: Pezzo[],
): Promise<Scritto | undefined> {
  if (parte === "spacer") {
    const { data, error } = await api.PUT("/api/v1/gear/rigs/{rig_id}/spacers", {
      params: { path: { rig_id: r.id } },
      body: { piece_ids: scelti },
    })
    if (error) throw error
    return data
  }
  const nuovo = voci.find((p) => p.id === scelti[0])
  // emptied, it is the kind you had chosen that goes back to the files
  const kind = (nuovo?.kind ?? prima[0]?.kind ?? parte) as Sceglibile
  const { data, error } = await api.PUT("/api/v1/gear/rigs/{rig_id}/parts/{kind}", {
    params: { path: { rig_id: r.id, kind } },
    body: { piece_id: nuovo?.id ?? null, none: scelti[0] === SENZA },
  })
  if (error) throw error
  return data
}
