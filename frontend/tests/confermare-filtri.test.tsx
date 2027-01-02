// @vitest-environment jsdom
/**
 * La sezione **filtri** di Da confermare: la prima che si risponde davvero.
 *
 * Due strade, e si sa sempre in quale sei (Marco, 14/9/2026; tavola v82, 190-199; il catalogo dei
 * modelli e' uscito con l'ADR 0031):
 *
 * - **filtro esistente**: uno dei tuoi, scelto fra le pillole; la grafia dell'header diventa quello.
 * - **nuovo filtro**: nome, una o piu' bande, la larghezza facoltativa.
 *   Parte solo intero: un filtro a meta' non e' una modifica.
 *
 * Il filtro **esiste gia'**: nasce dagli header con banda `UNKNOWN`. Qui gli si da' un'identita'.
 */
import { fireEvent, screen, waitFor, within } from "@testing-library/react"
import { afterEach, describe, expect, it } from "vitest"

import {
  SALUTE,
  STANOTTE,
  cartellaSenzaTipo,
  chiamate,
  daConfermare,
  disegna,
  domande,
  filtroIgnoto,
  impostazioni,
  parti,
  pulisci,
  riga,
  rispondi,
  scelta,
  scelto,
  scritture,
  vai,
  vaiASezione,
  voci,
} from "./banco"

afterEach(pulisci)

/** Due filtri che l'app non riconosce, il piu' usato in cima: l'ordine e' quello che manda l'API,
 *  e la pagina non lo tocca. E uno dei tuoi, fra cui scegliere. */
const PAGINA = daConfermare({
  to_confirm: 2,
  filters: [filtroIgnoto({ id: 7, name: "H", frames: 120 }), filtroIgnoto({ id: 8, name: "Filter 3", frames: 40 })],
  filter_choices: [{ id: 9, name: "Antlia ALP-T 3nm", passband: "DUO_HAOIII", bands: [{ band: "HA", width_nm: 3 }, { band: "OIII", width_nm: 3 }] }],
})

function aperta(pagina: unknown = PAGINA) {
  rispondi({
    ...STANOTTE,
    "/api/v1/review/apply": {
      stato: 200,
      corpo: { changed: 1, requeued: 120, run_started: true },
    },
    "/api/v1/review": { stato: 200, corpo: pagina },
    "/api/v1/settings": { stato: 200, corpo: impostazioni(true) },
    "/api/health": { stato: 200, corpo: SALUTE },
    "GET /api/v1/gear/ranges": { stato: 200, corpo: { focal_mm: [1, 200000], width_nm: [0.01, 2000] } },
  })
}

/** Da confermare, sulla sezione dei filtri. La navigazione e la ricerca della domanda vivono nel
 *  banco: le fanno tutte le sezioni. */
const vaiAConfermare = () => vaiASezione(/^filtri$/i)
const suH = async () => riga(await vaiAConfermare(), "H")

/** Sceglie una delle due strade: sono esclusive, e si vede solo quella scelta. */
const modo = (dove: HTMLElement, quale: string) => fireEvent.click(scelta(dove, quale))
/** Una risposta qualunque: il filtro proprio, sulla strada da cui si parte. */
const unoDeiMiei = (dove: HTMLElement) => fireEvent.click(scelta(dove, "Antlia ALP-T 3nm"))
const applica = () => screen.getByRole("button", { name: /applica/i })
const applicaSpento = () => expect(applica().getAttribute("aria-disabled")).toBe("true")
const applicaAcceso = () => expect(applica().getAttribute("aria-disabled")).toBeNull()

async function filtriMandati() {
  fireEvent.click(applica())
  let corpo: { filters: unknown[] } | undefined
  await waitFor(() => {
    corpo = scritture().find((s) => s.url.includes("/api/v1/review/apply"))?.corpo as typeof corpo
    expect(corpo).toBeDefined()
  })
  return corpo?.filters
}

