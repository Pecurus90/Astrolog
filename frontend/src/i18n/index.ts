/**
 * Come un testo arriva a schermo: `t('chiave')`, mai un letterale nel componente.
 *
 * Niente dipendenza: un dizionario per lingua e una sostituzione di segnaposti sono tutto cio'
 * che serve finche' le lingue si contano sulle dita. Una libreria si fa entrare quando risolve
 * un difetto che abbiamo, non prima.
 *
 * Vincoli non ovvi:
 *
 * - **Una chiave che manca nella lingua scelta ricade sulla sorgente**, non su una stringa vuota
 *   ne' sul nome della chiave: chi legge vede l'italiano invece di un buco, e la guardia delle
 *   traduzioni e' l'unica a dover accorgersi del vuoto. Un `t()` che mostra `review.failed` a
 *   schermo e' un difetto che si scopre da un utente, non da una macchina.
 * - **In italiano la virgola decimale e il meno vero** (Marco, 6/11; BIPM: il segno decimale segue
 *   la lingua), migliaia con lo spazio sottile solo da 10 000 in su (glossario): `formatta()` e' la
 *   sola casa di questa regola.
 */
import { it } from "./it"
import { LINGUA_SORGENTE, LINGUE, type Lingua } from "./lingue"
import { GIORNO_MS, dataLi } from "../tempo"

// Only the source ships in the first download: a language arrives when chosen (caricaLingua).
export const DIZIONARI: Partial<Record<Lingua, Record<string, string>>> = { it }

// loader of each language's dictionary; English is fetched as a separate chunk
const CARICA: Record<Lingua, () => Promise<Record<string, string>>> = {
  it: () => Promise.resolve(it),
  en: async () => (await import("./en")).en,
}

// A text key of the Italian source dictionary: `t` takes only these, so a typo does not compile.
export type Chiave = keyof typeof it

// La lingua di adesso: quella delle preferenze, scelta dall'App prima di montare le pagine.
let lingua: Lingua = LINGUA_SORGENTE

// the chosen language if the app has it, else the source language
function linguaDa(scelta: string): Lingua {
  return (LINGUE as readonly string[]).includes(scelta) ? (scelta as Lingua) : LINGUA_SORGENTE
}

/** Scarica i testi di una lingua, una volta sola; una che l'app non ha resta la sorgente. L'App
 *  la aspetta prima di montare le pagine: finche' non arriva, `t()` scrive la sorgente. */
export async function caricaLingua(scelta: string): Promise<Lingua> {
  const quale = linguaDa(scelta)
  DIZIONARI[quale] ??= await CARICA[quale]()
  return quale
}

/** Sceglie la lingua dei testi; una che l'app non ha resta la sorgente. Chi la chiama rimonta
 *  le pagine (`App`, `key`): `t()` non e' reattivo. */
export function usaLingua(scelta: string): Lingua {
  lingua = linguaDa(scelta)
  // screen readers' voice and the sheet's hyphenation read the page's language
  if (typeof document !== "undefined") document.documentElement.lang = lingua
  return lingua
}

// translated text of a key in the current language, placeholders filled, plural and elision applied
export function t(chiave: Chiave, valori?: Record<string, string | number>): string {
  const testo = singolare(chiave, valori) ?? DIZIONARI[lingua]?.[chiave] ?? it[chiave]
  if (!valori) return testo
  return elisione(
    testo.replace(/(\b[Aa] )?\{(\w+)\}/g, (intero, a: string | undefined, nome: string) => {
      const valore = valori[nome]
      // Un segnaposto senza valore resta com'e': meglio un `{n}` visibile, che si nota e si
      // ripara, di un vuoto che sembra un testo scritto male.
      if (valore === undefined) return intero
      return `${a ? eufonica(a, nome, String(valore)) : ""}${valore}`
    }),
  )
}

/** "a agosto" -> "ad agosto": la chiave non sa il mese che riceve. Solo i mesi: un nome di
 *  strumento o di sito si scrive com'e'. */
function eufonica(a: string, nome: string, valore: string): string {
  return lingua === "it" && nome === "mese" && /^[aeiou]/.test(valore) ? `${a.trim()}d ` : a
}

