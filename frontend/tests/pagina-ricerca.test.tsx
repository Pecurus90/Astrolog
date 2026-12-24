// @vitest-environment jsdom
/**
 * La **Ricerca**, scheda Stanotte (tavola `Ricerca` del 24/12, contratto `ricerca.md`): i minimi
 * proposti, le serie alla loro ora, la stella cercata per nome, la posa della notte, l'elenco da
 * scaricare, l'avviso dell'altro piano. Le frasi si provano una per una in fondo.
 */
import { fireEvent, screen, waitFor } from "@testing-library/react"
import { afterEach, describe, expect, it } from "vitest"

import type { Minimo, PianoRicerca, Serie, StellaTrovata } from "../src/api/ricerca"
import {
  motivoDellEscluso,
  rigaDellaSerie,
  rispostaDellaStella,
  siAggiunge,
} from "../src/RicercaDati"
import { type Voce, adesso, cambia, disegna, pulisci, scritture, vai, violazioni } from "./banco"
import { PIANO, piano, rispondiPiano } from "./piano-banco"

afterEach(pulisci)

const PAGINA = "/api/v1/research/tonight"
const CERCA = "GET /api/v1/research/binaries/search"
const ELENCO = "/api/v1/research/binaries"

const SERIE: Serie = {
  id: "minimo.3.100",
  star_id: 3,
  cycle: 100,
  name: "U Cep",
  minimum: "2026-12-21T22:51:00+01:00",
  error_min: 4.2,
  start: "2026-12-21T21:05:00+01:00",
  end: "2026-12-22T00:35:00+01:00",
  altitude: [
    { at: "2026-12-21T21:05:00+01:00", deg: 58.3 },
    { at: "2026-12-22T00:35:00+01:00", deg: 43.6 },
  ],
  filter: "V",
  exposure_s: 45,
  exposure_from: "frames",
  frames: 256,
  flip: null,
}

const MINIMO: Minimo = {
  star_id: 3,
  cycle: 100,
  name: "U Cep",
  minimum: SERIE.minimum,
  mag_max: 6.8,
  mag_min: 9.4,
  last_year: 2013,
  planned: true,
  clash: null,
}
const LIBERO: Minimo = { ...MINIMO, star_id: 5, name: "Z Dra", planned: false }
const COPERTO: Minimo = {
  ...LIBERO,
  star_id: 4,
  name: "RW Tau",
  clash: { name: "U Cep", overlap: true },
}

const RICERCA: PianoRicerca = {
  ...PIANO,
  gap: null,
  to_confirm: [],
  blocks: [SERIE],
  proposals: [MINIMO, COPERTO, LIBERO],
  dropped: 0,
  moving_gap: null,
  moving_blocks: [],
  moving: [],
  moving_dropped: 0,
}

const LETTO = {
  status: "ok",
  attempted_at: "2026-12-01T10:00:00Z",
  succeeded_at: "2026-12-01T10:00:00Z",
  next_at: null,
  stars: 2591,
  source: "x",
}

const NESSUNA: StellaTrovata = {
  name: "TV Cas",
  done: null,
  tonight: null,
  miss: null,
  minimum: null,
  next: null,
}

async function apri(
  campi: Partial<PianoRicerca> = {},
  porte: Record<string, Voce> = {},
  indirizzo = "/ricerca",
) {
  window.history.pushState({}, "", indirizzo)
  rispondiPiano(PIANO, {
    [`POST ${PAGINA}`]: { stato: 200, corpo: { ...RICERCA, ...campi } },
    [ELENCO]: { stato: 200, corpo: LETTO },
    ...porte,
  })
  return disegna()
}

const chieste = () =>
  scritture()
    .filter((s) => s.url.endsWith(PAGINA))
    .map((s) => s.corpo as Record<string, unknown>)

