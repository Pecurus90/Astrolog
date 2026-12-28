// @vitest-environment jsdom
/**
 * La pagina **Planner > Cielo profondo** (tavola v84 Planner 41-98, 301-312, 860-890): i modi, la
 * ricerca coi nomi e Sesame, le tre liste coi loro numeri, i Criteri che vanno alla domanda, gli
 * avvisi del cielo e il telefono. Niente si conta qui: le righe arrivano fatte da `/planner/*`.
 */
import { act, fireEvent, screen, waitFor, within } from "@testing-library/react"
import { afterEach, describe, expect, it } from "vitest"

import type { ListRow } from "../src/api/planner"
import { chiamate, cambia, adesso, pulisci, scritture } from "./banco"
import {
  M31,
  apriPlanner,
  domandeDelleListe,
  lista,
  rigaDellaLista,
  rotte,
} from "./planner-pagina-banco"
import { riga as rigaDelProgetto } from "./progetti-banco"

afterEach(pulisci)

const testo = () => document.body.textContent ?? ""
const cerca = () => screen.findByRole("textbox", { name: "Trova un oggetto" })
const parametro = (k: string) => new URLSearchParams(window.location.search).get(k)

/** Opens a ready list from the search's shortcuts, as the desktop does. */
async function apriLista(nome: RegExp) {
  fireEvent.focus(await cerca())
  fireEvent.click(await screen.findByRole("radio", { name: nome }))
  return screen.findByRole("button", { name: "Riduci la lista" })
}

/** The rows of the open list (RigaElenco), not the search's options. */
const righe = () => [
  ...document.querySelectorAll<HTMLElement>("a.al-riga-elenco:not([role=option])"),
]

/** The Criteri button beside the search field (Filtri `bottone`). */
const bottoneCriteri = () => screen.findByRole("link", { name: /^Criteri/ })

describe("la pagina e i modi", () => {
  it("cielo profondo acceso, gli altri due spenti; la carta porta il nome del sito", async () => {
    await apriPlanner()
    const modi = await screen.findByRole("radiogroup", { name: "Cosa pianifichi" })
    const voci = within(modi).getAllByRole("radio")
    expect(
      voci.map((v) => [
        v.textContent,
        v.getAttribute("aria-checked"),
        v.getAttribute("aria-disabled"),
      ]),
    ).toEqual([
      ["Cielo profondo", "true", null],
      ["Sistema solare", "false", "true"],
      ["Eventi", "false", "true"],
    ])
    expect(screen.getByRole("region", { name: "Carta del cielo da Cima Ekar" })).toBeDefined()
    expect(modi.className).toBe(
      "al-scelta al-scelta--segmentato al-scelta--sottili al-scelta__blocco-1",
    )
  })

  it("la pagina e' sul foglio nuovo, la lista nella sua colonna", async () => {
    await apriPlanner()
    const pagina = (await screen.findByRole("radiogroup", { name: "Cosa pianifichi" })).closest(
      "[data-pagina=planner]",
    )
    expect(pagina?.closest(".foglio-nuovo")).not.toBeNull()
    // [T] v119: the list is open on the desktop without asking
    expect(await screen.findByRole("button", { name: "Riduci la lista" })).toBeDefined()
    fireEvent.click(screen.getByRole("button", { name: "Riduci la lista" }))
    const barra = await screen.findByRole("link", { name: /^Migliori di stanotte/ })
    expect(screen.queryByRole("button", { name: "Riduci la lista" })).toBeNull()
    fireEvent.click(barra)
    expect(await screen.findByRole("button", { name: "Riduci la lista" })).toBeDefined()
  })

  it("mentre legge il cielo lo dice al centro della carta", async () => {
    let lascia: (v?: unknown) => void = () => {}
    const attesa = new Promise((r) => (lascia = r))
    await apriPlanner("/planner?formato=desktop", {
      "/api/v1/planner/list?which=best": { stato: 200, corpo: lista([M31]), attesa },
    })
    expect(await screen.findByText("Caricamento…")).toBeDefined()
    await act(async () => {
      lascia()
      await attesa
    })
    await waitFor(() => expect(screen.queryByText("Caricamento…")).toBeNull())
  })
})

