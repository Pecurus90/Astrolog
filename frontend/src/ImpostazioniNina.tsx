import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query"
import { useContext, useState } from "react"
import { useNavigate } from "react-router"

import { api } from "./api/client"
import type { components } from "./api/schema"
import { Avviso } from "./componenti/Avviso"
import { Carta } from "./componenti/Carta"
import { CampoIntero, SceltaBinning, intero } from "./componenti/CampoIntero"
import { useFormato } from "./componenti/formato"
import { Scheletro } from "./componenti/Scheletro"
import { SalvataggioFallito, useScriviImpostazioni } from "./ImpostazioniGenerale"
import { CartaComputer } from "./ImpostazioniNinaComputer"
import { CartaNotte } from "./ImpostazioniNinaNotte"
import { Sezione, Testa } from "./ImpostazioniScansioni"
import { type Chiave, numero, t, maiuscola } from "./i18n"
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
 * Crea's rows from; first the computers with the plugin and their keys (ADR 0055).
 */
export function Nina() {
  return (
    <Sezione>
      <CartaComputer />
      <CartaNotte />
      <CartaSequenze />
      <CartaCamere />
    </Sezione>
  )
}

/** "Sequenze del Planner": dithering every N frames, a setting of AstroLog. */
function CartaSequenze() {
  const formato = useFormato()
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
    <Carta formato={formato} gap="s-4" etichetta={t("settings.nina.sequences")}>
      <Testa titolo={t("settings.nina.sequences")} />
      <div className="al-imp-riga al-separato al-testo al-testo--testo">
        <span className="al-testo--tenue">{t("settings.nina.dither")}</span>
        <span className="al-imp-valore">
          <span className="al-testo al-testo--testo">{t("settings.nina.dither.every")}</span>
          <input
            className="al-campo al-campo--numero al-campo--stretto"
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
          <span className="al-testo al-testo--testo">{t("settings.nina.dither.frames")}</span>
        </span>
      </div>
      <p className="al-testo al-testo--piccolo al-testo--tenue" aria-live="polite">
        {fuori
          ? t("settings.moon.range", { min: numero(m.min), max: numero(m.max) })
          : t("settings.nina.dither.note")}
      </p>
    </Carta>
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
    <Carta formato={formato} gap="s-4" etichetta={t("ui.word.cameras")}>
      <Testa titolo={t("ui.word.cameras")} sotto={t("settings.nina.cameras.sub")} />
      {camere.isPending && (
        <Scheletro
          formato={formato}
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
    </Carta>
  )
}

/** One row per band, one for a colour camera; a change writes that band whole. */
function TabellaCamere({ camere }: { camere: Camera[] }) {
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
  // [T] SezioneServizi v139 45-50: a row per camera, its bands one under the other
  return (
    <>
      <div className="al-colonna" role="group" aria-label={t("settings.nina.cameras.table")}>
        {camere.map((c) => (
          <div key={c.camera_id} className="al-imp-riga al-separato al-testo al-testo--testo">
            <b className="al-testo--forte">{c.camera_name}</b>
            <span className="al-imp-valore al-imp-valore--colonna">
              {(c.colour ? (["broad"] as const) : (["broad", "narrow"] as const)).map((b) => {
                const p = c[b]
                const banda = c.colour ? t("ui.word.colour") : t(BANDE[b])
                const manda = (nuova: Partenza) =>
                  scrivi.mutate({ ...p, ...nuova, camera_id: c.camera_id, band: b })
                const nomi = { c: c.camera_name, b: banda }
                return (
                  <span key={b} className="al-riga al-a-capo al-spazio-3">
                    <span className="al-testo--forte">{banda}</span>
                    <span className="al-testo--tenue">{maiuscola(t("ui.word.gain"))}</span>
                    <Campo
                      valore={p.gain ?? null}
                      aria={t("settings.nina.gain.aria", nomi)}
                      onNumero={(gain) => manda({ gain })}
                    />
                    <span className="al-testo--tenue">{maiuscola(t("ui.word.offset"))}</span>
                    <Campo
                      valore={p.offset ?? null}
                      aria={t("settings.nina.offset.aria", nomi)}
                      onNumero={(offset) => manda({ offset })}
                    />
                    <span className="al-testo--tenue">{maiuscola(t("ui.word.binning"))}</span>
                    <SceltaBinning
                      valore={p.binning ?? null}
                      aria={t("settings.nina.binning.aria", nomi)}
                      onBinning={(binning) => manda({ binning })}
                    />
                  </span>
                )
              })}
            </span>
          </div>
        ))}
      </div>
      <p className="al-testo al-testo--piccolo al-testo--tenue">
        {t("settings.nina.cameras.note")}
      </p>
    </>
  )
}

// Whole-number field of a camera's band: gain or offset.
function Campo(p: { valore: number | null; aria: string; onNumero: (n: number | null) => void }) {
  return <CampoIntero {...p} classe="al-campo--numero al-campo--stretto" />
}
