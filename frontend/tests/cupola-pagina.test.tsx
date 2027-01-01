// @vitest-environment jsdom
/**
 * La cupola nella pagina del Planner (tavola v139, con le scelte di Marco del 28/12/2026): le viste,
 * la barra dell'ora, «Mostra», la lista che colora il cielo, la scheda all'ora mostrata, l'avviso di
 * chi e' sotto l'orizzonte, il volo di Pianifica. Il disegno e' finto: jsdom non ha WebGL.
 */
import { act, fireEvent, screen, waitFor, within } from "@testing-library/react"
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest"

import { faseDelCielo, tonoDelCielo } from "../src/CupolaBarra"
import { domandaDelCielo } from "../src/CupolaDati"
import { chiamate, pulisci, type Voce } from "./banco"
import { CAMPO, crea, RIG } from "./banco-planner"
import { ROTTE_DEL_CIELO } from "./cupola-banco"
import { STANOTTE_PIENA } from "./dashboard-banco"
import { apriPlanner, OGGETTO } from "./planner-pagina-banco"

const { spento } = vi.hoisted(() => ({ spento: { webgl: false } }))
vi.mock("three", async (vero) => ({
  ...(await vero<typeof import("three")>()),
  WebGLRenderer: class {
    constructor() {
      if (spento.webgl) throw new Error("Error creating WebGL context.")
    }
    setPixelRatio() {}
    setClearColor() {}
    setSize() {}
    render() {}
    dispose() {}
  },
}))

beforeEach(() => {
  spento.webgl = false
  localStorage.clear()
  vi.spyOn(HTMLElement.prototype, "clientWidth", "get").mockReturnValue(1300)
  vi.spyOn(HTMLElement.prototype, "clientHeight", "get").mockReturnValue(700)
  vi.stubGlobal(
    "ResizeObserver",
    class {
      constructor(private cb: ResizeObserverCallback) {}
      observe() {
        const voce = { contentRect: { width: 1300, height: 700 } } as ResizeObserverEntry
        this.cb([voce], this as unknown as ResizeObserver)
      }
      disconnect() {}
    },
  )
})
afterEach(() => {
  vi.restoreAllMocks()
  vi.useRealTimers()
  pulisci()
})

const apri = async (indirizzo = "", porte: Record<string, Voce> = {}) => {
  await apriPlanner(`/planner?formato=desktop${indirizzo}`, { ...ROTTE_DEL_CIELO, ...porte })
  return screen.findByRole("slider", { name: "Ora della notte" }, { timeout: 5000 })
}
const vista = () =>
  within(screen.getByRole("radiogroup", { name: "Vista" }))
    .getAllByRole("radio")
    .find((v) => v.getAttribute("aria-checked") === "true")?.textContent
const segni = (classe: string) => [
  ...document.querySelectorAll<HTMLElement>(`.al-cupola__${classe}`),
]
const detta = (barra: HTMLElement) => barra.getAttribute("aria-valuetext")
const clic = (nome: string | RegExp, ruolo = "button") =>
  fireEvent.click(screen.getByRole(ruolo, { name: nome }))