describe("le liste", () => {
  it("le scorciatoie della ricerca vuota coi totali; Migliori di stanotte con le sue righe", async () => {
    await apriPlanner()
    fireEvent.focus(await cerca())
    expect((await cerca()).getAttribute("placeholder")).toBe("Trova: M 31, NGC 7000…")
    // the sky chart comes with step 45: until then no text names it (#137)
    expect(await screen.findByText("Liste pronte")).toBeDefined()
    const pronte = screen.getByRole("radiogroup", { name: "Liste pronte" })
    const voci = within(pronte).getAllByRole("radio")
    expect(voci.map((v) => [v.textContent, v.getAttribute("aria-checked")])).toEqual([
      ["Migliori di stanotte3", "true"],
      ["Progetti in corso2", "false"],
      ["Le mie riprese2", "false"],
    ])
    fireEvent.click(voci[0] as HTMLElement)
    await screen.findByRole("button", { name: "Riduci la lista" })
    expect(screen.getByRole("tablist", { name: "Lista" })).toBeDefined()
    // [T] Planner v139 698: the site's name under the title, no dark window
    expect(screen.queryByText(/^da Cima Ekar col buio/)).toBeNull()
    expect(screen.getAllByText("Cima Ekar").length).toBeGreaterThan(0)
    expect(screen.getByText("oggetti")).toBeDefined()
    const [m31, ngc, ic] = righe()
    expect(m31?.textContent).toBe(
      "1M 31Galassia di Andromedafino a 72° alle 01:10 · Luna a 95°6 h 20visibili stanotte",
    )
    expect(ngc?.textContent).toBe("2NGC 7000—non sale col buio")
    expect(ic?.textContent).toBe(
      "3IC 1396Proboscide d'elefantefino a 50° alle 23:401 h 30visibili stanotte",
    )
    expect(righe()).toHaveLength(3)
    // the Criteri's line, with the Impostazioni's 30 degrees and one hour
    expect(
      screen.getByRole("button", {
        name: /^Sopra 30° per almeno 1 h col buio · Luna per la banda larga/,
      }),
    ).toBeDefined()
    expect(screen.queryByText(/^Mostra tutti/)).toBeNull()
  })

  it("un oggetto solo si dice al singolare; senza buio il sottotitolo non ha le ore", async () => {
    await apriPlanner("/planner?formato=desktop", {
      "/api/v1/tonight": {
        stato: 200,
        corpo: { ...(rotte()["/api/v1/tonight"]?.corpo as object), chart: null },
      },
      "/api/v1/planner/list?which=best": { stato: 200, corpo: lista([M31]) },
    })
    await apriLista(/^Migliori di stanotte/)
    expect(screen.getByText("oggetto")).toBeDefined()
    expect(screen.queryByText(/^da Cima Ekar col buio/)).toBeNull()
  })

  it("lista vuota: la frase dei criteri", async () => {
    await apriPlanner("/planner?formato=desktop", {
      "/api/v1/planner/list?which=best": { stato: 200, corpo: lista([]) },
    })
    await apriLista(/^Migliori di stanotte/)
    expect(screen.getByText(/^Stanotte nessun oggetto rispetta i criteri/)).toBeDefined()
  })

  it("oltre dodici righe: Mostra tutti chiede tutte, poi Mostra i primi 12", async () => {
    await apriPlanner("/planner?formato=desktop", {
      "/api/v1/planner/list?which=best": { stato: 200, corpo: lista([M31], { total: 40 }) },
    })
    await apriLista(/^Migliori di stanotte/)
    fireEvent.click(screen.getByRole("button", { name: "Mostra tutti i 40" }))
    await waitFor(() =>
      expect(
        domandeDelleListe(chiamate()).some(
          (q) => q.get("which") === "best" && q.get("limit") === "1000000",
        ),
      ).toBe(true),
    )
    fireEvent.click(await screen.findByRole("button", { name: "Mostra i primi 12" }))
    expect(await screen.findByRole("button", { name: "Mostra tutti i 40" })).toBeDefined()
    // the other lists keep twelve
    expect(
      domandeDelleListe(chiamate())
        .filter((q) => q.get("which") !== "best")
        .every((q) => q.get("limit") === "12"),
    ).toBe(true)
  })

  it("Progetti in corso: ore fatte sull'obiettivo e il setup; senza obiettivo solo le fatte", async () => {
    await apriPlanner()
    await apriLista(/^Progetti in corso/)
    expect(screen.queryByText("ore visibili stanotte e ore fatte")).toBeNull()
    expect(screen.getByText("in corso")).toBeDefined()
    expect(screen.getByText("1 h di 4 h · Rifrattore")).toBeDefined()
    expect(screen.getByText("1 h 30 ·")).toBeDefined()
    // no Criteri line outside Migliori, and no highest/Moon info on a project
    expect(screen.queryByRole("button", { name: /^Sopra/ })).toBeNull()
    expect(testo()).not.toContain("fino a 72°")
    const parte = (i: number) =>
      righe()
        [i]?.querySelector<HTMLElement>(".al-barra__pieno")
        ?.style.getPropertyValue("--barra-parte")
    expect(parte(0)).toBe("min(100%, 25%)")
    expect(parte(1)).toBe("min(100%, 0%)")
  })

  it("un progetto con zero ore fatte dice 0 h, come Progetti, non meno di 6 minuti (#135)", async () => {
    const zero = lista([
      rigaDellaLista({
        project: rigaDelProgetto({
          catalog_slug: "m-31",
          done_s: 0,
          goal_s: 36000,
          done_pct: 0,
          rig_title: "Rifrattore",
        }) as unknown as ListRow["project"],
      }),
    ])
    await apriPlanner(undefined, {
      "/api/v1/planner/list?which=projects": { stato: 200, corpo: zero },
    })
    await apriLista(/^Progetti in corso/)
    expect(screen.getByText("0 h di 10 h · Rifrattore")).toBeDefined()
    expect(testo()).not.toContain("< 6 min")
  })

  it("Le mie riprese: ore di posa, frame e produzioni; senza durata", async () => {
    await apriPlanner()
    await apriLista(/^Le mie riprese/)
    expect(screen.queryByText("ore di posa per oggetto")).toBeNull()
    expect(screen.getByText("oggetti ripresi")).toBeDefined()
    const [m31, m45] = righe()
    expect(m31?.textContent).toBe("1M 31Galassia di Andromeda120 frame · 3 produzioni2 hdi posa")
    expect(m45?.textContent).toBe("2M 451 frame · 1 produzionesenza duratadi posa")
  })

  it("una riga sceglie l'oggetto: l'indirizzo lo porta, la scheda si apre accanto alla lista", async () => {
    await apriPlanner()
    await apriLista(/^Migliori di stanotte/)
    fireEvent.click(righe()[0] as HTMLElement)
    await waitFor(() => expect(parametro("sel")).toBe("m-31"))
    expect(parametro("formato")).toBe("desktop")
    const scheda = await screen.findByRole("complementary", { name: "Scheda di M 31" })
    // the card takes the list's place (Marco 28/12), with the way back to it
    expect(scheda.style.getPropertyValue("--plan-right")).toBe("")
    expect(screen.queryByRole("button", { name: "Riduci la lista" })).toBeNull()
    fireEvent.click(within(scheda).getByRole("button", { name: "← Lista" }))
    expect(await screen.findByRole("button", { name: "Riduci la lista" })).toBeDefined()
    expect(parametro("sel")).toBeNull()
  })
})