function cerca(nome: string) {
  const campo = screen.getByRole("textbox", { name: "Aggiungi oggetto" })
  fireEvent.change(campo, { target: { value: nome } })
  fireEvent.submit(campo)
}

describe("la Ricerca, Stanotte", () => {
  it("si apre sul piano: proposte, serie alla sua ora, posa, ore pianificate, elenco", async () => {
    const { container } = await apri()
    expect(await screen.findByText("Cosa si fa stanotte · 3")).toBeDefined()
    expect(screen.getAllByText("mag 6,8–9,4 · ultimo minimo misurato nel 2013")).toHaveLength(3)
    expect(screen.getAllByText("minimo 22:51 · binaria a eclisse")).toHaveLength(3)
    expect(screen.getByText("✓ nel piano")).toBeDefined()
    expect(screen.getByText("Si sovrappone a U Cep: escluso.")).toBeDefined()
    // solo chi e' libero si aggiunge
    expect(screen.getAllByRole("button", { name: /^Aggiungi .* al piano$/ })).toHaveLength(1)

    const blocco = screen.getByRole("button", {
      name: "U Cep, minimo 22:51, dalle 21:05 alle 00:35",
    })
    expect(blocco.getAttribute("aria-pressed")).toBe("true")
    expect(blocco.querySelector("use")?.getAttribute("href")).toBe("#ico-lucchetto")
    expect(
      screen.getByText("minimo 22:51 ± 4 min · blocco 21:05–00:35, ora fissa · altezza 58°–44°"),
    ).toBeDefined()
    expect(screen.getByText("256 frame in V, senza dither")).toBeDefined()
    expect(screen.getByText(/^Posa dai tuoi frame in V/)).toBeDefined()
    expect(screen.getByText("pianificate su 9 h di buio")).toBeDefined()
    expect(
      await screen.findByText("Elenco dell'1 dicembre · Osservatorio di Cracovia, GCVS"),
    ).toBeDefined()
    // la Luna non ferma la fotometria: niente strisce banda larga e stretta
    expect(container.querySelector(".al-piano__strato-7")).toBeNull()
    // ne' tratteggio: una linea sola, come in legenda
    const luna = [...container.querySelectorAll(".al-piano__grafico-1 path")]
    expect(luna.map((p) => p.getAttribute("stroke-dasharray"))).toEqual([null])
    // 58,3 e 43,6 gradi al 70%: la curva resta sotto il nome e l'ora
    expect(blocco.querySelector(".al-curva")?.getAttribute("d")).toBe("M0.0 59.2L100.0 69.5")
    expect(chieste()[0]).toMatchObject({
      action: "open",
      setup_id: null,
      site_id: null,
      night_id: null,
    })
    expect(await violazioni(container)).toEqual([])
  })

  it("Aggiungi, Completa, Rifai e Togli chiedono il loro gesto; Canc toglie, le frecce niente", async () => {
    await apri()
    fireEvent.click(await screen.findByRole("button", { name: "Aggiungi Z Dra al piano" }))
    fireEvent.click(screen.getByText("Completa il piano"))
    await waitFor(() => expect(chieste()).toHaveLength(3))
    fireEvent.click(await screen.findByText("Rifai il piano"))
    fireEvent.click(screen.getByText("Togli dal piano"))
    const blocco = screen.getByRole("button", { name: /^U Cep, minimo/ })
    fireEvent.keyDown(blocco, { key: "ArrowRight" })
    fireEvent.keyDown(blocco, { key: "Delete" })
    await waitFor(() => expect(chieste()).toHaveLength(6))
    expect(chieste()[1]).toMatchObject({ action: "add", star_id: 5, cycle: 100 })
    expect(chieste()[2]).toMatchObject({ action: "complete" })
    expect(chieste().slice(4)).toMatchObject([
      { action: "remove", block_id: SERIE.id },
      { action: "remove", block_id: SERIE.id },
    ])
  })

  it("si vedono dieci proposte alla volta", async () => {
    const tante = Array.from({ length: 23 }, (_, i) => ({ ...LIBERO, star_id: i, name: `S${i}` }))
    await apri({ proposals: tante })
    const righe = () => screen.getAllByRole("button", { name: /^Aggiungi S\d+ al piano$/ }).length
    await screen.findByText("Cosa si fa stanotte · 23")
    expect(righe()).toBe(10)
    fireEvent.click(screen.getByRole("button", { name: "Carica altre" }))
    expect(righe()).toBe(20)
    fireEvent.click(screen.getByRole("button", { name: "Carica altre" }))
    expect(righe()).toBe(23)
    expect(screen.queryByRole("button", { name: "Carica altre" })).toBeNull()
  })

  it("la posa scritta vale per la notte; vuota torna quella calcolata; uguale non chiede", async () => {
    await apri()
    const campo = () => screen.findByRole("textbox", { name: "Posa di U Cep, secondi" })
    for (const [scritto, attesa] of [
      ["30", 30],
      ["12,5", 12.5],
      ["", null],
    ] as const) {
      const prima = chieste().length
      fireEvent.change(await campo(), { target: { value: scritto } })
      fireEvent.blur(await campo())
      await waitFor(() => expect(chieste()).toHaveLength(prima + 1))
      expect(chieste().at(-1)).toMatchObject({
        action: "exposure",
        block_id: SERIE.id,
        exposure_s: attesa,
      })
    }
    const prima = chieste().length
    for (const scritto of ["45", "boh"]) {
      fireEvent.change(await campo(), { target: { value: scritto } })
      fireEvent.blur(await campo())
    }
    expect(((await campo()) as HTMLInputElement).value).toBe("45")
    expect(chieste()).toHaveLength(prima)
  })

  it("una posa fuori misura dice i limiti, e il piano resta", async () => {
    await apri()
    const campo = await screen.findByRole("textbox", { name: "Posa di U Cep, secondi" })
    cambia({
      ...adesso(),
      [`POST ${PAGINA}`]: { stato: 422, corpo: { detail: { code: "bad_exposure" } } },
    })
    fireEvent.change(campo, { target: { value: "9999" } })
    fireEvent.blur(campo)
    expect(await screen.findByText("La posa va da 1 secondo a 30 minuti.")).toBeDefined()
    expect(screen.getByRole("button", { name: /^U Cep, minimo/ })).toBeDefined()
  })

  it("stazione, setup e notte stanno nell'indirizzo e cambiano il piano chiesto", async () => {
    await apri(
      {
        setups: [...RICERCA.setups, { setup_id: 8, name: "RedCat 51", sub_line: "", blocks: null }],
      },
      {},
      "/ricerca?sito=1&setup=7&notte=2026-12-22",
    )
    const setup = await screen.findByRole("combobox", { name: "Setup" })
    expect(chieste()[0]).toMatchObject({ setup_id: 7, site_id: 1, night_id: "2026-12-22" })
    fireEvent.change(setup, { target: { value: "8" } })
    fireEvent.click(screen.getByRole("tab", { name: /22 dic/ }))
    await waitFor(() =>
      expect(chieste().at(-1)).toMatchObject({ setup_id: 8, night_id: "2026-12-22" }),
    )
    expect(new URLSearchParams(window.location.search).get("setup")).toBe("8")
    expect(await screen.findByRole("combobox", { name: "Stazione" })).toBeDefined()
  })
})