describe("il cielo", () => {
  it("la Cupola col nome del sito, la legenda dei cataloghi, i numeri della lista", async () => {
    await apri()
    expect(vista()).toBe("Cupola")
    await waitFor(() => expect(segni("tu-nome")[0]?.textContent).toBe("CIMA EKAR"))
    const legenda = document.querySelector(".al-plan__riga-20")
    expect(legenda?.textContent).toContain("MessierNGCICSharpless e RCW")
    await waitFor(() => expect(segni("numero").length + segni("puntino").length).toBeGreaterThan(0))
    // each row says how it stands at the hour shown
    expect(screen.getAllByText(/^[✓✕!] (alto|basso|sotto|coperto)$/).length).toBe(3)
  })

  it("chiede gli oggetti di tutto il cielo, coi gruppi accesi", async () => {
    await apri()
    const chiesta = await waitFor(() => {
      const u = chiamate().find((x) => x.includes("/sky/objects"))
      expect(u).toBeDefined()
      return new URL(u ?? "", "http://localhost").searchParams
    })
    expect(chiesta.get("radius_deg")).toBe("180")
    expect(chiesta.getAll("group")).toHaveLength(9)
  })

  it("Dentro e Sfera; il sito si vede solo dalla Cupola", async () => {
    await apri()
    clic("Sfera", "radio")
    await waitFor(() => expect(segni("tu-nome")).toEqual([]), { timeout: 3000 })
    expect(vista()).toBe("Sfera")
    clic("Dentro", "radio")
    expect(vista()).toBe("Dentro")
  })

  it("− e +: avvicinando molto si entra", async () => {
    await apri()
    // a press during a walk does not count: under load the walk is longer, one presses again
    await waitFor(() => {
      clic("Avvicina")
      expect(vista()).toBe("Dentro")
    })
    // the walk ends before the next step counts
    await waitFor(() => expect(segni("tu-nome")).toEqual([]), { timeout: 3000 })
    await act(() => new Promise((r) => setTimeout(r, 1200)))
    clic("Allontana")
    await waitFor(() => expect(vista()).toBe("Cupola"))
  })

  it("Mostra spegne una cosa e il browser lo ricorda; i cataloghi spenti escono dalla legenda", async () => {
    await apri()
    await waitFor(() => expect(segni("costellazione").length).toBeGreaterThan(0))
    fireEvent.click(screen.getByRole("link", { name: /^Mostra/ }))
    const [cosa] = (await screen.findAllByRole("group", { name: "Cosa mostrare" })) as [HTMLElement]
    fireEvent.click(within(cosa).getByText("Costellazioni"))
    await waitFor(() => expect(segni("costellazione")).toEqual([]))
    expect(localStorage.getItem("astrolog.cupola.mostra")).toBe("constellations")
    fireEvent.click(within(cosa).getByText("Griglia"))
    expect(localStorage.getItem("astrolog.cupola.mostra")).toBe("constellations,grid")
    fireEvent.click(within(cosa).getByText("Costellazioni"))
    expect(localStorage.getItem("astrolog.cupola.mostra")).toBe("grid")
    fireEvent.click(within(cosa.parentElement as HTMLElement).getByText("Messier"))
    expect(document.querySelector(".al-plan__riga-20")?.textContent).not.toContain("Messier")
  })
})

describe("Le mie riprese", () => {
  it("la lista colora il cielo: la Sfera, gli anelli, la scala delle ore; e si torna alla Cupola", async () => {
    await apri()
    clic("Le mie riprese", "tab")
    expect(vista()).toBe("Sfera")
    await waitFor(() => expect(segni("anello").length).toBe(2), { timeout: 3000 })
    expect(document.querySelector(".al-plan__riga-20")?.textContent).toBe("2 h2 hore di posa")
    expect(segni("ore").map((x) => x.textContent)).toContain("M-31 2 h")
    clic("Migliori di stanotte", "tab")
    expect(vista()).toBe("Cupola")
    expect(document.querySelector(".al-plan__riga-20")?.textContent).toContain("Messier")
  })

  it("chi ha scelto un'altra vista ci resta", async () => {
    await apri()
    clic("Le mie riprese", "tab")
    clic("Dentro", "radio")
    clic("Migliori di stanotte", "tab")
    expect(vista()).toBe("Dentro")
  })
})