// Articolo davanti a un numero che si legge con vocale (otto, undici, uno, ottanta): 110 e 1.000 no.
const ARTICOLO_ELISO = /\b(il|al|dal|del|nel|sul) (?=8|11(?!\d)|1(?![\d.]))/g

/** "al 83%" -> "all'83%", "il 8 dicembre" -> "l'8 dicembre": la chiave non sa il numero. */
function elisione(testo: string): string {
  if (lingua !== "it") return testo
  return testo.replace(ARTICOLO_ELISO, (_, articolo: string) => (articolo === "il" ? "l'" : `${articolo}l'`))
}

/** La forma singolare, se il conto `n` e' 1 e la chiave ne ha una (`<chiave>.one`): la sceglie qui,
 *  una volta, invece che ogni pagina a mano. Il numero puo' arrivare gia' scritto per lo schermo, e 1
 *  si scrive "1" in ogni lingua che l'app ha. Il suffisso `.one` vuol dire solo questo. */
function singolare(chiave: string, valori?: Record<string, string | number>): string | undefined {
  if (valori?.n !== 1 && valori?.n !== "1") return undefined
  const una = `${chiave}.one`
  return DIZIONARI[lingua]?.[una] ?? it[una as Chiave]
}

/** Un punto del cielo come si legge accanto a un gruppo: `RA 98 Dec 4,9`, al decimo di grado. Dove
 *  puntava la montatura, o il centro di un mosaico, si riconosce a colpo d'occhio: non si misura. */
export function cielo(ra: number, dec: number): string {
  // `+ 0` perche' -0.04 al decimo e' -0, che si scriverebbe col segno
  const decimo = (gradi: number) => Math.round(gradi * 10) / 10 + 0
  // 359.99 al decimo e' 360, che e' lo stesso punto di 0
  return t("sky.point", { ra: numero(decimo(ra) % 360), dec: numero(decimo(dec)) })
}

/** A whole number with two digits, as minutes, months and days are written: `05`. */
export const dueCifre = (n: number): string => String(n).padStart(2, "0")

/** Un punto del cielo come lo scrive la tavola del Planner (`sky.pointHm`): ore e minuti, gradi e
 *  primi, al minuto arrotondato (21h 11,8m e' 21h 12m). Il segno della declinazione c'e' sempre. */
export function cieloOre(ra: number, dec: number): string {
  const minuti = Math.round((((ra % 360) + 360) % 360) * 4) % (24 * 60) // un grado, 4 minuti di tempo
  const primi = Math.round(Math.abs(dec) * 60)
  const ascensione = `${Math.floor(minuti / 60)}h ${dueCifre(minuti % 60)}m`
  const segno = dec < 0 && primi > 0 ? MENO : "+"
  const declinazione = `${segno}${Math.floor(primi / 60)}\u00b0 ${dueCifre(primi % 60)}\u2032`
  return t("sky.pointHm", { ra: ascensione, dec: declinazione })
}

/** Il centro di un'inquadratura come lo prendono N.I.N.A. e ASIAIR (tavola Planner v84 `hms`,
 *  `dms`): ore, minuti e secondi; gradi, primi e secondi, il segno sempre. */
export function cieloSecondi(ra: number, dec: number): { ra: string; dec: string } {
  const ts = Math.round((((ra / 15) % 24) + 24) % 24 * 3600) % 86400
  const ascensione = `${dueCifre(Math.floor(ts / 3600))}h ${dueCifre(Math.floor((ts % 3600) / 60))}m ${dueCifre(ts % 60)}s`
  const ta = Math.round(Math.abs(dec) * 3600)
  const segno = dec < 0 && ta > 0 ? MENO : "+"
  const declinazione = `${segno}${Math.floor(ta / 3600)}\u00b0 ${dueCifre(Math.floor((ta % 3600) / 60))}\u2032 ${dueCifre(ta % 60)}\u2033`
  return { ra: ascensione, dec: declinazione }
}

/** Un posto come lo scrive un'osservazione: ascensione retta al centesimo di secondo, declinazione al
 *  decimo (MPC, 80 colonne), a coppie di cifre: *03 12 40,07* e *+19 44 08,3*. */