describe("la ricerca", () => {
  const NOMI = {
    stato: 200,
    corpo: {
      rows: [
        {
          key: "m-31",
          name: "M 31",
          primary: null,
          common_name: "Galassia di Andromeda",
          type_code: "GALAXY",
          constellation: "And",
          ra_deg: 10.68,
          dec_deg: 41.27,
          match: "designation",
          in_archive: true,
          candidate: false,
        },
        {
          key: "m-33",
          name: "M 33",
          primary: null,
          common_name: null,
          type_code: "PLANETARY_NEBULA",
          constellation: "Tri",
          ra_deg: 23.46,
          dec_deg: 30.66,
          match: "designation_start",
          in_archive: false,
          candidate: true,
        },
      ],
    },
  }

  it("i nomi del catalogo; le frecce scelgono, Invio apre la scheda", async () => {
    await apriPlanner("/planner?formato=desktop", { "/api/v1/planner/search": NOMI })
    const campo = await cerca()
    fireEvent.change(campo, { target: { value: "m 3" } })
    const risultati = await screen.findByRole("listbox", { name: "Risultati" })
    const voci = within(risultati).getAllByRole("option")
    expect(voci.map((v) => v.textContent)).toEqual([
      "M 31Galassia di Andromedagalassia · Andromeda",
      "M 33nebulosa planetaria, candidata · Triangulum",
    ])
    expect(voci.map((v) => v.getAttribute("aria-selected"))).toEqual(["true", "false"])
    expect(
      chiamate().some(
        (u) => u.endsWith("/planner/search?q=m+3") || u.endsWith("/planner/search?q=m%203"),
      ),
    ).toBe(true)
    fireEvent.keyDown(campo, { key: "ArrowDown" })
    fireEvent.keyDown(campo, { key: "ArrowDown" })
    expect(
      within(risultati)
        .getAllByRole("option")
        .map((v) => v.getAttribute("aria-selected")),
    ).toEqual(["false", "true"])
    fireEvent.keyDown(campo, { key: "ArrowUp" })
    fireEvent.keyDown(campo, { key: "ArrowUp" })
    expect(
      within(risultati)
        .getAllByRole("option")
        .map((v) => v.getAttribute("aria-selected")),
    ).toEqual(["true", "false"])
    fireEvent.keyDown(campo, { key: "ArrowDown" })
    fireEvent.keyDown(campo, { key: "Enter" })
    await waitFor(() => expect(parametro("sel")).toBe("m-33"))
    expect((campo as HTMLInputElement).value).toBe("")
  })

  it("un clic su un nome lo sceglie; la x cancella; Esc svuota e chiude", async () => {
    await apriPlanner("/planner?formato=desktop", { "/api/v1/planner/search": NOMI })
    const campo = await cerca()
    fireEvent.change(campo, { target: { value: "m 3" } })
    fireEvent.click(await screen.findByRole("button", { name: "Togli la ricerca" }))
    expect((campo as HTMLInputElement).value).toBe("")
    fireEvent.change(campo, { target: { value: "m 3" } })
    fireEvent.keyDown(campo, { key: "Escape" })
    expect((campo as HTMLInputElement).value).toBe("")
    expect(screen.queryByRole("listbox")).toBeNull()
    fireEvent.change(campo, { target: { value: "m 3" } })
    const [primo] = within(await screen.findByRole("listbox")).getAllByRole("option")
    fireEvent.click(primo as HTMLElement)
    await waitFor(() => expect(parametro("sel")).toBe("m-31"))
  })

  it("nessun nome nel catalogo: Sesame trova online, Vola fin li' aggiunge e apre", async () => {
    await apriPlanner("/planner?formato=desktop", {
      "/api/v1/planner/search": { stato: 200, corpo: { rows: [] } },
      "POST /api/v1/planner/online": {
        stato: 200,
        corpo: {
          status: "found",
          key: null,
          answer: {
            found: true,
            name: "Sh2-155",
            ra_deg: 344.2,
            dec_deg: 62.6,
            type_code: "HII",
            source: "simbad",
          },
        },
      },
      "POST /api/v1/planner/added": { stato: 200, corpo: { key: "added-sh2-155" } },
    })
    fireEvent.change(await cerca(), { target: { value: "Sh2-155" } })
    expect(
      await screen.findByText(
        "Non è nel catalogo dell'app. Trovato online:",
        {},
        { timeout: 3000 },
      ),
    ).toBeDefined()
    expect(screen.getByText("Sh2-155")).toBeDefined()
    expect(screen.getByText("Sesame · SIMBAD (CDS)")).toBeDefined()
    fireEvent.click(screen.getByRole("button", { name: "Vola fin lì" }))
    await waitFor(() => expect(parametro("sel")).toBe("added-sh2-155"))
    const scritte = scritture().map((s) => [s.url.replace(/^.*\/api/, "/api"), s.corpo])
    expect(new Set(scritte.map((s) => JSON.stringify(s)))).toEqual(
      new Set([
        JSON.stringify(["/api/v1/planner/online", { name: "Sh2-155" }]),
        JSON.stringify(["/api/v1/planner/added", { name: "Sh2-155" }]),
      ]),
    )
  })

  it("trovato online e gia' aggiunto: vola senza aggiungere", async () => {
    await apriPlanner("/planner?formato=desktop", {
      "/api/v1/planner/search": { stato: 200, corpo: { rows: [] } },
      "POST /api/v1/planner/online": {
        stato: 200,
        corpo: {
          status: "found",
          key: "added-x",
          answer: {
            found: true,
            name: null,
            ra_deg: null,
            dec_deg: null,
            type_code: null,
            source: "other",
          },
        },
      },
    })
    fireEvent.change(await cerca(), { target: { value: " X 1 " } })
    const vola = await screen.findByRole("button", { name: "Vola fin lì" }, { timeout: 3000 })
    expect(screen.getByText("X 1")).toBeDefined()
    expect(screen.getByText("Sesame · other (CDS)")).toBeDefined()
    fireEvent.click(vola)
    await waitFor(() => expect(parametro("sel")).toBe("added-x"))
    expect(scritture().some((s) => s.url.includes("/added"))).toBe(false)
  })

  it("Sesame non lo trova, o non risponde: le due frasi", async () => {
    await apriPlanner("/planner?formato=desktop", {
      "/api/v1/planner/search": { stato: 200, corpo: { rows: [] } },
      "POST /api/v1/planner/online": {
        stato: 200,
        corpo: { status: "not_found", key: null, answer: null },
      },
    })
    fireEvent.change(await cerca(), { target: { value: "zzz" } })
    expect(
      await screen.findByText(
        /^Nessun oggetto con questo nome, né nel catalogo/,
        {},
        { timeout: 3000 },
      ),
    ).toBeDefined()
    cambia({
      ...adesso(),
      "POST /api/v1/planner/online": {
        stato: 200,
        corpo: { status: "offline", key: null, answer: null },
      },
    })
    fireEvent.change(await cerca(), { target: { value: "yyy" } })
    expect(
      await screen.findByText(/Sesame \(CDS\) non risponde/, {}, { timeout: 3000 }),
    ).toBeDefined()
  })
})

