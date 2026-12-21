// @vitest-environment jsdom
/**
 * The v58 bricks (`src/componenti/`), before any page mounts them (step 32): classes of the new
 * sheet for every variant, words from t(), sign and word together, roles, and the window's keys.
 *
 * Colour is not tested here: jsdom has no cascade. That every `al-*` written exists in the sheet
 * is `tools/controlli_veste.py`'s job.
 */
import { readFileSync } from "node:fs"
import { resolve } from "node:path"

import { fireEvent, render, screen } from "@testing-library/react"
import { MemoryRouter } from "react-router"
import { afterEach, describe, expect, it, vi } from "vitest"

import { Avviso } from "../src/componenti/Avviso"
import { Carta } from "../src/componenti/Carta"
import { Finestra } from "../src/componenti/Finestra"
import { PallinoDelFiltro } from "../src/componenti/PallinoDelFiltro"
import { Pillola } from "../src/componenti/Pillola"
import { PillolaScelta } from "../src/componenti/PillolaScelta"
import { RigaElenco } from "../src/componenti/RigaElenco"
import { Ripresa } from "../src/componenti/Ripresa"
import { Scheletro } from "../src/componenti/Scheletro"
import { Tema, VesteSalvata } from "../src/componenti/Tema"
import { t } from "../src/i18n"
import { pulisci } from "./banco"

afterEach(pulisci)

describe("Tema", () => {
  it("starts dark and amber, and wraps without a box", () => {
    const { container } = render(<Tema>x</Tema>)
    const involucro = container.firstElementChild as HTMLElement
    expect(involucro.dataset["modo"]).toBe("scuro")
    expect(involucro.dataset["accento"]).toBe("ambra")
    expect(involucro.className).toBe("al-riquadro__riga")
  })

  it("hands its mode and accent to the bricks inside", () => {
    const { container } = render(
      <Tema modo="chiaro" accento="ghiaccio">
        <Pillola esito={0} />
      </Tema>,
    )
    // the pill's own Tema reads the nearest one: its outer wrapper carries the same mode
    const blocco = container.querySelector(".al-pillola")?.closest("[data-modo]") as HTMLElement
    expect(blocco.dataset["modo"]).toBe("chiaro")
    expect(blocco.dataset["accento"]).toBe("ghiaccio")
  })

  it("a nested Tema without props wears the nearest Tema, not the saved theme", () => {
    const { container } = render(
      <VesteSalvata veste={{ modo: "scuro", accento: "ambra" }}>
        <Tema modo="chiaro" accento="ghiaccio">
          <Avviso titolo="x" />
        </Tema>
      </VesteSalvata>,
    )
    const vesti = [...container.querySelectorAll<HTMLElement>("[data-modo]")]
    expect(vesti.map((v) => `${v.dataset["modo"]} ${v.dataset["accento"]}`)).toEqual(
      vesti.map(() => "chiaro ghiaccio"),
    )
    expect(vesti.length).toBeGreaterThan(1)
  })

  it("an outermost Tema without props wears the saved theme", () => {
    const { container } = render(
      <VesteSalvata veste={{ modo: "chiaro", accento: "corallo" }}>
        <Tema>x</Tema>
      </VesteSalvata>,
    )
    const involucro = container.firstElementChild as HTMLElement
    expect(involucro.dataset["modo"]).toBe("chiaro")
    expect(involucro.dataset["accento"]).toBe("corallo")
  })
})