export function cieloFine(ra: number, dec: number): { ra: string; dec: string } {
  // whole hundredths and tenths first: 59.996 seconds are the next minute, never 60.00
  const cs = Math.round(ra * 24_000) % 8_640_000
  const ds = Math.round(Math.abs(dec) * 36_000)
  const terna = (n: number, unita: number, d: number) => {
    const intero = Math.floor(n / unita)
    const resto = decimali((n % (60 * unita)) / unita, d).padStart(3 + d, "0")
    return `${dueCifre(Math.floor(intero / 3600))} ${dueCifre(Math.floor(intero / 60) % 60)} ${resto}`
  }
  return { ra: terna(cs, 100, 2), dec: (dec < 0 && ds > 0 ? MENO : "+") + terna(ds, 10, 1) }
}

// Spazio sottile non separabile (U+202F): la cifra non va a capo a meta'.
const SPAZIO_SOTTILE = "\u202F"
// Il meno vero (U+2212), come la tavola (`AL.virg`): il trattino e' piu' corto della cifra.
const MENO = "\u2212"

/** Un numero per lo schermo. In italiano virgola decimale, meno vero e migliaia staccate solo da
 *  10 000 in su: 1,8 \u00B7 1366 \u00B7 10 000 (glossario). L'inglese resta come lo scrive `Intl`. */
function formatta(n: number, opzioni: Intl.NumberFormatOptions = {}): string {
  // -0.04 a un decimale e' zero, e uno zero non ha segno
  const senzaMenoZero = (s: string) => s.replace(/^-(?=0(?:[.,]0+)?$)/, "")
  if (lingua !== "it") return senzaMenoZero(new Intl.NumberFormat(lingua, opzioni).format(n))
  // La soglia guarda l'intero gia' arrotondato: 9999.96 a un decimale e' 10 000.
  const scritto = senzaMenoZero(new Intl.NumberFormat("en", { ...opzioni, useGrouping: false }).format(n))
  return scritto
    .replace(/^(-?)(\d+)(?:\.(\d+))?$/, (_, segno: string, intero: string, decimi?: string) => {
      const staccato = intero.length < 5 ? intero : intero.replace(/\B(?=(\d{3})+$)/g, SPAZIO_SOTTILE)
      return (segno ? MENO : "") + staccato + (decimi ? `,${decimi}` : "")
    })
}

/** Un numero dentro un campo da correggere: tutte le cifre, la virgola in italiano, il trattino
 *  che la tastiera scrive. `numero()` arrotonderebbe a tre decimali, e salvare toglierebbe cifre. */
export function numeroNelCampo(n: number): string {
  const scritto = String(n)
  return lingua === "it" ? scritto.replace(".", ",") : scritto
}

/** Un conteggio come lo scrive la lingua di adesso (le migliaia, soprattutto). */
export function numero(n: number): string {
  return formatta(n)
}

/** Quanto pesano dei file, come la tavola della Selezione (`MB`): `52 MB`, `1,04 GB` da mille MB;
 *  multipli decimali (SI), come li scrivono i dischi. Un file vero non e' mai "0 MB". */
export function peso(byte: number): string {
  const mb = byte / 1e6
  if (mb >= 1000) return `${decimali(mb / 1000, 2)} GB`
  if (byte > 0 && mb < 1) return `< ${formatta(1)} MB`
  return `${formatta(Math.round(mb))} MB`
}

/** Un angolo intero coi gradi attaccati: "47 gradi". */
export function gradi(v: number): string {
  return `${formatta(Math.round(v))}\u00b0`
}

/** Un valore gia' scritto con la sua unita': il percento attaccato ("40%", glossario), le altre
 *  staccate ("12 km/h"). */
export function valoreEUnita(valore: string, unita: string): string {
  return unita === "%" ? `${valore}${unita}` : `${valore} ${unita}`
}

/** Le coordinate di un posto, come si leggono accanto al suo nome: `46,4843 N - 12,0561 E`.
 *
 * Il verso si scrive con la lettera e non col segno meno: una latitudine negativa e' l'emisfero
 * sud, e "-33,86" chiede a chi legge di saperlo. Quattro decimali, che a queste latitudini sono
 * una decina di metri: piu' di cosi' finge una precisione che il posto non ha, e meno non
 * distingue due siti di osservazione vicini.
 *
 * Sta qui e non nella pagina del sito perche' e' formattazione di numeri, come `numero` e `ore`,
 * e la vorra' anche chi mostrera' il sito nella barra. */
