import type { ReactNode } from "react"
import { useSearchParams } from "react-router"

import {
  type LuoghiMisurati,
  type LuogoMisurato,
  type QualiMisure,
  type SerieDiLuce,
  useChiediResidui,
  useLuoghiMisurati,
  useSerieDiLuce,
} from "./api/registro"
import { Avviso } from "./componenti/Avviso"
import { Carta } from "./componenti/Carta"
import { gesto } from "./componenti/gesto"
import { Pillola } from "./componenti/Pillola"
import { PillolaScelta } from "./componenti/PillolaScelta"
import { scarica } from "./componenti/scarica"
import { Scheletro } from "./componenti/Scheletro"
import { type Chiave, cieloFine, notte, numero, t } from "./i18n"
import { Bersaglio } from "./RicercaBersaglio"
import { VoceDiLegenda } from "./RicercaCurva"
import { FileImportati } from "./RicercaImporta"
import {
  confrontoDetto,
  fonteDeiResidui,
  GENERI,
  type Genere,
  genereDetto,
  istante,
  luoghiInCsv,
  quanteGiudicate,
  righeDelleMedie,
  serieInCsv,
} from "./RicercaMisureDati"
import { ESITO_DELLO_STATO, magnitudine, secondi } from "./RicercaOggettiDati"
import { Registro, type RegistroAperto, useSparito } from "./RicercaRegistro"
import { Sfoglia } from "./RicercaSfoglia"

// The name of each genre in the bar.
const NOMI: Record<Genere, Chiave> = {
  astrometria: "research.measures.places",
  curve: "research.measures.series",
  file: "register.files",
}

/**
 * The tab **Misure** of Ricerca (board `Ricerca`, `mis`): the places with how far they are from the
 * orbit, the brightness by series, the files. Genre, object and year live in the address
 * (`?genere=&misurato=&anno=`).
 */
export function RicercaMisure() {
  return (
    <Registro
      vuoto={{ titolo: t("research.measures.none"), testo: t("research.measures.none.why") }}
    >
      {(r) => <Misure registro={r} />}
    </Registro>
  )
}

// The bar of the genres with its filters, and the genre open.
function Misure({ registro }: { registro: RegistroAperto }) {
  const [indirizzo, cambia] = useSearchParams()
  const genere = genereDetto(indirizzo.get("genere"))
  const quali: QualiMisure = {
    station: registro.stazione,
    object_id: Number(indirizzo.get("misurato")) || null,
    year: Number(indirizzo.get("anno")) || null,
  }
  const scrivi = (k: string, v: string | null) =>
    cambia(
      (p) => {
        if (v) p.set(k, v)
        else p.delete(k)
        return p
      },
      { replace: true },
    )
  const { oggetti, rilegge } = registro
  useSparito(
    !rilegge && quali.object_id !== null && oggetti.every((o) => o.id !== quali.object_id),
    () => scrivi("misurato", null),
  )
  return (
    <div className="al-stat__centro-1" data-formato="desktop">
      <Carta colonne={12} padding="s-6 s-7" etichetta={t("research.tab.measures")}>
        <div className="al-riga al-a-capo al-tra al-spazio-4">
          <PillolaScelta
            forma="segmentato"
            etichetta={t("research.measures.genre")}
            opzioni={GENERI.map((g) => ({
              l: t(NOMI[g]),
              sel: g === genere,
              on: () => scrivi("genere", g === GENERI[0] ? null : g),
            }))}
          />
          <span className="al-riga al-a-capo al-spazio-3">
            {genere !== "file" && (
              <>
                <Tendina
                  nome={t("register.col.name")}
                  tutti={t("research.measures.object.all")}
                  scelta={quali.object_id}
                  voci={registro.oggetti.map((o) => ({ v: o.id, l: o.name }))}
                  scegli={(v) => scrivi("misurato", v)}
                />
                <Anni quali={quali} genere={genere} scegli={(v) => scrivi("anno", v)} />
              </>
            )}
            <button
              type="button"
              onClick={registro.importa}
              className="al-bottone al-bottone--pieno"
            >
              {t("register.import")}
            </button>
          </span>
        </div>
      </Carta>
      {genere === "astrometria" && <Astrometria quali={quali} registro={registro} />}
      {genere === "curve" && <Curve quali={quali} apri={registro.apri} />}
      {genere === "file" && (
        <Carta colonne={12} gap="s-4" etichetta={t("register.files")}>
          <FileImportati />
        </Carta>
      )}
    </div>
  )
}

