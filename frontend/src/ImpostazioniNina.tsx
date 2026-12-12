import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query"
import { useContext, useState } from "react"
import { useNavigate } from "react-router"

import { api } from "./api/client"
import type { components } from "./api/schema"
import { Avviso } from "./componenti/Avviso"
import { CampoIntero, SceltaBinning, intero } from "./componenti/CampoIntero"
import { useFormato } from "./componenti/formato"
import { Scheletro } from "./componenti/Scheletro"
import { SalvataggioFallito, useScriviImpostazioni } from "./ImpostazioniGenerale"
import { Sezione } from "./ImpostazioniScansioni"
import { type Chiave, numero, t } from "./i18n"
import { usePreferenze } from "./preferenze"

// Answer of `/settings/nina/cameras`: every Gear camera's starts that Crea's rows begin from.
type Camere = components["schemas"]["CameraStarts"]
// One Gear camera's starting gain, offset, binning for broadband and narrowband.
type Camera = Camere["cameras"][number]
// Which start of a camera is written: broadband or narrowband.
type Banda = components["schemas"]["StartIn"]["band"]
// N.I.N.A.'s gain, offset, binning of one start; null means as in N.I.N.A.
type Partenza = components["schemas"]["Start"]

// Setting of N.I.N.A.'s dithering: every how many frames.
const DITHER = "nina_dither_every"
// Query key of the cameras' starting gain, offset and binning.
const CAMERE = ["settings", "nina", "cameras"] as const

/**
 * **N.I.N.A.** (tavola Impostazioni v93.2, `SezioneServizi` sezione `nina`): how the Planner
 * prepares N.I.N.A.'s sequence (dithering) and each camera's gain, offset and binning to start
 * Crea's rows from. "Postazioni" comes with their keys (piano 44.5).
 */
export function Nina() {
  return (
    <Sezione>
      <CartaSequenze />
      <CartaCamere />
    </Sezione>
  )
}

/** "Sequenze del Planner": dithering every N frames, a setting of AstroLog. */
function CartaSequenze() {
  const preferenze = usePreferenze().data
  const scrivi = useScriviImpostazioni()
  const [scritto, setScritto] = useState<string | null>(null)
  if (!preferenze) return null
  const salvato = preferenze.values[DITHER]
  const m = preferenze.ranges[DITHER] ?? { min: 1, max: 1 }
  const v = scritto ?? (salvato == null ? "" : String(salvato))
  const n = intero(v)
  const fuori = n === null || n < m.min || n > m.max
  const salva = () => {
    if (!fuori && n !== Number(salvato)) scrivi.mutate({ [DITHER]: n })
  }
  return (
    <section className="al-imp-carta" aria-label={t("settings.nina.sequences")}>
      <div className="al-imp-testa">
        <span className="al-imp-titoli">
          <b className="al-imp-titolo">{t("settings.nina.sequences")}</b>
          <span className="al-imp-sotto">{t("settings.nina.sequences.sub")}</span>
        </span>
      </div>
      <div className="al-imp-riga">
        <span className="al-imp-etichetta">{t("settings.nina.dither")}</span>
        <span className="al-imp-valore">
          <span className="al-imp__nina-testo-5">{t("settings.nina.dither.every")}</span>
          <input
            className="al-campo al-imp__nina-blocco-2"
            inputMode="numeric"
            aria-label={t("settings.nina.dither.aria")}
            aria-invalid={fuori ? "true" : "false"}
            value={v}
            placeholder={String(preferenze.factory[DITHER] ?? "")}
            onChange={(e) => setScritto(e.target.value.replace(/[^0-9]/g, "").slice(0, 4))}
            onBlur={salva}
            onKeyDown={(e) => {
              if (e.key === "Enter") e.currentTarget.blur()
            }}
          />
          <span className="al-imp__nina-testo-5">{t("settings.nina.dither.frames")}</span>
        </span>
      </div>
      <p className="al-imp-nota" aria-live="polite">
        {fuori
          ? t("settings.planner.range", { min: numero(m.min), max: numero(m.max) })
          : t("settings.nina.dither.note", { n: numero(Number(preferenze.factory[DITHER])) })}
      </p>
    </section>
  )
}

// Label key of a camera row's band: broadband or narrowband.
const BANDE: Record<Banda, Chiave> = {
  broad: "band.broad",
  narrow: "band.narrow",
}

