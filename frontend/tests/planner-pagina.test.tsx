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
  fireEvent.mouseDown(await screen.findByRole("button", { name: nome }))
  return screen.findByRole("button", { name: "Chiudi la lista" })
}

/** The rows of the open list, as their buttons: each opens with its place in a circle. */
const righe = () =>
  screen
    .getAllByRole("button")
    .filter((b) => b.firstElementChild?.matches("b[aria-hidden=true]") === true)

describe("la pagina e i modi", () => {
  it("cielo profondo acceso, gli altri due spenti; la carta porta il nome del sito", async () => {
    await apriPlanner()
    const modi = await screen.findByRole("radiogroup", { name: "Cosa pianifichi" })
    const voci = within(modi).getAllByRole("radio")
    expect(
      voci.map((v) => [
        v.textContent,
        v.getAttribute("aria-checked"),
        (v as HTMLButtonElement).disabled,
      ]),
    ).toEqual([
      ["Cielo profondo", "true", false],
      ["Sistema solare", "false", true],
      ["Eventi", "false", true],
    ])
    expect(screen.getByRole("region", { name: "Carta del cielo da Cima Ekar" })).toBeDefined()
    expect(modi.className).toBe("al-scelta al-scelta--segmentato al-scelta--sottili")
  })

  it("mentre legge il cielo lo dice al centro della carta", async () => {
    let lascia: (v?: unknown) => void = () => {}
    const attesa = new Promise((r) => (lascia = r))
    await apriPlanner("/planner?formato=desktop", {
      "/api/v1/planner/list?which=best": { stato: 200, corpo: lista([M31]), attesa },
    })
    expect(await screen.findByText("Leggo il cielo di stanotte…")).toBeDefined()
    await act(async () => {
      lascia()
      await attesa
    })
    await waitFor(() => expect(screen.queryByText("Leggo il cielo di stanotte…")).toBeNull())
  })
})