// A filter as a round select; its first voice is all.
function Tendina({
  nome,
  tutti,
  scelta,
  voci,
  scegli,
}: {
  nome: string
  tutti: string
  scelta: number | null
  voci: readonly { v: number; l: string }[]
  scegli: (v: string) => void
}) {
  return (
    <select
      value={scelta ?? ""}
      onChange={(e) => scegli(e.target.value)}
      aria-label={nome}
      className="al-tendina al-tendina--tondo"
    >
      <option value="">{tutti}</option>
      {voci.map((x) => (
        <option key={x.v} value={x.v}>
          {x.l}
        </option>
      ))}
    </select>
  )
}

// The years measured, from the reading of the genre open.
function Anni({
  quali,
  genere,
  scegli,
}: {
  quali: QualiMisure
  genere: Genere
  scegli: (v: string) => void
}) {
  const luoghi = useLuoghiMisurati(quali, genere === "astrometria")
  const serie = useSerieDiLuce(quali, genere === "curve")
  const { data, isFetching } = genere === "astrometria" ? luoghi : serie
  const anni = data?.years ?? []
  useSparito(
    !isFetching && data !== undefined && quali.year !== null && !anni.includes(quali.year),
    () => scegli(""),
  )
  return (
    <Tendina
      nome={t("research.measures.year")}
      tutti={t("research.measures.year.all")}
      scelta={quali.year}
      voci={anni.map((a) => ({ v: a, l: String(a) }))}
      scegli={scegli}
    />
  )
}

/** What a tab of the register says while it reads and when it does not. */
export function Attesa({ fallita, riprova }: { fallita: boolean; riprova: () => void }) {
  if (!fallita) return <Scheletro testo={t("register.loading")} />
  return (
    <Avviso
      tipo="pagina"
      titolo={t("register.failed")}
      azione={t("action.retry")}
      onAzione={riprova}
    />
  )
}

// The residuals beside the places they are of.
function Astrometria({ quali, registro }: { quali: QualiMisure; registro: RegistroAperto }) {
  const letti = useLuoghiMisurati(quali)
  if (!letti.data) return <Attesa fallita={letti.isError} riprova={() => void letti.refetch()} />
  return (
    <>
      <Residui letti={letti.data} mia={registro.stazioni.some((s) => s.site !== null)} />
      <Luoghi quali={quali} luoghi={letti.data.places} apri={registro.apri} />
    </>
  )
}

// The residuals' card; without a station of the user's, how to have them.
function Residui({ letti, mia }: { letti: LuoghiMisurati; mia: boolean }) {
  return (
    <Carta colonne={4} gap="s-4" etichetta={t("research.measures.residuals")}>
      <span className="al-colonna al-spazio-1">
        <h2 className="al-testo al-testo--grande al-testo--forte">
          {t("research.measures.residuals")}
        </h2>
        <span className="al-testo al-testo--piccolo al-testo--tenue">
          {t("research.measures.residuals.what")}
        </span>
      </span>
      {mia ? (
        <>
          <Giudizio letti={letti} />
          <Domanda letti={letti.check} />
        </>
      ) : (
        <Avviso
          tipo="blocco"
          segno="?"
          titolo={t("research.measures.noCode")}
          testo={t("research.measures.noCode.why")}
          azione={t("research.measures.noCode.go")}
          a="/impostazioni/siti"
        />
      )}
    </Carta>
  )
}