describe("gli avvisi del cielo", () => {
  it("la lista non risponde: AstroLog non risponde, Riprova rilegge", async () => {
    await apriPlanner("/planner?formato=desktop", {
      "/api/v1/planner/list?which=best": { stato: 500, corpo: {} },
    })
    // the notice under the sky and the list's own line, which writes no count
    expect(await screen.findAllByText("AstroLog non risponde, riprova.")).toHaveLength(2)
    expect(screen.queryByText("oggetti")).toBeNull()
    const prima = domandeDelleListe(chiamate()).filter((q) => q.get("which") === "best").length
    cambia({ ...adesso(), "/api/v1/planner/list?which=best": { stato: 200, corpo: lista([M31]) } })
    fireEvent.click(screen.getByRole("button", { name: "Riprova" }))
    await waitFor(() =>
      expect(screen.queryAllByText("AstroLog non risponde, riprova.")).toEqual([]),
    )
    expect(domandeDelleListe(chiamate()).filter((q) => q.get("which") === "best").length).toBe(
      prima + 1,
    )
  })

  it("senza sito: Sito mancante porta alle Impostazioni dei siti", async () => {
    await apriPlanner("/planner?formato=desktop", {
      "/api/v1/planner/list?which=best": { stato: 200, corpo: lista([], { state: "no_site" }) },
    })
    fireEvent.click(await screen.findByRole("button", { name: "Aggiungi sito" }))
    await waitFor(() => expect(window.location.pathname).toBe("/impostazioni/siti"))
  })

  it("il cielo in preparazione, e quello da riscrivere", async () => {
    await apriPlanner("/planner?formato=desktop", {
      "/api/v1/planner/list?which=best": { stato: 200, corpo: lista([], { state: "pending" }) },
    })
    expect(await screen.findByText(/^Il cielo di stanotte è in preparazione/)).toBeDefined()
    expect(screen.queryByText(/^Soglie cambiate/)).toBeNull()
    // tonight not written yet is not "no object answers"
    expect(screen.queryByText(/^Stanotte nessun oggetto/)).toBeNull()
    expect(screen.queryByText("Nessun sito")).toBeNull()
    // the board's waiting line, without the count (Planner Cielo senza carta 63-65)
    expect(screen.queryByText("oggetti")).toBeNull()
    expect(screen.getAllByText("Caricamento…").length).toBeGreaterThan(0)
    pulisci()
    await apriPlanner("/planner?formato=desktop", {
      "/api/v1/planner/list?which=best": { stato: 200, corpo: lista([M31], { state: "stale" }) },
    })
    expect(await screen.findByText(/^Soglie cambiate/)).toBeDefined()
  })

  it("la cornice piena solo con l'Inquadratura aperta, non con l'oggetto che manca", async () => {
    await apriPlanner("/planner?formato=desktop&sel=m-99&piano=m-99", {
      "/api/v1/planner/object/m-99": { stato: 404, corpo: {} },
    })
    expect(await screen.findByText("Oggetto non trovato")).toBeDefined()
    expect(document.querySelector('[data-pieno="si"]')).toBeNull()
    // the open Inquadratura's full frame: planner-scheda, "Pianifica apre l'Inquadratura"
    expect(document.querySelector('[data-cornice="si"]')).not.toBeNull()
  })

  it("un oggetto che non c'e' piu': il suo avviso chiude la scheda", async () => {
    await apriPlanner("/planner?formato=desktop&sel=m-99", {
      "/api/v1/planner/object/m-99": { stato: 404, corpo: {} },
    })
    expect(await screen.findByText("Oggetto non trovato")).toBeDefined()
    fireEvent.click(screen.getByRole("button", { name: "Chiudi la scheda" }))
    await waitFor(() => expect(parametro("sel")).toBeNull())
    expect(screen.queryByText("Oggetto non trovato")).toBeNull()
  })
})