describe("Da confermare -- i filtri", () => {
  it("l ordine e quello dell API, e la pagina non lo tocca", async () => {
    // In cima chi chiede una risposta, poi i piu' usati: l'ordine e' una decisione del backend
    // (`review.py` lo dichiara). Se la pagina riordinasse, sarebbero due case per lo stesso fatto.
    aperta()
    const righe = domande(await vaiAConfermare())
    expect(righe.at(0)?.textContent).toMatch(/^H/)
    expect(righe.at(1)?.textContent).toMatch(/^Filter 3/)
    // chiusa e senza risposta, la riga dice fra cosa si sceglie
    expect(righe.at(1)?.querySelector(".al-conf__blocco-9")?.textContent).toBe(
      "Filtro esistente · Nuovo filtro",
    )
  })

  it("le due strade sono pillole, se ne vede una alla volta, e la risposta e' quella della strada scelta", async () => {
    aperta()
    const h = await suH()
    const modi = within(h).getByRole("radiogroup", { name: "Come rispondere per H" })
    expect(modi.className).toBe("al-scelta al-scelta--risposta")
    // con un filtro proprio fra cui scegliere si parte da li'
    expect(voci(modi)).toEqual(["[x] Filtro esistente / uno dei tuoi filtri", "Nuovo filtro / va in Attrezzatura"])
    expect(within(h).queryByLabelText("Nome")).toBeNull()
    // i propri filtri si scelgono fra pillole, sotto
    const miei = within(h).getByRole("radiogroup", { name: "Filtro esistente" })
    expect(voci(miei)).toEqual(["Antlia ALP-T 3nm / H\u03b1 + OIII \u00b7 3 nm"])
    fireEvent.click(scelta(miei, "Antlia ALP-T 3nm"))
    applicaAcceso()
    // un'altra strada non si somma a quella di prima
    modo(h, "Nuovo filtro")
    expect(within(h).queryByRole("radiogroup", { name: "Filtro esistente" })).toBeNull()
    applicaSpento()
    // e la strada di prima, ripresa, ha ancora la sua scelta
    modo(h, "Filtro esistente")
    expect(scelto(scelta(h, "Antlia ALP-T 3nm"))).toBe(true)
    expect(await filtriMandati()).toEqual([{ id: 7, merge_into: 9 }])
  })

  it("senza filtri propri fra cui scegliere si parte da nome e banda", async () => {
    aperta({ ...PAGINA, filter_choices: [] })
    const h = await suH()
    expect(voci(within(h).getByRole("radiogroup", { name: "Come rispondere per H" }))).toEqual([
      "Filtro esistente",
      "[x] Nuovo filtro / va in Attrezzatura",
    ])
    expect(within(h).getByLabelText("Nome")).toBeDefined()
  })

  it("sotto ogni tuo filtro le sue bande e la larghezza, come la tavola (v139, 362)", async () => {
    aperta({
      ...PAGINA,
      filter_choices: [
        ...PAGINA.filter_choices,
        { id: 10, name: "Baader L", passband: "L", bands: [{ band: "L", width_nm: null }] },
        { id: 11, name: "Senza bande", passband: "OSC", bands: [] },
        {
          id: 12,
          name: "Due larghezze",
          passband: "DUO_HAOIII",
          bands: [
            { band: "HA", width_nm: 3 },
            { band: "OIII", width_nm: 5 },
          ],
        },
      ],
    })
    const h = await suH()
    expect(voci(within(h).getByRole("radiogroup", { name: "Filtro esistente" }))).toEqual([
      "Antlia ALP-T 3nm / H\u03b1 + OIII \u00b7 3 nm",
      "Baader L / L",
      "Senza bande",
      "Due larghezze / H\u03b1 3 nm + OIII 5 nm",
    ])
  })

  it("chi scrive nome e banda manda nome e bande, e basta", async () => {
    aperta()
    const h = await suH()
    modo(h, "Nuovo filtro")
    fireEvent.change(within(h).getByLabelText("Nome"), { target: { value: " Il mio Ha " } })
    fireEvent.click(scelta(within(h).getByRole("group", { name: "Bande" }), "H\u03b1"))
    expect(await filtriMandati()).toEqual([{ id: 7, name: "Il mio Ha", bands: [{ band: "HA" }] }])
  })

  it("passando i 700 px e tornando la risposta data e la domanda aperta restano (Issue #61)", async () => {
    // Il telaio cambia forma sotto 700 px: la pagina sotto non deve rinascere, o perde cio'
    // che hai in mano (una finestra stretta e poi riallargata, un tablet girato).
    aperta()
    const h = await suH()
    modo(h, "Nuovo filtro")
    fireEvent.change(within(h).getByLabelText("Nome"), { target: { value: "Il mio Ha" } })
    fireEvent.click(scelta(within(h).getByRole("group", { name: "Bande" }), "Hα"))
    const largo = window.innerWidth
    try {
      for (const lato of [500, largo]) {
        window.innerWidth = lato
        fireEvent(window, new Event("resize"))
      }
    } finally {
      window.innerWidth = largo
    }
    const dopo = riga(await screen.findByRole("region", { name: /^filtri$/i }), "H")
    expect((within(dopo).getByLabelText("Nome") as HTMLInputElement).value).toBe("Il mio Ha")
  })

  it("un filtro nuovo con due bande e una larghezza manda le bande nell'ordine dell'elenco", async () => {
    aperta()
    const h = await suH()
    modo(h, "Nuovo filtro")
    fireEvent.change(within(h).getByLabelText("Nome"), { target: { value: "Duo" } })
    const bande = within(h).getByRole("group", { name: "Bande" })
    expect(voci(bande)).toEqual(["L", "R", "G", "B", "H\u03b1", "H\u03b2", "OIII", "SII"])
    fireEvent.click(scelta(bande, "OIII"))
    fireEvent.click(scelta(bande, "H\u03b1"))
    expect(voci(bande).filter((v) => v.startsWith("[x]"))).toEqual(["[x] H\u03b1", "[x] OIII"])
    // una parte per le larghezze, un campo per banda
    expect(parti(h)).toEqual(["Come rispondere per H", "Larghezza delle bande"])
    expect(within(h).getByLabelText("OIII, in nm")).toBeDefined()
    fireEvent.change(within(h).getByLabelText("H\u03b1, in nm"), { target: { value: "7,5" } })
    expect(await filtriMandati()).toEqual([
      { id: 7, name: "Duo", bands: [{ band: "HA", width_nm: 7.5 }, { band: "OIII" }] },
    ])
  })

  it("un filtro nuovo a meta' non e' una modifica: Applica resta spento, e il piede non lo conta", async () => {
    aperta()
    const h = await suH()
    modo(h, "Nuovo filtro")
    const piede = () => screen.getByRole("region", { name: "Le modifiche da applicare" }).querySelector(".al-conf__riga-18")?.textContent
    fireEvent.change(within(h).getByLabelText("Nome"), { target: { value: "Duo" } })
    // il nome senza bande
    applicaSpento()
    expect(piede()).toBe("0modifiche da applicare")
    const bande = within(h).getByRole("group", { name: "Bande" })
    fireEvent.click(scelta(bande, "SII"))
    applicaAcceso()
    // una larghezza che non e' un numero non parte vuota: la risposta aspetta
    fireEvent.change(within(h).getByLabelText("SII, in nm"), { target: { value: "stretto" } })
    applicaSpento()
    // nor one past its range, and the field says the range
    fireEvent.change(within(h).getByLabelText("SII, in nm"), { target: { value: "3000" } })
    applicaSpento()
    expect(within(h).getByText(/^SII, in nm.*2000/)).toBeDefined()
    fireEvent.change(within(h).getByLabelText("SII, in nm"), { target: { value: "" } })
    applicaAcceso()
    // la banda tolta: di nuovo a meta'
    fireEvent.click(scelta(bande, "SII"))
    applicaSpento()
    // le bande senza nome, a meta' anche loro
    fireEvent.click(scelta(bande, "SII"))
    fireEvent.change(within(h).getByLabelText("Nome"), { target: { value: "  " } })
    applicaSpento()
    expect(piede()).toBe("0modifiche da applicare")
  })

  it("un filtro scritto a mano si rivede com'e' dopo che la sezione si e' chiusa e riaperta", async () => {
    // Una sezione chiusa si smonta: la strada "a mano" si rilegge dalla risposta in mano, o alla
    // riapertura si vedrebbero campi vuoti mentre Applica manda il nome scritto.
    aperta({
      ...PAGINA,
      filters: PAGINA.filters.slice(0, 1),
      typeless: [cartellaSenzaTipo({ key: "D:/Astro/dark", frames: 120 })],
    })
    const h = await suH()
    modo(h, "Nuovo filtro")
    fireEvent.change(within(h).getByLabelText("Nome"), { target: { value: "Il mio Ha" } })
    fireEvent.click(scelta(h, "H\u03b1"))
    fireEvent.change(within(h).getByLabelText("H\u03b1, in nm"), { target: { value: "7" } })
    fireEvent.click(screen.getByRole("button", { name: "Rispondi: D:/Astro/dark" }))
    expect(screen.queryByRole("region", { name: /^filtri$/i })).toBeNull()
    fireEvent.click(screen.getByRole("button", { name: /^Riapri: Filtri/ }))
    const riaperta = riga(screen.getByRole("region", { name: /^filtri$/i }), "H")
    expect(scelto(scelta(riaperta, "Nuovo filtro"))).toBe(true)
    expect(within(riaperta).getByLabelText("Nome")).toHaveProperty("value", "Il mio Ha")
    expect(scelto(scelta(riaperta, "H\u03b1"))).toBe(true)
    expect(within(riaperta).getByLabelText("H\u03b1, in nm")).toHaveProperty("value", "7")
  })

  it("la larghezza in nanometri e facoltativa: si risponde anche senza", async () => {
    // Un anti inquinamento luminoso non ha una larghezza, e pretenderla bloccherebbe la risposta
    // su una cosa che non esiste. Lo schema la lascia nulla apposta.
    aperta()
    const h = await suH()
    modo(h, "Nuovo filtro")
    fireEvent.change(within(h).getByLabelText("Nome"), { target: { value: "L-Pro" } })
    fireEvent.click(scelta(h, "L"))
    expect(await filtriMandati()).toEqual([{ id: 7, name: "L-Pro", bands: [{ band: "L" }] }])
  })

  it("filtro esistente senza dire quale non e' una risposta", async () => {
    aperta()
    const h = await suH()
    modo(h, "Filtro esistente")
    expect(scelto(scelta(h, "Antlia ALP-T 3nm"))).toBe(false)
    applicaSpento()
  })

  it("passare a mano toglie uno dei miei, anche senza scrivere niente", async () => {
    // Le pillole dei miei a quel punto sono nascoste: un'unione rimasta in mano partirebbe senza che si veda.
    aperta()
    const h = await suH()
    modo(h, "Filtro esistente")
    fireEvent.click(scelta(h, "Antlia ALP-T 3nm"))
    modo(h, "Nuovo filtro")
    applicaSpento()
  })

  it("scelto uno dei miei e poi scritto a mano, parte il filtro scritto e non l'unione", async () => {
    // Sono due strade e non si sommano: col nome dentro la stessa risposta dell'unione, il
    // backend unirebbe e il nome scritto sparirebbe senza un messaggio.
    aperta()
    const h = await suH()
    modo(h, "Filtro esistente")
    fireEvent.click(scelta(h, "Antlia ALP-T 3nm"))
    modo(h, "Nuovo filtro")
    fireEvent.change(within(h).getByLabelText("Nome"), { target: { value: "Il mio H" } })
    fireEvent.click(scelta(h, "H\u03b1"))
    expect(await filtriMandati()).toEqual([{ id: 7, name: "Il mio H", bands: [{ band: "HA" }] }])
  })

  it("se Applica fallisce, lo dice", async () => {
    rispondi({
      ...STANOTTE,
      "/api/v1/review/apply": { stato: 500, corpo: { detail: { code: "rotto" } } },
      "/api/v1/review": { stato: 200, corpo: PAGINA },
      "/api/v1/settings": { stato: 200, corpo: impostazioni(true) },
      "/api/health": { stato: 200, corpo: SALUTE },
    })
    const h = await suH()
    unoDeiMiei(h)
    fireEvent.click(applica())
    expect(await screen.findByRole("alert")).toBeDefined()
  })

  it("una sezione senza domande non si vede", async () => {
    // Scelta di Marco: una pagina di undici titoli vuoti sembra rotta, e il giorno che hai
    // finito vuoi vederlo.
    aperta({ ...PAGINA, filters: [], to_confirm: 0 })
    await disegna()
    vai("/da-confermare")
    // il conto, o "niente da confermare" se non resta nessuna sezione
    await waitFor(() => expect(document.querySelector("[data-an=esito], [role=status]")).not.toBeNull())
    expect(screen.queryByRole("region", { name: /^filtri$/i })).toBeNull()
  })

  it("Applica manda solo le risposte, senza seen", async () => {
    // Applica scrive solo le risposte (ADR 0014): il server rifiuta un campo che non conosce.
    aperta()
    const h = await suH()
    unoDeiMiei(h)
    fireEvent.click(applica())
    await waitFor(() => {
      const scritta = scritture().find((s) => s.url.includes("/api/v1/review/apply"))
      expect(scritta?.corpo).toBeDefined()
      expect(scritta?.corpo).not.toHaveProperty("seen")
    })
  })

  it("dopo Applica la pagina si rilegge e l accumulatore si svuota", async () => {
    // L'elenco di prima direbbe cose non piu' vere: la risposta rifa' il lavoro sui frame
    // toccate. E le risposte gia' mandate non restano in mano.
    aperta()
    const h = await suH()
    unoDeiMiei(h)
    fireEvent.click(applica())
    await screen.findByRole("status")
    // la pagina si e' riletta: due chiamate a /review, quella d'apertura e quella dopo
    await waitFor(() =>
      expect(chiamate().filter((u) => /\/api\/v1\/review($|\?)/.test(u)).length).toBeGreaterThan(1),
    )
    // e l'Applica torna spento, perche' non c'e' piu' niente in mano
    applicaSpento()
  })

  it("le risposte si accumulano e partono con un solo Applica", async () => {
    // La scelta di Marco: una sola attesa e un solo ricalcolo, invece di uno per risposta.
    aperta()
    const h = await suH()
    unoDeiMiei(h)
    // Prima di Applica non e' partita nessuna scrittura: le risposte stanno nella pagina.
    expect(scritture().some((s) => s.url.includes("/apply"))).toBe(false)
    fireEvent.click(applica())
    await waitFor(() =>
      expect(chiamate().filter((u) => u.includes("/api/v1/review/apply")).length).toBe(1),
    )
  })

  it("dopo Applica la pagina dice cosa e cambiato", async () => {
    // La ricevuta porta numeri veri (`changed`, `requeued`): un "fatto!" muto lascerebbe
    // l'utente a chiedersi se e' successo qualcosa.
    aperta()
    const h = await suH()
    unoDeiMiei(h)
    fireEvent.click(applica())
    // Si cerca la RICEVUTA, non il numero: "120 frame" e' gia' a schermo nella riga del filtro,
    // quindi cercarlo da solo passava anche togliendo la ricevuta -- provato dal revisore.
    const ricevuta = await screen.findByRole("status")
    expect(ricevuta.textContent).toContain("120")
    expect(ricevuta.textContent).toMatch(/da rielaborare/i)
  })
})