// The target and what its dots say together.
function Giudizio({ letti }: { letti: LuoghiMisurati }) {
  const { summary: medie, dots } = letti
  return (
    <>
      {medie && (
        <span className="al-riga al-riga--base al-spazio-3">
          <span className="al-testo al-testo--numero-grande">{secondi(medie.rms)}</span>
          <span className="al-testo al-testo--piccolo al-testo--tenue">
            {quanteGiudicate(medie, letti.unsure)}
          </span>
        </span>
      )}
      <Bersaglio punti={dots} lato={letti.shown_arcsec} />
      <div className="al-legenda">
        <VoceDiLegenda colore="var(--accento)">{t("research.measures.near")}</VoceDiLegenda>
        <VoceDiLegenda colore="var(--male)">{t("research.measures.far")}</VoceDiLegenda>
      </div>
      {medie && (
        <dl className="al-ric__cit al-testo al-testo--piccolo">
          {righeDelleMedie(medie).map(({ k, v }) => [
            <dt key={k}>{t(k)}</dt>,
            <dd key={`${k}.v`}>{v}</dd>,
          ])}
        </dl>
      )}
    </>
  )
}

// When the orbits were asked, and the asking again.
function Domanda({ letti }: { letti: LuoghiMisurati["check"] }) {
  const chiedi = useChiediResidui()
  const stato = chiedi.data?.status ?? letti.status
  return (
    <>
      {(chiedi.isError || (stato !== null && stato !== "ok")) && (
        <Avviso tipo="riga" titolo={t("research.measures.askFailed")} />
      )}
      <span className="al-riga al-a-capo al-tra al-spazio-3">
        <span className="al-testo al-testo--nota al-testo--tenue">
          {fonteDeiResidui(letti.attempted_at)}
        </span>
        <button
          type="button"
          aria-disabled={chiedi.isPending ? "true" : undefined}
          onClick={() => !chiedi.isPending && chiedi.mutate()}
          className="al-bottone al-bottone--testo"
        >
          {t(chiedi.isPending ? "research.measures.asking" : "research.measures.ask")}
        </button>
      </span>
    </>
  )
}

// A list a page at a time, and how to take it away.
function Elenco<T>({
  quali,
  righe,
  testa,
  riga,
  nome,
  inCsv,
}: {
  quali: QualiMisure
  righe: readonly T[]
  testa: readonly Chiave[]
  riga: (r: T) => ReactNode
  /** The name of the file it is taken away in. */
  nome: string
  inCsv: (righe: readonly T[]) => Blob
}) {
  if (righe.length === 0)
    return (
      <span className="al-testo al-testo--testo al-testo--tenue">
        {t("research.measures.nothing")}
      </span>
    )
  return (
    <Sfoglia
      righe={righe}
      scelta={JSON.stringify(quali)}
      accanto={
        <button
          type="button"
          onClick={() => scarica(nome, inCsv(righe))}
          className="al-bottone al-bottone--contorno"
        >
          {t("register.csv")}
        </button>
      }
    >
      {(visibili) => (
        <table className="al-ric__tabella al-testo al-testo--piccolo">
          <thead>
            <tr>
              {testa.map((k) => (
                <th key={k} scope="col">
                  {t(k)}
                </th>
              ))}
            </tr>
          </thead>
          <tbody>{visibili.map(riga)}</tbody>
        </table>
      )}
    </Sfoglia>
  )
}

// The name of an object, that opens its window.
function Nome({ id, nome, apri }: { id: number; nome: string; apri: (id: number) => void }) {
  return (
    <a href="#" aria-haspopup="dialog" onClick={gesto(() => apri(id))}>
      <b>{nome}</b>
    </a>
  )
}