describe("l'ora", () => {
  it("di giorno parte dall'inizio del buio, e Adesso dice perche' e' spento", async () => {
    const barra = await apri()
    expect(detta(barra)).toBe("20:48, buio astronomico")
    const adesso = screen.getByRole("button", { name: "Adesso" })
    expect(adesso.getAttribute("aria-disabled")).toBe("true")
    expect(adesso.title).toBe("Adesso è giorno: la barra va dal tramonto all'alba")
    fireEvent.click(adesso)
    expect(detta(barra)).toBe("20:48, buio astronomico")
  })

  it("di notte parte da adesso, e Adesso ci riporta", async () => {
    vi.useFakeTimers({ toFake: ["Date"], now: new Date("2026-09-30T21:15:20+02:00") })
    const barra = await apri()
    expect(detta(barra)).toBe("21:15, buio astronomico")
    clic("Un'ora dopo")
    expect(detta(barra)).toBe("22:15, buio astronomico")
    clic("Adesso")
    expect(detta(barra)).toBe("21:15, buio astronomico")
  })

  it("le frecce, la pagina e i capi, mai fuori dalla notte", async () => {
    const barra = await apri()
    const tasto = (key: string) => {
      fireEvent.keyDown(barra, { key })
      return detta(barra)?.slice(0, 5)
    }
    expect(["ArrowRight", "ArrowLeft", "PageUp", "PageDown", "Home", "PageDown", "End"].map(tasto)).toEqual([
      "20:53", "20:48", "21:48", "20:48", "18:30", "18:30", "07:30",
    ]) // prettier-ignore
    expect(tasto("a")).toBe("07:30")
    clic("Un'ora prima")
    expect(detta(barra)).toBe("06:30, crepuscolo nautico")
  })

  it("la barra segue il dito, solo premuto", async () => {
    const barra = await apri()
    barra.getBoundingClientRect = () => ({ left: 100, width: 780 }) as DOMRect
    const dito = (tipo: "pointerDown" | "pointerMove" | "pointerUp", clientX: number) => {
      fireEvent[tipo](barra, { clientX, pointerId: 1 })
      return detta(barra)?.slice(0, 5)
    }
    // thirteen hours over 780 px: a px a minute
    expect(dito("pointerMove", 500)).toBe("20:48")
    expect(dito("pointerDown", 160)).toBe("19:30")
    expect(dito("pointerMove", 220)).toBe("20:30")
    expect(dito("pointerMove", 0)).toBe("18:30")
    dito("pointerUp", 0)
    expect(dito("pointerMove", 500)).toBe("18:30")
  })

  it("la notte scorre, si ferma a mano e alla fine; da finita riparte dall'inizio", async () => {
    const barra = await apri()
    clic("Fai scorrere la notte")
    await waitFor(() => expect(detta(barra)?.slice(0, 5)).not.toBe("20:48"))
    clic("Ferma il cielo")
    const ferma = detta(barra)
    await act(() => new Promise((r) => setTimeout(r, 200)))
    expect(detta(barra)).toBe(ferma)
    fireEvent.keyDown(barra, { key: "End" })
    fireEvent.keyDown(barra, { key: "ArrowLeft" })
    clic("Fai scorrere la notte")
    await waitFor(() => expect(detta(barra)?.slice(0, 5)).toBe("07:30"))
    expect(await screen.findByRole("button", { name: "Fai scorrere la notte" })).toBeDefined()
    clic("Fai scorrere la notte")
    expect(detta(barra)?.slice(0, 2)).toBe("18")
  })

  it("dice la notte, il buio e la Luna quando e' su; sotto, le ore del sito", async () => {
    const barra = await apri()
    const testo = () => barra.closest(".al-plan__strato-13")?.textContent
    expect(testo()).toContain("mercoledì 30 settembre · buio 20:48–05:48")
    expect(testo()).not.toContain("Luna")
    fireEvent.keyDown(barra, { key: "End" })
    expect(testo()).toContain("Luna 62% sopra")
    expect(barra.querySelectorAll("[data-luna=su]")).toHaveLength(1)
    const ore = [...(barra.nextElementSibling?.children ?? [])].map((x) => x.textContent)
    expect(ore).toEqual([
      "19",
      "20",
      "21",
      "22",
      "23",
      "00",
      "01",
      "02",
      "03",
      "04",
      "05",
      "06",
      "07",
    ])
  })

  it("le parole e i colori del cielo", () => {
    const fasce = STANOTTE_PIENA.sky_bands as unknown as Parameters<typeof faseDelCielo>[0]
    const alle = (h: string) => faseDelCielo(fasce, Date.parse(h))
    expect(alle("2026-09-30T19:20:00+02:00")).toBe("crepuscolo civile")
    expect(alle("2026-10-02T19:20:00+02:00")).toBe("giorno")
    expect(faseDelCielo([], 0)).toBe("")
    expect(tonoDelCielo(20)).toBe("var(--volta-1)")
    expect(tonoDelCielo(-30)).toBe("var(--volta-8)")
    expect(tonoDelCielo(5)).toBe("color-mix(in srgb, var(--volta-1) 50.0%, var(--volta-2))")
  })
})