describe("Avviso", () => {
  // [T] Avviso v139: the page notice is a Carta, the block a tile, the row a tile in a row
  const forme = [
    ["pagina", "desktop", "al-riga al-spazio-4"],
    ["pagina", "telefono", "al-colonna al-spazio-4"],
    ["blocco", "desktop", "al-tessera al-tessera--non-adatta al-tessera--riga al-tessera--fissa"],
    ["blocco", "telefono", "al-tessera al-tessera--non-adatta al-tessera--fissa al-spazio-3"],
    ["riga", "desktop", "al-tessera al-tessera--riga al-tessera--fissa"],
    ["riga", "telefono", "al-tessera al-tessera--fissa al-spazio-3"],
  ] as const

  it.each(forme)(
    "%s on %s wears the board's pieces and says status",
    (tipo, formato, involucro) => {
      render(<Avviso tipo={tipo} formato={formato} titolo="Meteo non risponde" />)
      const avviso = screen.getByRole("status")
      expect(avviso.className).toBe(involucro)
      expect(avviso.querySelector(".al-segno--avviso")?.textContent).toBe("!")
      expect(avviso.textContent).toContain("Meteo non risponde")
    },
  )

  it("the page notice is a card of the page grid, named by its title", () => {
    render(<Avviso tipo="pagina" colonne={8} titolo="Notte sparita" />)
    const carta = screen.getByRole("region", { name: "Notte sparita" })
    expect(carta.style.getPropertyValue("--carta-colonna")).toBe("span 8")
  })

  it("the sign is hidden from who listens, and never comes alone", () => {
    render(<Avviso segno={"✓"} titolo="Fatto" />)
    const segno = screen.getByRole("status").querySelector('[aria-hidden="true"]')
    expect(segno?.textContent).toBe("✓")
    expect(screen.getByRole("status").textContent).toContain("Fatto")
  })

  it("each sign is a Segno of the sheet; only a failure reddens the tile", () => {
    const segni = [
      ["!", "al-segno al-segno--avviso", true],
      ["?", "al-segno al-segno--neutra", false],
      ["✓", "al-segno al-segno--buona", false],
    ] as const
    for (const [segno, classe, rossa] of segni) {
      const { unmount } = render(<Avviso segno={segno} titolo="x" />)
      const avviso = screen.getByRole("status")
      expect(avviso.querySelector('[aria-hidden="true"]')?.className, segno).toBe(classe)
      expect(avviso.classList.contains("al-tessera--non-adatta"), segno).toBe(rossa)
      unmount()
    }
  })

  it("the action is a button of the sheet, and it calls back", () => {
    const azione = vi.fn()
    render(<Avviso titolo="x" testo="dettaglio" azione="Riprova ora" onAzione={azione} />)
    const bottone = screen.getByRole("button", { name: "Riprova ora" })
    expect(bottone.className).toBe("al-bottone al-bottone--contorno")
    fireEvent.click(bottone)
    expect(azione).toHaveBeenCalledOnce()
    expect(screen.getByText("dettaglio").className).toBe("al-testo al-testo--testo al-testo--tenue")
  })
})

describe("Pillola", () => {
  it.each([
    [0, "al-pillola--buona", "✓", "ui.outcome.good"],
    [1, "al-pillola--incerta", "!", "ui.outcome.uncertain"],
    [2, "al-pillola--non-adatta", "✕", "ui.outcome.unsuitable"],
    ["mancante", "al-pillola--mancante", "?", "state.unavailable.word"],
  ] as const)("outcome %s: class, sign and word together", (esito, classe, segno, parola) => {
    const { container } = render(<Pillola esito={esito} />)
    const pillola = container.querySelector(".al-pillola") as HTMLElement
    expect(pillola.classList).toContain(classe)
    expect(pillola.textContent).toBe(`${segno} ${t(parola)}`)
  })

  it("the words of the outcomes match their names too", () => {
    const { container } = render(<Pillola esito="non adatta" />)
    expect(container.querySelector(".al-pillola")?.classList).toContain("al-pillola--non-adatta")
  })

  it("a neutral pill shows only the text it is given", () => {
    const { container } = render(
      <Pillola esito="neutra" testo="12 frame" fondo="carta" dimensione="micro" />,
    )
    const pillola = container.querySelector(".al-pillola") as HTMLElement
    expect(pillola.className).toBe(
      "al-pillola al-pillola--neutra al-pillola--micro al-pillola--su-carta al-riquadro__blocco-1",
    )
    expect(pillola.textContent).toBe("12 frame")
  })

  it("the sign shape is the round alone, hidden from who listens", () => {
    const { container } = render(<Pillola forma="segno" esito={1} fondo="carta2" />)
    const segno = container.querySelector(".al-segno") as HTMLElement
    expect(segno.className).toBe("al-segno al-segno--avviso al-segno--neutra al-riquadro__blocco-1")
    expect(segno.getAttribute("aria-hidden")).toBe("true")
    expect(segno.textContent).toBe("!")
  })
})