export function coordinate(lat: number, lon: number): string {
  const quattro = { minimumFractionDigits: 4, maximumFractionDigits: 4 }
  const verso = (n: number, positivo: Chiave, negativo: Chiave) =>
    `${formatta(Math.abs(n), quattro)} ${t(n < 0 ? negativo : positivo)}`
  return `${verso(lat, "unit.dir.n", "unit.dir.s")} - ${verso(lon, "unit.dir.e", "unit.dir.w")}`
}

// Le lettere che questo lato **accetta**, un asse per volta: la `O` dell'italiano e la `W`
// dell'inglese stanno insieme perche' chi compila non sa in che lingua gli e' stata proposta la
// casella, e rifiutare "45 W" a un italiano vorrebbe dire rifiutare cio' che ogni catalogo del
// mondo scrive cosi'.
//
// **Divise per asse, e non tutte in un mucchio**: `"45 W"` scritto nella latitudine, letto da una
// tabella sola, diventava 45 gradi **sud** -- un numero giusto su un emisfero che nessuno aveva
// chiesto, salvato senza una parola. Una lettera dell'altro asse adesso non e' un numero.
const VERSI = {
  lat: { n: 1, s: -1 },
  lon: { e: 1, o: -1, w: -1 },
} as const

/** L'asse su cui si sta leggendo: decide quali lettere hanno senso. */
export type Asse = keyof typeof VERSI

/** Una coordinata **scritta a mano**, riletta come numero: l'inverso di `coordinate`.
 *
 * Esiste perche' `Number("46,4843")` e' `NaN`, e l'app scrive la virgola mentre chi copia da un
 * catalogo scrive il punto: accetta tutti e due, e il meno vero come il trattino. Accetta anche la
 * lettera del verso -- `46,4843 N`, come il disegno la mostra e come `coordinate` la scrive --
 * cosi' cio' che si legge a schermo si puo' riscrivere nel campo senza tradurlo.
 *
 * **La lettera comanda sul segno**: "45 S" e' sud, e "-45 S" pure, perche' due modi di dire la
 * stessa cosa non fanno un nord. Cio' che non e' un numero resta `NaN`, compreso il campo vuoto:
 * `Number("")` fa zero, e zero-zero e' un punto nel Golfo di Guinea. */
export function coordinataDa(scritto: string, asse: Asse): number {
  const pulito = scritto.trim().replace(",", ".").replace(MENO, "-")
  const ultima = pulito.slice(-1).toLowerCase()
  const verso = (VERSI[asse] as Record<string, number | undefined>)[ultima]
  // Una lettera che non e' di questo asse non si ignora: `"45 W"` in latitudine non e' 45, e'
  // qualcosa che chi scrive ha in testa e noi non sappiamo leggere.
  if (verso === undefined && /[a-z]/.test(ultima)) return Number.NaN
  const cifre = (verso === undefined ? pulito : pulito.slice(0, -1)).trim()
  if (cifre === "") return Number.NaN
  const n = Number(cifre)
  return verso === undefined ? n : verso * Math.abs(n)
}

/** Le ore di una notte come le scrive la tavola v76 (`tema.js`, `ore`): `2 h 18`, `45 min`,
 *  `< 6 min` sotto il decimo d'ora; "0 h" solo lo zero vero (#135). */
export function oreEMinuti(secondi: number): string {
  const h = secondi / 3600
  if (secondi === 0) return `${numero(0)} h`
  if (h < 0.1) return `< ${numero(6)} min`
  if (h < 1) return `${numero(Math.round(h * 60))} min`
  const intere = Math.floor(h + 1e-9)
  const minuti = Math.round((h - intere) * 60)
  if (minuti === 60) return `${numero(intere + 1)} h`
  return minuti ? `${numero(intere)} h ${dueCifre(minuti)}` : `${numero(intere)} h`
}

/** A duration in whole minutes under the hour, else as `oreEMinuti()`: "5 min", "1 h 56"
 * (board Piano della notte v100 `mn`). */
export function minutiOOre(secondi: number): string {
  return secondi < 3600 ? `${numero(Math.round(secondi / 60))} min` : oreEMinuti(secondi)
}