describe("l'oggetto scelto", () => {
  // from the bench's sky at 20:48 M 31 is high; the object's own hours are the backend's
  const scheda = () => screen.findByRole("complementary", { name: "Scheda di M 31" })

  it("la scheda dice dov'e' all'ora mostrata, la curva la segna, il cielo lo cerchia", async () => {
    const barra = await apri("&sel=m-31")
    const s = await scheda()
    expect(within(s).getByText(/^alto alle 20:48, verso /)).toBeDefined()
    expect(within(s).getByText("✓ alto")).toBeDefined()
    await waitFor(() => expect(segni("mirino")).toHaveLength(1))
    expect(segni("percorso")).toHaveLength(3)
    const segno = () => s.querySelector("[data-ora=mostrata]")?.getAttribute("x1")
    const prima = segno()
    fireEvent.keyDown(barra, { key: "PageUp" })
    expect(within(s).getByText(/^alto alle 21:48, verso /)).toBeDefined()
    expect(Number(segno())).toBeGreaterThan(Number(prima))
    // out of the track the backend drew there is nothing to mark
    fireEvent.keyDown(barra, { key: "End" })
    expect(segno()).toBeUndefined()
  })

  it("Pianifica vola e poi apre l'inquadratura; tornando si e' di nuovo sulla Cupola", async () => {
    await apri("&sel=m-31", {
      "/api/v1/gear": { stato: 200, corpo: { rigs: [RIG] } },
      "POST /api/v1/planner/object/m-31/frame": { stato: 200, corpo: CAMPO },
      "POST /api/v1/planner/object/m-31/create": { stato: 200, corpo: crea() },
      "/api/v1/planner/sensors": { stato: 200, corpo: { groups: [] } },
      "/api/v1/sky/maps": { stato: 200, corpo: { maps: [] } },
    })
    // the flight needs the engine: without it the frame opens at once
    await waitFor(() => expect(screen.queryByText("Preparo il cielo…")).toBeNull())
    clic("Pianifica")
    const piano = () => new URLSearchParams(window.location.search).get("piano")
    expect(piano()).toBeNull()
    await waitFor(() => expect(piano()).toBe("m-31"), { timeout: 6000 })
    fireEvent.click(await screen.findByRole("button", { name: /Cielo$/ }))
    await screen.findByRole("slider", { name: "Ora della notte" })
    expect(vista()).toBe("Cupola")
  }, 15000)

  it("tornare alla lista durante il volo lo annulla: l'inquadratura non si apre", async () => {
    await apri("&sel=m-31")
    const s = await scheda()
    clic("Pianifica")
    fireEvent.click(within(s).getByRole("button", { name: /Lista$/ }))
    // longer than the flight, 3400 ms
    await act(() => new Promise((r) => setTimeout(r, 3700)))
    const dopo = new URLSearchParams(window.location.search)
    expect([dopo.get("sel"), dopo.get("piano")]).toEqual([null, null])
    // the sky is back where it was, not at the end of the flight
    expect(vista()).toBe("Cupola")
    await waitFor(() => expect(segni("tu-nome")).toHaveLength(1))
  }, 15000)

  it("chiedere una vista durante il volo lo annulla", async () => {
    await apri("&sel=m-31")
    await scheda()
    clic("Pianifica")
    clic("Sfera", "radio")
    await act(() => new Promise((r) => setTimeout(r, 3700)))
    expect(new URLSearchParams(window.location.search).get("piano")).toBeNull()
    expect(vista()).toBe("Sfera")
  }, 15000)

  it("un clic sul cielo vuoto chiude la scheda", async () => {
    await apri("&sel=m-31")
    await scheda()
    const tela = document.querySelector(".al-cupola__tela")
    await waitFor(() => expect(segni("mirino")).toHaveLength(1))
    fireEvent.pointerDown(tela as Element, { clientX: 5, clientY: 5, pointerId: 1 })
    fireEvent.pointerUp(tela as Element, { clientX: 5, clientY: 5, pointerId: 1 })
    await waitFor(() =>
      expect(screen.queryByRole("complementary", { name: "Scheda di M 31" })).toBeNull(),
    )
  })
})

