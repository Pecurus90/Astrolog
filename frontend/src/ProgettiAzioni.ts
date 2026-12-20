import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query"
import { useState } from "react"
import { useSearchParams } from "react-router"

import {
  type Gruppo,
  type Ordine,
  type Riga,
  type Scheda,
  anelloDi,
  ariaDellAnello,
  barreDelProgetto,
  mesiDelleNotti,
  obiettivoDellAnello,
  ordina,
  pillolaDelGruppo,
  trova,
} from "./ProgettiDati"
import { api } from "./api/client"
import { useSetupDellAttrezzatura } from "./api/planner"
import { useProgetti } from "./api/progetti"
import type { GoalIn as Obiettivo } from "./api/tipi"
import {
  annoIso,
  giornoEMese,
  numeroDelGiorno,
  numeroDelMese,
  oreEMinuti,
  oreOSenzaDurata,
  t,
} from "./i18n"
import { usePreferenze } from "./preferenze"

/** The project in the address; else the first on the desktop, none on the phone (the list). */
function sceltoDi(progetti: Riga[], chiesto: number | null, tel: boolean): Riga | null {
  const qui = progetti.find((p) => p.id === chiesto)
  if (qui) return qui
  return tel ? null : (progetti[0] ?? null)
}

/**
 * The page's state, one home for the desktop and the phone: the list, the search, the order, the
 * first-reading question, and the chosen project in the address (`?p=`, the Dashboard's rows open
 * it). The desktop opens on the first project; the phone on the list.
 */
export function usePaginaDeiProgetti(tel: boolean) {
  const [indirizzo, setIndirizzo] = useSearchParams()
  const elenco = useProgetti()
  const [cerca, setCerca] = useState("")
  const [ordine, setOrdine] = useState<Ordine>("data")
  const progetti = elenco.data?.projects ?? []
  const offerte = elenco.data?.offers
  const chiesto = Number(indirizzo.get("p")) || null
  const scelto = sceltoDi(progetti, chiesto, tel)
  return {
    elenco,
    progetti,
    // [T] Progetti.dc.html 32: the first reading's question atop the list, once
    domanda: offerte && !offerte.later ? offerte.asked : 0,
    senzaCasa: elenco.data?.home_site === null,
    scelto,
    // [T] Progetti.dc.html 190: the project Crea just made (`?nuovo=1`) wears the accent ring
    nuovo: indirizzo.get("nuovo") === "1" ? chiesto : null,
    scegli: (id: number | null) => {
      setIndirizzo(id === null ? {} : { p: String(id) }, { replace: true })
      if (tel) window.scrollTo?.({ top: 0 })
    },
    cerca,
    setCerca,
    ordine,
    setOrdine,
    nessuno: !!cerca.trim() && !progetti.some((p) => trova(p, cerca)),
    righeDel: (g: Gruppo) =>
      ordina(
        progetti.filter((p) => p.group === g && trova(p, cerca)),
        ordine,
      ),
  }
}

/**
 * A project's card and its gestures (`s`, 222-299), one home for the desktop and the phone: the
 * detail, Segna come finito / Riapri, Elimina. Every number from the API.
 */
function useSchedaDelProgetto(id: number, onVia: () => void) {
  const cache = useQueryClient()
  const dettaglio = useQuery({
    queryKey: ["projects", id],
    queryFn: async () => {
      const { data, error } = await api.GET("/api/v1/projects/{project_id}", {
        params: { path: { project_id: id } },
      })
      if (error) throw new Error(t("state.unreachable"))
      return data
    },
  })
  const aggiorna = () => cache.invalidateQueries({ queryKey: ["projects"] })
  const segna = useMutation({
    mutationFn: async (g: { finished: boolean }) => {
      const { error } = await api.PATCH("/api/v1/projects/{project_id}", {
        params: { path: { project_id: id } },
        body: { ...g, confirm: false },
      })
      if (error) throw new Error(t("state.notSaved"))
    },
    onSuccess: aggiorna,
  })
  const elimina = useMutation({
    mutationFn: async () => {
      const { error } = await api.DELETE("/api/v1/projects/{project_id}", {
        params: { path: { project_id: id } },
      })
      if (error) throw new Error(t("projects.delete.failed"))
    },
    onSuccess: async () => {
      await aggiorna()
      onVia()
    },
  })
  return { s: dettaglio.data, segna, elimina }
}

/**
 * The card's state and words, one home for the desktop and the phone: the detail and its gestures,
 * the menu, the delete question, Modifica, the proposal to finish, the ring's words.
 */