describe("Ripresa", () => {
  // board v139 Ripresa `in-riga`: the Moon calendar's sign alone, one drawing, no words
  it("in riga e' il segno solo, un disegno, nascosto ai lettori", () => {
    const { container } = render(<Ripresa tipo="mista" testo="3 h" forma="in-riga" />)
    const svg = container.querySelectorAll("svg")
    expect(svg).toHaveLength(1)
    expect(svg[0]?.getAttribute("class")).toBe("al-ripresa al-ripresa--in-riga")
    expect(svg[0]?.getAttribute("aria-hidden")).toBe("true")
    expect(svg[0]?.querySelectorAll("rect")).toHaveLength(3)
    expect(container.textContent).toBe("")
    const stretta = render(<Ripresa tipo="stretta" testo="" forma="in-riga" />).container
    expect(stretta.querySelectorAll(".al-ripresa__contorno")).toHaveLength(1)
    expect(stretta.querySelectorAll("rect")).toHaveLength(2)
  })
})

describe("Carta", () => {
  it("a section with its name, on the card or protagonist ground", () => {
    render(
      <Carta etichetta="Stanotte" tono="protagonista" colonne={6}>
        dentro
      </Carta>,
    )
    const carta = screen.getByRole("region", { name: "Stanotte" })
    expect(carta.className).toBe("al-c-carta__blocco-1")
    expect(carta.dataset.tono).toBe("protagonista")
    expect(carta.style.getPropertyValue("--carta-colonna")).toBe("span 6")
    // v78: the sheet puts a card under 1000 px on the whole row
    expect(carta.dataset.col).toBe("6")
    expect(carta.dataset.disp).toBe("flex")
  })

  it("on the phone the columns are not the card's to choose", () => {
    render(
      <Carta etichetta="x" formato="telefono" colonne={6} griglia="1fr 1fr">
        dentro
      </Carta>,
    )
    const carta = screen.getByRole("region", { name: "x" })
    expect(carta.style.getPropertyValue("--carta-colonna")).toBe("")
    expect(carta.dataset.col).toBeUndefined()
    expect(carta.dataset.disp).toBe("grid")
    expect(carta.dataset.formato).toBe("telefono")
  })
})

