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

type Camere = components["schemas"]["CameraStarts"]
type Camera = Camere["cameras"][number]
type Banda = "broad" | "narrow"
type Partenza = components["schemas"]["Start"]

const DITHER = "nina_dither_every"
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
          <span style={{ fontSize: 14 }}>{t("settings.nina.dither.every")}</span>
          <input
            className="al-campo"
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
            style={{
              width: 64,
              minHeight: 40,
              boxSizing: "border-box",
              padding: "0 10px",
              textAlign: "right",
            }}
          />
          <span style={{ fontSize: 14 }}>{t("settings.nina.dither.frames")}</span>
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

const BANDE: Record<Banda, Chiave> = {
  broad: "settings.nina.band.broad",
  narrow: "settings.nina.band.narrow",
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
    <section className="al-imp-carta" aria-label={t("settings.nina.cameras")}>
      <div className="al-imp-testa">
        <span className="al-imp-titoli">
          <b className="al-imp-titolo">{t("settings.nina.cameras")}</b>
          <span className="al-imp-sotto">{t("settings.nina.cameras.sub")}</span>
        </span>
      </div>
      {camere.isPending && (
        <Scheletro
          formato={formato}
          testo={t("settings.nina.loading")}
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
          azione={t("settings.retry")}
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
  const cella = { display: "flex", alignItems: "center", minHeight: 48 }
  const testa = { padding: "6px 0", fontSize: 12, color: "var(--tenue)" }
  return (
    <>
      <div
        role="table"
        aria-label={t("settings.nina.cameras.table")}
        style={{
          display: "grid",
          gridTemplateColumns: tel
            ? "minmax(0,1fr) auto auto auto"
            : "minmax(0,1.3fr) minmax(0,1fr) auto auto auto",
          gap: "0 10px",
          alignItems: "center",
          fontSize: 14,
        }}
      >
        {!tel && (
          <div role="row" style={{ display: "contents" }}>
            {(
              [
                "settings.nina.col.camera",
                "settings.nina.col.band",
                "settings.nina.col.gain",
                "settings.nina.col.offset",
                "settings.nina.col.binning",
              ] as const
            ).map((k) => (
              <span key={k} role="columnheader" style={testa}>
                {t(k)}
              </span>
            ))}
          </div>
        )}
        {righe.map(({ c, b, prima, banda }) => {
          const p = c[b]
          const bordo = prima ? "1px solid var(--linea)" : "0"
          const manda = (nuova: Partenza) =>
            scrivi.mutate({ ...p, ...nuova, camera_id: c.camera_id, band: b })
          const nomi = { c: c.camera_name, b: banda }
          return (
            <div key={`${c.camera_id}-${b}`} role="row" style={{ display: "contents" }}>
              <span
                role="cell"
                style={{
                  ...cella,
                  minHeight: tel ? 36 : 48,
                  display: tel && !prima ? "none" : "flex",
                  borderTop: bordo,
                  fontWeight: 600,
                  gridColumn: tel ? "1 / -1" : "auto",
                }}
              >
                {prima ? c.camera_name : ""}
              </span>
              <span
                role="cell"
                style={{ ...cella, borderTop: tel ? "0" : bordo, color: "var(--tenue)" }}
              >
                {banda}
              </span>
              <span role="cell" style={{ ...cella, borderTop: tel ? "0" : bordo }}>
                <Campo
                  valore={p.gain ?? null}
                  aria={t("settings.nina.gain.aria", nomi)}
                  onNumero={(gain) => manda({ gain })}
                />
              </span>
              <span role="cell" style={{ ...cella, borderTop: tel ? "0" : bordo }}>
                <Campo
                  valore={p.offset ?? null}
                  aria={t("settings.nina.offset.aria", nomi)}
                  onNumero={(offset) => manda({ offset })}
                />
              </span>
              <span role="cell" style={{ ...cella, borderTop: tel ? "0" : bordo }}>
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

function Campo(p: { valore: number | null; aria: string; onNumero: (n: number | null) => void }) {
  return <CampoIntero {...p} stile={{ width: 64, minHeight: 36, padding: "0 8px" }} />
}