export function useAzioniDellaScheda(riga: Riga, onVia: () => void) {
  const { s, segna, elimina } = useSchedaDelProgetto(riga.id, onVia)
  const [menu, setMenu] = useState(false)
  const [conferma, setConferma] = useState(false)
  const [modifica, setModifica] = useState(false)
  const fatte = oreOSenzaDurata(riga.done_s, riga.untimed)
  const mosaico = (riga.framing?.cols ?? 1) * (riga.framing?.rows ?? 1) > 1
  const voci = vociDelMenu(
    riga,
    (g) => segna.mutate(g),
    () => setModifica(true),
    () => setConferma(true),
  )
  return {
    s,
    segna,
    elimina,
    menu,
    setMenu,
    conferma,
    setConferma,
    modifica,
    setModifica,
    gr: pillolaDelGruppo(riga),
    prima: primaAzione(riga),
    ...senzaObiettivo(riga, voci),
    voci,
    proposta: riga.group === "running" && riga.goal_reached && !conferma && !modifica,
    anello: {
      testo: anelloDi(riga),
      sotto: t("projects.ring.of"),
      fatte,
      obiettivo: t("projects.row.of", { ore: obiettivoDellAnello(riga) }),
      aria: ariaDellAnello(riga, fatte),
      titolo: t(mosaico ? "projects.perFilter.mosaic" : "perfilter.title"),
      filtri: barreDelProgetto(riga),
    },
  }
}

/**
 * [T] Progetti.dc.html 229-236: without a goal the full action opens Modifica, Reinquadra becomes
 * the round arrow beside it, and the desktop menu leaves Modifica out. A project in progress has
 * Seleziona i frame as a round arrow too (230).
 */
function senzaObiettivo<V>(riga: Riga, voci: V[]) {
  const scrivi = riga.goal_s === null
  const reinquadra = {
    href: `/planner?p=${riga.id}`,
    tit: t("projects.action.reframe.title"),
    aria: t("projects.action.reframe.aria"),
  }
  const seleziona = {
    href: `/selezione-dei-frame?progetto=${riga.id}`,
    tit: t("projects.action.select.title"),
    aria: t("projects.action.select.aria"),
  }
  return {
    scrivi,
    tondi: [...(scrivi ? [reinquadra] : []), ...(riga.group === "running" ? [seleziona] : [])],
    vociDellaScheda: scrivi ? voci.slice(1) : voci,
  }
}

/** The menu's gestures: Modifica, Segna come finito or Riapri, Elimina last and red. */
function vociDelMenu(
  riga: Riga,
  segna: (g: { finished: boolean }) => void,
  modifica: () => void,
  conferma: () => void,
): { l: string; on: () => void; rosso?: boolean }[] {
  return [
    { l: t("action.edit"), on: modifica },
    riga.group === "finished"
      ? { l: t("action.reopen"), on: () => segna({ finished: false }) }
      : { l: t("projects.action.finish"), on: () => segna({ finished: true }) },
    { l: t("action.delete"), on: conferma, rosso: true },
  ]
}

/** The full action's words and the Planner's address: the phone opens it for both (v76). */
function primaAzione(riga: Riga): { l: string; href: string } {
  return {
    l: t(riga.goal_s === null ? "projects.action.writeGoal" : "projects.action.reframe"),
    href: `/planner?p=${riga.id}`,
  }
}

/** Modifica's words: the duplicate rig, the hours a rig change drops, the save button. */
function scrittiDelModulo(
  oggetto: string,
  setup: string,
  chiedi: number | null,
  doppio: boolean,
  errore: boolean,
) {
  let salvaL = t("action.save")
  if (errore) salvaL = t("action.retry")
  else if (chiedi !== null) salvaL = t("action.saveAnyway")
  return {
    doppioL: doppio ? t("projects.edit.double", { oggetto, setup }) : null,
    chiediL:
      chiedi === null ? null : t("projects.edit.ask.what", { setup, ore: oreEMinuti(chiedi) }),
    salvaL,
  }
}

/** Whether the project has star rows: Modifica's "Stelle" starts from them. */
const conStelle = (scheda: Scheda): boolean => scheda.plan.some((g) => g.role === "stars")

/** What Salva sends (`salvaE`, 282): the name if changed, the rig if changed, every goal. */
function corpoDellaModifica(
  riga: Riga,
  scheda: Scheda,
  scelto: { nome: string; rig: number | null; ob: Record<string, number>; stelle: boolean },
  conferma: boolean,
) {
  const scritto = scelto.nome.trim()
  const posaDi = (k: string) =>
    scheda.filters.find((f) => f.panel === 0 && f.filter_key === k)?.exposure_s ?? null
  const intero: Obiettivo[] = riga.bar
    .filter((b) => b.filter_key === "" || b.filter_name !== null)
    .map((b) => ({
      filter: b.filter_name,
      panel: 0,
      goal_s: scelto.ob[b.filter_key] ?? null,
      exposure_s: posaDi(b.filter_key),
    }))
  const pannelli: Obiettivo[] = scheda.filters
    .filter((f) => f.panel > 0 && (f.goal_s !== null || f.exposure_s !== null))
    .map((f) => ({
      filter: f.filter_name,
      panel: f.panel,
      goal_s: f.goal_s,
      exposure_s: f.exposure_s,
    }))
  const rig = scelto.rig
  return {
    name: scritto && scritto !== riga.object_name ? scritto : null,
    ...(rig !== null && rig !== riga.rig_id ? { rig_id: rig } : {}),
    goals: [...intero, ...pannelli],
    // the switch moved: off drops the star rows, on writes Crea's (planner.md, Frame per le stelle)
    ...(scelto.stelle !== conStelle(scheda) ? { stars_on: scelto.stelle } : {}),
    confirm: conferma,
  }
}

