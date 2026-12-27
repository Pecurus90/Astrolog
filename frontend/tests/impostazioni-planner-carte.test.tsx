// @vitest-environment jsdom
/**
 * Impostazioni › *Planner*, le tre carte riga per riga (tavola v82, 191-203 e 400-412): cosa dice
 * ogni riga (etichetta, unita', partenza e fonte), quando una soglia si dice cambiata o sbagliata,
 * quando un campo scrive e quando no, e la forma del telefono.
 */
import { fireEvent, screen, waitFor, within } from "@testing-library/react"
import { afterEach, describe, expect, it } from "vitest"

import {
  SALUTE,
  SPINA,
  STANOTTE,
  chiamate,
  disegna,
  impostazioni,
  pulisci,
  rispondi,
  scritture,
  vai,
} from "./banco"

const LARGO = window.innerWidth
afterEach(() => {
  pulisci()
  window.innerWidth = LARGO
})

/** The settings, with some values changed from the factory ones. */
function preferenze(valori: Record<string, unknown> = {}) {
  const p = impostazioni(true)
  return { ...p, values: { ...p.values, ...valori } }
}

async function planner(corpo: unknown = preferenze()) {
  rispondi({
    ...STANOTTE,
    "/api/v1/settings": { stato: 200, corpo },
    "PATCH /api/v1/settings": { stato: 200, corpo: impostazioni(true) },
    "/api/v1/review": { stato: 200, corpo: { to_confirm: 0 } },
    "/api/health": { stato: 200, corpo: SALUTE },
    ...SPINA,
  })
  await disegna()
  vai("/impostazioni/planner")
  return screen.findByRole("region", { name: "Planner" })
}

const patch = () => scritture().filter((s) => s.metodo === "PATCH")
const ALT = "Altezza minima, deep sky"
const campo = (carta: HTMLElement, nome: string) =>
  within(carta).getByLabelText(nome) as HTMLInputElement
const aspetta = () => new Promise((r) => setTimeout(r, 20))