describe("i Criteri", () => {
  const ultimaBest = () =>
    domandeDelleListe(chiamate())
      .filter((q) => q.get("which") === "best")
      .at(-1)
  const spento = (nome: string) =>
    screen.getByRole("button", { name: nome }).getAttribute("aria-disabled")
  const togli = () => screen.queryByRole("link", { name: "Togli i criteri" })

  async function apriCriteri() {
    await apriPlanner()
    const bottone = await bottoneCriteri()
    expect(bottone.getAttribute("aria-expanded")).toBe("false")
    expect(bottone.getAttribute("data-acceso")).toBe("false")
    fireEvent.click(bottone)
    expect((await bottoneCriteri()).getAttribute("aria-expanded")).toBe("true")
    return bottone
  }

  it("altezza e durata coi passi della lista e di mezz'ora; il riassunto e la domanda li portano", async () => {
    await apriCriteri()
    expect(await screen.findByText("Criteri di Migliori di stanotte")).toBeDefined()
    expect(await screen.findByText("3 oggetti rispettano i criteri stanotte")).toBeDefined()
    // the Criteri take the list's place
    expect(screen.queryByRole("button", { name: "Riduci la lista" })).toBeNull()
    expect(togli()).toBeNull()
    expect(screen.getByText("30°")).toBeDefined()
    fireEvent.click(screen.getByRole("button", { name: "Cinque gradi in più" }))
    expect(screen.getByText("35°")).toBeDefined()
    fireEvent.click(screen.getByRole("button", { name: "Cinque gradi in più" }))
    expect(screen.getByText("40°")).toBeDefined()
    expect(spento("Cinque gradi in più")).toBe("true")
    await waitFor(() => expect(ultimaBest()?.get("altitude_deg")).toBe("40"))
    fireEvent.click(screen.getByRole("button", { name: "Cinque gradi in meno" }))
    expect(screen.getByText("35°")).toBeDefined()
    fireEvent.click(screen.getByRole("button", { name: "Mezz'ora in più" }))
    expect(screen.getByText("1 h 30")).toBeDefined()
    await waitFor(() => {
      expect(ultimaBest()?.get("duration_min")).toBe("90")
      expect(ultimaBest()?.get("altitude_deg")).toBe("35")
    })
    fireEvent.click(screen.getByRole("button", { name: "Mezz'ora in meno" }))
    fireEvent.click(screen.getByRole("button", { name: "Mezz'ora in meno" }))
    expect(screen.getByText("30 min")).toBeDefined()
    expect(spento("Mezz'ora in meno")).toBe("true")
    // a stopped step does nothing
    fireEvent.click(screen.getByRole("button", { name: "Mezz'ora in meno" }))
    expect(screen.getByText("30 min")).toBeDefined()
    // changed: the button lights up and Togli i criteri appears
    expect((await bottoneCriteri()).getAttribute("data-acceso")).toBe("true")
    fireEvent.click(togli() as HTMLElement)
    expect(screen.getByText("30°")).toBeDefined()
    expect(screen.getByText("1 h")).toBeDefined()
    expect(togli()).toBeNull()
  })

  it("al limite basso e alto delle altezze il passo si spegne", async () => {
    await apriPlanner("/planner?formato=desktop", {
      "/api/v1/planner/list?which=best": { stato: 200, corpo: lista([M31], { altitudes: [30] }) },
    })
    fireEvent.click(await bottoneCriteri())
    expect(await screen.findByText("1 oggetto rispetta i criteri stanotte")).toBeDefined()
    expect(spento("Cinque gradi in meno")).toBe("true")
    expect(spento("Cinque gradi in più")).toBe("true")
  })

  it("Luna, verso, tipo, catalogo, archivio e ordine vanno alla domanda e al riassunto", async () => {
    await apriCriteri()
    fireEvent.click(await screen.findByRole("radio", { name: "Banda stretta" }))
    fireEvent.click(screen.getByRole("checkbox", { name: "SE" }))
    fireEvent.click(screen.getByRole("checkbox", { name: "S" }))
    fireEvent.click(screen.getByRole("checkbox", { name: "nebulose" }))
    fireEvent.click(screen.getByRole("checkbox", { name: "Sh2" }))
    fireEvent.click(screen.getByRole("checkbox", { name: "Altri" }))
    fireEvent.click(screen.getByRole("radio", { name: "Mai ripresi" }))
    fireEvent.click(
      within(screen.getByRole("radiogroup", { name: "Ordina per" })).getByRole("radio", {
        name: "Magnitudine",
      }),
    )
    await waitFor(() => {
      const q = ultimaBest()
      expect(q?.get("moon")).toBe("narrow")
      expect(q?.getAll("direction")).toEqual(["se", "s"])
      expect(q?.getAll("kind")).toEqual(["nebulae"])
      expect(q?.getAll("catalogue")).toEqual(["sh2", "other"])
      expect(q?.get("archive")).toBe("never")
      expect(q?.get("order")).toBe("magnitude")
    })
    // a second click takes a direction away
    fireEvent.click(screen.getByRole("checkbox", { name: "SE" }))
    await waitFor(() => expect(ultimaBest()?.getAll("direction")).toEqual(["s"]))
    fireEvent.click(screen.getByRole("radio", { name: "Già ripresi" }))
    fireEvent.click(screen.getByRole("radio", { name: "Non conta" }))
    // Mostra la lista: the list with the Criteri's line
    fireEvent.click(screen.getByRole("link", { name: "Mostra la lista" }))
    expect(
      await screen.findByRole("button", {
        name: /^Sopra 30° per almeno 1 h col buio · Luna: non conta · verso S · nebulose · Sh2, Altri · già ripresi/,
      }),
    ).toBeDefined()
    expect(screen.queryByText("Criteri di Migliori di stanotte")).toBeNull()
  })

  it("il riassunto: Luna per l'OIII e mai ripresi", async () => {
    await apriCriteri()
    fireEvent.click(await screen.findByRole("radio", { name: "OIII" }))
    fireEvent.click(screen.getByRole("radio", { name: "Mai ripresi" }))
    fireEvent.click(screen.getByRole("radio", { name: "Banda larga" }))
    fireEvent.click(screen.getByRole("radio", { name: "OIII" }))
    fireEvent.click(screen.getByRole("link", { name: "Mostra la lista" }))
    expect(
      await screen.findByRole("button", { name: /· Luna per la OIII · mai ripresi/ }),
    ).toBeDefined()
  })

  it("Altri criteri: i numeri scritti e la costellazione contano, la domanda li porta", async () => {
    await apriCriteri()
    const altri = await screen.findByRole("group", { name: "Altri criteri" })
    const campo = (nome: string) => within(altri).getByRole("textbox", { name: nome })
    expect(campo("Dec da (°)").getAttribute("placeholder")).toBe("−90")
    expect(campo("Magnitudine fino a").getAttribute("placeholder")).toBe("tutte")
    fireEvent.change(campo("Magnitudine fino a"), { target: { value: "9,5" } })
    fireEvent.change(campo("Dec da (°)"), { target: { value: "−10" } })
    fireEvent.change(campo("RA fino a (°)"), { target: { value: "abc" } })
    fireEvent.change(within(altri).getByRole("combobox", { name: "Costellazione" }), {
      target: { value: "Cyg" },
    })
    await waitFor(() => {
      const q = ultimaBest()
      expect(q?.get("magnitude_max")).toBe("9.5")
      expect(q?.get("dec_min")).toBe("-10")
      expect(q?.get("constellation")).toBe("Cyg")
      expect(q?.has("ra_max")).toBe(false)
    })
    fireEvent.click(screen.getByRole("link", { name: "Mostra la lista" }))
    expect(await screen.findByRole("button", { name: /· altri criteri: 3/ })).toBeDefined()
  })

  it("archivio vuoto: la scelta Archivio non c'e', c'e' la frase", async () => {
    await apriPlanner("/planner?formato=desktop", {
      "/api/v1/planner/list?which=best": {
        stato: 200,
        corpo: lista([M31], { archive_empty: true }),
      },
    })
    fireEvent.click(await bottoneCriteri())
    expect(await screen.findByText(/^Archivio vuoto/)).toBeDefined()
    expect(screen.queryByRole("radio", { name: "Mai ripresi" })).toBeNull()
  })

  it("la x chiude i criteri; la riga Cambia della lista li riapre", async () => {
    await apriCriteri()
    fireEvent.click(await screen.findByRole("button", { name: "Chiudi i criteri" }))
    expect((await bottoneCriteri()).getAttribute("aria-expanded")).toBe("false")
    const riga = await screen.findByRole("button", { name: /^Sopra 30°.*Cambia$/ })
    expect(riga.getAttribute("aria-expanded")).toBe("false")
    fireEvent.click(riga)
    expect(await screen.findByRole("button", { name: "Chiudi i criteri" })).toBeDefined()
  })
})

