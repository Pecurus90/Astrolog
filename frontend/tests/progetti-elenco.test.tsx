// @vitest-environment jsdom
/**
 * L'**elenco dei Progetti** (tavola v139, `gruppi` 190-210): lo scheletro mentre legge, l'errore,
 * il vuoto, i gruppi con le loro righe, la ricerca, l'ordine, i gruppi chiusi a tre righe e il
 * progetto scelto nell'indirizzo.
 */
import { fireEvent, screen, waitFor, within } from "@testing-library/react"
import { afterEach, describe, expect, it } from "vitest"

import { chiamate, pulisci } from "./banco"
import { type Campi, apri, cartaDi, progetti, riga, scheda } from "./progetti-banco"

afterEach(pulisci)

const testoDi = (el: Element | null): string | null => el?.textContent ?? null
const elenco = () => screen.findByRole("region", { name: "Elenco dei progetti" })
/** The list's rows, as the names they show. */
const nomi = (dentro: HTMLElement) =>
  [...dentro.querySelectorAll(".al-prog__griglia-1 b.al-prog__taglia")].map((n) => n.textContent)
/** A group's block in the list, by its header. */
const gruppo = (dentro: HTMLElement, testa: RegExp): HTMLElement =>
  within(dentro).getByText(testa).closest(".al-colonna.al-spazio-2") as HTMLElement
const rigaDi = (dentro: HTMLElement, nome: string): HTMLElement =>
  within(dentro).getByText(nome, { selector: "b.al-prog__taglia" }).closest("a") as HTMLElement

const ATTESA = riga({
  id: 2,
  catalog_slug: "m-101",
  object_name: "M 101",
  common_name: null,
  group: "waiting",
  next_night: null,
  back_month: 3,
})
const FERMO = riga({
  id: 3,
  catalog_slug: "m-51",
  object_name: "M 51",
  common_name: null,
  group: "stalled",
  next_night: null,
  stalled: { since: "2025-01-10", first_month: "2026-01", last_month: "2026-04", for_months: 17 },
})
const FINITO = riga({
  id: 4,
  catalog_slug: "m-45",
  object_name: "M 45",
  common_name: null,
  group: "finished",
  next_night: null,
  finished_at: "2026-02-12T20:00:00+00:00",
})

/** `n` waiting rows, ids from 2, each its last night a day later than the one before. */
const inAttesa = (n: number): Campi[] =>
  Array.from({ length: n }, (_, i) =>
    riga({
      id: i + 2,
      catalog_slug: `ngc-${String(i)}`,
      object_name: `NGC ${String(i + 1)}`,
      common_name: null,
      group: "waiting",
      next_night: null,
      back_month: 3,
      last_night: `2026-0${String(i + 1)}-01`,
    }),
  )