describe("un indirizzo superato", () => {
  // The first ask is refused, the ones after it answered.
  async function rifiutaPoi(
    porta: string,
    stato: number,
    code: string,
    dopo: unknown,
    dove: string,
  ) {
    let via = () => {}
    const attesa = new Promise<void>((r) => {
      via = r
    })
    await apri({}, { [porta]: { stato, corpo: { detail: { code } }, attesa } }, dove)
    await waitFor(() => expect(scritture().length).toBeGreaterThan(0))
    cambia({ ...adesso(), [porta]: { stato: 200, corpo: dopo } })
    via()
  }

  it.each([
    ["notte_passata", 422, "?setup=7&sito=1", { night_id: null, site_id: 1 }],
    ["notte_non_valida", 422, "?setup=7&sito=1", { night_id: null, site_id: 1 }],
    ["site_not_found", 404, "?setup=7&notte=2026-12-20", { night_id: "2026-12-20", site_id: null }],
  ])("%s: la pagina riparte senza quel pezzo, il resto resta", async (code, stato, resto, q) => {
    const dove = "/ricerca?setup=7&sito=1&notte=2026-12-20"
    await rifiutaPoi(`POST ${PAGINA}`, stato, code, RICERCA, dove)
    expect(await screen.findByText("Cosa si fa stanotte · 3")).toBeDefined()
    expect(chieste()).toHaveLength(2)
    expect(chieste()[1]).toMatchObject({ setup_id: 7, ...q })
    expect(window.location.search).toBe(resto)
  })

  it("anche il Piano della notte torna a stanotte", async () => {
    const dove = "/piano-della-notte?setup=7&notte=2026-12-20"
    await rifiutaPoi("POST /api/v1/stanotte/piano/pagina", 422, "notte_passata", PIANO, dove)
    expect(await screen.findByText("Cosa si fa stanotte · 2")).toBeDefined()
    const foto = scritture().filter((s) => s.url.endsWith("/stanotte/piano/pagina"))
    expect(foto.at(-1)?.corpo).toMatchObject({ setup_id: 7, night_id: null })
  })
})