/** Under a twentieth of an hour the Ore di posa are not written (board `posaOre`, 0,05 h). */
export const POSA_MINIMA_S = 180

/** True when no frame says its time (glossario `integration_s`, `untimed`): zero seconds alone
 *  is a measure, "0 h"; only untimed frames with nothing summed leave the hours out. */
export const nessunaDurata = (secondi: number, senza: number): boolean => senza > 0 && secondi === 0

/** Frames' hours where one word fits, as the Archive: `oreEMinuti`, or "senza durata" (#141). */
export function oreOSenzaDurata(secondi: number, senza: number): string {
  return nessunaDurata(secondi, senza) ? t("state.untimed") : oreEMinuti(secondi)
}

/** Un numero con `d` decimali fissi, all'italiana: `0,45`. Le misure dei frame (tavola v76,
 *  `ALsoglie.num`). */
export function decimali(n: number, d: number): string {
  return formatta(n, { minimumFractionDigits: d, maximumFractionDigits: d })
}

/** Un numero con `d` decimali, che cadono solo se sono tutti zero: `4,40`, `5,6`, `55`. I conti
 *  del setup (tavola Attrezzatura v82, `VG`). */
export function alPiu(n: number, d: number): string {
  return decimali(n, d).replace(/[.,]0+$/, "")
}

/** Un numero con un decimale fisso, all'italiana: `4,0`. Le ore di posa (tavola v76, `posaN`). */
export function unDecimale(n: number): string {
  return decimali(n, 1)
}

/** Quanto e' durata una cosa, come si legge: `4 s`, `2 min 14 s`, `1 h 12 min`.
 *
 * Non e' `oreEMinuti()`, che serve alle **ore di integrazione**: una lettura dura
 * secondi, e "0 h" direbbe che non e' successo niente.
 *
 * **L'unita' piu' piccola cade quando quella grande e' abbastanza grande**: sotto il minuto i
 * secondi sono tutto; sopra il minuto dicono ancora se vale la pena aspettare la prossima; sopra
 * l'ora sono rumore. E un resto **zero non si scrive**: "2 min 0 s" non aggiunge niente a "2 min".
 *
 * Un tempo **vero** sotto il secondo non si scrive zero, come in `oreEMinuti()`: una cartella piccola si
 * legge in decimi, e "0 s" e' cio' che scriverebbe una corsa mai partita. Lo zero vero resta zero.
 *
 * `undefined` per una durata che non c'e' -- una corsa ancora aperta -- cosi' chi chiama mostra il
 * suo "sta leggendo" invece di uno zero che direbbe "finita in un istante". */
export function durata(secondi: number | null): string | undefined {
  if (secondi === null) return undefined
  if (secondi > 0 && secondi < 0.5) return `< ${numero(1)} s`
  const tondi = Math.round(secondi)
  if (tondi < 60) return `${numero(tondi)} s`
  const min = Math.floor(tondi / 60)
  if (min < 60) {
    const resto = tondi % 60
    return resto === 0 ? `${numero(min)} min` : `${numero(min)} min ${numero(resto)} s`
  }
  const restoMin = min % 60
  return restoMin === 0
    ? `${numero(Math.floor(min / 60))} h`
    : `${numero(Math.floor(min / 60))} h ${numero(restoMin)} min`
}

// The parts of an ISO date or instant, read from the string as `oraDelSito()` does.
/** `2026-09-16...` -> `2026`. */
export const annoIso = (iso: string): string => iso.slice(0, 4)
/** `2026-09-16...` -> `2026-09`. */
export const meseIso = (iso: string): string => iso.slice(0, 7)
/** `2026-09-16T...` -> `2026-09-16`. */
export const giornoIso = (iso: string): string => iso.slice(0, 10)
/** `2026-09-16` -> 9, the month 1-12. */
export const numeroDelMese = (iso: string): number => Number(iso.slice(5, 7))
/** `2026-09-16` -> 16, the day of the month. */
export const numeroDelGiorno = (iso: string): number => Number(iso.slice(8, 10))

/** An instant (ms) at a site, "21:40", in the zone the backend names: the page picks it, no string of
 *  the backend carries it. */
