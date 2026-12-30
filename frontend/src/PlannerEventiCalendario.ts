import type { Evento } from "./api/eventi"
import { unisci } from "./i18n"
import { sottoDellEvento, titoloDellEvento } from "./PlannerEventiDati"
import { oraDetta } from "./PlannerEventiTesti"
import { MINUTO_MS } from "./tempo"

// how long a line of the file may be [C RFC 5545 3.1: 75 octets, the rest after CRLF and a space]
const OTTETTI = 75

/** An instant as a calendar writes it: "20270101T040758Z". [C RFC 5545 3.3.5, form 2] */
const istante = (ms: number): string => new Date(ms).toISOString().replace(/[-:]|\.\d+/gu, "")

/** A text with the signs a calendar reads as its own. [C RFC 5545 3.3.11] */
const testo = (s: string): string =>
  s.replace(/[\\;,]/gu, (c) => `\\${c}`).replace(/\r?\n/gu, "\\n")

/** A long line folded, never inside a character. */
function piegata(riga: string): string {
  const scrive = new TextEncoder()
  const righe: string[] = []
  let ora = ""
  let spazio = OTTETTI
  for (const c of riga) {
    const peso = scrive.encode(c).length
    if (peso > spazio) {
      righe.push(ora)
      ora = " "
      spazio = OTTETTI - 1
    }
    ora += c
    spazio -= peso
  }
  return [...righe, ora].join("\r\n")
}

/** When and how it is, each thing said once: one may have the other inside. */
function descrizione(e: Evento): string {
  const [ora, sotto] = [oraDetta(e), sottoDellEvento(e)]
  if (ora.includes(sotto)) return ora
  return sotto.includes(ora) ? sotto : unisci([ora, sotto])
}

/** The event as a calendar's file: from its first moment to its last, at least a minute. */
export function calendarioDellEvento(e: Evento, sito: string, adesso: number): string {
  const da = Date.parse(e.starts_at)
  const a = Math.max(Date.parse(e.ends_at), da + MINUTO_MS)
  return [
    "BEGIN:VCALENDAR",
    "VERSION:2.0",
    "PRODID:-//AstroLog//Planner//EN",
    "BEGIN:VEVENT",
    `UID:${e.id}@astrolog`,
    `DTSTAMP:${istante(adesso)}`,
    `DTSTART:${istante(da)}`,
    `DTEND:${istante(a)}`,
    `SUMMARY:${testo(titoloDellEvento(e))}`,
    `LOCATION:${testo(sito)}`,
    `DESCRIPTION:${testo(descrizione(e))}`,
    "END:VEVENT",
    "END:VCALENDAR",
    "",
  ]
    .map(piegata)
    .join("\r\n")
}