describe("la Ricerca, cosa manca", () => {
  it("senza l'elenco si scarica col pulsante, e il piano si rilegge", async () => {
    await apri(
      { gap: "no_list", blocks: [], proposals: [] },
      { [`POST ${ELENCO}/refresh`]: { stato: 200, corpo: LETTO } },
    )
    const scarica = await screen.findByRole("button", { name: "Scarica l’elenco" })
    expect(screen.queryByText(/Cosa si fa stanotte/)).toBeNull()
    cambia({ ...adesso(), [`POST ${PAGINA}`]: { stato: 200, corpo: RICERCA } })
    fireEvent.click(scarica)
    expect(await screen.findByText("Cosa si fa stanotte · 3")).toBeDefined()
  })

  it.each([
    ["unreachable", /il servizio non risponde/],
    ["limited", /troppe richieste/],
    ["refused", /ha rifiutato/],
    ["bad_answer", /non è quella attesa/],
  ])(
    "uno scarico fallito (%s) dice come e' andata, col pulsante ancora li'",
    async (status, dice) => {
      await apri(
        { gap: "no_list", blocks: [], proposals: [] },
        { [`POST ${ELENCO}/refresh`]: { stato: 200, corpo: { ...LETTO, status } } },
      )
      fireEvent.click(await screen.findByRole("button", { name: "Scarica l’elenco" }))
      expect(await screen.findByText(dice)).toBeDefined()
      expect(screen.getByRole("button", { name: "Scarica l’elenco" })).toBeDefined()
    },
  )

  it("senza un filtro lo dice; se un posto della ruota aspetta, manda a rispondere", async () => {
    await apri({
      gap: "waiting",
      to_confirm: [{ position: 3, name: "V" }],
      blocks: [],
      proposals: [],
    })
    expect(await screen.findByText("Da confermare nella ruota: posto 3 (V).")).toBeDefined()
    expect(screen.getByText(/aspetta la tua conferma: rispondi/)).toBeDefined()
    pulisci()
    await apri({ gap: "no_filter", blocks: [], proposals: [] })
    expect(await screen.findByText(/I minimi si riprendono in V/)).toBeDefined()
    expect(screen.getByRole("link", { name: "Apri Attrezzatura" }).getAttribute("href")).toBe(
      "/attrezzatura",
    )
  })

  it("senza setup, senza sito, e se AstroLog non risponde", async () => {
    await apri({ setup_id: null, setups: [], blocks: [], proposals: [] })
    expect(await screen.findByText("Nessun setup in Attrezzatura")).toBeDefined()
    pulisci()
    await apri(
      {},
      { [`POST ${PAGINA}`]: { stato: 422, corpo: { detail: { code: "no_active_site" } } } },
    )
    expect(await screen.findByText(/^Serve un sito/)).toBeDefined()
    pulisci()
    await apri({}, { [`POST ${PAGINA}`]: { stato: 500, corpo: {} } })
    expect(await screen.findByText("Il piano non si carica")).toBeDefined()
  })

  it("una notte senza minimi e un piano che ne ha persi lo dicono", async () => {
    await apri({ blocks: [], proposals: [], dropped: 2 })
    expect(
      await screen.findByText("Tolti dal piano 2 minimi che non si riprendono più per intero."),
    ).toBeDefined()
    expect(screen.getAllByText("Stanotte nessun minimo si riprende per intero.")).toHaveLength(2)
  })
})