describe("le soglie", () => {
  it("ogni riga: etichetta, valore nella sua unita', partenza e fonte", async () => {
    const carta = await planner()
    expect(carta.style.getPropertyValue("--carta-pad")).toBe("24px 28px")
    expect(carta.querySelector(".al-imp__riga-9 .al-testo--titolo")?.textContent).toBe("Planner")
    expect(carta.querySelector(".al-imp__riga-9 .al-testo--piccolo")?.textContent).toBe(
      "soglie, con la partenza e la fonte",
    )
    const righe = [...carta.querySelectorAll(".al-imp__griglia-9")].map((r) => [
      r.querySelector(":scope > .al-testo--tenue")?.textContent,
      (r.querySelector("input") as HTMLInputElement).value,
      r.querySelector("input")?.getAttribute("placeholder"),
      r.querySelector(".al-riga > .al-testo--tenue")?.textContent,
      r.querySelector(":scope > .al-testo--piccolo")?.textContent,
    ])
    expect(righe).toEqual([
      [ALT, "30", "30", "°", "partenza 30° · massa d'aria 2"],
      [
        "Durata minima sopra l'altezza",
        "1",
        "1",
        "h",
        "partenza 1 h · nessuna convenzione: scegli tu",
      ],
      [
        "Mesi buoni: quota delle ore del mese migliore",
        "67",
        "67",
        "%",
        "partenza 67 % · nessuna convenzione: scegli tu (due terzi)",
      ],
      [
        "Mesi buoni: ore visibili almeno, il 15 del mese",
        "3",
        "3",
        "h",
        "partenza 3 h · nessuna convenzione: scegli tu",
      ],
      [
        "Progetto nuovo: ore in tutto, divise fra i filtri",
        "10",
        "10",
        "h",
        "partenza 10 h · nessuna convenzione: scegli tu",
      ],
      [
        "Progetto nuovo: posa in banda larga",
        "120",
        "120",
        "s",
        "partenza 120 s · nessuna convenzione: dipende da cielo e camera",
      ],
      [
        "Progetto nuovo: posa in banda stretta",
        "300",
        "300",
        "s",
        "partenza 300 s · nessuna convenzione: dipende da cielo e camera",
      ],
      [
        "Margine per gli scarti, su ogni filtro",
        "25",
        "25",
        "%",
        "partenza 25 % · Target Scheduler: Exposure Throttle 125%",
      ],
      [
        "Adatti al mio setup: grandi almeno, sul lato corto del campo",
        "10",
        "10",
        "%",
        "partenza 10 % · nessuna convenzione: scegli tu",
      ],
    ])
    const alt = campo(carta, ALT)
    expect(alt.className).toBe("al-campo al-campo--numero al-imp__blocco-19")
    expect(alt.getAttribute("aria-invalid")).toBe("false")
    expect(carta.querySelector(".al-imp__riga-21 > span")?.textContent).toBe(
      "Il Planner, Progetti e il Piano della notte leggono questi valori.",
    )
    expect(carta.querySelector(".al-testo--nota.al-testo--forte")).toBeNull()
    expect(document.querySelector(".al-imp__griglia-2")).not.toBeNull()
  })

  it("un valore valido diverso dalla partenza si dice cambiato; uno sbagliato lo dice", async () => {
    const carta = await planner()
    const alt = campo(carta, ALT)
    fireEvent.change(alt, { target: { value: "40" } })
    expect(carta.querySelector(".al-testo--nota.al-testo--forte")?.textContent).toBe("· cambiato")
    fireEvent.change(alt, { target: { value: "30" } })
    expect(carta.querySelector(".al-testo--nota.al-testo--forte")).toBeNull()
    // empty is not zero
    fireEvent.change(alt, { target: { value: "" } })
    const errore = carta.querySelector(".al-imp__testo-20") as HTMLElement
    expect(errore.textContent).toBe("✕ Un numero da 0 a 90.")
    expect(errore.getAttribute("aria-live")).toBe("polite")
    expect(alt.getAttribute("aria-invalid")).toBe("true")
    expect(carta.querySelector(".al-testo--nota.al-testo--forte")).toBeNull()
    // the range's ends are in
    fireEvent.change(alt, { target: { value: "0" } })
    expect(carta.querySelector(".al-imp__testo-20")).toBeNull()
    fireEvent.change(alt, { target: { value: "90" } })
    expect(carta.querySelector(".al-imp__testo-20")).toBeNull()
    fireEvent.change(alt, { target: { value: "91" } })
    expect(carta.querySelector(".al-imp__testo-20")?.textContent).toBe("✕ Un numero da 0 a 90.")
    // six characters at most
    fireEvent.change(alt, { target: { value: "1234567" } })
    expect(alt.value).toBe("123456")
  })

  it("lasciare il campo scrive solo un valore nuovo e valido, e Invio lo lascia", async () => {
    const carta = await planner()
    const alt = campo(carta, ALT)
    fireEvent.blur(alt)
    fireEvent.change(alt, { target: { value: "95" } })
    fireEvent.blur(alt)
    await aspetta()
    expect(patch()).toEqual([])
    const stanotte = chiamate().filter((u) => u.includes("/api/v1/tonight")).length
    fireEvent.change(alt, { target: { value: "35" } })
    alt.focus()
    fireEvent.keyDown(alt, { key: "a" })
    await aspetta()
    expect(patch()).toEqual([])
    fireEvent.keyDown(alt, { key: "Enter" })
    await waitFor(() =>
      expect(patch().map((p) => p.corpo)).toEqual([{ values: { planner_alt_deg: 35 } }]),
    )
    // what reads the thresholds is read again
    await waitFor(() =>
      expect(chiamate().filter((u) => u.includes("/api/v1/tonight")).length).toBeGreaterThan(
        stanotte,
      ),
    )
  })

  it("valori diversi dalla partenza: cambiati dall'inizio, e Rimetti riscrive i campi", async () => {
    const carta = await planner(preferenze({ planner_alt_deg: 40, planner_month_min: 240 }))
    expect(campo(carta, ALT).value).toBe("40")
    expect(campo(carta, "Mesi buoni: ore visibili almeno, il 15 del mese").value).toBe("4")
    expect([...carta.querySelectorAll(".al-testo--nota.al-testo--forte")]).toHaveLength(2)
    const rimetti = within(carta).getByText("Rimetti i valori di partenza")
    expect(rimetti.className).toBe("al-bottone al-bottone--contorno")
    fireEvent.click(rimetti)
    expect(campo(carta, ALT).value).toBe("30")
    expect(campo(carta, "Mesi buoni: ore visibili almeno, il 15 del mese").value).toBe("3")
    expect(carta.querySelector(".al-testo--nota.al-testo--forte")).toBeNull()
  })
})