describe("mentre legge, se non risponde, se e' vuoto", () => {
  it("lo scheletro ha la forma della pagina", async () => {
    progetti([riga()], {
      porte: {
        "/api/v1/projects": { stato: 200, corpo: {}, attesa: new Promise(() => undefined) },
      },
    })
    await apri()
    const stato = await waitFor(() => {
      const s = within(screen.getByRole("main"))
        .getAllByRole("status", { name: "Caricamento…" })
        .find((x) => x.querySelector(".al-c-scheletro__carta"))
      if (!s) throw new Error("scheletro della pagina")
      return s
    })
    // each measure at the nearest step of the sheet scale (Scheletro v139)
    expect(stato.dataset.gap).toBe("s-5")
    const carte = [...stato.querySelectorAll(".al-c-scheletro__carta")] as HTMLElement[]
    expect(carte.map((c) => `${c.dataset.col}|${c.dataset.h}`)).toEqual(["1|z-480", "2|z-480"])
    const blocchi = (c: HTMLElement) =>
      ([...c.querySelectorAll(".al-c-scheletro__blocco-3")] as HTMLElement[]).map(
        (b) =>
          `${b.dataset.h}|${b.dataset.w}|${b.classList.contains("al-c-scheletro__tondo")}|${b.dataset.flex}`,
      )
    expect(blocchi(carte[0] as HTMLElement)).toEqual([
      "s-7|undefined|true|undefined",
      "s-4|z-128|false|undefined",
      "s-9|undefined|false|undefined",
      "s-9|undefined|false|undefined",
      "s-9|undefined|false|undefined",
      "undefined|undefined|false|1",
    ])
    expect(blocchi(carte[1] as HTMLElement)).toEqual([
      "s-7|z-200|false|undefined",
      "z-160|z-160|true|undefined",
      "undefined|undefined|false|1",
    ])
    const riga2 = carte[1]?.querySelector(".al-c-scheletro__gruppo") as HTMLElement
    expect(riga2.dataset.tra).toBe("tra")
    expect(testoDi(riga2.querySelector(".al-testo--tenue"))).toBe("Caricamento…")
  })

  it("se l'API non risponde lo dice, e Riprova rilegge", async () => {
    progetti([], { porte: { "/api/v1/projects": { stato: 500, corpo: { detail: "no" } } } })
    await apri()
    expect(await screen.findByText("AstroLog non risponde, riprova.")).toBeDefined()
    expect(
      screen.getByText("Nessun dato è cambiato. Se non torna, riavvia AstroLog."),
    ).toBeDefined()
    expect(screen.queryByRole("region", { name: "Elenco dei progetti" })).toBeNull()
    const prima = chiamate().filter((u) => u.endsWith("/api/v1/projects")).length
    fireEvent.click(screen.getByRole("button", { name: "Riprova" }))
    await waitFor(() =>
      expect(chiamate().filter((u) => u.endsWith("/api/v1/projects")).length).toBe(prima + 1),
    )
  })

  it("vuoto: il segno, le parole e il Planner, senza elenco ne' sottotitolo", async () => {
    progetti([])
    await apri()
    const vuoto = await screen.findByRole("region", { name: "Nessun progetto" })
    expect(vuoto.dataset.pad).toBe("s-7")
    expect(vuoto.dataset.allinea).toBe("flex-start")
    expect(testoDi(vuoto.querySelector(".al-comune__tondo-12"))).toBe("◉")
    expect(testoDi(vuoto.querySelector(".al-testo--titolo.al-testo--forte"))).toBe(
      "Nessun progetto ancora.",
    )
    expect(screen.queryByRole("region", { name: "Elenco dei progetti" })).toBeNull()
    expect(document.querySelector(".al-comune__riga-64")).toBeNull()
    const planner = within(vuoto).getByRole("link", { name: "Apri il Planner" })
    expect(planner.getAttribute("href")).toBe("/planner")
    fireEvent.click(planner)
    await waitFor(() => expect(window.location.pathname).toBe("/planner"))
  })
})

describe("la domanda della prima scansione", () => {
  it("non c'e' senza oggetti da chiedere, ne' dopo Decido dopo", async () => {
    progetti([riga()], { offers: { asked: 0, later: false } })
    await apri()
    await elenco()
    expect(screen.queryByRole("region", { name: "Prima scansione finita" })).toBeNull()
    pulisci()
    progetti([riga()], { offers: { asked: 2, later: true } })
    await apri()
    await elenco()
    expect(screen.queryByRole("region", { name: "Prima scansione finita" })).toBeNull()
    pulisci()
    progetti([riga()], { offers: { asked: 1, later: false } })
    await apri()
    const c = within(await screen.findByRole("region", { name: "Prima scansione finita" }))
    expect(c.getByText(/^1 oggetto già ripreso\./)).toBeDefined()
  })
})

