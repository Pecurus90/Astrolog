import type { SchedaTorre } from "./api/torre"
import type { RigaEvento } from "./componenti/Eventi"
import { decimali, numero, oraDelSito, t } from "./i18n"
import { chiave, PUNTO } from "./TorreParole"

/** The equipment of a card (board `stato`): a row per device N.I.N.A. tells of. */

// what the plugin told of the equipment
type Attrezzi = NonNullable<SchedaTorre["gear"]>
// a row: its words and how it is; no outcome: just said
type Riga = { nome: string; esito?: "ok" | "inc" | "no" | undefined } | null

// a temperature of the equipment
const temperatura = (v: number) => `${decimali(v, 1)} °C` // glifo-ok: degrees

// a code of the plugin in words, or as it came
const parola = (prefisso: string, codice: string): string => {
  const nota = chiave(`${prefisso}.${codice}`)
  return nota ? t(nota) : codice
}

// the parts of a row that have something to say
const unisci = (...parti: string[]): string => parti.filter(Boolean).join(PUNTO)

// the sensor; without a live status the last frame's
function camera(c: SchedaTorre): Riga {
  const gradi = c.gear ? c.gear.camera_temp_c : (c.last_frame?.sensor_temp_c ?? null)
  if (gradi === null) return null
  const freddo = c.gear?.cooler_pct ?? null
  const potenza = freddo === null ? "" : t("tower.gear.cooler", { n: numero(Math.round(freddo)) })
  return {
    nome: unisci(t("tower.gear.camera", { gradi: temperatura(gradi) }), potenza),
    esito: "ok",
  }
}

// the mount: parked or still is wrong only while the sequence shoots
function montatura({ mount, side }: Attrezzi, riprende: boolean): Riga {
  if (mount === null) return null
  const lato = side ? t("tower.gear.side", { lato: parola("tower.side", side) }) : ""
  const nome = unisci(t("tower.gear.mount", { stato: parola("tower.mount", mount) }), lato)
  const ferma = mount === "parcheggiata" || mount === "ferma"
  return { nome, esito: riprende ? (ferma ? "inc" : "ok") : undefined }
}

// the dew's margin
function rugiada({ dew_margin_c: margine, dew_risk: rischio }: Attrezzi): Riga {
  if (margine === null) return null
  const nome = t(rischio ? "tower.gear.dew.risk" : "tower.gear.dew", {
    gradi: temperatura(margine),
  })
  return { nome, esito: rischio ? "inc" : "ok" }
}

// the disk of the frames
function disco({ disk_free_gb: liberi, disk_short: corto }: Attrezzi): Riga {
  if (liberi === null) return null
  const nome = t(corto ? "tower.gear.disk.short" : "tower.gear.disk", {
    n: numero(Math.round(liberi)),
  })
  return { nome, esito: corto ? "no" : "ok" }
}

// the roof: closed is wrong only while the sequence shoots
function tetto({ roof }: Attrezzi, riprende: boolean): Riga {
  if (roof === null) return null
  const nome = t("tower.gear.roof", { stato: parola("tower.roof", roof) })
  if (roof === "errore") return { nome, esito: "no" }
  return { nome, esito: riprende ? (roof === "chiuso" ? "inc" : "ok") : undefined }
}

// the safety sensor
const sicurezza = ({ safe }: Attrezzi): Riga =>
  safe === null
    ? null
    : { nome: t(safe ? "tower.gear.safe" : "tower.gear.unsafe"), esito: safe ? "ok" : "inc" }

/** The equipment, a row per device; none: no row. */
export function righeAttrezzatura(c: SchedaTorre): RigaEvento[] {
  const g = c.gear
  const riprende = c.state === "shooting"
  const altre = g
    ? [montatura(g, riprende), rugiada(g), disco(g), tetto(g, riprende), sicurezza(g)]
    : []
  return [camera(c), ...altre]
    .filter((x) => x !== null)
    .map(({ nome, esito }) => ({
      chiave: nome,
      ora: "",
      nome,
      tipo: "punto",
      ...(esito ? { esito } : { colore: "var(--tenue)" }),
      aria: nome,
    }))
}

/** "Attrezzatura", with its hour when it is not now. */
export function titoloAttrezzatura(c: SchedaTorre): string {
  const quando = c.gear ? c.gear_at : (c.last_frame?.at ?? null)
  return c.live || !quando ? t("tower.gear") : t("tower.gear.at", { ora: oraDelSito(quando) })
}