describe("al telefono", () => {
  it("la lente apre la ricerca con le liste; la lista sta sotto la carta; la x chiude", async () => {
    await apriPlanner("/planner?formato=telefono")
    expect(await screen.findByRole("radiogroup", { name: "Cosa pianifichi" })).toBeDefined()
    expect(screen.queryByRole("textbox", { name: "Trova un oggetto" })).toBeNull()
    fireEvent.click(screen.getByRole("button", { name: "Trova un oggetto" }))
    const campo = await cerca()
    // what the catalogue finds, as in the Archive (#137)
    expect(campo.getAttribute("placeholder")).toBe("M 31, NGC 7000…")
    // the open field takes the lens's place: no button half under it
    expect(screen.queryByRole("button", { name: "Trova un oggetto" })).toBeNull()
    expect(screen.queryByRole("link", { name: "Criteri" })).toBeNull()
    fireEvent.click(await screen.findByRole("radio", { name: /^Le mie riprese/ }))
    const chiudi = await screen.findByRole("button", { name: "Chiudi la lista" })
    expect(screen.queryByRole("textbox", { name: "Trova un oggetto" })).toBeNull()
    expect(screen.getByText("oggetti ripresi")).toBeDefined()
    // the phone's list has no reduce
    expect(screen.queryByRole("button", { name: "Riduci la lista" })).toBeNull()
    fireEvent.click(chiudi)
    expect(screen.queryByText("oggetti ripresi")).toBeNull()
  })

  it("Chiudi la ricerca svuota e chiude", async () => {
    await apriPlanner("/planner?formato=telefono", {
      "/api/v1/planner/search": { stato: 200, corpo: { rows: [] } },
      "POST /api/v1/planner/online": {
        stato: 200,
        corpo: { status: "not_found", key: null, answer: null },
      },
    })
    fireEvent.click(await screen.findByRole("button", { name: "Trova un oggetto" }))
    fireEvent.change(await cerca(), { target: { value: "m" } })
    fireEvent.click(screen.getByRole("button", { name: "Chiudi la ricerca" }))
    expect(screen.queryByRole("textbox", { name: "Trova un oggetto" })).toBeNull()
    fireEvent.click(screen.getByRole("button", { name: "Trova un oggetto" }))
    expect(((await cerca()) as HTMLInputElement).value).toBe("")
  })

  it("Migliori di stanotte: i criteri si aprono nella lista, Chiudi li chiude", async () => {
    await apriPlanner("/planner?formato=telefono")
    fireEvent.click(await screen.findByRole("button", { name: "Trova un oggetto" }))
    fireEvent.click(await screen.findByRole("radio", { name: /^Migliori di stanotte/ }))
    const riga = await screen.findByRole("button", { name: /^Sopra 30°.*Cambia$/ })
    fireEvent.click(riga)
    expect(riga.textContent).toMatch(/Chiudi$/)
    expect(screen.getByText("3 oggetti rispettano i criteri stanotte")).toBeDefined()
    // on the phone the panel has neither its x nor Mostra la lista
    expect(screen.queryByRole("button", { name: "Chiudi i criteri" })).toBeNull()
    expect(screen.queryByRole("link", { name: "Mostra la lista" })).toBeNull()
    fireEvent.click(riga)
    expect(screen.queryByText("3 oggetti rispettano i criteri stanotte")).toBeNull()
  })

  it("una riga apre la scheda sulla carta", async () => {
    await apriPlanner("/planner?formato=telefono")
    fireEvent.click(await screen.findByRole("button", { name: "Trova un oggetto" }))
    fireEvent.click(await screen.findByRole("radio", { name: /^Migliori di stanotte/ }))
    await screen.findByRole("button", { name: "Chiudi la lista" })
    fireEvent.click(righe()[0] as HTMLElement)
    const scheda = await screen.findByRole("complementary", { name: "Scheda di M 31" })
    expect(scheda.style.getPropertyValue("--plan-right")).toBe("var(--z-18)")
    expect(screen.queryByRole("button", { name: "Chiudi la lista" })).toBeNull()
  })

  it("la lista aperta viene in vista: sopra c'e' il cielo, alto quanto lo schermo (#138)", async () => {
    const viste: Element[] = []
    const prima = Element.prototype.scrollIntoView
    Element.prototype.scrollIntoView = function (this: Element) {
      viste.push(this)
    }
    try {
      await apriPlanner("/planner?formato=telefono")
      fireEvent.click(await screen.findByRole("button", { name: "Trova un oggetto" }))
      fireEvent.click(await screen.findByRole("radio", { name: /^Migliori di stanotte/ }))
      const chiudi = await screen.findByRole("button", { name: "Chiudi la lista" })
      await waitFor(() => expect(viste).toContain(chiudi.parentElement))
    } finally {
      Element.prototype.scrollIntoView = prima
    }
  })
})