describe("i gruppi e le righe", () => {
  it("il sottotitolo conta i progetti e quelli in corso", async () => {
    progetti([riga(), ATTESA, FERMO, FINITO])
    await apri()
    expect(testoDi(await screen.findByText(/progetti, /))).toBe("4 progetti, 1 in corso")
    pulisci()
    progetti([ATTESA])
    await apri()
    expect(testoDi(await screen.findByText(/progetto, /))).toBe("1 progetto, 0 in corso")
  })

  it("ogni gruppo ha la sua testa e le sue parole quando e' vuoto", async () => {
    progetti([riga(), FERMO])
    await apri()
    const l = await elenco()
    // board v139: the head is the group and its count, no note under it
    expect([...l.querySelectorAll(".al-prog__riga-4")].map((t) => t.textContent)).toEqual([
      "IN CORSO · 1",
      "IN ATTESA · 0",
      "FERMI · 1",
      "FINITI · 0",
      "SISTEMA SOLARE · 0",
    ])
    expect([...l.querySelectorAll(".al-prog__blocco-9")].map((v) => v.textContent)).toEqual([
      "Nessun progetto fuori dai mesi buoni.",
      "Nessun progetto finito.",
      "Nessun corpo salvato dal Planner.",
    ])
    pulisci()
    progetti([ATTESA, FINITO])
    await apri()
    const l2 = await elenco()
    expect([...l2.querySelectorAll(".al-prog__blocco-9")].map((v) => v.textContent)).toEqual([
      "Nessun progetto nei suoi mesi buoni.",
      "Nessun progetto fermo.",
      "Nessun corpo salvato dal Planner.",
    ])
  })

  it("le ore annunciate dal plugin: due pillole nella riga, la notte e i filtri nella scheda", async () => {
    const r = riga({ provisional_s: 1800, not_found_s: 4800 })
    const persa = {
      night_date: "2026-09-20",
      filters: [
        { filter_name: "Hα", passband: "HA" },
        { filter_name: "OIII", passband: "OIII" },
      ],
    }
    progetti([r], { schede: { 1: scheda(r, { not_found: [persa] }) } })
    await apri("/progetti?p=1")
    const pillole = rigaDi(await elenco(), "M 42").querySelectorAll(".al-ore-provvisorie")
    expect([...pillole].map((x) => x.textContent)).toEqual([
      "30 min provvisori",
      "1 h 20 non trovate",
    ])
    expect(pillole[1]?.className).toContain("al-ore-provvisorie--non-trovate")
    const carta = await cartaDi()
    expect(testoDi(carta.querySelector(".al-prog__provvisorie"))).toBe("30 min provvisori")
    expect(
      await within(carta).findByText("Hα e OIII, notte del 20 settembre: non sono nei file."),
    ).toBeTruthy()
    const apriNotti = within(carta).getByRole("link", { name: "Apri Notti" })
    expect(apriNotti.getAttribute("href")).toBe("/notti")
  })

  it("senza ore annunciate nessuna pillola e nessun avviso", async () => {
    progetti([riga({ provisional_s: 0, not_found_s: 0 })])
    await apri("/progetti?p=1")
    await cartaDi()
    expect(document.querySelector(".al-ore-provvisorie")).toBeNull()
    expect(screen.queryByRole("link", { name: "Apri Notti" })).toBeNull()
  })

  it("una riga: anello, nome, setup, barra dei filtri, stato e ore", async () => {
    progetti([
      riga({
        bar: [
          {
            filter_key: "ha",
            filter_name: "Hα",
            passband: "HA",
            done_s: 12600,
            goal_s: 18000,
            done_pct: 70,
          },
          {
            filter_key: "x",
            filter_name: "X",
            passband: null,
            done_s: 6000,
            goal_s: null,
            done_pct: null,
          },
        ],
      }),
      riga({
        id: 2,
        catalog_slug: "m-1",
        object_name: "M 1",
        common_name: null,
        rig_title: null,
        bar: [],
        over_s: 3600,
        goal_reached: true,
        done_pct: 113,
      }),
      { ...FERMO, done_s: 0, missing_s: 0 },
    ])
    await apri()
    const l = await elenco()
    const r1 = rigaDi(l, "M 42")
    expect(r1.getAttribute("aria-current")).toBe("true")
    expect(r1.classList.contains("al-prog__griglia-1")).toBe(true)
    const tondo = r1.querySelector(".al-prog__tondo-3") as HTMLElement
    expect(tondo.style.getPropertyValue("--sfondo")).toBe(
      "conic-gradient(var(--anello) 0 65%, var(--traccia) 65% 100%)",
    )
    const dentro = r1.querySelector(".al-prog__tondo-4") as HTMLElement
    expect(dentro.textContent).toBe("65%")
    expect(dentro.dataset.grande).toBeUndefined()
    const [nome, setup] = r1.querySelectorAll(".al-prog__taglia")
    expect(testoDi(nome ?? null)).toBe("M 42")
    expect(testoDi(setup ?? null)).toBe("Rifrattore 80 · Mono 26")
    // each piece its share of the goal (`segs`, 193): 12600 s and 6000 s of 28800
    const pezzi = [...r1.querySelectorAll(".al-prog__barra > span")] as HTMLElement[]
    expect(
      pezzi.map((p) => [
        p.style.getPropertyValue("--prog-width"),
        p.style.getPropertyValue("--sfondo"),
      ]),
    ).toEqual([
      ["43.75%", "var(--filtro-0)"],
      ["20.83%", "transparent"],
    ])
    const stato = r1.querySelector(".al-prog__blocco-7") as HTMLElement
    expect(stato.textContent).toBe("prossima: sab 5 · 4 h 45 visibili")
    expect(stato.dataset.fermo).toBeUndefined()
    expect(testoDi(r1.querySelector(".al-prog__colonna-5 b"))).toBe("5 h 10")
    const sotto = r1.querySelector(".al-prog__testo-11") as HTMLElement
    expect(sotto.textContent).toBe("di 8 h")
    expect(sotto.dataset.oltre).toBeUndefined()

    const r2 = rigaDi(l, "M 1")
    expect(r2.getAttribute("aria-current")).toBeNull()
    const dentro2 = r2.querySelector(".al-prog__tondo-4") as HTMLElement
    expect(dentro2.textContent).toBe("✓")
    expect(dentro2.dataset.grande).toBe("true")
    expect(testoDi(r2.querySelectorAll(".al-prog__taglia")[1] ?? null)).toBe("")
    expect(r2.querySelector(".al-prog__barra")).toBeNull()
    const sotto2 = r2.querySelector(".al-prog__testo-11") as HTMLElement
    expect(sotto2.textContent).toBe("+ 1 h")
    expect(sotto2.dataset.oltre).toBe("true")

    const r3 = rigaDi(l, "M 51")
    // nothing done: no bar even with filters
    expect(r3.querySelector(".al-prog__barra")).toBeNull()
    expect((r3.querySelector(".al-prog__blocco-7") as HTMLElement).dataset.fermo).toBe("true")
  })

  it("una riga senza percentuale ha l'anello col segno grande", async () => {
    progetti([riga({ goal_s: null, done_pct: null })])
    await apri()
    const dentro = rigaDi(await elenco(), "M 42").querySelector(".al-prog__tondo-4") as HTMLElement
    expect(dentro.textContent).toBe("—")
    expect(dentro.dataset.grande).toBe("true")
  })

  it("toccare una riga la sceglie: l'indirizzo e la scheda cambiano", async () => {
    progetti([riga(), ATTESA])
    await apri()
    const l = await elenco()
    expect(await cartaDi("M 42")).toBeDefined()
    fireEvent.click(rigaDi(l, "M 101"))
    await waitFor(() => expect(window.location.search).toBe("?p=2"))
    expect(await cartaDi("M 101")).toBeDefined()
    expect(rigaDi(l, "M 101").getAttribute("aria-current")).toBe("true")
    expect(rigaDi(l, "M 42").getAttribute("aria-current")).toBeNull()
    expect(screen.queryByRole("region", { name: "M 42" })).toBeNull()
  })

  it("il progetto appena creato porta l'anello d'accento finche' non se ne sceglie un altro", async () => {
    progetti([riga(), ATTESA])
    await apri("/progetti?p=2&nuovo=1")
    const l = await elenco()
    expect(rigaDi(l, "M 101").dataset.evidenza).toBe("true")
    expect(rigaDi(l, "M 42").dataset.evidenza).toBeUndefined()
    fireEvent.click(rigaDi(l, "M 42"))
    await waitFor(() => expect(window.location.search).toBe("?p=1"))
    expect(rigaDi(l, "M 101").dataset.evidenza).toBeUndefined()
  })

  it("l'indirizzo sceglie il progetto; uno che non c'e' apre il primo", async () => {
    progetti([riga(), ATTESA])
    await apri("/progetti?p=2")
    expect(await cartaDi("M 101")).toBeDefined()
    pulisci()
    progetti([riga(), ATTESA])
    await apri("/progetti?p=99")
    expect(await cartaDi("M 42")).toBeDefined()
    pulisci()
    progetti([ATTESA, riga()])
    await apri("/progetti?p=abc")
    expect(await cartaDi("M 101")).toBeDefined()
  })

  it("senza sito di casa: l'avviso porta ai siti, e la scheda non dice la prossima notte", async () => {
    progetti([riga()], { casa: null })
    await apri()
    expect(await screen.findByText("Nessun sito")).toBeDefined()
    const notti = await screen.findByRole("region", { name: "Le notti" })
    expect(within(notti).getByText("serve il sito di casa")).toBeDefined()
    fireEvent.click(screen.getByRole("button", { name: "Aggiungi sito" }))
    await waitFor(() => expect(window.location.pathname).toBe("/impostazioni/siti"))
  })

  it("col sito di casa niente avviso, e la prossima notte c'e'", async () => {
    progetti([riga()])
    await apri()
    const notti = await screen.findByRole("region", { name: "Le notti" })
    expect(within(notti).getByText("sabato 5 dicembre")).toBeDefined()
    expect(screen.queryByText("Nessun sito")).toBeNull()
  })
})

