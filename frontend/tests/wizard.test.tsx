// @vitest-environment jsdom
/**
 * Il primo avvio: le sue domande, e poi si toglie di mezzo.
 *
 * test-tolto: "ogni campo e ogni bottone dei tre passi passa dal suo mattone" -- rinominata: i passi sono quattro
 * test-tolto: "senza il timbro l app mostra le tre domande, non il contatore" -- rinominata: le domande sono quattro
 *
 * Non e' un indirizzo, e' un **cancelletto**: se il timbro non c'e' l'app mostra il primo avvio,
 * altrimenti mostra se stessa. Il perche' e le conseguenze stanno nel contratto
 * (`docs/domini/sito.md`), che e' la loro casa; qui si prova che il codice le rispetti.
 *
 * Ogni prova qui sotto guarda una regola che, rotta, deve far diventare rosso **questo** file.
 * Il banco sta in `banco.tsx`: rifiuta le rotte che non gli sono state dichiarate, quindi
 * "questa chiamata non doveva partire" e' dimostrabile e non solo sperabile.
 */
import { fireEvent, screen, waitFor, within } from "@testing-library/react"
import { afterEach, describe, expect, it } from "vitest"

import { CASA, SALUTE, SENZA_SITI, SPINA, STANOTTE, cambia, chiamate, disegna, fuoriDaiMattoni, impostazioni, nomiDeiPassi, pulisci, quantiControlli, rispondi, scritture, tornaSullaScheda } from "./banco"

afterEach(pulisci)


/** Le rotte che l'app puo' chiedere **dopo** il timbro. Prima non deve chiederle: il primo avvio
 *  non mostra ne' il contatore ne' la salute, e a mani vuote sarebbero richieste che nessuno
 *  legge. */
const DOPO = {
  "/api/v1/review": { stato: 200, corpo: { to_confirm: 7 } },
  "/api/health": { stato: 200, corpo: SALUTE },
  ...CASA,
  ...SPINA,
}

/** Le risposte dell'API con o senza il timbro. Le rotte piu' lunghe stanno davanti: il banco
 *  sceglie la prima che l'indirizzo contiene, e `/api/v1/settings` ingoierebbe il timbro. */
function conTimbro(fatto: boolean, extra: Parameters<typeof rispondi>[0] = {}) {
  rispondi({
    ...STANOTTE,
    ...(fatto ? {} : SENZA_SITI),
    // Il terzo passo chiede sempre queste due: dove stanno i dati (per sapere se le cartelle si
    // scelgono o si scrivono) e quelle gia' registrate, che mostra in elenco.
    "GET /api/v1/folders/path-info": { stato: 200, corpo: { family: "windows", data_root: null } },
    "GET /api/v1/folders": { stato: 200, corpo: { items: [], total: 0 } },
    "/api/v1/settings/wizard-done": { stato: 200, corpo: impostazioni(true) },
    "/api/v1/settings": { stato: 200, corpo: impostazioni(fatto) },
    ...extra,
    ...(fatto ? DOPO : {}),
  })
}

/** Le righe della chiusura: «segno voce=valore». */
function righe(carta: HTMLElement) {
  return [...carta.querySelectorAll("li.al-avvio__centro-7")].map(
    (r) =>
      `${r.querySelector(".al-segno")?.textContent} ${r.querySelector(":scope > span:nth-child(2)")?.textContent}=${r.querySelector(".al-avvio__testo-22")?.textContent}`,
  )
}

/** Porta il primo avvio al passo chiesto (0 = il primo). */
function vaiAlPasso(n: number) {
  for (let i = 0; i < n; i++) fireEvent.click(screen.getByRole("button", { name: /avanti/i }))
}