describe("Scheletro", () => {
  it("says loading to who listens, with the word of the dictionary", () => {
    render(<Scheletro carte={[{ col: "span 6", blocchi: [{ h: "36px", w: "60%" }, "Notti"] }]} />)
    const scheletro = screen.getByRole("status", { name: t("state.loading") })
    expect(scheletro.className).toBe("al-c-scheletro__blocco-2")
    expect(scheletro.dataset.griglia).toBe("colonne-12")
    const carte = scheletro.querySelectorAll<HTMLElement>(".al-c-scheletro__carta")
    expect(carte).toHaveLength(1)
    expect(carte[0]?.dataset.col).toBe("span6")
    expect(scheletro.querySelector(".al-c-scheletro__blocco-3")).not.toBeNull()
    expect(scheletro.querySelector(".al-testo--tenue")?.textContent).toBe("Notti")
  })

  it("every measure goes to the nearest step of the sheet's scale (Scheletro v139)", () => {
    render(
      <Scheletro
        gap="10px"
        carte={[{ h: "var(--z-220)", pad: "20px", blocchi: [{ h: "36px", w: "60%", r: "50%" }] }]}
      />,
    )
    const scheletro = screen.getByRole("status")
    expect(scheletro.dataset.gap).toBe("s-3")
    const carta = scheletro.querySelector<HTMLElement>(".al-c-scheletro__carta")!
    expect([carta.dataset.h, carta.dataset.pad]).toEqual(["z-200", "s-5"])
    const blocco = scheletro.querySelector<HTMLElement>(".al-c-scheletro__blocco-3")!
    expect([blocco.dataset.h, blocco.dataset.w]).toEqual(["s-7", "p60"])
    expect(blocco.classList).toContain("al-c-scheletro__tondo")
  })

  it("a card with no padding keeps none (the sheet's data-pad 0)", () => {
    render(<Scheletro carte={[{ h: "56px", pad: "0", blocchi: [{ h: "18px", w: "40%" }] }]} />)
    const carta = screen.getByRole("status").querySelector<HTMLElement>(".al-c-scheletro__carta")!
    expect(carta.dataset.pad).toBe("0")
  })

  it("a pile of cards sits in one column", () => {
    render(
      <Scheletro carte={[{ pila: [{ h: "120px" }, { h: "80px", blocchi: [{ w: "40%" }] }] }]} />,
    )
    const scheletro = screen.getByRole("status")
    expect(scheletro.querySelectorAll(".al-c-scheletro__colonna-2")).toHaveLength(2)
  })

  it("a row of blocks inside a card becomes a group", () => {
    render(
      <Scheletro
        carte={[{ blocchi: [{ riga: [{ w: "20%" }, { colonna: [{ h: "8px" }, { h: "8px" }] }] }] }]}
      />,
    )
    const gruppo = screen
      .getByRole("status")
      .querySelector(".al-c-scheletro__gruppo") as HTMLElement
    expect(gruppo.dataset.forma).toBe("riga")
    expect(gruppo.querySelectorAll(".al-c-scheletro__blocco-3")).toHaveLength(3)
  })
})