describe("la Luna per oggetto", () => {
  const luna = () => screen.findByRole("region", { name: "Luna per oggetto" })

  it("ogni banda: etichetta, gradi e giorni, partenza e fonte; la nota dell'altezza", async () => {
    await planner()
    const c = await luna()
    expect(c.style.getPropertyValue("--carta-pad")).toBe("24px 28px")
    expect(c.querySelector(".al-imp__riga-22 .al-testo--titolo")?.textContent).toBe(
      "Luna per oggetto",
    )
    expect(c.querySelector(".al-imp__riga-22 .al-testo--piccolo")?.textContent).toBe(
      "per la banda del filtro · al posto della distanza fissa",
    )
    const righe = [...c.querySelectorAll(".al-imp__riga-15")].map((r) => [
      r.querySelector(".al-imp__blocco-16")?.textContent,
      [...r.querySelectorAll("input")].map((i) => [
        i.getAttribute("aria-label"),
        i.value,
        i.placeholder,
      ]),
      [...r.querySelectorAll(".al-imp__colonna-12 .al-testo--tenue")].map((x) => x.textContent),
      r.querySelector(".al-imp__blocco-17")?.textContent,
    ])
    expect(righe).toEqual([
      [
        "Luna, banda larga (L, RGB, colore)",
        [
          ["Luna, banda larga (L, RGB, colore), gradi a Luna piena", "120", "120"],
          ["Luna, banda larga (L, RGB, colore), giorni per la metà", "10", "10"],
        ],
        ["° a Luna piena", "metà a", "giorni"],
        "partenza 120° · metà a 10 giorni · ACP e Telescopius; giorni: nessuna convenzione, scegli tu",
      ],
      [
        "Luna, OIII",
        [
          ["Luna, OIII, gradi a Luna piena", "90", "90"],
          ["Luna, OIII, giorni per la metà", "10", "10"],
        ],
        ["° a Luna piena", "metà a", "giorni"],
        "partenza 90° · metà a 10 giorni · Telescopius; giorni: nessuna convenzione, scegli tu",
      ],
      [
        "Luna, Hα, SII, dual band",
        [
          ["Luna, Hα, SII, dual band, gradi a Luna piena", "60", "60"],
          ["Luna, Hα, SII, dual band, giorni per la metà", "7", "7"],
        ],
        ["° a Luna piena", "metà a", "giorni"],
        "partenza 60° · metà a 7 giorni · Target Scheduler",
      ],
    ])
    expect(c.querySelector(":scope > span.al-separato")?.textContent).toBe(
      "Più la Luna è piena, più l'oggetto deve stare lontano. Sotto l'orizzonte la Luna non conta.",
    )
    expect(campo(c, "Luna, OIII, gradi a Luna piena").className).toBe("al-campo al-imp__blocco-19")
  })

  it("parla il primo campo sbagliato della riga; ogni campo dice se e' sbagliato", async () => {
    await planner()
    const c = await luna()
    const gradi = campo(c, "Luna, OIII, gradi a Luna piena")
    const giorni = campo(c, "Luna, OIII, giorni per la metà")
    const riga = gradi.closest(".al-imp__riga-15") as HTMLElement
    expect(riga.querySelector(".al-imp__testo-20")).toBeNull()
    fireEvent.change(giorni, { target: { value: "20" } })
    expect(riga.querySelector(".al-imp__testo-20")?.textContent).toBe("✕ Un numero da 1 a 15.")
    expect(giorni.getAttribute("aria-invalid")).toBe("true")
    expect(gradi.getAttribute("aria-invalid")).toBe("false")
    fireEvent.change(gradi, { target: { value: "200" } })
    expect(riga.querySelector(".al-imp__testo-20")?.textContent).toBe("✕ Un numero da 0 a 180.")
    // five characters at most
    fireEvent.change(gradi, { target: { value: "1234567" } })
    expect(gradi.value).toBe("12345")
  })

  it("scrive solo un valore nuovo e valido; Invio lo lascia", async () => {
    await planner()
    const c = await luna()
    const gradi = campo(c, "Luna, banda larga (L, RGB, colore), gradi a Luna piena")
    fireEvent.blur(gradi)
    fireEvent.change(gradi, { target: { value: "190" } })
    fireEvent.blur(gradi)
    await aspetta()
    expect(patch()).toEqual([])
    fireEvent.change(gradi, { target: { value: "100" } })
    gradi.focus()
    fireEvent.keyDown(gradi, { key: "Tab" })
    await aspetta()
    expect(patch()).toEqual([])
    fireEvent.keyDown(gradi, { key: "Enter" })
    await waitFor(() =>
      expect(patch().map((p) => p.corpo)).toEqual([{ values: { moon_broad_deg: 100 } }]),
    )
  })

  it("la nota dice l'altezza sotto cui la Luna non conta", async () => {
    await planner(preferenze({ moon_above_deg: -5 }))
    const c = await luna()
    expect(c.querySelector(":scope > span.al-separato")?.textContent).toMatch(
      /Sotto −5° la Luna non conta\.$/,
    )
  })
})

