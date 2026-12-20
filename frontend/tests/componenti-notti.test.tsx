// @vitest-environment jsdom
/**
 * The six bricks of the Nights page (Striscia, CalendarioNotti, Filtri, BarraFiltri, Ripresa,
 * Luna): delivery classes, words from t(), roles and aria. Colour is not tested: jsdom has no cascade.
 */
import { fireEvent, render, screen } from "@testing-library/react"
import { afterEach, describe, expect, it, vi } from "vitest"

import { BarraFiltri } from "../src/componenti/BarraFiltri"
import { CalendarioNotti } from "../src/componenti/CalendarioNotti"
import { Eventi } from "../src/componenti/Eventi"
import { Filtri } from "../src/componenti/Filtri"
import { Luna } from "../src/componenti/Luna"
import { Ripresa } from "../src/componenti/Ripresa"
import { Striscia } from "../src/componenti/Striscia"
import { t } from "../src/i18n"
import { pulisci } from "./banco"

afterEach(pulisci)

describe("Ripresa", () => {
  it("says the shooting in words, the sign hidden", () => {
    render(<Ripresa tipo="larga" testo="Tutta la notte banda larga" />)
    const ripresa = screen.getByRole("img")
    expect(ripresa.className).toBe("al-riga al-spazio-3 al-riducibile")
    expect(ripresa.getAttribute("aria-label")).toBe("Ripresa: Tutta la notte banda larga")
    expect(ripresa.querySelector('[aria-hidden="true"]')?.querySelectorAll("svg")).toHaveLength(1)
    expect(ripresa.querySelector(".al-c-ripresa__blocco-1")?.textContent).toBe(
      "Tutta la notte banda larga",
    )
  })

  it("mixed draws both signs, narrow only the narrow one", () => {
    const { container, rerender } = render(<Ripresa tipo="mista" testo="x" />)
    expect(container.querySelectorAll("svg.al-ripresa")).toHaveLength(2)
    rerender(<Ripresa tipo="stretta" testo="x" />)
    expect(container.querySelectorAll("svg rect")).toHaveLength(2)
    expect(container.querySelector(".al-ripresa__contorno")).not.toBeNull()
  })
})

describe("Luna", () => {
  it("draws the lit limb on the side the app sends", () => {
    const { container, rerender } = render(<Luna percento={60} lato="destra" />)
    expect(container.querySelector("path")?.getAttribute("d")).toBe(
      "M 0 -10 A 10 10 0 0 1 0 10 A 2.00 10 0 0 1 0 -10 Z",
    )
    rerender(<Luna percento={60} lato="sinistra" />)
    expect(container.querySelector("path")?.getAttribute("d")).toContain("A 10 10 0 0 0 0 10")
  })

  it("names the fraction, with the elided article, and the title first", () => {
    render(<Luna percento={83} lato="destra" titolo="Luna 83%" testo="sorge 21:40" misura={30} />)
    const disco = screen.getByRole("img")
    expect(disco.getAttribute("aria-label")).toBe("Luna 83%, Luna illuminata all'83%")
    expect(disco.getAttribute("width")).toBe("30")
    expect(disco.getAttribute("viewBox")).toBe("-12 -12 24 24")
    expect(document.querySelector(".al-luna + .al-colonna b")?.textContent).toBe("Luna 83%")
    expect(document.querySelector(".al-luna + .al-colonna .al-testo--tenue")?.textContent).toBe(
      "sorge 21:40",
    )
  })

  it("a new Moon keeps the dark disc and draws nothing lit", () => {
    const { container } = render(<Luna percento={0} lato="destra" misura={22} />)
    expect(container.querySelector("circle")).not.toBeNull()
    expect(container.querySelector("path")).toBeNull()
    expect(container.querySelector(".al-luna + .al-colonna")).toBeNull()
  })
})