describe("PillolaScelta", () => {
  const opzioni = [
    { l: "Notti", sel: true },
    { l: "Archivio", no: true },
  ]

  it("pills are pressed, in a named group", () => {
    const scelta = vi.fn()
    render(
      <PillolaScelta
        opzioni={[
          { l: "Notti", sel: true },
          { l: "Archivio", on: scelta },
        ]}
      />,
    )
    const gruppo = screen.getByRole("group", { name: t("ui.choice") })
    expect(gruppo.className).toBe("al-scelta al-scelta--pillole")
    expect(screen.getByText("Notti").closest("a")?.getAttribute("aria-pressed")).toBe("true")
    fireEvent.click(screen.getByText("Archivio"))
    expect(scelta).toHaveBeenCalledOnce()
  })

  it("a pill said as a button answers Space as Enter, and Space does not scroll the page", () => {
    const scelta = vi.fn()
    render(
      <PillolaScelta
        opzioni={[
          { l: "Notti", sel: true },
          { l: "Archivio", on: scelta },
          { l: "Meteo", no: true, on: scelta },
        ]}
      />,
    )
    const pillola = screen.getByRole("button", { name: "Archivio" })
    const lasciato = fireEvent.keyDown(pillola, { key: " " })
    expect(scelta).toHaveBeenCalledOnce()
    expect(lasciato).toBe(false)
    fireEvent.keyDown(screen.getByRole("button", { name: "Meteo" }), { key: " " })
    expect(scelta).toHaveBeenCalledOnce()
  })

  it("a switched-off option does not answer", () => {
    const scelta = vi.fn()
    render(
      <PillolaScelta
        opzioni={[
          { l: "Notti", sel: true },
          { l: "Archivio", no: true, on: scelta },
        ]}
      />,
    )
    fireEvent.click(screen.getByText("Archivio"))
    expect(scelta).not.toHaveBeenCalled()
    expect(screen.getByText("Archivio").closest("a")?.getAttribute("aria-disabled")).toBe("true")
  })

  it("radio role: a radiogroup with checked voices", () => {
    render(<PillolaScelta opzioni={opzioni} ruolo="radio" forma="segmentato" etichetta="Vista" />)
    expect(screen.getByRole("radiogroup", { name: "Vista" }).className).toBe(
      "al-scelta al-scelta--segmentato al-scelta__blocco-1",
    )
    expect(screen.getByRole("radio", { name: "Notti" }).getAttribute("aria-checked")).toBe("true")
  })

  it("a segmented radio with icons: the icon, the word in a span, the word as its name", () => {
    render(
      <PillolaScelta
        opzioni={[
          { l: "Carte", icona: "griglia", sel: true },
          { l: "Elenco", icona: "elenco" },
        ]}
        ruolo="radio"
        forma="segmentato"
        etichetta="Vista"
      />,
    )
    const carte = screen.getByRole("radio", { name: "Carte" })
    expect(carte.getAttribute("aria-label")).toBe("Carte")
    expect(carte.querySelector("use")?.getAttribute("href")).toBe("#ico-griglia")
    expect(carte.querySelector(":scope > span")?.textContent).toBe("Carte")
  })

  it("segmented without radio is a tab list", () => {
    render(<PillolaScelta opzioni={opzioni} forma="linguette" misura="piccola" />)
    expect(screen.getByRole("tablist").className).toBe(
      "al-scelta al-scelta--linguette al-scelta--piccola al-scelta__blocco-1",
    )
    expect(screen.getByRole("tab", { name: "Notti" }).getAttribute("aria-selected")).toBe("true")
  })

  it("ticks are checkboxes with the colour of their measure", () => {
    render(
      <PillolaScelta
        opzioni={[{ l: "FWHM", sel: true, colore: "var(--filtro-1)" }]}
        forma="spunta"
      />,
    )
    const voce = screen.getByRole("checkbox", { name: "FWHM" })
    expect(voce.style.getPropertyValue("--voce-colore")).toBe("var(--filtro-1)")
    expect(voce.querySelector(".al-scelta__pallino")).not.toBeNull()
  })

  it("answers carry a round and an optional line below", () => {
    render(
      <PillolaScelta
        opzioni={[{ l: "Si", sub: "per tutti i frame", sel: true }]}
        forma="risposta"
        fondo="carta2"
      />,
    )
    const voce = screen.getByRole("radio", { name: /Si/ })
    expect(voce.className).toBe("al-scelta__voce")
    expect(screen.getByRole("radiogroup").className).toBe(
      "al-scelta al-scelta--risposta al-scelta--fondo-carta-2",
    )
    expect(screen.getByText("per tutti i frame").className).toBe("al-scelta__riga")
  })

  it("the switch is a real button with role switch", () => {
    render(
      <PillolaScelta
        opzioni={[{ l: "Notifiche", titolo: "Notifiche accese", sel: true }]}
        forma="interruttore"
      />,
    )
    const interruttore = screen.getByRole("switch", { name: "Notifiche accese" })
    expect(interruttore.tagName).toBe("BUTTON")
    expect(interruttore.className).toBe("al-interruttore")
    expect(interruttore.getAttribute("aria-checked")).toBe("true")
  })

  it("on the phone the wrapper says so to the sheet", () => {
    const { container } = render(<PillolaScelta opzioni={opzioni} formato="telefono" />)
    expect(
      container.querySelector(".foglio-nuovo [data-formato]")?.getAttribute("data-formato"),
    ).toBe("telefono")
  })

  it("a filter's dot draws its colour, and the empty ones their thread, as the v139 board", () => {
    render(
      <PillolaScelta
        opzioni={[
          { l: "Ha", tinta: { fondo: "var(--filtro-0)" } },
          { l: "?", tinta: { fondo: "none", vuoto: true } },
        ]}
        allinea="inizio"
        ruolo="radio"
      />,
    )
    const [ha, ignoto] = [...document.querySelectorAll<HTMLElement>(".al-scelta__tinta")]
    expect(ha?.style.getPropertyValue("--scelta-background")).toBe("var(--filtro-0)")
    expect(ha?.hasAttribute("data-vuoto")).toBe(false)
    expect(ignoto?.dataset.vuoto).toBe("true")
    expect(screen.getByRole("radiogroup").dataset.allinea).toBe("inizio")
  })
})