describe("la notte del piano", () => {
  it("la banda larga fissa, la stretta a scelta; la scelta ha l'anello", async () => {
    await planner()
    const c = await screen.findByRole("region", { name: "La notte del piano" })
    expect(c.querySelector(".al-imp__riga-22 .al-testo--titolo")?.textContent).toBe(
      "La notte del piano",
    )
    expect(c.querySelector(".al-imp__riga-22 .al-testo--piccolo")?.textContent).toBe("crepuscolo")
    expect(c.querySelector(":scope > span.al-separato")).toBeNull()
    const righe = [...c.querySelectorAll(".al-imp__riga-15")]
    expect(righe.map((r) => r.querySelector(".al-imp__blocco-16")?.textContent)).toEqual([
      "Crepuscolo ammesso, banda larga",
      "Crepuscolo ammesso, banda stretta",
    ])
    expect(righe.map((r) => r.querySelector(".al-imp__blocco-17")?.textContent)).toEqual([
      "fisso",
      "partenza buio astronomico",
    ])
    expect(righe[0]?.querySelector(".al-imp__colonna-12 > .al-testo")?.textContent).toBe(
      "buio astronomico",
    )
    const scelte = within(c).getAllByRole("radio")
    expect(scelte.map((s) => [s.textContent, s.getAttribute("aria-checked"), s.className])).toEqual(
      [
        ["buio astronomico", "true", "al-scelta__voce"],
        ["crepuscolo nautico · Sole sotto −6°", "false", "al-scelta__voce"],
      ],
    )
    // the one already chosen writes nothing
    fireEvent.click(scelte[0] as HTMLElement)
    await aspetta()
    expect(patch()).toEqual([])
  })
})

describe("sul telefono", () => {
  it("le carte strette, le teste senza sottotitolo, gli errori e il bottone del telefono", async () => {
    window.innerWidth = 500
    const carta = await planner(preferenze({ planner_alt_deg: 40 }))
    expect(document.querySelector(".al-comune__griglia-3")).toBeNull()
    expect(document.querySelector(".al-imp__griglia-2")).toBeNull()
    expect(carta.style.getPropertyValue("--carta-pad")).toBe("20px")
    expect(carta.querySelector(".al-testo--titolo")?.textContent).toBe("Planner")
    expect(carta.querySelector(".al-imp__riga-9")).toBeNull()
    const righe = [...carta.querySelectorAll(".al-riga.al-tra.al-separato")]
    expect(righe).toHaveLength(9)
    expect(righe[0]?.querySelector(".al-colonna > .al-testo--testo")?.textContent).toBe(ALT)
    expect(righe[0]?.querySelector(".al-colonna > .al-testo--nota")?.textContent).toBe(
      "partenza 30° · massa d'aria 2",
    )
    expect(righe[0]?.querySelector(":scope > .al-riga > .al-testo--piccolo")?.textContent).toBe("°")
    const alt = campo(carta, ALT)
    expect(alt.className).toBe("al-campo al-campo--numero al-imp__blocco-19")
    // the phone does not say "cambiato"
    expect(carta.querySelector(".al-testo--nota.al-testo--forte")).toBeNull()
    fireEvent.change(alt, { target: { value: "99" } })
    expect(carta.querySelector(".al-tinta--male")?.textContent).toBe("✕ Un numero da 0 a 90.")
    expect(within(carta).getByText("Rimetti i valori di partenza").className).toBe(
      "al-bottone al-bottone--contorno al-bottone--blocco",
    )
    expect(carta.querySelector(".al-imp__riga-21")).toBeNull()
    const luna = screen.getByRole("region", { name: "Luna per oggetto" })
    expect(luna.style.getPropertyValue("--carta-pad")).toBe("20px")
    expect(luna.querySelector(".al-testo--titolo")?.textContent).toBe("Luna per oggetto")
    expect(campo(luna, "Luna, OIII, gradi a Luna piena").className).toBe(
      "al-campo al-imp__blocco-19",
    )
    const notte = screen.getByRole("region", { name: "La notte del piano" })
    expect(
      within(notte)
        .getAllByRole("radio")
        .map((r) => r.className),
    ).toEqual(["al-scelta__voce", "al-scelta__voce"])
  })
})