describe("BarraFiltri", () => {
  const filtri = [
    { banda: "HA", nome: "Ha 3nm", frame: 70, secondi: 8280, peso: 8280 },
    { banda: "MISTERO", nome: "Boh", frame: 1, secondi: null, peso: 1 },
  ]

  it("an empty bar says nothing to who listens: the line under it speaks", () => {
    const { container } = render(<BarraFiltri filtri={[]} testo="Filtri non disponibili" />)
    const barra = container.querySelector(".al-barra") as HTMLElement
    expect(barra.getAttribute("aria-hidden")).toBe("true")
    expect(barra.getAttribute("role")).toBeNull()
    expect(barra.getAttribute("aria-label")).toBeNull()
  })

  it("colours by passband, an unknown one dashed, and says it all to who listens", () => {
    render(<BarraFiltri filtri={filtri} />)
    const barra = screen.getByRole("img")
    expect(barra.className).toBe("al-barra al-barra--spessa al-barra--a-pezzi")
    expect(barra.closest(".foglio-nuovo")).not.toBeNull()
    expect(barra.getAttribute("aria-label")).toBe("Filtri: Ha 3nm 2 h 18, Boh senza durata")
    const pezzi = barra.querySelectorAll<HTMLElement>(".al-barra__pieno")
    expect(pezzi[0]?.style.getPropertyValue("--barra-colore")).toBe("var(--filtro-ha)")
    expect(pezzi[0]?.dataset["vuoto"]).toBe("false")
    expect(pezzi[1]?.dataset["vuoto"]).toBe("true")
    expect(pezzi[0]?.style.getPropertyValue("--barra-parte")).toBe("99.99%")
    expect(document.querySelector(".al-legenda")).toBeNull()
  })

  it("with rows, a line per filter; animated, the growing bar", () => {
    render(<BarraFiltri filtri={filtri} righe anima testo="sotto" />)
    const barra = screen.getByRole("img")
    expect(barra.dataset["an"]).toBe("barra")
    const righe = document.querySelectorAll(".al-legenda__voce")
    expect(righe).toHaveLength(2)
    expect(righe[0]?.textContent).toBe("Ha 3nm70 frame2 h 18")
    expect(righe[1]?.textContent).toBe("Boh1 framesenza durata")
    expect(screen.getByText("sotto")).toBeTruthy()
  })
})

describe("Filtri", () => {
  it("the button says how many criteria are on, and whether it is open", () => {
    const apri = vi.fn()
    render(<Filtri parte="bottone" attivi={2} aperto onApri={apri} formato="telefono" />)
    const bottone = screen.getByText(t("ui.filters.criteria")).closest("a") as HTMLElement
    expect(bottone.className).toBe("al-bottone al-bottone--tenue")
    expect(bottone.closest(".foglio-nuovo")).not.toBeNull()
    expect(bottone.getAttribute("aria-expanded")).toBe("true")
    expect(bottone.dataset["acceso"]).toBe("true")
    expect(bottone.querySelector(".al-scelta__conto")?.textContent).toBe("2")
    expect(bottone.querySelector('[aria-hidden="true"]')?.textContent).toBe("\u25B4")
    fireEvent.click(bottone)
    expect(apri).toHaveBeenCalledOnce()
  })

  it("clear shows only with criteria on", () => {
    const togli = vi.fn()
    const { rerender } = render(<Filtri parte="togli" attivi={0} onTogli={togli} />)
    expect(screen.queryByText("Togli i criteri")).toBeNull()
    rerender(<Filtri parte="togli" attivi={1} onTogli={togli} />)
    const link = screen.getByText("Togli i criteri")
    expect(link.className).toBe("al-bottone al-bottone--testo")
    fireEvent.click(link)
    expect(togli).toHaveBeenCalledOnce()
  })

  it("the body holds field and named groups, and on the phone the show button", () => {
    const cerca = vi.fn()
    const mostra = vi.fn()
    render(
      <Filtri
        gruppi={[{ l: "Anno", opz: [{ l: "2026", c: "11", sel: true }] }]}
        campo="per esempio M 31 o Velo"
        q="M 3"
        onCerca={cerca}
        attivi={1}
        mostra="Mostra 6 notti"
        onMostra={mostra}
        formato="telefono"
      />,
    )
    const campo = screen.getByLabelText("oggetto")
    expect(campo.getAttribute("placeholder")).toBe("per esempio M 31 o Velo")
    fireEvent.change(campo, { target: { value: "M 31" } })
    expect(cerca).toHaveBeenCalledWith("M 31")
    const gruppo = screen.getAllByRole("group", { name: "Anno" })[0] as HTMLElement
    expect(gruppo.className).toBe("al-colonna al-spazio-3 al-riducibile al-separato")
    expect(screen.getByText("2026").getAttribute("aria-pressed")).toBe("true")
    fireEvent.click(screen.getByText("Mostra 6 notti"))
    expect(mostra).toHaveBeenCalledOnce()
    expect(screen.getByText("Togli i criteri").className).toContain("al-bottone--testo")
    const griglia = document.querySelector(".al-c-filtri__gruppi") as HTMLElement
    expect(griglia.style.getPropertyValue("--filtri-colonne")).toBe("1")
  })

  it("on desktop there is no show button, and no field without a placeholder", () => {
    render(<Filtri gruppi={[]} mostra="Mostra 6 notti" colonne={3} />)
    expect(screen.queryByText("Mostra 6 notti")).toBeNull()
    expect(screen.queryByRole("textbox")).toBeNull()
    const griglia = document.querySelector(".al-c-filtri__gruppi") as HTMLElement
    expect(griglia.style.getPropertyValue("--filtri-colonne")).toBe("3")
  })
})