/** What became of a measure, or of a series. */
export const Stato = ({ stato }: { stato: LuogoMisurato["state"] }) => (
  <Pillola
    esito={ESITO_DELLO_STATO[stato]}
    testo={t(`register.state.${stato}`)}
    dimensione="piccola"
  />
)

// The places measured, the newest first.
function Luoghi({
  quali,
  luoghi,
  apri,
}: {
  quali: QualiMisure
  luoghi: readonly LuogoMisurato[]
  apri: (id: number) => void
}) {
  return (
    <Carta colonne={8} gap="s-4" etichetta={t("research.measures.places")}>
      <h2 className="al-testo al-testo--grande al-testo--forte">{t("research.measures.places")}</h2>
      <Elenco
        quali={quali}
        righe={luoghi}
        nome={t("research.measures.places.file")}
        inCsv={luoghiInCsv}
        testa={[
          "register.col.name",
          "research.measures.when",
          "research.measures.ra",
          "research.measures.dec",
          "register.col.mag",
          "research.measures.others",
          "research.measures.residual",
          "register.state",
        ]}
        riga={(l) => {
          const { ra, dec } = cieloFine(l.ra_deg, l.dec_deg)
          return (
            <tr key={l.id}>
              <td>
                <Nome id={l.object_id} nome={l.name} apri={apri} />
              </td>
              <td>{istante(l.at_utc)}</td>
              <td>{ra}</td>
              <td>{dec}</td>
              <td>{l.mag !== null && `${magnitudine(l.mag)} ${l.band ?? ""}`}</td>
              <td
                className={l.far && l.others_arcsec !== null ? "al-tinta--male" : undefined}
                title={confrontoDetto(l)}
              >
                {l.others_arcsec === null ? "\u2014" : secondi(l.others_arcsec)}
              </td>
              <td className={l.far && l.others_arcsec === null ? "al-tinta--male" : undefined}>
                {l.residual_arcsec === null ? "\u2014" : secondi(l.residual_arcsec)}
              </td>
              <td>
                <Stato stato={l.state} />
              </td>
            </tr>
          )
        }}
      />
    </Carta>
  )
}

// The brightness measured, a row a series.
function Curve({ quali, apri }: { quali: QualiMisure; apri: (id: number) => void }) {
  const letti = useSerieDiLuce(quali)
  if (!letti.data) return <Attesa fallita={letti.isError} riprova={() => void letti.refetch()} />
  const estremi = (s: SerieDiLuce) =>
    s.brightest === null || s.faintest === null
      ? t("register.curve.notSeen")
      : s.brightest === s.faintest
        ? magnitudine(s.brightest)
        : `${magnitudine(s.brightest)}\u2013${magnitudine(s.faintest)}`
  return (
    <Carta colonne={12} gap="s-4" etichetta={t("research.measures.series")}>
      <span className="al-colonna al-spazio-1">
        <h2 className="al-testo al-testo--grande al-testo--forte">
          {t("research.measures.series")}
        </h2>
        <span className="al-testo al-testo--piccolo al-testo--tenue">
          {t("research.measures.series.what")}
        </span>
      </span>
      <Elenco
        quali={quali}
        righe={letti.data.series}
        nome={t("research.measures.series.file")}
        inCsv={serieInCsv}
        testa={[
          "register.col.name",
          "research.measures.night",
          "register.curve.band",
          "research.measures.points",
          "research.measures.error",
          "register.data.mag",
          "register.state",
        ]}
        riga={(s) => (
          <tr key={`${s.object_id}.${s.night}.${s.band}`}>
            <td>
              <Nome id={s.object_id} nome={s.name} apri={apri} />
            </td>
            <td>{s.night && notte(s.night)}</td>
            <td>{s.band}</td>
            <td>{numero(s.count)}</td>
            <td>{s.mag_err !== null && magnitudine(s.mag_err)}</td>
            <td>{estremi(s)}</td>
            <td>
              <Stato stato={s.state} />
            </td>
          </tr>
        )}
      />
    </Carta>
  )
}