describe("il primo avvio", () => {
  it("senza il timbro l app mostra le sue domande, non il contatore", async () => {
    conTimbro(false)
    await disegna()
    expect(await screen.findByRole("button", { name: /salta/i })).toBeDefined()
    expect(screen.queryByText(/^da confermare$/)).toBeNull()
  })

  it("col timbro l app mostra se stessa e non richiede niente", async () => {
    conTimbro(true)
    await disegna()
    expect(await within(await screen.findByRole("main")).findByText("Per cominciare")).toBeDefined()
    expect(screen.queryByRole("button", { name: /salta/i })).toBeNull()
    // E soprattutto: il timbro e' stato **letto**. Senza questa riga il test sarebbe verde anche
    // se l'app ignorasse del tutto `wizard_done` -- infatti lo era, prima che il primo avvio
    // esistesse, perche' i due rami mostrano tutti e due il contatore.
    expect(chiamate().some((u) => u.includes("/api/v1/settings"))).toBe(true)
  })

  it("se le impostazioni non rispondono non si tira a indovinare", async () => {
    // Le due scelte sbagliate sono simmetriche: mostrare l'app direbbe "tutto configurato"
    // senza saperlo, mostrare il primo avvio rifarebbe domande gia' risposte. Si dice che non
    // si sa, e basta.
    rispondi({
      ...STANOTTE,
      "/api/v1/settings": { stato: 500, corpo: { detail: { code: "rotto" } } },
      ...DOPO,
    })
    await disegna()
    // tavola v82 `appErr`: l'avviso di pagina dentro il primo avvio, con Riprova
    const avviso = await screen.findByText("AstroLog non risponde, riprova.")
    expect(avviso.closest(".al-avvio__colonna-1")).not.toBeNull()
    expect(screen.getByText(/nessun dato è cambiato/i)).toBeDefined()
    expect(screen.queryByText(/^da confermare$/)).toBeNull()
    expect(screen.queryByRole("button", { name: /salta/i })).toBeNull()
    // Riprova rilegge davvero le impostazioni
    const quante = () => chiamate().filter((u) => u.endsWith("/api/v1/settings")).length
    const prima = quante()
    fireEvent.click(screen.getByRole("button", { name: "Riprova" }))
    await waitFor(() => expect(quante()).toBeGreaterThan(prima))
  })

  it("un errore senza corpo (il 502 di un proxy) dice la stessa frase, non tace", async () => {
    rispondi({ ...STANOTTE, "/api/v1/settings": { stato: 502, corpo: undefined }, ...DOPO })
    await disegna()
    expect(await screen.findByText("AstroLog non risponde, riprova.")).toBeDefined()
  })

  it("una richiesta che non arriva (rete caduta) dice la stessa frase, non l'errore del browser", async () => {
    rispondi({ ...STANOTTE, ...DOPO })
    await disegna()
    expect(await screen.findByText("AstroLog non risponde, riprova.")).toBeDefined()
    expect(document.body.textContent).not.toContain("rotta non prevista")
  })

  it("si salta da OGNI passo, non solo dal primo", async () => {
    conTimbro(false)
    await disegna()
    await screen.findByRole("button", { name: /salta/i })
    for (let passo = 1; passo <= 2; passo++) {
      vaiAlPasso(1)
      expect(screen.queryByRole("button", { name: /salta/i })).not.toBeNull()
    }
  })

  it("saltare TIMBRA: domani l app non rifa le stesse domande", async () => {
    // La meta' che si dimentica. "Si salta sempre" senza il timbro non e' saltare, e' rimandare
    // a ogni avvio: il contratto dice che completare e saltare scrivono **lo stesso** timbro.
    conTimbro(false)
    await disegna()
    fireEvent.click(await screen.findByRole("button", { name: /salta/i }))
    await waitFor(() =>
      expect(chiamate().some((u) => u.includes("/settings/wizard-done"))).toBe(true),
    )
  })

  it("e dopo il timbro il primo avvio si toglie davvero di mezzo", async () => {
    // L'altra meta' della stessa promessa: scrivere il timbro e restare fermi nel wizard
    // sarebbe la stessa prigione, con una riga in piu' nel database.
    conTimbro(false)
    await disegna()
    await screen.findByRole("button", { name: /salta/i })
    cambia({
      "GET /api/v1/folders": { stato: 200, corpo: { items: [], total: 0 } },
      "/api/v1/settings/wizard-done": { stato: 200, corpo: impostazioni(true) },
      "/api/v1/settings": { stato: 200, corpo: impostazioni(true) },
      ...STANOTTE,
      ...DOPO,
    })
    fireEvent.click(screen.getByRole("button", { name: /salta/i }))
    // Prima si aspetta l'app -- la barra c'e' solo dopo il timbro -- e poi si guarda dentro il
    // contenuto: cercando subito, il `main` trovato e' ancora quello del primo avvio.
    await screen.findByRole("navigation")
    expect(await within(screen.getByRole("main")).findByText("Per cominciare")).toBeDefined()
  })

  it("un nome di soli spazi non si salva, e il passo resta saltato", async () => {
    // tavola v82 `esito`: `!!s.nome.trim()`
    conTimbro(false)
    await disegna()
    fireEvent.change(await screen.findByLabelText(/^nome$/i), { target: { value: "   " } })
    vaiAlPasso(1)
    await screen.findByRole("region", { name: "Sito di osservazione" })
    expect(scritture().some((s) => s.url.endsWith("/api/v1/settings"))).toBe(false)
    expect(document.querySelector(".al-avvio__riga-1")?.getAttribute("aria-label")).toBe(
      "Nome utente, saltato",
    )
  })

  it("il primo passo chiede il nome, e quello che scrivo viene salvato", async () => {
    conTimbro(false)
    await disegna()
    fireEvent.change(await screen.findByLabelText(/^nome$/i), {
      target: { value: "Marco" },
    })
    vaiAlPasso(1)
    await waitFor(() => {
      const scritta = scritture().find((s) => s.url.includes("/api/v1/settings"))
      expect(scritta?.corpo).toEqual({ values: { user_name: "Marco" } })
    })
  })

  it("il terzo passo guarda la cartella prima di registrarla, e dice quanti file", async () => {
    conTimbro(false, {
      "/api/v1/folders/probe": {
        stato: 200,
        corpo: { root_path: "D:/Astro", reachable: true, fits_count: 10957, complete: true, inside: null, holds: [] },
      },
      "/api/v1/folders": { stato: 201, corpo: { id: 1, name: null, root_path: "D:/Astro" } },
    })
    await disegna()
    await screen.findByRole("button", { name: /salta/i })
    vaiAlPasso(3)
    fireEvent.change(screen.getByLabelText(/percorso della cartella/i), {
      target: { value: "D:/Astro" },
    })
    fireEvent.click(screen.getByRole("button", { name: /^verifica$/i }))
    // Il numero si vede **prima** di registrare: e' cosi' che si capisce di aver puntato la
    // cartella giusta invece di scoprirlo a scansione finita. `findByText` riduce lo spazio
    // sottile delle migliaia a uno spazio normale.
    expect(await screen.findByText(/10 957 file FITS/)).toBeDefined()
    fireEvent.click(screen.getByRole("button", { name: /aggiungi cartella/i }))
    await waitFor(() => {
      const scritta = scritture().find(
        (s) => s.url.includes("/api/v1/folders") && !s.url.includes("probe"),
      )
      expect(scritta?.corpo).toMatchObject({ root_path: "D:/Astro" })
    })
  })

  it("una conta fermata dal tempo si dice come minimo, non come totale", async () => {
    // Il "non lo so" che il backend produce DAVVERO non e' `fits_count` nullo -- quello arriva
    // solo con la cartella irraggiungibile (`backend/astrolog/api/folders.py`) -- ma
    // `complete: false`: la conta si e' fermata al suo tetto di tempo, quindi il numero e' un
    // **minimo**. Mostrarlo come totale su un archivio lento e' la stessa bugia tranquillizzante
    // dello zero, spostata di un campo.
    conTimbro(false, {
      "/api/v1/folders/probe": {
        stato: 200,
        corpo: { root_path: "D:/Astro", reachable: true, fits_count: 10957, complete: false, inside: null, holds: [] },
      },
    })
    await disegna()
    await screen.findByRole("button", { name: /salta/i })
    vaiAlPasso(3)
    fireEvent.change(screen.getByLabelText(/percorso della cartella/i), {
      target: { value: "D:/Astro" },
    })
    fireEvent.click(screen.getByRole("button", { name: /^verifica$/i }))
    expect(await screen.findByText(/conteggio interrotto a/i)).toBeDefined()
    expect(screen.getByText(/957/)).toBeDefined()
    // la parte non contata puo' essere vuota: "di piu'" non si sa
    expect(screen.getByText(/potrebbero essercene altri/i)).toBeDefined()
  })

  it("una cartella che non si registra non fa timbrare il primo avvio", async () => {
    // Timbrare dopo una scrittura fallita e' la trappola peggiore di tutte: l'utente esce dal
    // primo avvio senza niente di fatto, e non puo' rientrarci -- le Impostazioni non esistono.
    conTimbro(false, {
      "/api/v1/folders/probe": {
        stato: 200,
        corpo: { root_path: "D:/Astro", reachable: true, fits_count: 12, complete: true, inside: null, holds: [] },
      },
      "/api/v1/folders": { stato: 500, corpo: { detail: { code: "rotto" } } },
    })
    await disegna()
    await screen.findByRole("button", { name: /salta/i })
    vaiAlPasso(3)
    fireEvent.change(screen.getByLabelText(/percorso della cartella/i), {
      target: { value: "D:/Astro" },
    })
    fireEvent.click(screen.getByRole("button", { name: /^verifica$/i }))
    fireEvent.click(await screen.findByRole("button", { name: /aggiungi cartella/i }))
    expect(await screen.findByText("Cartella non aggiunta")).toBeDefined()
    expect(chiamate().some((u) => u.includes("/settings/wizard-done"))).toBe(false)
  })

  it("una cartella irraggiungibile non si puo nemmeno aggiungere", async () => {
    // Dirlo e poi offrire lo stesso il tasto per registrarla sarebbe un invito a sbagliare.
    conTimbro(false, {
      "/api/v1/folders/probe": {
        stato: 200,
        corpo: { root_path: "Z:/via", reachable: false, fits_count: null, complete: null, inside: null, holds: [] },
      },
    })
    await disegna()
    await screen.findByRole("button", { name: /salta/i })
    vaiAlPasso(3)
    fireEvent.change(screen.getByLabelText(/percorso della cartella/i), {
      target: { value: "Z:/via" },
    })
    fireEvent.click(screen.getByRole("button", { name: /^verifica$/i }))
    expect(await screen.findByText(/cartella non raggiungibile/i)).toBeDefined()
    expect(screen.queryByRole("button", { name: /aggiungi cartella/i })).toBeNull()
  })

  it("una sonda che non riesce a guardare lo dice", async () => {
    // Raggiungibile davvero: un percorso relativo prende 422 `path_not_absolute`. Senza questa
    // riga il clic su "Guarda" non produrrebbe nulla e sembrerebbe un tasto rotto.
    conTimbro(false, {
      "/api/v1/folders/probe": { stato: 422, corpo: { detail: [{ msg: "path_not_absolute" }] } },
    })
    await disegna()
    await screen.findByRole("button", { name: /salta/i })
    vaiAlPasso(3)
    fireEvent.change(screen.getByLabelText(/percorso della cartella/i), {
      target: { value: "casa" },
    })
    fireEvent.click(screen.getByRole("button", { name: /^verifica$/i }))
    expect(await screen.findByText("Verifica non riuscita.")).toBeDefined()
  })

  it("se le impostazioni non accettano il nome, non si va avanti fingendo", async () => {
    // La rotta si legge e si scrive: deve rispondere BENE in lettura (o il primo avvio non
    // comparirebbe) e MALE in scrittura. Per questo il banco distingue il metodo.
    conTimbro(false, {
      "PATCH /api/v1/settings": { stato: 500, corpo: { detail: { code: "rotto" } } },
    })
    await disegna()
    fireEvent.change(await screen.findByLabelText(/^nome$/i), { target: { value: "Marco" } })
    fireEvent.click(screen.getByRole("button", { name: /avanti/i }))
    // tavola v82 `salvaErr`: un avviso nel passo, e ci si resta
    expect(await screen.findByText("Salvataggio non riuscito")).toBeDefined()
    expect(screen.getByText(/AstroLog non risponde, riprova/)).toBeDefined()
    expect(screen.getByLabelText(/^nome$/i)).toBeDefined()
  })

  it("il binario dice davvero come si chiamano i passi, e quale sono", async () => {
    // La meta' positiva della promessa: che non ci sia una percentuale lo prova gia' un'altra
    // riga, ma se i nomi sparissero o il segno del passo corrente non si spostasse, il binario
    // non direbbe piu' niente e nessuna prova cadrebbe.
    conTimbro(false)
    await disegna()
    await screen.findByRole("button", { name: /salta/i })
    expect(nomiDeiPassi()).toEqual([
      "Nome utente",
      "Sito di osservazione",
      "Tema",
      "Cartelle",
      "Seeing (Meteoblue)",
    ])
    const corrente = () =>
      screen.getAllByRole("listitem").findIndex((li) => li.getAttribute("aria-current") === "step")
    expect(corrente()).toBe(0)
    vaiAlPasso(1)
    expect(corrente()).toBe(1)
  })

  it("una tappa dice a che punto e', e non col solo colore", async () => {
    // Le tre forme del binario sono la promessa di questa veste, e nessuna prova le guardava:
    // il segno e' `aria-hidden`, quindi chi ascolta ha solo la parola -- e chi non distingue i
    // colori ha solo la forma. Se domani sparisse una delle due, la suite resterebbe verde.
    conTimbro(false)
    await disegna()
    await screen.findByRole("button", { name: /salta/i })
    const tappe = () => [...document.querySelectorAll(".al-avvio__riga-1")]
    const etichette = () => tappe().map((t) => t.getAttribute("aria-label"))
    const segni = () => tappe().map((t) => t.querySelector(".al-segno")?.textContent)

    // al primo passo: la prima e' quella di adesso, le altre da fare, e lo dicono a parole
    expect(etichette()).toEqual([
      "Nome utente, passo attuale",
      "Sito di osservazione, da fare",
      "Tema, da fare",
      "Cartelle, da fare",
      "Seeing (Meteoblue), da fare",
    ])
    expect(segni()).toEqual(["1", "2", "3", "4", "5"])

    // Nome scritto e salvato: fatto. Sito lasciato vuoto: saltato, col trattino e non la spunta.
    fireEvent.change(screen.getByLabelText(/^nome$/i), { target: { value: "Marco" } })
    fireEvent.click(screen.getByRole("button", { name: /avanti/i }))
    await waitFor(() => expect(etichette()[0]).toBe("Nome utente, fatto"))
    vaiAlPasso(1)
    expect(etichette().slice(0, 3)).toEqual([
      "Nome utente, fatto",
      "Sito di osservazione, saltato",
      "Tema, passo attuale",
    ])
    // il segno per intero, e la parola visibile sotto il nome
    expect(segni().slice(0, 3)).toEqual(["\u2713", "\u2013", "3"])
    expect(tappe()[1]?.querySelector(".al-testo--nota")?.textContent).toBe("saltato")
    expect(tappe()[0]?.querySelector(".al-testo--nota")?.textContent).toBe("fatto")
    // e quelle che vengono non dicono niente sotto il nome
    expect(tappe()[3]?.querySelector(".al-testo--nota")).toBeNull()
  })

  it("la pagina ha i passi di lato, il passo in una carta col suo nome, e i gesti in fondo", async () => {
    // tavola v82 `Primo avvio`: lato con titolo e passi, la carta del passo, i gesti nel suo piede
    conTimbro(false)
    await disegna()
    await screen.findByRole("button", { name: /salta/i })
    const pagina = screen.getByRole("main")
    expect(pagina.className).toBe("al-avvio__centro-1")
    const lato = pagina.querySelector(":scope > .al-avvio__colonna-2")
    expect(lato?.querySelector("h1.al-titolo-pagina")?.textContent).toBe("Primo avvio")
    expect(lato?.querySelector("h1 + p")?.textContent).toBe("Tutti i passi sono facoltativi.")
    expect(lato?.querySelector(".al-avvio__blocco-2")?.textContent).toMatch(/passo 1 di 5/i)
    expect(lato?.querySelector("ol.al-passi")).not.toBeNull()
    // la carta porta il nome del passo, per chi ascolta e per chi guarda
    const carta = screen.getByRole("region", { name: "Nome utente" })
    expect(carta.className).toBe("al-avvio__colonna-8 al-fondo--carta")
    expect(carta.querySelector("h2.al-avvio__riga-4")?.textContent).toBe("Nome utente")
    // saltare sta per primo, lontano da cio' che manda avanti; il pieno e' l'ultimo
    const gesti = () => [...carta.querySelectorAll(".al-avvio__riga-16 > *")]
    expect(gesti().map((g) => g.textContent)).toEqual(["Salta", "", "Avanti"])
    expect(gesti().at(-1)?.className).toContain("al-bottone--pieno")

    vaiAlPasso(2)
    expect(screen.getByRole("region", { name: "Tema" })).toBeDefined()
    const piede = [...document.querySelectorAll(".al-avvio__riga-16 > *")]
    expect(piede.map((g) => g.textContent)).toEqual(["Salta", "", "Indietro", "Avanti"])
  })

  it("sul telefono i passi sono cerchi col filo e i gesti una barra in fondo", async () => {
    window.history.pushState({}, "", "/?formato=telefono")
    conTimbro(false)
    await disegna()
    await screen.findAllByRole("button", { name: /salta/i })
    // niente nomi di lato: i cerchi, e sotto «Passo 1 di 5 · Nome utente»
    expect(document.querySelector("ol.al-passi")).toBeNull()
    const cerchi = [...document.querySelectorAll("ol.al-avvio__riga-2 > li")]
    expect(cerchi).toHaveLength(5)
    // il filo c'e' in ogni passo, il foglio lo mostra da quello dopo il primo (`data-mostra`)
    expect(cerchi.map((c) => c.querySelector(".al-avvio__riquadro-1")?.getAttribute("data-mostra"))).toEqual(["false", "true", "true", "true", "true"])
    expect(document.querySelector("ol.al-avvio__riga-2 + span")?.textContent).toBe("Passo 1 di 5 · Nome utente")
    // i gesti fuori dalla carta, nella barra fissa
    expect(document.querySelector(".al-avvio__riga-16")).toBeNull()
    const barra = document.querySelector(".al-avvio__riga-18")
    expect(barra?.closest(".al-avvio__colonna-8")).toBeNull()
    expect([...(barra?.children ?? [])].map((g) => g.textContent)).toEqual(["Salta", "", "Avanti"])
  })

  it("il passo Tema mostra la scelta del tema, e la scelta si salva subito", async () => {
    conTimbro(false)
    await disegna()
    await screen.findByRole("button", { name: /salta/i })
    vaiAlPasso(2)
    // passo Sito saltato, nessun sito predefinito: Automatico spento e la nota dice perche' (v82)
    screen.getByText(/Automatico ha bisogno di un sito di osservazione/)
    // tavola v139: il passo Tema non ha testo sotto il titolo
    expect(document.querySelector(".al-avvio__colonna-8 > header > .al-avvio__blocco-3")).toBeNull()
    expect(screen.getByRole("radio", { name: "Automatico" }).getAttribute("aria-disabled")).toBe("true")
    fireEvent.click(screen.getByRole("radio", { name: "Chiaro" }))
    await waitFor(() => {
      const scritta = scritture().find((s) => s.url.endsWith("/api/v1/settings"))
      expect(scritta?.corpo).toEqual({ values: { theme_mode: "chiaro" } })
    })
  })

  it("Indietro riporta al passo di prima", async () => {
    conTimbro(false)
    await disegna()
    await screen.findByRole("button", { name: /salta/i })
    vaiAlPasso(1)
    expect(screen.getByLabelText(/cerca un luogo/i)).toBeDefined()
    fireEvent.click(screen.getByRole("button", { name: /indietro/i }))
    expect(screen.getByLabelText(/^nome$/i)).toBeDefined()
  })

  it("la riga sulle notti sta dove e vera, non su ogni passo", async () => {
    // Visto a schermo collaudando il 14/9/2026: al terzo passo il sito e' appena stato
    // dichiarato, e ripetere li' "senza un luogo le notti non nascono" dice il falso proprio a
    // chi ha appena fatto la cosa giusta. Una frase vale dove e' vera.
    conTimbro(false)
    await disegna()
    await screen.findByRole("button", { name: /salta/i })
    vaiAlPasso(1)
    expect(screen.getByText(/per le notti e l'altezza/i)).toBeDefined()
    vaiAlPasso(1)
    expect(screen.queryByText(/per le notti e l'altezza/i)).toBeNull()
  })

  it("ogni passo dice a che punto sei e perche' l app chiede", async () => {
    // Due cose che il disegno mette in cima e che senza prova si possono togliere senza che
    // niente cada: il conto dei passi (chi entra deve sapere quanto manca) e la riga che spiega
    // **perche'** l'app chiede quella cosa.
    //
    // Si guardano **tutti e quattro** i passi, non i primi due: la riga del terzo era sbagliata e
    // nessuno se n'era accorto, perche' la prova si fermava prima di arrivarci. E si guarda che
    // stia **nell'intestazione della carta**, non solo che sia a schermo da qualche parte:
    // spostata nel corpo, la pagina direbbe la domanda prima della ragione -- che e' il contrario
    // di cio' che il disegno fa -- e una prova sulla sola presenza resterebbe verde.
    conTimbro(false, {
      "/api/v1/settings": {
        stato: 200,
        corpo: { ...impostazioni(false), missing: ["no_active_site", "no_solver"] },
      },
    })
    await disegna()
    await screen.findByRole("button", { name: /salta/i })

    const perche = () =>
      document.querySelector(".al-avvio__colonna-8 > header > .al-avvio__blocco-3")?.textContent ?? ""
    const attesi = [
      /intestare le statistiche/i,
      /per le notti e l'altezza/i,
      /^$/,
      /^anche le sottocartelle\. più di una\.$/i,
      /seeing ora per ora, sette notti/i,
      /ASTAP non installato/i,
    ]
    for (const [i, atteso] of attesi.entries()) {
      expect(screen.getByText(new RegExp(`passo ${i + 1} di 6`, "i"))).toBeDefined()
      expect(perche()).toMatch(atteso)
      if (i < attesi.length - 1) vaiAlPasso(1)
    }
    // all'ultimo passo lo stato di ASTAP sta accanto al titolo, col segno e la parola
    expect(document.querySelector("h2.al-avvio__riga-4 .al-pillola")?.textContent).toBe(
      "! Non trovato",
    )
  })

  it("ogni campo e ogni bottone dei quattro passi passa dal suo mattone", async () => {
    // I mattoni esistono perche' la stessa classe non finisca scritta a mano in dodici file, e la
    // sola macchina che lo impedisce guarda le classi **dei mattoni** (`tools/controlli_veste.py`):
    // un campo o un bottone che i mattoni non li usa affatto non e' una classe fuori casa, e li'
    // non si vede. Qui si guarda l'altra meta': cio' che a schermo e' rimasto grezzo.
    // Si attraversano i quattro passi perche' i campi di questa pagina non esistono tutti insieme --
    // sei dei sette compaiono uno passo per volta, e un conto fatto sul primo torna zero perche'
    // non li vede.
    conTimbro(false)
    await disegna()
    await screen.findByRole("button", { name: /salta/i })
    for (const passo of [0, 1, 2, 3, 4]) {
      // che ci sia qualcosa da guardare si afferma **prima**. Il conto e' sempre almeno due --
      // il piede porta *Salta* e *Avanti* su ogni schermata -- quindi qui la soglia e' piu' alta:
      // ogni passo ha un controllo **suo**, e senza di quello si sta guardando un'altra pagina.
      expect(quantiControlli(), `al passo ${passo}`).toBeGreaterThan(3)
      expect(fuoriDaiMattoni(), `al passo ${passo}`).toEqual([])
      if (passo < 4) vaiAlPasso(1)
    }
  })

  it("mentre l'app si apre lo dice, col segno dell'attesa", async () => {
    conTimbro(false, {
      "/api/v1/settings": { stato: 200, corpo: impostazioni(false), attesa: new Promise(() => {}) },
    })
    await disegna()
    // tavola v82 `appCar`: lo Scheletro con «Leggo le impostazioni…», dentro il primo avvio
    const attesa = screen.getByRole("status")
    expect(attesa.textContent).toContain("Caricamento…")
    expect(attesa.closest(".al-avvio__colonna-1")).not.toBeNull()
    // tavola v139 riga 16: una colonna sola, le carte una sopra l'altra
    expect(attesa.getAttribute("data-griglia")).toBe("colonne-1")
    expect(screen.queryByRole("main")).toBeNull()
  })

  it("dopo Fine una schermata dice cosa e' stato dato, e da li' si apre l'app", async () => {
    // Chi ha sbagliato qualcosa lo vede prima di cominciare. Dice solo cio' che e' vero: qui il
    // nome c'e', il sito e le cartelle no, la chiave nemmeno.
    conTimbro(false, {
      "/api/v1/settings/wizard-done": {
        stato: 200,
        corpo: { ...impostazioni(true), values: { ...impostazioni(true).values, user_name: "Marco" } },
      },
      "/api/v1/sites": { stato: 200, corpo: { items: [], total: 0, limit: 50, offset: 0 } },
    })
    await disegna()
    await screen.findByRole("button", { name: /salta/i })
    fireEvent.change(screen.getByLabelText("Nome"), { target: { value: "Marco" } })
    vaiAlPasso(1)
    await screen.findByRole("region", { name: "Sito di osservazione" })
    vaiAlPasso(3)
    fireEvent.click(screen.getByRole("button", { name: /^fine$/i }))

    const carta = await screen.findByRole("region", { name: "Primo avvio completato" })
    expect(carta.className).toBe("al-avvio__colonna-8 al-fondo--carta")
    expect(within(carta).getByText("Tutto si cambia dalle Impostazioni.")).toBeDefined()
    // tavola v82 `righe`: cinque righe, col segno dato/non dato accanto
    expect(righe(carta)).toEqual([
      "✓ Nome utente=Marco",
      "– Sito di osservazione=Nessun sito",
      "✓ Tema=Scuro · ambra · blu notte",
      "– Cartelle=Nessuna",
      "– Seeing=Senza chiave",
    ])
    // nessuna cartella: nessuna scansione da dire che non e' partita
    expect(within(carta).queryByText(/la scansione non è partita/i)).toBeNull()
    // i passi di lato dicono come sono stati lasciati, e nessuno e' quello di adesso
    expect(
      [...document.querySelectorAll(".al-avvio__riga-1")].map((li) => li.getAttribute("aria-label")),
    ).toEqual([
      "Nome utente, fatto",
      "Sito di osservazione, saltato",
      "Tema, fatto",
      "Cartelle, saltato",
      "Seeing (Meteoblue), saltato",
    ])
    expect(document.querySelector(".al-avvio__blocco-2")).toBeNull()
    // il timbro e' gia' scritto, ma nell'app si entra col suo comando: l'unico, e pieno
    expect(chiamate().some((u) => u.includes("/settings/wizard-done"))).toBe(true)
    expect(screen.queryByRole("button", { name: /salta/i })).toBeNull()
    const quante = () => chiamate().filter((u) => u.endsWith("/api/v1/settings")).length
    const prima = quante()
    const apri = screen.getByRole("button", { name: "Apri AstroLog" })
    expect(apri.className).toContain("al-bottone--pieno")
    fireEvent.click(apri)
    await waitFor(() => expect(quante()).toBeGreaterThan(prima))
  })

  it("la chiusura legge dal database: pagina ricaricata a meta', nome e sito ci sono lo stesso", async () => {
    // Nome e sito salvati prima del ricaricamento: questa pagina non li ha mai visti scrivere.
    conTimbro(false, {
      "/api/v1/settings/wizard-done": {
        stato: 200,
        corpo: { ...impostazioni(true), values: { ...impostazioni(true).values, user_name: "Marco" } },
      },
      "GET /api/v1/sites": STANOTTE["/api/v1/sites"],
    })
    await disegna()
    await screen.findByRole("button", { name: /salta/i })
    vaiAlPasso(4)
    fireEvent.click(screen.getByRole("button", { name: /^fine$/i }))

    const carta = await screen.findByRole("region", { name: "Primo avvio completato" })
    expect(righe(carta).slice(0, 2)).toEqual([
      "✓ Nome utente=Marco",
      "✓ Sito di osservazione=Vicenza · Bortle 5",
    ])
    // i passi di lato dicono lo stesso delle righe: li decide il database, non questa pagina
    const tappe = [...document.querySelectorAll(".al-avvio__riga-1")].map((li) =>
      li.getAttribute("aria-label"),
    )
    expect(tappe.slice(0, 2)).toEqual(["Nome utente, fatto", "Sito di osservazione, fatto"])
  })

  it("cartelle date e scansione non partita: la riga lo segna, e un avviso dice dove si avvia", async () => {
    conTimbro(false, {
      "GET /api/v1/folders": { stato: 200, corpo: { items: [], total: 2 } },
      "POST /api/v1/scan": { stato: 500, corpo: { detail: { code: "rotto" } } },
    })
    await disegna()
    await screen.findByRole("button", { name: /salta/i })
    vaiAlPasso(4)
    fireEvent.click(screen.getByRole("button", { name: /^fine$/i }))
    const carta = await screen.findByRole("region", { name: "Primo avvio completato" })
    expect(righe(carta)[3]).toBe("! Cartelle=2")
    expect(
      within(carta).getByText(
        "La scansione non è partita: si avvia da Scansiona, nel menu dell'ingranaggio.",
      ),
    ).toBeDefined()
  })

  it("la chiusura resta finche' non si preme Apri AstroLog, anche a impostazioni rilette", async () => {
    // Il timbro e' scritto a Fine: tornando sulla scheda le impostazioni si rileggono e dicono
    // "fatto". Senza memoria in App il primo avvio si smonta e la chiusura sparisce da sola.
    conTimbro(false)
    await disegna()
    await screen.findByRole("button", { name: /salta/i })
    vaiAlPasso(4)
    fireEvent.click(screen.getByRole("button", { name: /^fine$/i }))
    await screen.findByRole("region", { name: "Primo avvio completato" })

    cambia({
      ...STANOTTE,
      "GET /api/v1/folders": { stato: 200, corpo: { items: [], total: 0 } },
      "/api/v1/settings": { stato: 200, corpo: impostazioni(true) },
      ...DOPO,
    })
    const quante = () => chiamate().filter((u) => u.endsWith("/api/v1/settings")).length
    const prima = quante()
    tornaSullaScheda()
    await waitFor(() => expect(quante()).toBeGreaterThan(prima))
    // la risposta nuova deve arrivare ed essere disegnata, prima di guardare
    await new Promise((r) => setTimeout(r, 50))
    expect(screen.getByRole("region", { name: "Primo avvio completato" })).toBeDefined()
    expect(screen.queryByRole("navigation")).toBeNull()

    fireEvent.click(screen.getByRole("button", { name: "Apri AstroLog" }))
    await screen.findByRole("navigation")
    expect(screen.queryByText("Primo avvio completato")).toBeNull()
  })

  it("una rilettura delle impostazioni che fallisce non toglie la chiusura da sotto gli occhi", async () => {
    // Tornando sulla scheda col backend che non risponde, l'errore prendeva il posto della pagina
    // e la chiusura andava persa: cio' che si sapeva gia' resta a schermo.
    conTimbro(false)
    await disegna()
    await screen.findByRole("button", { name: /salta/i })
    vaiAlPasso(4)
    fireEvent.click(screen.getByRole("button", { name: /^fine$/i }))
    await screen.findByRole("region", { name: "Primo avvio completato" })

    cambia({ ...STANOTTE, "/api/v1/settings": { stato: 500, corpo: {} }, ...DOPO })
    const quante = () => chiamate().filter((u) => u.endsWith("/api/v1/settings")).length
    const prima = quante()
    tornaSullaScheda()
    await waitFor(() => expect(quante()).toBeGreaterThan(prima))
    await new Promise((r) => setTimeout(r, 50))
    expect(screen.getByRole("region", { name: "Primo avvio completato" })).toBeDefined()
  })

  it("cio' che non si e' saputo la chiusura lo tace: non dice Nessuna a chi le cartelle le ha", async () => {
    // Le due letture della chiusura falliscono: "Nessun sito" e "Nessuna" sarebbero un fatto
    // falso per chi sito e cartelle li ha dati.
    conTimbro(false)
    await disegna()
    await screen.findByRole("button", { name: /salta/i })
    vaiAlPasso(4)
    cambia({
      "GET /api/v1/folders": { stato: 500, corpo: { detail: { code: "rotto" } } },
      "/api/v1/sites": { stato: 500, corpo: { detail: { code: "rotto" } } },
      "/api/v1/settings/wizard-done": { stato: 200, corpo: impostazioni(true) },
      "/api/v1/settings": { stato: 200, corpo: impostazioni(false) },
    })
    fireEvent.click(screen.getByRole("button", { name: /^fine$/i }))

    const carta = await screen.findByRole("region", { name: "Primo avvio completato" })
    const nomi = [...carta.querySelectorAll("li.al-avvio__centro-7 > span:nth-child(2)")].map((v) => v.textContent)
    expect(nomi).toEqual(["Nome utente", "Tema", "Seeing"])
  })

  it("chi salta entra subito: nessuna schermata di chiusura", async () => {
    conTimbro(false)
    await disegna()
    fireEvent.click(await screen.findByRole("button", { name: /salta/i }))
    await waitFor(() => expect(chiamate().some((u) => u.includes("/settings/wizard-done"))).toBe(true))
    expect(screen.queryByText("Primo avvio completato")).toBeNull()
  })

  it("si completa, e completare timbra come saltare", async () => {
    conTimbro(false)
    await disegna()
    await screen.findByRole("button", { name: /salta/i })
    vaiAlPasso(4)
    // All'ultimo passo "Avanti" non ha piu' senso: al suo posto c'e' la fine.
    expect(screen.queryByRole("button", { name: /avanti/i })).toBeNull()
    fireEvent.click(screen.getByRole("button", { name: /^fine$/i }))
    await waitFor(() =>
      expect(chiamate().some((u) => u.includes("/settings/wizard-done"))).toBe(true),
    )
  })
})