describe("cerca e ordina", () => {
  it("la ricerca filtra le righe; nessuna trovata lo dice, anche gruppo per gruppo", async () => {
    progetti([riga(), ATTESA, FERMO])
    await apri()
    const l = await elenco()
    const cerca = within(l).getByRole("searchbox", { name: "Cerca un progetto" })
    expect(cerca.getAttribute("placeholder")).toBe("Cerca un progetto")
    expect(cerca.className).toBe("al-campo al-campo--tondo")
    fireEvent.change(cerca, { target: { value: "  m 101 " } })
    expect(nomi(l)).toEqual(["M 101"])
    expect(l.querySelector(".al-prog__blocco-5")).toBeNull()
    expect([...l.querySelectorAll(".al-prog__blocco-9")].map((v) => v.textContent)).toEqual([
      "Nessuno in questo gruppo.",
      "Nessuno in questo gruppo.",
      "Nessuno in questo gruppo.",
      "Nessuno in questo gruppo.",
    ])
    fireEvent.change(cerca, { target: { value: " zzz " } })
    expect(testoDi(l.querySelector(".al-prog__blocco-5"))).toBe("Nessun risultato per «zzz».")
    fireEvent.change(cerca, { target: { value: "   " } })
    expect(l.querySelector(".al-prog__blocco-5")).toBeNull()
    expect(nomi(l)).toEqual(["M 42", "M 101", "M 51"])
    expect([...l.querySelectorAll(".al-prog__blocco-9")].map((v) => v.textContent)).toEqual([
      "Nessun progetto finito.",
      "Nessun corpo salvato dal Planner.",
    ])
  })

  it("l'ordine nei gruppi: data, ore che mancano, nome", async () => {
    progetti([
      riga({ id: 2, object_name: "M 9", missing_s: 100, last_night: "2026-11-01" }),
      riga({ id: 3, object_name: "M 42", missing_s: 9000, last_night: "2026-09-01" }),
      riga({ id: 4, object_name: "M 13", missing_s: 500, last_night: "2026-10-01" }),
    ])
    await apri()
    const l = await elenco()
    const ordine = within(l).getByRole("combobox", { name: "Ordine nei gruppi" })
    expect(ordine.className).toBe("al-tendina al-tendina--tondo al-prog__ordine")
    expect(
      [...ordine.querySelectorAll("option")].map((o) => [o.getAttribute("value"), o.textContent]),
    ).toEqual([
      ["data", "Data"],
      ["manca", "Ore che mancano"],
      ["nome", "Nome"],
    ])
    expect(nomi(l)).toEqual(["M 9", "M 13", "M 42"])
    fireEvent.change(ordine, { target: { value: "manca" } })
    expect(nomi(l)).toEqual(["M 42", "M 13", "M 9"])
    fireEvent.change(ordine, { target: { value: "nome" } })
    expect(nomi(l)).toEqual(["M 9", "M 13", "M 42"])
  })
})