describe("i due piani della stessa notte", () => {
  it("ognuna delle due pagine dice dell'altro piano e ci porta, stesso setup e stessa notte", async () => {
    await apri({ other_site_id: 4 })
    const apriDeep = await screen.findByRole("link", { name: "Apri il Deep sky" })
    expect(apriDeep.getAttribute("href")).toBe("/piano-della-notte?setup=7&notte=2026-12-21")
    cambia({
      ...adesso(),
      "POST /api/v1/stanotte/piano/pagina": { stato: 200, corpo: piano({ other_site_id: 4 }) },
    })
    vai("/piano-della-notte?setup=7&notte=2026-12-21")
    const apriRicerca = await screen.findByRole("link", { name: "Apri la Ricerca" })
    expect(apriRicerca.getAttribute("href")).toBe("/ricerca?sito=4&setup=7&notte=2026-12-21")
    const foto = scritture().filter((s) => s.url.endsWith("/stanotte/piano/pagina"))
    expect(foto[0]?.corpo).toMatchObject({ setup_id: 7, night_id: "2026-12-21" })
  })

  it("con un piano solo nessuna delle due lo dice", async () => {
    await apri()
    await screen.findByText("Cosa si fa stanotte · 3")
    expect(screen.queryByText(/il telescopio è uno/)).toBeNull()
  })
})