describe("CalendarioNotti", () => {
  it("lays September 2026 from Tuesday, with the month as title and weekdays from t()", () => {
    render(<CalendarioNotti anno={2026} mese={8} />)
    expect(screen.getByText("Settembre 2026").closest(".foglio-nuovo")).not.toBeNull()
    const intestazioni = document.querySelectorAll(".al-calendario__settimana")
    expect([...intestazioni].map((d) => d.textContent)).toEqual([
      "lu",
      "ma",
      "me",
      "gi",
      "ve",
      "sa",
      "do",
    ])
    const celle = document.querySelectorAll(".al-calendario__giorno")
    // 1 September 2026 is a Tuesday: one blank, then 30 days
    expect(celle).toHaveLength(31)
    expect(celle[0]?.classList).toContain("al-calendario__giorno--vuoto")
    expect(celle[1]?.classList).toContain("al-calendario__giorno--spento")
    expect(celle[1]?.textContent).toBe("1")
  })

  it("a day with nights is a button with its signs, coloured by the app's outcome", () => {
    const scegli = vi.fn()
    render(
      <CalendarioNotti
        anno={2026}
        mese={8}
        giorni={[
          { d: 16, esiti: [2, -1], esito: 2, aria: "16 settembre: non adatta" },
          { d: 24, esiti: [0], esito: 0, sel: true, on: scegli },
        ]}
      />,
    )
    const sedici = screen.getByRole("button", { name: "16 settembre: non adatta" })
    expect(sedici.getAttribute("aria-pressed")).toBe("false")
    expect(sedici.querySelector(".al-calendario__segni")?.textContent).toBe("\u2715?")
    expect(sedici.dataset["tinta"]).toBe("non-adatta")
    const ventiquattro = screen.getByRole("button", { pressed: true })
    expect(ventiquattro.dataset["tinta"]).toBe("scelta")
    fireEvent.click(ventiquattro)
    expect(scegli).toHaveBeenCalledOnce()
  })

  it("in the current month the grid stops at today's week, and today is said", () => {
    // 16 September 2026 is a Wednesday: the week ends on Sunday 20
    render(<CalendarioNotti anno={2026} mese={8} oggi={16} />)
    const celle = document.querySelectorAll(".al-calendario__giorno")
    expect(celle).toHaveLength(1 + 20)
    expect(celle[17]?.classList).toContain("al-calendario__giorno--vuoto")
    expect(celle[16]?.classList).toContain("al-calendario__giorno--oggi")
    expect(screen.getByText("16 settembre, oggi").className).toBe("al-solo-voce")
  })

  it("the arrows go back and forth, and a closed one does not answer", () => {
    const prima = vi.fn()
    const dopo = vi.fn()
    render(
      <CalendarioNotti
        anno={2026}
        mese={8}
        onPrima={prima}
        onDopo={dopo}
        dopoNo
        formato="telefono"
      />,
    )
    const indietro = screen.getByLabelText("Mese prima")
    expect(indietro.closest(".al-calendario--telefono")).not.toBeNull()
    fireEvent.click(indietro)
    expect(prima).toHaveBeenCalledOnce()
    const avanti = screen.getByLabelText("Mese dopo")
    expect(avanti.getAttribute("aria-disabled")).toBe("true")
    fireEvent.click(avanti)
    expect(dopo).not.toHaveBeenCalled()
  })

  it("the legend gives the four outcomes, and the big number when sent", () => {
    render(<CalendarioNotti anno={2026} mese={8} numero="31" numeroL="ore" conta="6 notti" />)
    const legenda = document.querySelector(".al-calendario__legenda") as HTMLElement
    expect([...legenda.children].map((v) => v.textContent)).toEqual([
      "\u2713buona",
      "!incerta",
      "\u2715non adatta",
      "?senza meteo",
    ])
    expect(screen.getByText("31").className).toBe("al-testo al-testo--numero")
    expect(screen.getByText("6 notti").className).toBe("al-testo al-testo--piccolo al-testo--tenue")
  })
})