export function oraNelFuso(istante: number, zona: string): string {
  let scrive = NEL_FUSO.get(zona)
  if (!scrive) {
    // en-GB: two digits and 24 hours in every language, as `oraDelSito`
    scrive = new Intl.DateTimeFormat("en-GB", { hour: "2-digit", minute: "2-digit", timeZone: zona })
    NEL_FUSO.set(zona, scrive)
  }
  return scrive.format(istante)
}
// one writer a zone: making one costs more than writing a hundred hours
const NEL_FUSO = new Map<string, Intl.DateTimeFormat>()

/** L'ora di un istante **nel fuso del sito**, come `15:49`.
 *
 * Si legge dalla stringa, non da `Date`: l'ISO che arriva porta gia' l'ora del posto e il suo
 * scarto, e passare da `Date` la rimostrerebbe nel fuso del browser -- cioe' sbagliata per
 * chiunque guardi l'archivio da fuori casa. E' la stessa ragione per cui `notte()` legge in UTC. */
export function oraDelSito(istante: string): string {
  return istante.slice(11, 16)
}

/** L'ora di un **istante**, nel fuso di chi guarda: `00:30`.
 *
 * Non e' `oraDelSito()`, e la differenza si vede a schermo: quella **taglia** la stringa perche'
 * l'ISO delle effemeridi porta gia' l'ora del posto col suo scarto, mentre un istante scritto dal
 * backend (`clock.now_iso`) e' in UTC -- tagliato, mostrerebbe l'ora di Greenwich a chiunque non
 * ci abiti. Va **in coppia con `giorno()`**, che legge nello stesso fuso: uno locale e l'altro in
 * UTC fanno una riga che nomina due momenti diversi. */
export function orario(istante: string): string {
  return new Intl.DateTimeFormat(lingua, { hour: "2-digit", minute: "2-digit" }).format(
    new Date(istante),
  )
}

/** Il giorno di un **istante**, nel fuso di chi guarda.
 *
 * Non e' `notte()`: quella formatta una **data** gia' data, e la legge in UTC apposta. Qui arriva
 * un istante UTC -- quando una cosa e' stata fatta -- e il giorno giusto e' quello dell'orologio
 * di chi l'ha fatta: una cartella aggiunta all'una di notte, letta in UTC, si racconterebbe col
 * giorno prima. */
export function giorno(istante: string): string {
  return new Intl.DateTimeFormat(lingua, { day: "numeric", month: "short", year: "numeric" }).format(
    new Date(istante),
  )
}

/** Il giorno di un istante col mese per esteso e senza anno, nel fuso di chi guarda come `giorno()`:
 *  *30 settembre*. E' la forma della previsione nel Meteo e nella Dashboard. */
export function giornoBreve(istante: string): string {
  return new Intl.DateTimeFormat(lingua, { day: "numeric", month: "long" }).format(new Date(istante))
}

/** La data di una notte, come si legge a schermo.
 *
 * Arriva `YYYY-MM-DD` gia' nel fuso del sito: e' una **data**, non un istante. Letta con
 * `new Date(data)` diventa mezzanotte UTC, e mostrata nel fuso del browser scivola al giorno prima
 * per chiunque stia a ovest di Greenwich -- in Arizona, o sul NAS di casa guardato dagli Stati
 * Uniti. Quindi si legge **e si scrive in UTC**: il giorno esce identico a quello del database. */
export function notte(data: string): string {
  return new Intl.DateTimeFormat(lingua, {
    day: "numeric",
    month: "short",
    year: "numeric",
    timeZone: "UTC",
  }).format(mezzanotteUtc(data))
}

/** Una data `YYYY-MM-DD` come istante: mezzanotte **UTC**, che e' il solo modo di rileggerla
 *  senza farla scivolare di un giorno. Chi la mostra tiene `timeZone: "UTC"` anche nel formato,
 *  o la riporterebbe nel fuso del browser dall'altra parte. */
function mezzanotteUtc(data: string): Date {
  return new Date(`${data}T00:00:00Z`)
}

/** Le notti raggruppate per mese, come si leggono in un elenco lungo: il mese una volta, poi i
 *  giorni. In UTC come `notte`: sono date, non istanti. Nell'ordine in cui arrivano. */