describe("un gruppo chiuso a tre righe", () => {
  it("oltre tre righe mostra le prime tre e un gesto per tutte, avanti e indietro", async () => {
    progetti([riga(), ...inAttesa(5)])
    await apri()
    const l = await elenco()
    const attesa = gruppo(l, /^IN ATTESA · 5$/)
    expect(nomi(attesa)).toEqual(["NGC 5", "NGC 4", "NGC 3"])
    const tutti = within(attesa).getByRole("link", { name: "Mostra tutti · 5" })
    expect(tutti.getAttribute("aria-expanded")).toBe("false")
    fireEvent.click(tutti)
    expect(nomi(attesa)).toEqual(["NGC 5", "NGC 4", "NGC 3", "NGC 2", "NGC 1"])
    const meno = within(attesa).getByRole("link", { name: "Mostra meno" })
    expect(meno.getAttribute("aria-expanded")).toBe("true")
    fireEvent.click(meno)
    expect(nomi(attesa)).toEqual(["NGC 5", "NGC 4", "NGC 3"])
  })

  it("tre righe o meno, In corso, o una ricerca: tutte, senza il gesto", async () => {
    progetti([...inAttesa(3), riga({ id: 9 }), riga({ id: 8 }), riga({ id: 7 }), riga({ id: 6 })])
    await apri()
    const l = await elenco()
    expect(nomi(gruppo(l, /^IN ATTESA · 3$/))).toHaveLength(3)
    expect(nomi(gruppo(l, /^IN CORSO · 4$/))).toHaveLength(4)
    expect(within(l).queryByRole("link", { name: /Mostra/ })).toBeNull()
    pulisci()
    progetti([riga(), ...inAttesa(4)])
    await apri()
    const l2 = await elenco()
    expect(within(l2).getByRole("link", { name: "Mostra tutti · 4" })).toBeDefined()
    fireEvent.change(within(l2).getByRole("searchbox"), { target: { value: "ngc" } })
    expect(nomi(gruppo(l2, /^IN ATTESA · 4$/))).toHaveLength(4)
    expect(within(l2).queryByRole("link", { name: /Mostra/ })).toBeNull()
  })

  it("il progetto scelto resta visibile anche nel gruppo chiuso", async () => {
    progetti([riga(), ...inAttesa(5)])
    await apri("/progetti?p=2")
    const l = await elenco()
    expect(nomi(gruppo(l, /^IN ATTESA · 5$/))).toEqual(["NGC 5", "NGC 4", "NGC 3", "NGC 1"])
  })
})