// How Modifica's save went: done, or the 409's code and the seconds it would lose.
type Esito = { ok: true } | { ok: false; codice: string; perse?: number }

/** The project being edited, its card, every project (one per object and rig), the way out. */
export interface DaModificare {
  riga: Riga
  scheda: Scheda
  tutti: Riga[]
  onChiudi: () => void
}

/**
 * Modifica (`ed`, 280-289): the name, the rig, a goal per filter. A rig that drops hours asks
 * first with the hours the backend counted on the real frames; one project per object and rig.
 */
export function useModificaDelProgetto({ riga, scheda, tutti, onChiudi }: DaModificare) {
  // [T] Progetti.dc.html:288: the goal moves by a step, never under it; none starts at zero (#141)
  const passo = riga.goal_step_s
  const cache = useQueryClient()
  const setup = useSetupDellAttrezzatura()
  const [nome, setNome] = useState(riga.name ?? riga.object_name)
  const [rig, setRig] = useState(riga.rig_id)
  const [ob, setOb] = useState<Record<string, number>>(() =>
    Object.fromEntries(
      riga.bar.flatMap((b) => (b.goal_s === null ? [] : [[b.filter_key, b.goal_s]])),
    ),
  )
  const [stelle, setStelle] = useState(() => conStelle(scheda))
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
      const { error, response } = await api.PATCH("/api/v1/projects/{project_id}", {
        params: { path: { project_id: riga.id } },
        body: corpoDellaModifica(riga, scheda, { nome, rig, ob, stelle }, conferma),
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
  const doppio = !!doppione || (salva.data?.ok === false && salva.data.codice === "project_exists")
  const spento = doppio || salva.isPending
  const metti = (chiave: string, x: number) => setOb({ ...ob, [chiave]: Math.max(passo, x) })
  return {
    setup: setup.data?.rigs ?? [],
    // a goal per filter: its name, the goal, what is done, a step down and up
    obiettivi: riga.bar.map((b) => {
      const v = ob[b.filter_key] ?? 0
      return {
        b,
        nome: b.filter_name ?? t("projects.noFilter"),
        v,
        fatto:
          b.done_s > 0
            ? t("projects.edit.done", { ore: oreEMinuti(b.done_s) })
            : t("projects.edit.nothing"),
        meno: () => {
          if (v > 0) metti(b.filter_key, v - passo)
        },
        piu: () => metti(b.filter_key, v + passo),
      }
    }),
    nome,
    setNome,
    rig,
    scegliRig: (v: string) => {
      if (v) setRig(Number(v))
      setChiedi(null)
      salva.reset()
    },
    stelle,
    cambiaStelle: () => setStelle(!stelle),
    ...scrittiDelModulo(riga.object_name, titoloDi(rig), chiedi, doppio, salva.isError),
    errore: salva.isError,
    spento,
    salva: () => {
      if (!spento) salva.mutate(chiedi !== null)
    },
  }
}

/** The calendar of "Le notti": the month shown, its shot nights, the night chosen. */
export function useNottiDelProgetto(s: Scheda) {
  const pref = usePreferenze().data
  const meseBuono = pref ? Number(pref.values.planner_month_min) / 60 : null
  const mesi = mesiDelleNotti(s)
  const [mese, setMese] = useState<string | null>(null)
  const [giorno, setGiorno] = useState<number | null>(null)
  const qui = mese !== null && mesi.includes(mese) ? mese : (mesi.at(-1) ?? null)
  const i = qui === null ? -1 : mesi.indexOf(qui)
  const delMese = s.nights.filter((n) => n.night_date.startsWith(qui ?? "-"))
  const scelta = delMese.find((n) => numeroDelGiorno(n.night_date) === giorno) ?? null
  const cambia = (k: number) => {
    setMese(mesi[k] ?? null)
    setGiorno(null)
  }
  const scegli = (d: number) => setGiorno(d === giorno ? null : d)
  return {
    meseBuono,
    mesi,
    qui,
    anno: qui === null ? 0 : Number(annoIso(qui)),
    // month 0-11, as the calendar counts it
    mese: qui === null ? 0 : numeroDelMese(qui) - 1,
    giorni: delMese.map((n) => {
      const d = numeroDelGiorno(n.night_date)
      return {
        d,
        sel: d === giorno,
        on: () => scegli(d),
        aria: t("projects.calendar.day", {
          giorno: giornoEMese(n.night_date),
          ore: oreOSenzaDurata(n.integration_s, n.untimed),
        }),
      }
    }),
    giorno,
    scelta,
    scegli,
    prima: () => cambia(i - 1),
    dopo: () => cambia(i + 1),
    primaNo: i <= 0,
    dopoNo: i >= mesi.length - 1,
  }
}