/** "Camere" (tavola v93.2 SezioneServizi:46-55): its states inside the card. */
function CartaCamere() {
  const formato = useFormato()
  const vai = useNavigate()
  const camere = useQuery({
    queryKey: CAMERE,
    queryFn: async () => {
      const { data, error } = await api.GET("/api/v1/settings/nina/cameras")
      if (error) throw new Error(t("settings.nina.failed"))
      return data
    },
  })
  return (
    <section className="al-imp-carta" aria-label={t("gear.kind.camera")}>
      <div className="al-imp-testa">
        <span className="al-imp-titoli">
          <b className="al-imp-titolo">{t("gear.kind.camera")}</b>
          <span className="al-imp-sotto">{t("settings.nina.cameras.sub")}</span>
        </span>
      </div>
      {camere.isPending && (
        <Scheletro
          formato={formato}
          testo={t("state.loading")}
          griglia="minmax(0,1fr)"
          carte={[
            {
              h: "150px",
              pad: "8px 0",
              gap: "14px",
              blocchi: [
                { h: "14px", w: "60%" },
                { h: "36px", w: "100%" },
                { h: "36px", w: "100%" },
                { h: "36px", w: "80%" },
              ],
            },
          ]}
        />
      )}
      {camere.isError && (
        <Avviso
          tipo="blocco"
          formato={formato}
          segno="!"
          titolo={t("settings.nina.failed")}
          testo={t("settings.nina.failed.why")}
          azione={t("action.retry")}
          onAzione={() => void camere.refetch()}
        />
      )}
      {camere.data?.cameras.length === 0 && (
        <Avviso
          tipo="blocco"
          formato={formato}
          segno="?"
          titolo={t("settings.nina.empty")}
          testo={t("settings.nina.empty.why")}
          azione={t("settings.nina.empty.gear")}
          onAzione={() => void vai("/attrezzatura")}
        />
      )}
      {!!camere.data?.cameras.length && <TabellaCamere camere={camere.data.cameras} />}
    </section>
  )
}

/** One row per band, one for a colour camera; a change writes that band whole. */
function TabellaCamere({ camere }: { camere: Camera[] }) {
  const formato = useFormato()
  const tel = formato === "telefono"
  const cache = useQueryClient()
  const fallito = useContext(SalvataggioFallito)
  const scrivi = useMutation({
    mutationFn: async (body: Partenza & { camera_id: number; band: Banda }) => {
      const { data, error } = await api.PUT("/api/v1/settings/nina/cameras", { body })
      if (error) throw new Error(t("settings.saveFailed"))
      return data
    },
    onSuccess: (data) => {
      cache.setQueryData(CAMERE, data)
      void cache.invalidateQueries({ queryKey: ["planner"] })
      fallito(null)
    },
    onError: (_e, body) => fallito(() => scrivi.mutate(body)),
  })
  const righe = camere.flatMap((c) =>
    (c.colour ? (["broad"] as const) : (["broad", "narrow"] as const)).map((b, i) => ({
      c,
      b,
      prima: i === 0,
      banda: c.colour ? t("settings.nina.band.colour") : t(BANDE[b]),
    })),
  )
  const bordo = (prima: boolean) => (prima && !tel ? " al-imp__nina-cella--prima" : "")
  return (
    <>
      <div
        role="table"
        aria-label={t("settings.nina.cameras.table")}
        className="al-imp__nina-griglia-1"
        style={{
          gridTemplateColumns: tel
            ? "minmax(0,1fr) auto auto auto"
            : "minmax(0,1.3fr) minmax(0,1fr) auto auto auto",
        }}
      >
        {!tel && (
          <div role="row" className="al-imp__nina-contenuto">
            {(
              [
                "settings.nina.col.camera",
                "settings.nina.col.band",
                "settings.nina.col.gain",
                "settings.nina.col.offset",
                "settings.nina.col.binning",
              ] as const
            ).map((k) => (
              <span key={k} role="columnheader" className="al-imp__nina-testata">
                {t(k)}
              </span>
            ))}
          </div>
        )}
        {righe.map(({ c, b, prima, banda }) => {
          const p = c[b]
          const manda = (nuova: Partenza) =>
            scrivi.mutate({ ...p, ...nuova, camera_id: c.camera_id, band: b })
          const nomi = { c: c.camera_name, b: banda }
          return (
            <div key={`${c.camera_id}-${b}`} role="row" className="al-imp__nina-contenuto">
              <span
                role="cell"
                className={
                  "al-imp__nina-cella" +
                  (prima ? " al-imp__nina-cella--prima" : "") +
                  (tel ? " al-imp__nina-cella--tel" : "") +
                  (tel && !prima ? " al-imp__nina-cella--nascosta" : "")
                }
                style={{ fontWeight: 600, gridColumn: tel ? "1 / -1" : "auto" }}
              >
                {prima ? c.camera_name : ""}
              </span>
              <span
                role="cell"
                className={"al-imp__nina-cella al-imp__nina-cella--banda" + bordo(prima)}
              >
                {banda}
              </span>
              <span role="cell" className={"al-imp__nina-cella" + bordo(prima)}>
                <Campo
                  valore={p.gain ?? null}
                  aria={t("settings.nina.gain.aria", nomi)}
                  onNumero={(gain) => manda({ gain })}
                />
              </span>
              <span role="cell" className={"al-imp__nina-cella" + bordo(prima)}>
                <Campo
                  valore={p.offset ?? null}
                  aria={t("settings.nina.offset.aria", nomi)}
                  onNumero={(offset) => manda({ offset })}
                />
              </span>
              <span role="cell" className={"al-imp__nina-cella" + bordo(prima)}>
                <SceltaBinning
                  valore={p.binning ?? null}
                  aria={t("settings.nina.binning.aria", nomi)}
                  onBinning={(binning) => manda({ binning })}
                  stile={{ minHeight: 36, paddingRight: 28 }}
                />
              </span>
            </div>
          )
        })}
      </div>
      <p className="al-imp-nota">{t("settings.nina.cameras.note")}</p>
    </>
  )
}

// Whole-number cell of the cameras table: gain or offset.
function Campo(p: { valore: number | null; aria: string; onNumero: (n: number | null) => void }) {
  return <CampoIntero {...p} classe="al-imp__nina-blocco-3" />
}