describe("Striscia", () => {
  const notti = [
    {
      day: "mer 30",
      tag: "settembre",
      tagS: "set",
      esito: 0 as const,
      hours: "9 h",
      range: "Cima Ekar",
      rip: { tipo: "larga" as const, testo: "Tutta la notte banda larga" },
      cells: [
        { h: 30, esito: null },
        { h: 60, esito: 0 as const },
      ],
    },
    {
      day: "gio 1",
      esito: "ignoto" as const,
      pillT: "in arrivo",
      hours: "4 h",
      range: "x",
      sel: true,
    },
  ]

  it("on desktop, a tab per night with pill, shooting, hours and spark cells", () => {
    const scegli = vi.fn()
    render(<Striscia notti={notti.map((n) => ({ ...n, on: scegli }))} etichetta="Le notti" />)
    const lista = screen.getByRole("tablist", { name: "Le notti" })
    expect(lista.classList).toContain("al-c-striscia__blocco-2")
    expect(lista.closest(".foglio-nuovo")).not.toBeNull()
    // v79: --n lets the sheet keep 176 px tiles, scrolling inside the card
    expect(lista.style.getPropertyValue("--n")).toBe("2")
    expect(lista.dataset["scorre"]).toBe("false")
    expect(lista.querySelector(".al-c-striscia__testo-4")?.getAttribute("title")).toBe("Cima Ekar")
    const schede = screen.getAllByRole("tab")
    expect(schede[0]?.className).toBe("al-tessera al-c-striscia__casella")
    expect(schede[0]?.getAttribute("aria-selected")).toBe("false")
    expect(schede[1]?.getAttribute("aria-selected")).toBe("true")
    expect(schede[1]?.classList).toContain("al-tessera--scelta")
    expect(schede[0]?.querySelector(".al-testo--medio")?.textContent).toBe("mer 30")
    expect(schede[0]?.querySelector(".al-testo--nota")?.textContent).toBe("settembre")
    expect(schede[0]?.querySelector(".al-pillola--piccola")?.textContent).toBe("\u2713 buona")
    expect(schede[1]?.querySelector(".al-pillola--mancante")?.textContent).toBe("? in arrivo")
    expect(screen.getByRole("img", { name: "Ripresa: Tutta la notte banda larga" })).toBeTruthy()
    const celle = schede[0]?.querySelectorAll<HTMLElement>(".al-barrette__ora") ?? []
    expect(celle[0]?.className).toBe("al-barrette__ora")
    expect(celle[1]?.className).toBe("al-barrette__ora al-barrette__ora--buona")
    expect(celle[1]?.style.getPropertyValue("--ora-altezza")).toBe("60%")
    fireEvent.click(schede[0] as HTMLElement)
    expect(scegli).toHaveBeenCalledOnce()
  })

  it("a trend night not chosen is dashed and bare", () => {
    render(<Striscia notti={[{ ...notti[0]!, tend: true }]} />)
    expect(screen.getByRole("tab").classList).toContain("al-tessera--seconda")
    expect(screen.getByRole("tablist").getAttribute("aria-label")).toBe("le sette notti")
  })

  it("on the phone, the scrolling row with the short tag and the micro pill", () => {
    render(<Striscia notti={notti} formato="telefono" rientro={16} />)
    const lista = screen.getByRole("tablist")
    expect(lista.className).toBe("al-c-striscia__riga-3")
    expect(lista.style.padding).toBe("0px 16px 2px")
    const scheda = screen.getAllByRole("tab")[0] as HTMLElement
    expect(scheda.className).toBe("al-c-striscia__colonna-3")
    expect(scheda.querySelector(".al-c-striscia__testo-6")?.textContent).toBe("set")
    expect(scheda.querySelector(".al-pillola--micro")).not.toBeNull()
    expect(scheda.querySelector(".al-c-striscia__blocco-4 [role=img]")).not.toBeNull()
    expect(scheda.querySelector(".al-c-striscia__testo-7")?.textContent).toBe("9 h")
  })

  it("more than eight nights on desktop scroll instead of squeezing", () => {
    const molte = Array.from({ length: 9 }, (_, i) => ({ ...notti[0]!, day: `g ${i}` }))
    render(<Striscia notti={molte} />)
    const lista = screen.getByRole("tablist")
    expect(lista.dataset["scorre"]).toBe("true")
    expect(lista.style.getPropertyValue("--striscia-sotto")).toBe("var(--s-2)")
  })
})

describe("Eventi", () => {
  it("a row that can be pressed is reached by keyboard and pressed with Enter or Space", () => {
    const premi = vi.fn()
    render(
      <Eventi
        righe={[
          {
            chiave: "a",
            ora: "21:00",
            nome: "Buio",
            tipo: "punto",
            aria: "Buio 21:00",
            onPremi: premi,
          },
          { chiave: "b", ora: "22:00", nome: "Luna", tipo: "punto", aria: "Luna 22:00" },
        ]}
      />,
    )
    const [premibile, ferma] = screen.getAllByRole("listitem")
    expect(premibile?.getAttribute("tabindex")).toBe("0")
    expect(ferma?.getAttribute("tabindex")).toBe("-1")
    fireEvent.keyDown(premibile as HTMLElement, { key: "Enter" })
    fireEvent.keyDown(premibile as HTMLElement, { key: " " })
    expect(premi).toHaveBeenCalledTimes(2)
  })
})