describe("PallinoDelFiltro", () => {
  // [T] tema.js `FD.senza` 'tenue': no filter is a full muted dot; only the unknown is dashed
  it("no filter is a full muted dot, the unknown band a dashed empty one", () => {
    render(
      <>
        <PallinoDelFiltro passband="NONE" />
        <PallinoDelFiltro passband="UNKNOWN" />
      </>,
    )
    const [senza, ignoto] = [...document.querySelectorAll<HTMLElement>(".al-legenda__pallino")]
    expect(senza?.dataset.vuoto).toBe("false")
    expect(senza?.style.getPropertyValue("--legenda-colore")).toBe("var(--tenue)")
    expect(ignoto?.dataset.vuoto).toBe("true")
  })
})

describe("Finestra", () => {
  function aperta(onChiudi = vi.fn()) {
    const fuori = document.createElement("button")
    document.body.appendChild(fuori)
    fuori.focus()
    const resa = render(
      <Finestra titolo="Aggiungi oggetto" onChiudi={onChiudi}>
        <div className="al-finestra__gesti">
          <button type="button">Annulla</button>
          <button type="button">Aggiungi</button>
        </div>
      </Finestra>,
    )
    return { fuori, onChiudi, ...resa }
  }

  it("is a modal dialog named by its title, and takes the focus", () => {
    aperta()
    const finestra = screen.getByRole("dialog", { name: "Aggiungi oggetto" })
    expect(finestra.getAttribute("aria-modal")).toBe("true")
    expect(finestra.className).toBe("al-pannello al-pannello--sopra al-finestra__pannello")
    expect(document.activeElement).toBe(finestra)
  })

  it("Esc closes, and so do the x and a click on the veil", () => {
    const { onChiudi, container } = aperta()
    fireEvent.keyDown(document, { key: "Escape" })
    fireEvent.click(screen.getByRole("link", { name: t("action.close") }))
    fireEvent.click(container.querySelector(".al-finestra") as HTMLElement)
    expect(onChiudi).toHaveBeenCalledTimes(3)
    // [T] Finestra v139: the x is the sprite's cross on a quiet round button
    const x = screen.getByRole("link", { name: t("action.close") })
    expect(x.className).toBe("al-bottone al-bottone--tenue al-bottone--icona al-fisso")
    expect(x.querySelector("use")?.getAttribute("href")).toBe("#ico-croce")
  })

  it("a click inside the panel does not close", () => {
    const { onChiudi } = aperta()
    fireEvent.click(screen.getByRole("dialog"))
    expect(onChiudi).not.toHaveBeenCalled()
  })

  it("Tab turns inside, and the focus goes back on closing", () => {
    const { fuori, unmount } = aperta()
    const ultimo = screen.getByRole("button", { name: "Aggiungi" })
    ultimo.focus()
    fireEvent.keyDown(ultimo, { key: "Tab" })
    expect(document.activeElement).toBe(screen.getByRole("link", { name: t("action.close") }))
    fireEvent.keyDown(document.activeElement as HTMLElement, { key: "Tab", shiftKey: true })
    expect(document.activeElement).toBe(ultimo)
    unmount()
    expect(document.activeElement).toBe(fuori)
    fuori.remove()
  })

  it("narrow, inside the page, with its sign", () => {
    const { container } = render(
      <Finestra
        titolo="x"
        segno="!"
        larghezza="stretta"
        posizione="dentro"
        formato="telefono"
        onChiudi={vi.fn()}
      >
        corpo
      </Finestra>,
    )
    expect(container.querySelector(".al-finestra")?.className).toBe(
      "al-finestra al-finestra--dentro",
    )
    expect(screen.getByRole("dialog").className).toBe(
      "al-pannello al-pannello--sopra al-finestra__pannello al-finestra__pannello--stretta",
    )
    expect(container.querySelector(".al-finestra__testa .al-segno--avviso")?.textContent).toBe("!")
    expect((container.firstElementChild as HTMLElement).dataset["formato"]).toBe("telefono")
  })

  it("wide on the wide veil", () => {
    const { container } = render(
      <Finestra titolo="x" larghezza="larga" onChiudi={vi.fn()}>
        corpo
      </Finestra>,
    )
    expect(container.querySelector(".al-finestra")?.className).toBe(
      "al-finestra al-finestra--larga",
    )
    expect(screen.getByRole("dialog").className).toContain("al-finestra__pannello--larga")
  })

  it("without a head keeps the title as the dialog's name only", () => {
    render(
      <Finestra titolo="Frame" testa={false} larghezza="schermo" onChiudi={vi.fn()}>
        corpo
      </Finestra>,
    )
    expect(screen.getByRole("dialog", { name: "Frame" }).className).toBe(
      "al-finestra__pannello al-finestra__pannello--schermo",
    )
    expect(screen.queryByRole("link", { name: t("action.close") })).toBeNull()
  })
})