describe("chi e' sotto l'orizzonte", () => {
  const acrux = (altro: object = {}) => ({
    "/api/v1/planner/object/m-31": {
      stato: 200,
      corpo: { ...OGGETTO, row: { ...OGGETTO.row, ra_deg: 186.65, dec_deg: -63.1 }, ...altro },
    },
  })

  it("lo dice, porta all'ora in cui e' piu' alto, o alla Sfera", async () => {
    const barra = await apri("&sel=m-31", acrux())
    const avviso = await screen.findByText("M 31 alle 20:48 è sotto l'orizzonte")
    expect(avviso.nextElementSibling?.textContent).toBe("Stanotte sale fino a 72° alle 01:10.")
    expect(screen.getByText("sotto l'orizzonte alle 20:48")).toBeDefined()
    clic("Vai alle 01:10")
    expect(detta(barra)?.slice(0, 5)).toBe("01:10")
    clic("Cercalo sulla sfera")
    expect(vista()).toBe("Sfera")
    expect(screen.queryByText(/è sotto l'orizzonte$/)).toBeNull()
  })

  it("chi non sale mai non ha un'ora; l'avviso chiuso resta chiuso", async () => {
    const mai = { at: "2026-10-01T01:10:00+02:00", altitude_deg: -20, azimuth_deg: 0, toward: "n" }
    await apri("&sel=m-31", acrux({ highest: mai }))
    expect(await screen.findByText("M 31 stanotte non sale sopra l'orizzonte")).toBeDefined()
    expect(screen.getByText("Sotto l'orizzonte per tutto il buio.")).toBeDefined()
    expect(screen.queryByRole("button", { name: /^Vai alle/ })).toBeNull()
    clic("Chiudi")
    expect(screen.queryByText(/non sale sopra l'orizzonte$/)).toBeNull()
  })

  it("con le ore ancora da scrivere dice solo dov'e' adesso", async () => {
    await apri("&sel=m-31", acrux({ highest: null, state: "stale" }))
    expect(await screen.findByText("M 31 alle 20:48 è sotto l'orizzonte")).toBeDefined()
    expect(screen.queryByText("Sotto l'orizzonte per tutto il buio.")).toBeNull()
  })

  it("Pianifica apre subito: non c'e' dove volare", async () => {
    await apri("&sel=m-31", acrux())
    clic("Pianifica")
    expect(new URLSearchParams(window.location.search).get("piano")).toBe("m-31")
  })
})

describe("quando il cielo non c'e'", () => {
  const apriSenza = (porte: Record<string, Voce>) =>
    apriPlanner("/planner?formato=desktop", { ...ROTTE_DEL_CIELO, ...porte })

  it("senza WebGL lo dice, la lista resta", async () => {
    spento.webgl = true
    await apri()
    expect(
      await screen.findByText("Il cielo in 3D non si disegna: questo browser ha WebGL spento."),
    ).toBeDefined()
    expect(screen.getByRole("button", { name: "Riduci la lista" })).toBeDefined()
  })

  it("se il cielo fisso non arriva lo dice, e Riprova lo richiede", async () => {
    await apriSenza({ "/api/v1/sky/chart": { stato: 500, corpo: {} } })
    expect(await screen.findByText("AstroLog non risponde, riprova.")).toBeDefined()
    const prima = chiamate().filter((u) => u.includes("/sky/chart")).length
    clic("Riprova")
    await waitFor(() =>
      expect(chiamate().filter((u) => u.includes("/sky/chart")).length).toBe(prima + 1),
    )
  })

  it("se gli oggetti o le mie ore non arrivano lo dice la legenda, con Riprova", async () => {
    const guasto = { stato: 500, corpo: {} }
    await apri("", { "/api/v1/sky/shot": guasto, "/api/v1/sky/objects": guasto })
    expect(await screen.findByText("Oggetti del catalogo non disponibili")).toBeDefined()
    clic("Le mie riprese", "tab")
    expect(await screen.findByText("AstroLog non risponde, riprova.")).toBeDefined()
    const prima = chiamate().filter((u) => u.includes("/sky/shot")).length
    clic("Riprova")
    await waitFor(() =>
      expect(chiamate().filter((u) => u.includes("/sky/shot")).length).toBe(prima + 1),
    )
  })

  it("con la notte ancora da scrivere si prepara;senza sito tace, che lo dice la pagina", async () => {
    await apriPlanner()
    expect(await screen.findByText("Preparo il cielo…")).toBeDefined()
    pulisci()
    await apriSenza({
      "/api/v1/tonight": { stato: 200, corpo: { ...STANOTTE_PIENA, chart: null } },
    })
    await screen.findByRole("button", { name: "Riduci la lista" })
    await waitFor(() => expect(screen.queryByText("Preparo il cielo…")).toBeNull())
    expect(screen.queryByRole("slider", { name: "Ora della notte" })).toBeNull()
  })

  it("sul telefono la cupola non si chiede", async () => {
    await apriPlanner("/planner?formato=telefono", ROTTE_DEL_CIELO)
    await screen.findByRole("button", { name: "Trova un oggetto" })
    expect(chiamate().filter((u) => u.includes("/sky/"))).toEqual([])
  })
})

describe("gli oggetti da chiedere", () => {
  const s = { spenti: [], quanti: 50 }

  it("da fuori tutto il cielo; da vicino il pezzo che si vede, a scatti", () => {
    const tutto = domandaDelCielo({ ra: 10, dec: 5, raggio: 180, gradiPerPx: 0.15 }, s)
    expect(tutto).toMatchObject({ ra_deg: 0, dec_deg: 0, radius_deg: 180 })
    const v = (ra: number) => domandaDelCielo({ ra, dec: 40, raggio: 8, gradiPerPx: 0.01 }, s)
    expect(v(83.8)).toMatchObject({ ra_deg: 84, dec_deg: 40, radius_deg: 12, spacing_deg: 1.5 })
    // a little further asks the same thing
    expect(v(84.9)).toEqual(v(83.8))
    expect(v(359.9).ra_deg).toBe(360)
  })

  it("«Quanti oggetti» e i cataloghi spenti sono quelli della foto", () => {
    const da = { ra: 0, dec: 0, raggio: 180, gradiPerPx: 0.15 }
    const meno = domandaDelCielo(da, { spenti: ["ngc"], quanti: 12.5 })
    expect(meno.spacing_deg).toBeCloseTo(2 * (domandaDelCielo(da, s).spacing_deg ?? 0))
    expect(meno.group).not.toContain("ngc")
  })

  it("alla vista piu' stretta ci sono tutti", () => {
    const stretta = domandaDelCielo({ ra: 0, dec: 89.9, raggio: 0.2, gradiPerPx: 0.0003 }, s)
    expect(stretta.spacing_deg).toBe(0)
    expect(stretta.dec_deg).toBeLessThanOrEqual(90)
  })
})