export function nottiPerMese(notti: readonly string[]): { mese: string; giorni: string }[] {
  const mese = new Intl.DateTimeFormat(lingua, { month: "short", year: "numeric", timeZone: "UTC" })
  const gruppi: { mese: string; giorni: number[] }[] = []
  for (const notte of notti) {
    const quando = mezzanotteUtc(notte)
    const nome = mese.format(quando)
    const ultimo = gruppi.at(-1)
    if (ultimo?.mese === nome) ultimo.giorni.push(quando.getUTCDate())
    else gruppi.push({ mese: nome, giorni: [quando.getUTCDate()] })
  }
  return gruppi.map((g) => ({ mese: g.mese, giorni: g.giorni.join(", ") }))
}

/** Che giorno della settimana era quella notte: *sabato*, o breve *sab*. In UTC come `notte`, o a
 *  ovest di Greenwich uscirebbe il nome del giorno prima. */
export function giornoDellaSettimana(data: string, breve = false): string {
  return new Intl.DateTimeFormat(lingua, {
    weekday: breve ? "short" : "long",
    timeZone: "UTC",
  }).format(mezzanotteUtc(data))
}

/** Il giorno di una notte col suo numero, come la chiama il Meteo: *sabato 3*, o breve *sab 3*.
 *  In UTC come `notte`, per la stessa ragione. */
export function giornoENumero(data: string, breve = false): string {
  return new Intl.DateTimeFormat(lingua, {
    weekday: breve ? "short" : "long",
    day: "numeric",
    timeZone: "UTC",
  }).format(mezzanotteUtc(data))
}

/** Il giorno di una notte col mese, come lo scrive la Dashboard: *sabato 19 settembre*. In UTC come
 *  `notte`, per la stessa ragione. */
export function giornoEMese(data: string): string {
  return new Intl.DateTimeFormat(lingua, { weekday: "long", day: "numeric", month: "long", timeZone: "UTC" }).format(
    mezzanotteUtc(data),
  )
}

/** Il giorno col mese, senza il giorno della settimana: *4 gennaio*. */
export function giornoDelMese(data: string): string {
  return new Intl.DateTimeFormat(lingua, { day: "numeric", month: "long", timeZone: "UTC" }).format(mezzanotteUtc(data))
}

/** La prima lettera maiuscola: un titolo che comincia con un giorno o un mese. */
export function maiuscola(s: string): string {
  return s.charAt(0).toUpperCase() + s.slice(1)
}

/** La prima lettera minuscola: un nome di pagina dentro una frase o un elenco (*notti*). Solo
 *  parole comuni: una sigla o un nome proprio non passano di qui. */
export function minuscola(s: string): string {
  return s.charAt(0).toLowerCase() + s.slice(1)
}

/** Le parti di una riga che ci sono, col punto in mezzo: *Luna - mosaico - R*. */
export function unisci(parti: readonly (string | null | false | undefined)[]): string {
  return parti.filter(Boolean).join(" \u00b7 ")
}

/** Il titolo di una notte (tavola v76): *Domenica 20 settembre 2026*, l'iniziale maiuscola. */
export function dataLunga(data: string): string {
  const scritta = new Intl.DateTimeFormat(lingua, {
    weekday: "long",
    day: "numeric",
    month: "long",
    year: "numeric",
    timeZone: "UTC",
  }).format(mezzanotteUtc(data))
  return maiuscola(scritta)
}

/** Il giorno col mese e l'anno: *27 settembre 2026*; `breve`, *27 set 2026*. */
export function giornoMeseAnno(data: string, breve = false): string {
  return new Intl.DateTimeFormat(lingua, {
    day: "numeric",
    month: breve ? "short" : "long",
    year: "numeric",
    timeZone: "UTC",
  }).format(mezzanotteUtc(data))
}

/** Due notti diverse come estremi, il comune detto una volta: *16* e *27 settembre 2026*,
 *  *30 aprile* e *2 maggio 2024*. Le parti a mano: l'ICU scrive *02 maggio* in un intervallo. */
export function estremi(da: string, a: string): { da: string; a: string } {
  const stessoAnno = annoIso(da) === annoIso(a)
  const inizio = !stessoAnno
    ? giornoMeseAnno(da)
    : meseIso(da) === meseIso(a)
      ? String(numeroDelGiorno(da))
      : giornoDelMese(da)
  return { da: inizio, a: giornoMeseAnno(a) }
}