describe("the two sheets", () => {
  const radice = process.cwd()

  it("the new sheet is the delivery's, with its classes", () => {
    const foglio = readFileSync(
      resolve(radice, "src", "stili", "consegna", "astrolog.css"),
      "utf-8",
    )
    expect(foglio).toContain('@import url("caratteri.css");')
    expect(foglio).toContain(".al-pillola--buona")
  })

  it("main loads the delivery, then the phone's v58 copy and its rules, and nothing else", () => {
    // Marco 20/12: the old sheets are gone outside the phone; the copy goes at step 48
    const main = readFileSync(resolve(radice, "src", "main.tsx"), "utf-8")
    const fogli = [...main.matchAll(/import "(\.\/stili\/[^"]+\.css)"/g)].map((m) => m[1])
    expect(fogli).toEqual([
      "./stili/consegna/astrolog.css",
      "./stili/consegna/caratteri.css",
      "./stili/vecchio/consegna.css",
      "./stili/vecchio/telefono.css",
    ])
  })

  it("the phone's link reset stays in the old copy's scope, which ends at the delivery", () => {
    // unlayered, it beats every delivery layer: only the scope keeps it off a delivery link
    // (the computed values are measured in Chrome: tools/test_misura_pagine.py)
    const telefono = readFileSync(
      resolve(radice, "src", "stili", "vecchio", "telefono.css"),
      "utf-8",
    )
    const scope = telefono.indexOf("@scope (.foglio-vecchio) to (.foglio-nuovo) {")
    const regola = telefono.search(/\na \{\s*color: inherit;\s*text-decoration: none;/)
    expect(scope).toBeGreaterThan(-1)
    expect(regola).toBeGreaterThan(scope)
    expect(telefono).not.toMatch(/\[data-formato="telefono"\]\) a \{/)
  })
})

describe("RigaElenco spenta", () => {
  it("non porta alla sua pagina e non sceglie, e la riga lunga resta intera nel title", () => {
    const scelta = vi.fn()
    render(
      <MemoryRouter>
        <RigaElenco
          a="/meteo"
          spenta
          titolo="Meteo"
          info="una riga lunga che il foglio taglia"
          onScegli={scelta}
        />
      </MemoryRouter>,
    )
    const riga = screen.getByText("Meteo").closest("a")
    expect(riga?.getAttribute("href")).toBe("#")
    expect(riga?.getAttribute("aria-disabled")).toBe("true")
    expect(riga?.className).toContain("al-riga-elenco--spenta")
    fireEvent.click(riga as HTMLElement)
    expect(scelta).not.toHaveBeenCalled()
    expect(screen.getByText("una riga lunga che il foglio taglia").getAttribute("title")).toBe(
      "una riga lunga che il foglio taglia",
    )
  })
})