describe("Aggiungi oggetto", () => {
  it("una stella col minimo libero entra subito nel piano, e lo dice finche' c'e'", async () => {
    await apri(
      {},
      { [CERCA]: { stato: 200, corpo: { ...NESSUNA, name: "Z Dra", tonight: LIBERO } } },
    )
    await screen.findByText("Cosa si fa stanotte · 3")
    const zDra: Serie = { ...SERIE, id: "minimo.5.100", star_id: 5, name: "Z Dra" }
    const risponde = (blocks: Serie[]) =>
      cambia({ ...adesso(), [`POST ${PAGINA}`]: { stato: 200, corpo: { ...RICERCA, blocks } } })
    risponde([zDra])
    cerca(" z dra ")
    expect((await screen.findByRole("status")).textContent).toBe(
      "✓Z Dra è nel piano, minimo alle 22:51.",
    )
    await waitFor(() =>
      expect(chieste().at(-1)).toMatchObject({ action: "add", star_id: 5, cycle: 100 }),
    )
    risponde([SERIE])
    fireEvent.click(screen.getByText("Togli dal piano"))
    await waitFor(() => expect(screen.queryByText(/Z Dra è nel piano/)).toBeNull())
  })

  it("una gia' fatta aspetta un secondo clic", async () => {
    await apri(
      {},
      {
        [CERCA]: {
          stato: 200,
          corpo: { ...NESSUNA, name: "Z Dra", done: "2026-12-18", tonight: LIBERO },
        },
      },
    )
    await screen.findByText("Cosa si fa stanotte · 3")
    cerca("Z Dra")
    expect((await screen.findByRole("status")).textContent).toBe(
      "?Z Dra è già fatta, il 18 dicembre 2026: si può rifare. Il minimo di Z Dra è alle 22:51.",
    )
    expect(chieste()).toHaveLength(1)
    // first in the page: the form's button, above the proposals' own
    const rifai = screen.getAllByRole("button", { name: "Aggiungi Z Dra al piano" })
    fireEvent.click(rifai[0] as HTMLElement)
    await waitFor(() => expect(chieste().at(-1)).toMatchObject({ action: "add", star_id: 5 }))
  })

  it("una che stanotte non c'e' dice perche' e non chiede niente; un errore lo dice", async () => {
    await apri(
      {},
      {
        [CERCA]: {
          stato: 200,
          corpo: { ...NESSUNA, miss: "no_minimum", next: "2026-12-27T20:31:00+01:00" },
        },
      },
    )
    await screen.findByText("Cosa si fa stanotte · 3")
    cerca("")
    cerca("TV Cas")
    expect((await screen.findByRole("status")).textContent).toBe(
      "?TV Cas non ha un minimo questa notte. Il prossimo che si riprende intero è il 27 dicembre alle 20:31.",
    )
    expect(chieste()).toHaveLength(1)
    cambia({ ...adesso(), [CERCA]: { stato: 500, corpo: {} } })
    cerca("TV Cas")
    expect(await screen.findByText("Il piano non ha risposto: riprova.")).toBeDefined()
  })
})

describe("le frasi della Ricerca", () => {
  const con = (campi: Partial<StellaTrovata>) =>
    rispostaDellaStella("tv cas", { ...NESSUNA, ...campi })

  it.each([
    ["day", "Il minimo di TV Cas alle 19:05 non cade tutto nel buio."],
    ["low", "Il minimo di TV Cas alle 19:05 è troppo basso, o dietro gli ostacoli del sito."],
    ["base", "Il minimo di TV Cas alle 19:05 non ha mezz’ora di base prima e dopo l’eclisse."],
    ["flip", "Il flip al meridiano cade nel minimo di TV Cas delle 19:05."],
    ["exposure", "TV Cas è troppo luminosa o troppo debole per questo setup."],
  ] as const)("perche' non c'e' stanotte: %s", (miss, frase) => {
    const senza = " Nei prossimi dodici mesi nessun suo minimo si riprende intero da qui."
    expect(con({ miss, minimum: "2026-12-21T19:05:00+01:00" })).toBe(frase + senza)
  })

  it("un nome che non e' nell'elenco, e un minimo coperto", () => {
    expect(con({ name: null })).toBe("«tv cas» non è nell’elenco delle binarie a eclisse.")
    const next = "2027-01-31T23:27:00+01:00"
    expect(con({ tonight: COPERTO, next })).toBe(
      "Il minimo delle 22:51 si sovrappone a U Cep. Il prossimo che si riprende intero è il 31 gennaio alle 23:27.",
    )
    const stretto = { ...COPERTO, clash: { name: "U Cep", overlap: false } }
    expect(con({ tonight: stretto, next })).toMatch(
      /^Fra il minimo delle 22:51 e U Cep manca il tempo del cambio\./,
    )
    expect(motivoDellEscluso(stretto)).toBe("Manca il tempo del cambio con U Cep: escluso.")
    expect([COPERTO, LIBERO, MINIMO].map((tonight) => siAggiunge({ ...NESSUNA, tonight }))).toEqual(
      [false, true, false],
    )
  })

  it("l'errore della previsione non e' mai zero", () => {
    expect(rigaDellaSerie({ ...SERIE, error_min: 0.1 })).toMatch(/± 1 min/)
  })
})