/** Un mese col suo anno, da `YYYY-MM`: *settembre 2026*. */
export function meseEAnno(mese: string): string {
  return new Intl.DateTimeFormat(lingua, { month: "long", year: "numeric", timeZone: "UTC" }).format(mezzanotteUtc(`${mese}-01`))
}

/** Le date che la ricerca ha letto, unite come la lingua unisce: *5 giugno e 6 maggio*,
 *  *maggio 2024*. Anno e giorno mancano dove chi cercava non li ha scritti. */
export function dateLette(date: readonly { year: number | null; month: number; day: number | null }[]): string {
  const una = (d: (typeof date)[number]) =>
    new Intl.DateTimeFormat(lingua, {
      day: d.day === null ? undefined : "numeric",
      month: "long",
      year: d.year === null ? undefined : "numeric",
      timeZone: "UTC",
    }).format(Date.UTC(d.year ?? 2000, d.month - 1, d.day ?? 1))
  return unite(date.map(una))
}

/** Parti unite come la lingua unisce: *12:00-12:41 e 14:07-12:00*. */
export function unite(parti: readonly string[]): string {
  return new Intl.ListFormat(lingua, { type: "conjunction" }).format(parti)
}

/** Il nome di un mese, 1-12: *novembre*. */
export function nomeDelMese(mese: number): string {
  return new Intl.DateTimeFormat(lingua, { month: "long", timeZone: "UTC" }).format(Date.UTC(2000, mese - 1, 1))
}

/** Il mese di una data in breve, senza punto: *gen*. */
export const meseBreve = (data: string): string => mesiBrevi()[numeroDelMese(data) - 1] ?? ""

/** I dodici mesi in breve, senza punto: *gen*, *feb*. */
export function mesiBrevi(): string[] {
  const breve = new Intl.DateTimeFormat(lingua, { month: "short", timeZone: "UTC" })
  return Array.from({ length: 12 }, (_, m) => breve.format(Date.UTC(2000, m, 1)).replace(".", ""))
}

/** Le iniziali dei mesi (tavola v80, `MC`): `G F M A ...` quando il grafico e' stretto. */
export function mesiIniziali(): string[] {
  const stretto = new Intl.DateTimeFormat(lingua, { month: "narrow", timeZone: "UTC" })
  return Array.from({ length: 12 }, (_, m) => stretto.format(Date.UTC(2000, m, 1)).toUpperCase())
}

/** How far an instant is, as the language says it: hours and minutes within a day, then days on the
 *  site's calendar, months, years: *tra 3 h 20*, *domani*, *tra 8 mesi*. */
export function quantoManca(at: string, adesso: number): string {
  const ms = Date.parse(at) - adesso
  if (Math.abs(ms) < GIORNO_MS)
    return t(ms < 0 ? "events.ago" : "events.in", { quanto: minutiOOre(Math.abs(ms) / 1000) })
  const formato = new Intl.RelativeTimeFormat(lingua, { numeric: "auto" })
  const giorno = (iso: string) => mezzanotteUtc(giornoIso(iso)).getTime()
  const giorni = (giorno(at) - giorno(dataLi(adesso, at))) / GIORNO_MS
  // [T] PlannerEventi2 `conto`: days up to sixty, months up to two years
  if (Math.abs(giorni) < 60) return formato.format(giorni, "day")
  const mesi = Math.round(giorni / 30.44)
  if (Math.abs(mesi) < 24) return formato.format(mesi, "month")
  return formato.format(Math.round(giorni / 36.525) / 10, "year")
}

/** Quanto tempo fa, come lo dice la lingua: *2 ore fa*, *ieri*. L'eta' di un istante la sa solo
 *  chi guarda, adesso: il backend non puo' mandarla scritta. */
export function fa(istante: string, adesso: Date = new Date()): string {
  const minuti = (new Date(istante).getTime() - adesso.getTime()) / 60000
  const formato = new Intl.RelativeTimeFormat(lingua, { numeric: "auto" })
  if (Math.abs(minuti) < 60) return formato.format(Math.round(minuti), "minute")
  if (Math.abs(minuti) < 24 * 60) return formato.format(Math.round(minuti / 60), "hour")
  return formato.format(Math.round(minuti / (24 * 60)), "day")
}