describe("le liste", () => {
  it("le scorciatoie della ricerca vuota coi totali; Migliori di stanotte con le sue righe", async () => {
    await apriPlanner()
    fireEvent.focus(await cerca())
    expect((await cerca()).getAttribute("placeholder")).toBe("Trova: M 31, NGC 7000…")
    // the sky chart comes with step 45: until then no text names it (#137)
    expect(await screen.findByText("Liste pronte")).toBeDefined()
    const migliori = await screen.findByRole("button", { name: "Migliori di stanotte 3" })
    expect(screen.getByRole("button", { name: "Progetti in corso 2" })).toBeDefined()
    expect(screen.getByRole("button", { name: "Le mie riprese 2" })).toBeDefined()
    expect(migliori.style.background).toBe("var(--scelta)")
    fireEvent.mouseDown(migliori)
    await screen.findByRole("button", { name: "Chiudi la lista" })
    expect(screen.getByText("Lista")).toBeDefined()
    expect(screen.getByText("da Cima Ekar col buio, 20:48–05:48")).toBeDefined()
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
    expect(screen.getByText("da Cima Ekar col buio")).toBeDefined()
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
    expect(screen.getByText("ore visibili stanotte e ore già fatte")).toBeDefined()
    expect(screen.getByText("in corso")).toBeDefined()
    expect(screen.getByText("1 h di 4 h · Rifrattore")).toBeDefined()
    expect(screen.getByText("1 h 30 ·")).toBeDefined()
    // no Criteri line outside Migliori, and no highest/Moon info on a project
    expect(screen.queryByRole("button", { name: /^Sopra/ })).toBeNull()
    expect(testo()).not.toContain("fino a 72°")
    const barra = righe()[0]?.querySelector("i")
    expect(barra?.style.width).toBe("min(100%, 25%)")
    expect(righe()[1]?.querySelector("i")?.style.width).toBe("min(100%, 0%)")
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
    expect(screen.getByText("ore di posa per oggetto")).toBeDefined()
    expect(screen.getByText("oggetti ripresi")).toBeDefined()
    const [m31, m45] = righe()
    expect(m31?.textContent).toBe("1M 31Galassia di Andromeda120 frame · 3 produzioni2 hdi posa")
    expect(m45?.textContent).toBe("2M 451 frame · 1 produzionesenza duratadi posa")
  })

  it("una riga sceglie l'oggetto: la lista si chiude, l'indirizzo lo porta, la scheda si apre", async () => {
    await apriPlanner()
    await apriLista(/^Migliori di stanotte/)
    fireEvent.click(righe()[0] as HTMLElement)
    await waitFor(() => expect(parametro("sel")).toBe("m-31"))
    expect(parametro("formato")).toBe("desktop")
    expect(screen.queryByRole("button", { name: "Chiudi la lista" })).toBeNull()
    expect(await screen.findByRole("complementary", { name: "Scheda di M 31" })).toBeDefined()
    // reopened, the chosen row is marked
    await apriLista(/^Migliori di stanotte/)
    expect(righe()[0]?.getAttribute("aria-current")).toBe("true")
    expect(righe()[1]?.getAttribute("aria-current")).toBeNull()
    // the card hides under an open list
    expect(screen.queryByRole("complementary", { name: "Scheda di M 31" })).toBeNull()
    fireEvent.click(screen.getByRole("button", { name: "Chiudi la lista" }))
    expect(await screen.findByRole("complementary", { name: "Scheda di M 31" })).toBeDefined()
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
        },
        {
          key: "m-33",
          name: "M 33",
          primary: null,
          common_name: null,
          type_code: null,
          constellation: "Tri",
          ra_deg: 23.46,
          dec_deg: 30.66,
          match: "designation_start",
          in_archive: false,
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
      "M 31 Galassia di Andromedagalassia · Andromeda",
      "M 33Triangulum",
    ])
    expect(voci.map((v) => v.getAttribute("aria-selected"))).toEqual(["true", "false"])
    expect(
      chiamate().some(
        (u) =>
          u.includes("/planner/search?q=m+3&limit=7") ||
          u.includes("/planner/search?q=m%203&limit=7"),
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
    fireEvent.click(await screen.findByRole("button", { name: "Cancella la ricerca" }))
    expect((campo as HTMLInputElement).value).toBe("")
    fireEvent.change(campo, { target: { value: "m 3" } })
    fireEvent.keyDown(campo, { key: "Escape" })
    expect((campo as HTMLInputElement).value).toBe("")
    expect(screen.queryByRole("listbox")).toBeNull()
    fireEvent.change(campo, { target: { value: "m 3" } })
    const [primo] = within(await screen.findByRole("listbox")).getAllByRole("option")
    fireEvent.mouseDown(primo as HTMLElement)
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
    fireEvent.mouseDown(screen.getByRole("button", { name: "Vola fin lì" }))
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
    fireEvent.mouseDown(vola)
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
    expect(await screen.findByText("AstroLog non risponde, riprova")).toBeDefined()
    const prima = domandeDelleListe(chiamate()).filter((q) => q.get("which") === "best").length
    cambia({ ...adesso(), "/api/v1/planner/list?which=best": { stato: 200, corpo: lista([M31]) } })
    fireEvent.click(screen.getByRole("button", { name: "Riprova" }))
    await waitFor(() => expect(screen.queryByText("AstroLog non risponde, riprova")).toBeNull())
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
    expect(screen.queryByText("Sito mancante")).toBeNull()
    pulisci()
    await apriPlanner("/planner?formato=desktop", {
      "/api/v1/planner/list?which=best": { stato: 200, corpo: lista([M31], { state: "stale" }) },
    })
    expect(await screen.findByText(/^Soglie cambiate/)).toBeDefined()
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

  async function apriCriteri() {
    await apriPlanner()
    const bottone = await screen.findByRole("button", { name: "Criteri" })
    expect(bottone.getAttribute("aria-expanded")).toBe("false")
    expect(bottone.style.background).toBe("rgba(255, 255, 255, 0.1)")
    fireEvent.click(bottone)
    expect(bottone.getAttribute("aria-expanded")).toBe("true")
    return bottone
  }

  it("altezza e durata coi passi della lista e di mezz'ora; il riassunto e la domanda li portano", async () => {
    await apriCriteri()
    expect(await screen.findByText("3 oggetti rispettano i criteri stanotte")).toBeDefined()
    expect(screen.queryByRole("button", { name: "Ripristina" })).toBeNull()
    expect(screen.getByText("30°")).toBeDefined()
    fireEvent.click(screen.getByRole("button", { name: "Cinque gradi in più" }))
    expect(screen.getByText("35°")).toBeDefined()
    fireEvent.click(screen.getByRole("button", { name: "Cinque gradi in più" }))
    expect(screen.getByText("40°")).toBeDefined()
    expect(
      (screen.getByRole("button", { name: "Cinque gradi in più" }) as HTMLButtonElement).disabled,
    ).toBe(true)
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
    expect(
      (screen.getByRole("button", { name: "Mezz'ora in meno" }) as HTMLButtonElement).disabled,
    ).toBe(true)
    // changed: the button lights up and Ripristina appears
    expect(screen.getByRole("button", { name: "Criteri" }).style.background).toBe(
      "var(--cielo-accento)",
    )
    fireEvent.click(screen.getByRole("button", { name: "Ripristina" }))
    expect(screen.getByText("30°")).toBeDefined()
    expect(screen.getByText("1 h")).toBeDefined()
    expect(screen.queryByRole("button", { name: "Ripristina" })).toBeNull()
  })

  it("al limite basso e alto delle altezze il passo si spegne", async () => {
    await apriPlanner("/planner?formato=desktop", {
      "/api/v1/planner/list?which=best": { stato: 200, corpo: lista([M31], { altitudes: [30] }) },
    })
    fireEvent.click(await screen.findByRole("button", { name: "Criteri" }))
    expect(await screen.findByText("1 oggetto rispetta i criteri stanotte")).toBeDefined()
    expect(
      (screen.getByRole("button", { name: "Cinque gradi in meno" }) as HTMLButtonElement).disabled,
    ).toBe(true)
    expect(
      (screen.getByRole("button", { name: "Cinque gradi in più" }) as HTMLButtonElement).disabled,
    ).toBe(true)
  })

  it("Luna, verso, tipo, catalogo, archivio e ordine vanno alla domanda e al riassunto", async () => {
    await apriCriteri()
    fireEvent.click(await screen.findByRole("tab", { name: "Banda stretta" }))
    fireEvent.click(screen.getByRole("checkbox", { name: "SE" }))
    fireEvent.click(screen.getByRole("checkbox", { name: "S" }))
    fireEvent.click(screen.getByRole("checkbox", { name: "nebulose" }))
    fireEvent.click(screen.getByRole("checkbox", { name: "Sh2" }))
    fireEvent.click(screen.getByRole("checkbox", { name: "Altri" }))
    fireEvent.click(screen.getByRole("tab", { name: "Mai ripresi" }))
    fireEvent.click(within(screen.getByRole("group", { name: "Ordina" })).getByText("Magnitudine"))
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
    fireEvent.click(screen.getByRole("tab", { name: "Già ripresi" }))
    fireEvent.click(screen.getByRole("tab", { name: "Non conta" }))
    // Mostra la lista: the list with the Criteri's line
    fireEvent.click(screen.getByRole("button", { name: "Mostra la lista" }))
    expect(
      await screen.findByRole("button", {
        name: /^Sopra 30° per almeno 1 h col buio · Luna: non conta · verso S · nebulose · Sh2, Altri · già ripresi/,
      }),
    ).toBeDefined()
    expect(screen.queryByText("Criteri", { selector: "b" })).toBeNull()
  })

  it("il riassunto: Luna per l'OIII e mai ripresi", async () => {
    await apriCriteri()
    fireEvent.click(await screen.findByRole("tab", { name: "OIII" }))
    fireEvent.click(screen.getByRole("tab", { name: "Mai ripresi" }))
    fireEvent.click(screen.getByRole("tab", { name: "Banda larga" }))
    fireEvent.click(screen.getByRole("tab", { name: "OIII" }))
    fireEvent.click(screen.getByRole("button", { name: "Mostra la lista" }))
    expect(
      await screen.findByRole("button", { name: /· Luna per la OIII · mai ripresi/ }),
    ).toBeDefined()
  })

  it("Altri criteri: i numeri scritti e la costellazione contano, la domanda li porta", async () => {
    await apriCriteri()
    const altri = await screen.findByRole("button", { name: "Altri criteri" })
    expect(altri.getAttribute("aria-expanded")).toBe("false")
    fireEvent.click(altri)
    expect(
      screen.getByRole("button", { name: "Altri criteri" }).getAttribute("aria-expanded"),
    ).toBe("true")
    const campo = (nome: string) => screen.getByRole("textbox", { name: nome })
    expect(campo("Dec da (°)").getAttribute("placeholder")).toBe("−90")
    expect(campo("Magnitudine fino a").getAttribute("placeholder")).toBe("tutte")
    fireEvent.change(campo("Magnitudine fino a"), { target: { value: "9,5" } })
    fireEvent.change(campo("Dec da (°)"), { target: { value: "−10" } })
    fireEvent.change(campo("RA fino a (°)"), { target: { value: "abc" } })
    fireEvent.change(screen.getByRole("combobox", { name: "Costellazione" }), {
      target: { value: "Cyg" },
    })
    expect(screen.getByRole("button", { name: "Altri criteri · 3" })).toBeDefined()
    await waitFor(() => {
      const q = ultimaBest()
      expect(q?.get("magnitude_max")).toBe("9.5")
      expect(q?.get("dec_min")).toBe("-10")
      expect(q?.get("constellation")).toBe("Cyg")
      expect(q?.has("ra_max")).toBe(false)
    })
    fireEvent.click(screen.getByRole("button", { name: "Mostra la lista" }))
    expect(await screen.findByRole("button", { name: /· altri criteri: 3/ })).toBeDefined()
  })

  it("archivio vuoto: la scelta Archivio non c'e', c'e' la frase", async () => {
    await apriPlanner("/planner?formato=desktop", {
      "/api/v1/planner/list?which=best": {
        stato: 200,
        corpo: lista([M31], { archive_empty: true }),
      },
    })
    fireEvent.click(await screen.findByRole("button", { name: "Criteri" }))
    expect(await screen.findByText(/^Archivio vuoto/)).toBeDefined()
    expect(screen.queryByRole("tab", { name: "Mai ripresi" })).toBeNull()
  })

  it("la x chiude i criteri; la riga Cambia della lista li riapre", async () => {
    const bottone = await apriCriteri()
    expect(screen.getByText("Valgono per la lista; la ricerca per nome li ignora.")).toBeDefined()
    fireEvent.click(await screen.findByRole("button", { name: "Chiudi i criteri" }))
    expect(bottone.getAttribute("aria-expanded")).toBe("false")
    fireEvent.click(bottone)
    fireEvent.click(screen.getByRole("button", { name: "Mostra la lista" }))
    const riga = await screen.findByRole("button", { name: /^Sopra 30°.*Cambia$/ })
    expect(riga.getAttribute("aria-expanded")).toBe("false")
    fireEvent.click(riga)
    expect(await screen.findByRole("button", { name: "Chiudi i criteri" })).toBeDefined()
  })
})

describe("al telefono", () => {
  it("la lente apre la ricerca con le liste; la lista sta sotto la carta; la x chiude", async () => {
    await apriPlanner("/planner?formato=telefono")
    const modi = await screen.findByRole("radiogroup", { name: "Cosa pianifichi" })
    expect(modi.className).toBe("al-scelta al-scelta--sottili")
    expect(screen.queryByRole("textbox", { name: "Trova un oggetto" })).toBeNull()
    fireEvent.click(screen.getByRole("button", { name: "Trova un oggetto" }))
    const campo = await cerca()
    // what the catalogue finds, as in the Archive (#137)
    expect(campo.getAttribute("placeholder")).toBe("M 31, NGC 7000…")
    expect(screen.queryByRole("button", { name: "Criteri" })).toBeNull()
    fireEvent.mouseDown(await screen.findByRole("button", { name: "Le mie riprese 2" }))
    const chiudi = await screen.findByRole("button", { name: "Chiudi la lista" })
    expect(screen.queryByRole("textbox", { name: "Trova un oggetto" })).toBeNull()
    expect(screen.getByText("oggetti ripresi")).toBeDefined()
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
    fireEvent.mouseDown(await screen.findByRole("button", { name: "Migliori di stanotte 3" }))
    const riga = await screen.findByRole("button", { name: /^Sopra 30°.*Cambia$/ })
    fireEvent.click(riga)
    expect(riga.textContent).toMatch(/Chiudi$/)
    expect(screen.getByText("3 oggetti rispettano i criteri stanotte")).toBeDefined()
    // on the phone the panel has neither its x nor Mostra la lista
    expect(screen.queryByRole("button", { name: "Chiudi i criteri" })).toBeNull()
    expect(screen.queryByRole("button", { name: "Mostra la lista" })).toBeNull()
    fireEvent.click(riga)
    expect(screen.queryByText("3 oggetti rispettano i criteri stanotte")).toBeNull()
  })

  it("una riga apre la scheda sulla carta", async () => {
    await apriPlanner("/planner?formato=telefono")
    fireEvent.click(await screen.findByRole("button", { name: "Trova un oggetto" }))
    fireEvent.mouseDown(await screen.findByRole("button", { name: "Migliori di stanotte 3" }))
    await screen.findByRole("button", { name: "Chiudi la lista" })
    fireEvent.click(righe()[0] as HTMLElement)
    expect(await screen.findByRole("complementary", { name: "Scheda di M 31" })).toBeDefined()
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
      fireEvent.mouseDown(await screen.findByRole("button", { name: "Migliori di stanotte 3" }))
      const chiudi = await screen.findByRole("button", { name: "Chiudi la lista" })
      await waitFor(() => expect(viste).toContain(chiudi.closest("section")))
    } finally {
      Element.prototype.scrollIntoView = prima
    }
  })
})
