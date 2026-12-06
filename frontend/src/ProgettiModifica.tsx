import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query"
import { useState } from "react"

import { gesto } from "./componenti/gesto"
import type { Formato } from "./componenti/Tema"
import { type Riga, type Scheda, oreDi } from "./ProgettiDati"
import { tintaDi } from "./MisureDati"
import { api } from "./api/client"
import type { components } from "./api/schema"
import { t } from "./i18n"

type Obiettivo = components["schemas"]["GoalIn"]
// [T] Progetti.dc.html:288: the goal moves by 30 minutes, never under 30
const PASSO_S = 1800
// [T] Progetti.dc.html:235: "Scrivi l'obiettivo" starts an hour over what is done, whole hours
const partenza = (fatte: number): number => Math.ceil(fatte / 3600) * 3600 + 3600

type Esito = { ok: true } | { ok: false; codice: string; perse?: number }

/**
 * Modifica (`ed`, 280-289): the name, the rig, a goal per filter. A rig that drops hours asks
 * first with the hours the backend counted on the real frames; one project per object and rig.
 */
export function ProgettiModifica({
  riga,
  scheda,
  tutti,
  formato,
  onChiudi,
}: {
  riga: Riga
  scheda: Scheda
  tutti: Riga[]
  formato: Formato
  onChiudi: () => void
}) {
  // [T] Progetti.dc.html `L.bh3` (302-303): the steppers' size
  const tondo = formato === "telefono" ? "44px" : "34px"
  const cache = useQueryClient()
  const setup = useQuery({
    queryKey: ["gear"],
    queryFn: async () => {
      const { data, error } = await api.GET("/api/v1/gear")
      if (error) throw new Error(t("projects.failed"))
      return data
    },
  })
  const [nome, setNome] = useState(riga.name ?? riga.object_name)
  const [rig, setRig] = useState(riga.rig_id)
  const [ob, setOb] = useState<Record<string, number>>(() =>
    Object.fromEntries(riga.bar.map((b) => [b.filter_key, b.goal_s ?? partenza(b.done_s)])),
  )
  const [chiedi, setChiedi] = useState<number | null>(null)
  const doppione =
    rig !== riga.rig_id
      ? tutti.find(
          (p) => p.id !== riga.id && p.catalog_slug === riga.catalog_slug && p.rig_id === rig,
        )
      : undefined
  const titoloDi = (id: number | null) => setup.data?.rigs.find((r) => r.id === id)?.title ?? ""

  const salva = useMutation({
    mutationFn: async (conferma: boolean): Promise<Esito> => {
      const scritto = nome.trim()
      const intero: Obiettivo[] = riga.bar
        .filter((b) => b.filter_key === "" || b.filter_name !== null)
        .map((b) => {
          const posa =
            scheda.filters.find((f) => f.panel === 0 && f.filter_key === b.filter_key)
              ?.exposure_s ?? null
          return {
            filter: b.filter_name,
            panel: 0,
            goal_s: ob[b.filter_key] ?? null,
            exposure_s: posa,
          }
        })
      const pannelli: Obiettivo[] = scheda.filters
        .filter((f) => f.panel > 0 && (f.goal_s !== null || f.exposure_s !== null))
        .map((f) => ({
          filter: f.filter_name,
          panel: f.panel,
          goal_s: f.goal_s,
          exposure_s: f.exposure_s,
        }))
      const { error, response } = await api.PATCH("/api/v1/projects/{project_id}", {
        params: { path: { project_id: riga.id } },
        body: {
          name: scritto && scritto !== riga.object_name ? scritto : null,
          ...(rig !== null && rig !== riga.rig_id ? { rig_id: rig } : {}),
          goals: [...intero, ...pannelli],
          confirm: conferma,
        },
      })
      if (!error) return { ok: true }
      const d = (error as { detail?: { code?: string; lost_s?: number } }).detail
      if (response.status === 409 && d?.code)
        return { ok: false, codice: d.code, ...(d.lost_s ? { perse: d.lost_s } : {}) }
      throw new Error(t("projects.edit.failed"))
    },
    onSuccess: async (esito) => {
      if (esito.ok) {
        await cache.invalidateQueries({ queryKey: ["projects"] })
        onChiudi()
      } else if (esito.codice === "hours_would_drop") setChiedi(esito.perse ?? 0)
    },
  })
  const doppioServer = salva.data?.ok === false && salva.data.codice === "project_exists"
  const salvaL = salva.isError
    ? t("projects.retry")
    : chiedi !== null
      ? t("projects.save.anyway")
      : t("projects.save")
  const spento = !!doppione || doppioServer || salva.isPending

  return (
    <div className="al-prog__colonna-7" role="form" aria-label={t("projects.edit.aria")}>
      <span className="al-prog__riga-16">
        <b className="al-prog__testo-15">{t("projects.edit")}</b>
        <span className="al-prog__testo-7">{t("projects.edit.note")}</span>
      </span>
      <label className="al-prog__colonna-8">
        <span className="al-prog__testo-16">{t("projects.edit.name")}</span>
        <input
          value={nome}
          onChange={(e) => setNome(e.target.value)}
          className="al-campo al-campo--rovescio al-campo--piccolo al-prog__testo-5"
        />
      </label>
      <div className="al-prog__colonna-8">
        <span className="al-prog__testo-16">{t("projects.edit.rig")}</span>
        <select
          value={rig ?? ""}
          onChange={(e) => {
            if (e.target.value) setRig(Number(e.target.value))
            setChiedi(null)
            salva.reset()
          }}
          aria-label={t("projects.edit.rig")}
          className="al-tendina al-tendina--tondo"
          // [T] Progetti.dc.html:63, inline in the board
          style={{
            alignSelf: "flex-start",
            maxWidth: "100%",
            minHeight: "44px",
            boxSizing: "border-box",
            fontFamily: "var(--carattere)",
          }}
        >
          {(setup.data?.rigs ?? []).map((r) => (
            <option key={r.id} value={r.id}>
              {r.title ?? ""}
            </option>
          ))}
        </select>
        {(doppione || doppioServer) && (
          <span role="alert" style={{ fontSize: "13px", lineHeight: 1.4, textWrap: "pretty" }}>
            {`2715 ${t("projects.edit.double", { oggetto: riga.object_name, setup: titoloDi(rig) })}`}
          </span>
        )}
      </div>
      <div className="al-prog__colonna-8">
        <span className="al-prog__testo-16">{t("projects.edit.goals")}</span>
        {riga.bar.map((b) => {
          const nomeF = b.filter_name ?? t("projects.noFilter")
          const v = ob[b.filter_key] ?? PASSO_S
          const metti = (x: number) => setOb({ ...ob, [b.filter_key]: Math.max(PASSO_S, x) })
          return (
            <span key={b.filter_key} className="al-prog__riga-17">
              <span
                className="al-prog__tondo-8"
                aria-hidden="true"
                style={{ background: tintaDi(b.passband ?? undefined).fondo }}
              />
              <span className="al-prog__colonna-9">
                <b className="al-prog__testo-17">{nomeF}</b>
                <span className="al-prog__testo-18">
                  {b.done_s > 0
                    ? t("projects.edit.done", { ore: oreDi(b.done_s) })
                    : t("projects.edit.nothing")}
                </span>
              </span>
              <span className="al-prog__blocco-12">{oreDi(v)}</span>
              <a
                className="al-prog__tondo-9"
                style={{ width: tondo, height: tondo }}
                href="#"
                onClick={gesto(() => metti(v - PASSO_S))}
                aria-label={t("projects.edit.less", { filtro: nomeF })}
              >
                {"−" /* glifo-ok: segno della tavola */}
              </a>
              <a
                className="al-prog__tondo-9"
                style={{ width: tondo, height: tondo }}
                href="#"
                onClick={gesto(() => metti(v + PASSO_S))}
                aria-label={t("projects.edit.more", { filtro: nomeF })}
              >
                +
              </a>
            </span>
          )
        })}
      </div>
      {chiedi !== null && (
        <div
          role="alertdialog"
          aria-label={t("projects.edit.ask")}
          style={{
            display: "flex",
            flexDirection: "column",
            gap: "6px",
            padding: "12px 14px",
            borderRadius: "16px",
            boxShadow: "inset 0 0 0 1.5px var(--linea)",
          }}
        >
          <b style={{ fontSize: "14px", fontWeight: 600 }}>{t("projects.edit.ask")}</b>
          <span style={{ fontSize: "13px", lineHeight: 1.4, textWrap: "pretty" }}>
            {t("projects.edit.ask.what", { setup: titoloDi(rig), ore: oreDi(chiedi) })}
          </span>
        </div>
      )}
      {salva.isError && (
        <span role="alert" style={{ fontSize: "13px", lineHeight: 1.4 }}>
          {t("projects.edit.failed")}
        </span>
      )}
      <span className="al-prog__riga-14">
        <a
          href="#"
          onClick={gesto(() => {
            if (!spento) salva.mutate(chiedi !== null)
          })}
          aria-disabled={spento ? "true" : undefined}
          className="al-bottone al-bottone--pieno al-bottone--blocco al-bottone--a-sinistra"
        >
          {salvaL}
        </a>
        <a
          href="#"
          onClick={gesto(onChiudi)}
          className="al-bottone al-bottone--contorno al-bottone--blocco al-bottone--a-sinistra"
        >
          {t("projects.cancel")}
        </a>
      </span>
    </div>
  )
}
