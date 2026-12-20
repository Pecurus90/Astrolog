// @vitest-environment jsdom
/**
 * Le carte delle Notti (`src/NottiCarte.tsx`, il telefono in `src/NottiTelefono.tsx`), disegnate
 * da sole: la protagonista sul desktop e sul telefono, le righe di *A confronto*, *Tutto
 * l'archivio*. Classi della consegna, testi da t(), ruoli e aria; il colore no, jsdom non ha la
 * cascata.
 */
import { fireEvent, render, screen, within } from "@testing-library/react"
import type { ReactElement } from "react"
import { MemoryRouter } from "react-router"
import { afterEach, describe, expect, it, vi } from "vitest"

import type { Formato } from "../src/componenti/Tema"
import { t } from "../src/i18n"
import { AConfronto, Protagonista, TuttoLArchivio, type VoceFuori } from "../src/NottiCarte"
import { ProtagonistaTelefono, TuttoLArchivioTelefono } from "../src/NottiTelefono"
import type { Elenco, Notte } from "../src/NottiDati"
import { pulisci, una } from "./banco"

afterEach(pulisci)

const METEO: Notte["weather"] = {
  state: "ok",
  arrives_on: null,
  verdict: "go",
  cloud_total_pct: 8,
  usable_hours: 7,
  window: "dark",
  window_hours: 9,
  transparency: 88,
  exposure_s: 7920,
  dark_s: 14400,
  without_aerosol: false,
  sky_word: "scattered",
  cloud_shown_pct: 8,
}

const oggetto = (key: string, integration_s: number, bar_pct: number) => ({
  key,
  name: key.toUpperCase(),
  frames: 1,
  integration_s,
  untimed: 0,
  bar_pct,
})

const PIENA: Notte = {
  id: 7,
  night_date: "2026-09-30",
  site: "Cima Ekar",
  site_source: "detected",
  site_from: "frames",
  shooting: { kind: "mixed", broadband_s: 12600, dark_s: 27000 },
  frames: 3,
  integration_s: 10800,
  untimed: 0,
  objects: [
    oggetto("m-51", 7200, 100),
    oggetto("m-101", 3600, 50),
    oggetto("m-13", 1800, 25),
    oggetto("m-27", 600, 5),
  ],
  filters: [
    { name: "Ha", passband: "HA", frames: 2, integration_s: 7200, untimed: 0 },
    { name: "OIII", passband: "OIII", frames: 1, integration_s: 3600, untimed: 0 },
  ],
  moon: { phase_key: "waxing_gibbous", illumination_pct: 69, lit_side: "right" },
  weather: METEO,
}

// Una notte di un sito senza fuso: niente ripresa, Luna, tacche; il cielo porta al sito.
const SENZA_FUSO: Notte = {
  ...PIENA,
  id: 6,
  night_date: "2026-09-28",
  site: "Casa",
  site_from: "home",
  shooting: null,
  integration_s: 0,
  untimed: 3,
  objects: [{ ...oggetto("m-31", 0, 0), untimed: 1 }],
  filters: [],
  moon: null,
  weather: { ...METEO, state: "unknown", verdict: null, exposure_s: null },
}

const conRouter = (ui: ReactElement) => render(<MemoryRouter>{ui}</MemoryRouter>)

function protagonista(
  notte: Notte,
  formato: Formato,
  extra: Partial<{
    sola: boolean
    onPrima: () => void
    onDopo: () => void
    onApri: () => void
  }> = {},
) {
  const sola = extra.sola ?? false
  const onApri = extra.onApri ?? (() => {})
  conRouter(
    formato === "desktop" ? (
      <Protagonista notte={notte} sola={sola} onApri={onApri} />
    ) : (
      <ProtagonistaTelefono
        notte={notte}
        sola={sola}
        onPrima={extra.onPrima}
        onDopo={extra.onDopo}
        onApri={onApri}
      />
    ),
  )
  return screen.getByRole("region", { name: "La notte" })
}

const testi = (dentro: Element, selettore: string): string[] =>
  [...dentro.querySelectorAll(selettore)].map((e) => e.textContent ?? "")

const tacche = (carta: HTMLElement): string[] =>
  [...una(carta, ".al-notti__barrette").children].map((s) => s.className)

describe("la protagonista sul desktop", () => {
  it("occupa otto colonne accanto alla striscia, dodici da sola", () => {
    expect(protagonista(PIENA, "desktop").style.getPropertyValue("--carta-colonna")).toBe("span 8")
    pulisci()
    expect(
      protagonista(PIENA, "desktop", { sola: true }).style.getPropertyValue("--carta-colonna"),
    ).toBe("span 12")
  })

  it("il sito porta il segno della misura del desktop e dice da dove viene", () => {
    const carta = protagonista(PIENA, "desktop")
    const sito = una(carta, ".al-notti__riga-5")
    expect(sito.classList).toContain("al-pillola")
    expect(sito.querySelector("use")?.getAttribute("href")).toBe("#ico-posizione")
    // v79: the pill holds only the name; the source sits beside it, outside the pill
    expect(sito.textContent).toBe("Cima Ekar")
    expect(sito.querySelector(".al-notti__sito-fonte")).toBeNull()
    const insieme = una(carta, ".al-notti__sito")
    expect(una(insieme, ".al-notti__sito-fonte").textContent).toBe("dai frame")
    expect(una(sito, ".al-notti__sito-nome").textContent).toBe("Cima Ekar")
    expect(sito.getAttribute("title")).toBe("Cima Ekar · dai frame")
  })

  it("titolo, ore grandi, parola e frame nei loro posti", () => {
    const carta = protagonista(PIENA, "desktop")
    expect(una(carta, "b.al-testo--titolo").textContent).toBe("Mercoledì 30 settembre 2026")
    expect(una(carta, '.al-testo--numero-enorme[data-an="big"]').textContent).toBe("3 h")
    expect(una(carta, ".al-comune__colonna-15 .al-testo--medio").textContent).toBe("Integrazione")
    expect(una(carta, ".al-comune__colonna-15 .al-testo--piccolo").textContent).toBe("3 frame")
  })

  it("la freccia apre Tutto della notte", () => {
    const apri = vi.fn()
    const carta = protagonista(PIENA, "desktop", { onApri: apri })
    const freccia = within(carta).getByRole("link", { name: "Tutto della notte" })
    expect(freccia.getAttribute("aria-haspopup")).toBe("dialog")
    expect(freccia.querySelector("use")?.getAttribute("href")).toBe("#ico-su-destra")
    fireEvent.click(freccia)
    expect(apri).toHaveBeenCalledOnce()
  })

  it("una notte buona porta la pillola buona, con le nuvole e la posa accanto", () => {
    const carta = protagonista(PIENA, "desktop")
    const pillola = una(carta, ".al-notti__riga-7 .al-pillola")
    expect(pillola.className).toContain("al-pillola--buona")
    expect(pillola.className).toContain("al-pillola--piccola")
    expect(pillola.textContent).toContain("buona")
    expect(una(carta, ".al-notti__colonna-2 > b").textContent).toBe("Nuvole sparse, in media 8%")
    expect(una(carta, ".al-notti__colonna-2 > .al-testo--piccolo").textContent).toBe(
      "2 h 12 di posa su 4 h di buio",
    )
  })

  it("le tacche, nella loro barra: una per ora di buio, piene quante le ore di posa, nel colore dell'esito", () => {
    const carta = protagonista(PIENA, "desktop")
    expect(una(carta, ".al-notti__barrette").getAttribute("aria-hidden")).toBe("true")
    expect(tacche(carta)).toEqual([
      "al-barrette__ora al-barrette__ora--buona",
      "al-barrette__ora al-barrette__ora--buona",
      "al-barrette__ora al-barrette__ora--vuota",
      "al-barrette__ora al-barrette__ora--vuota",
    ])
  })

  it("le tacche piene di una notte incerta prendono il colore dell'incerta", () => {
    const incerta = { ...PIENA, weather: { ...METEO, verdict: "marginal" as const } }
    expect(tacche(protagonista(incerta, "desktop"))[0]).toContain("al-barrette__ora--incerta")
  })

  it("le tacche piene di una notte non adatta prendono il colore della non adatta", () => {
    const no = { ...PIENA, weather: { ...METEO, verdict: "nogo" as const } }
    expect(tacche(protagonista(no, "desktop"))[0]).toContain("al-barrette__ora--non-adatta")
  })

  it("la ripresa sta nella sua riga, la Luna nella sua", () => {
    const carta = protagonista(PIENA, "desktop")
    expect(
      within(una(carta, ".al-notti__riga-8")).getByRole("img").getAttribute("aria-label"),
    ).toBe("Ripresa: 3 h 30 di banda larga")
    const luna = una(carta, ".al-notti__riga-10")
    expect(luna.textContent).toContain("Gibbosa crescente")
    expect(luna.textContent).toContain("illuminata al 69%")
  })

  it("gli oggetti: etichetta, nome, barra e ore, poi quanti altri", () => {
    const carta = protagonista(PIENA, "desktop")
    const colonne = carta.querySelectorAll(".al-notti__griglia-3 > .al-conf__fin")
    expect(colonne).toHaveLength(2)
    const og = colonne[0] as HTMLElement
    expect(testi(og, ":scope > .al-testo--piccolo")).toEqual(["oggetti", "e 1 altro"])
    expect(og.querySelectorAll(".al-notti__griglia-4")).toHaveLength(3)
    expect(testi(og, ".al-notti__griglia-4 > b")).toEqual(["M-51", "M-101", "M-13"])
    expect(testi(og, ".al-notti__testo-7")).toEqual(["2 h", "1 h", "30 min"])
    const barra = una(og, ".al-barra--spessa > .al-barra__pieno")
    expect(barra.dataset["an"]).toBe("barra")
    expect(barra.style.getPropertyValue("--barra-parte")).toBe("100%")
  })

  it("i filtri: etichetta e barra con una riga per filtro", () => {
    const carta = protagonista(PIENA, "desktop")
    const fi = carta.querySelectorAll(".al-notti__griglia-3 > .al-conf__fin")[1] as HTMLElement
    expect(una(fi, ":scope > .al-testo--piccolo").textContent).toBe("filtri")
    expect(within(fi).getByRole("img").getAttribute("aria-label")).toBe("Filtri: Ha 2 h, OIII 1 h")
    expect(fi.querySelectorAll(".al-legenda__voce")).toHaveLength(2)
  })

  it("un sito senza fuso: pillola mancante, il bottone piccolo verso il sito, niente tacche, ripresa, Luna", () => {
    const carta = protagonista(SENZA_FUSO, "desktop")
    expect(una(carta, ".al-notti__riga-7 .al-pillola").className).toContain("al-pillola--mancante")
    const link = within(carta).getByRole("link", { name: "Modifica sito" })
    expect(link.getAttribute("href")).toBe("/impostazioni/siti")
    expect(link.className).toBe("al-bottone al-bottone--pieno")
    expect(carta.querySelector(".al-notti__barrette")).toBeNull()
    expect(carta.querySelector(".al-notti__riga-8")).toBeNull()
    expect(carta.querySelector(".al-notti__riga-10")).toBeNull()
  })

  it("tre oggetti o meno non scrivono altri", () => {
    const carta = protagonista({ ...PIENA, objects: PIENA.objects.slice(0, 2) }, "desktop")
    const og = una(carta, ".al-conf__fin")
    expect(testi(og, ":scope > .al-testo--piccolo")).toEqual(["oggetti"])
  })

  it("una notte senza meteo ha la pillola mancante e niente link al sito", () => {
    const carta = protagonista({ ...PIENA, weather: { ...METEO, verdict: null } }, "desktop")
    expect(una(carta, ".al-notti__riga-7 .al-pillola").className).toContain("al-pillola--mancante")
    expect(carta.querySelector('a[href="/impostazioni/siti"]')).toBeNull()
  })
})

describe("la protagonista sul telefono", () => {
  it("il sito porta il segno piu' piccolo, nella riga del telefono", () => {
    const carta = protagonista(PIENA, "telefono")
    expect(carta.querySelector(".al-notti__riga-5")).toBeNull()
    expect(una(carta, ".al-notti__riga-27 svg").getAttribute("width")).toBe("13")
    expect(una(carta, ".al-notti__testo-24").textContent).toBe("Mercoledì 30 settembre 2026")
    expect(carta.style.getPropertyValue("--carta-colonna")).toBe("")
  })

  it("le frecce vanno alla notte prima e dopo; una che non c'e' e' spenta", () => {
    const prima = vi.fn()
    const carta = protagonista(PIENA, "telefono", { onPrima: prima })
    const indietro = within(carta).getByLabelText("La notte prima")
    const avanti = within(carta).getByLabelText("La notte dopo")
    expect(indietro.textContent).toBe("‹")
    expect(avanti.textContent).toBe("›")
    expect(indietro.className).toBe("al-notti__tondo-1")
    expect(indietro.getAttribute("aria-disabled")).toBeNull()
    expect(indietro.style.opacity).toBe("1")
    expect(avanti.getAttribute("aria-disabled")).toBe("true")
    expect(avanti.style.opacity).toBe("0.35")
    fireEvent.click(indietro)
    expect(prima).toHaveBeenCalledTimes(1)
  })

  it("la freccia dopo, quando c'e', e' accesa e chiama", () => {
    const dopo = vi.fn()
    const carta = protagonista(PIENA, "telefono", { onDopo: dopo })
    const avanti = within(carta).getByLabelText("La notte dopo")
    expect(avanti.getAttribute("aria-disabled")).toBeNull()
    expect(avanti.style.opacity).toBe("1")
    const indietro = within(carta).getByLabelText("La notte prima")
    expect(indietro.style.opacity).toBe("0.35")
    expect(indietro.getAttribute("aria-disabled")).toBe("true")
    fireEvent.click(avanti)
    expect(dopo).toHaveBeenCalledTimes(1)
  })

  it("da sola non ha frecce", () => {
    const carta = protagonista(PIENA, "telefono", { sola: true })
    expect(within(carta).queryByLabelText("La notte prima")).toBeNull()
    expect(carta.querySelector(".al-notti__riga-28")).toBeNull()
  })

  it("ore, cielo, ripresa, tacche e Luna nei posti del telefono", () => {
    const carta = protagonista(PIENA, "telefono")
    expect(una(carta, '.al-notti__testo-25[data-an="big"]').textContent).toBe("3 h")
    expect(una(carta, ".al-notti__colonna-15 .al-notti__testo-26").textContent).toBe("Integrazione")
    expect(una(carta, ".al-notti__colonna-15 .al-notti__testo-11").textContent).toBe("3 frame")
    expect(una(carta, ".al-notti__riga-30 .al-notti__testo-11").textContent).toBe("cielo")
    expect(una(carta, ".al-notti__riga-30 .al-pillola").className).toContain("al-pillola--buona")
    expect(una(carta, ".al-notti__testo-23").textContent).toBe("Nuvole sparse, in media 8%")
    expect(una(carta, ".al-notti__testo-27").textContent).toBe("2 h 12 di posa su 4 h di buio")
    expect(
      within(una(carta, ".al-notti__colonna-16"))
        .getAllByRole("img")[0]
        ?.getAttribute("aria-label"),
    ).toBe("Ripresa: 3 h 30 di banda larga")
    const segni = una(carta, ".al-notti__riga-31")
    expect(segni.querySelectorAll(".al-notti__pillola-1")).toHaveLength(4)
    expect(carta.querySelector(".al-notti__barrette")).toBeNull()
    expect(una(carta, ".al-notti__colonna-16 > .al-notti__testo-11").textContent).toBe(
      t("nights.ticks"),
    )
    expect(una(carta, ".al-notti__riga-32").textContent).toContain("illuminata al 69%")
  })

  it("oggetti e filtri nelle colonne del telefono", () => {
    const carta = protagonista(PIENA, "telefono")
    const og = una(carta, ".al-notti__colonna-17")
    expect(testi(og, ":scope > .al-notti__testo-11")).toEqual(["oggetti", "e 1 altro"])
    expect(og.querySelectorAll(".al-notti__griglia-8")).toHaveLength(3)
    expect(testi(og, ".al-notti__blocco-11")).toEqual(["M-51", "M-101", "M-13"])
    expect(testi(og, ".al-notti__testo-29")).toEqual(["2 h", "1 h", "30 min"])
    expect(carta.querySelector(".al-notti__griglia-4")).toBeNull()
    const fi = una(carta, ".al-notti__colonna-18")
    expect(una(fi, ":scope > .al-notti__testo-11").textContent).toBe("filtri")
  })

  it("un sito senza fuso: bottone a tutta riga verso il sito, niente ripresa, tacche, Luna", () => {
    const carta = protagonista(SENZA_FUSO, "telefono")
    const link = within(carta).getByRole("link", { name: "Modifica sito" })
    expect(link.className).toBe(
      "al-bottone al-bottone--pieno al-bottone--blocco al-notti__testo-28",
    )
    expect(una(carta, ".al-pillola").className).toContain("al-pillola--mancante")
    expect(within(una(carta, ".al-notti__colonna-16")).queryByRole("img")).toBeNull()
    expect(carta.querySelector(".al-notti__riga-31")).toBeNull()
    expect(carta.querySelector(".al-notti__riga-32")).toBeNull()
  })
})

const MESI: Elenco["months"] = [{ month: "2026-09", nights: 2, integration_s: 10800, untimed: 0 }]

const AGOSTO: Notte = { ...PIENA, id: 3, night_date: "2026-08-15", shooting: null, moon: null }

type Altre = Parameters<typeof AConfronto>[0]["altre"]

function confronto(
  notti: Notte[],
  extra: {
    scelta?: number
    onScegli?: (id: number) => void
    altre?: Altre
    sotto?: string | null
  } = {},
) {
  conRouter(
    <AConfronto
      notti={notti}
      mesi={MESI}
      colonne={8}
      sotto={extra.sotto === undefined ? "2 notti con questi criteri" : extra.sotto}
      conta="2 di 30"
      scelta={extra.scelta}
      onScegli={extra.onScegli ?? (() => undefined)}
      altre={extra.altre ?? null}
    />,
  )
  return screen.getByRole("region", { name: "A confronto" })
}

const riga = (carta: HTMLElement, i: number): HTMLElement =>
  carta.querySelectorAll<HTMLElement>('[data-an="riga"]')[i] as HTMLElement

// the row's six columns, in the order of the heads
const colonna = (r: HTMLElement, i: number): HTMLElement => r.children[i] as HTMLElement

describe("A confronto", () => {
  it("il titolo, la riga sotto, le colonne e il conto", () => {
    const carta = confronto([PIENA])
    expect(una(carta, ".al-notti__riga-15 .al-testo--titolo").textContent).toBe("A confronto")
    expect(una(carta, ".al-notti__riga-15 .al-testo--piccolo").textContent).toBe(
      "2 notti con questi criteri",
    )
    const teste = una(carta, ".al-notti__griglia-5")
    expect(teste.getAttribute("aria-hidden")).toBe("true")
    expect(testi(teste, "span")).toEqual([
      "giorno",
      "sito e oggetti",
      "integrazione",
      "filtri",
      "cielo",
      "Luna",
    ])
    expect(una(carta, ".al-notti__testo-16").textContent).toBe("2 di 30")
    expect(carta.style.getPropertyValue("--carta-colonna")).toBe("span 8")
  })

  it("senza criteri il titolo sta da solo", () => {
    const carta = confronto([PIENA], { sotto: null })
    expect(carta.querySelector(".al-notti__riga-15 .al-testo--piccolo")).toBeNull()
  })

  it("senza aerosol nello storico: lo dice la testa del cielo e chi legge la riga (v77)", () => {
    const senza = { ...PIENA, weather: { ...METEO, without_aerosol: true } }
    const carta = confronto([senza])
    const teste = testi(una(carta, ".al-notti__griglia-5"), "span")
    expect(teste[4]).toBe("cielo · senza aerosol")
    expect(riga(carta, 0).getAttribute("aria-label")).toContain(
      "2 h 12 di posa su 4 h · senza aerosol",
    )
  })

  it("le notti si raggruppano per mese, il mese col nome maiuscolo e la sua somma", () => {
    const carta = confronto([PIENA, SENZA_FUSO, AGOSTO])
    const mesi = carta.querySelectorAll(".al-notti__riga-16")
    expect([...mesi].map((m) => m.querySelector("b")?.textContent)).toEqual([
      "Settembre 2026",
      "Agosto 2026",
    ])
    expect([...mesi].map((m) => m.querySelector("span")?.textContent)).toEqual([
      "2 notti · 3 h",
      "",
    ])
    expect(carta.querySelectorAll('[data-an="riga"]')).toHaveLength(3)
  })

  it("ogni riga dice giorno, sito, oggetti, ore, frame, filtri, cielo e Luna", () => {
    const r = riga(confronto([PIENA]), 0)
    expect(r.className).toBe("al-riga-elenco al-notti__griglia-6")
    expect(r.getAttribute("aria-label")).toBe(
      "Mercoledì 30 settembre 2026, Cima Ekar, 3 h, cielo: buona",
    )
    expect(testi(colonna(r, 0), "span")).toEqual(["30", "mer"])
    expect(testi(colonna(r, 1), ":scope > *")).toEqual([
      "Cima Ekar",
      "M-51 · M-101 · M-13 e 1 altro",
    ])
    expect(testi(colonna(r, 2), "span")).toEqual(["3 h", "3 frame"])
    expect(una(colonna(r, 3), ".al-comune__blocco-3").textContent).toBe("Ha · OIII")
    const pillola = una(colonna(r, 4), ".al-pillola")
    expect(pillola.className).toContain("al-pillola--buona")
    expect(pillola.className).toContain("al-pillola--minima")
    expect(una(colonna(r, 4), ".al-testo--di-fila").textContent).toBe("2 h 12 di posa su 4 h")
    expect(within(colonna(r, 4)).getByRole("img").getAttribute("aria-label")).toBe(
      "Ripresa: 3 h 30 di banda larga",
    )
    expect(colonna(r, 5).textContent).toBe("69%")
    expect(colonna(r, 5).querySelector("svg")).not.toBeNull()
  })

  it("una riga senza tempo, meteo, ripresa e Luna lo dice senza buchi", () => {
    const r = riga(confronto([SENZA_FUSO]), 0)
    expect(una(colonna(r, 2), ".al-testo--medio").textContent).toBe("senza durata")
    expect(r.getAttribute("aria-label")).toContain(", senza durata, cielo: non disponibile")
    expect(una(r, ".al-pillola").className).toContain("al-pillola--mancante")
    expect(within(colonna(r, 4)).queryByRole("img")).toBeNull()
    expect(colonna(r, 5).textContent).toBe("")
    expect(colonna(r, 5).querySelector("svg")).toBeNull()
  })

  it("i frame che non dicono il filtro hanno il loro nome sotto la barra", () => {
    const sola = riga(confronto([SENZA_FUSO]), 0)
    expect(una(colonna(sola, 3), ".al-comune__blocco-3").textContent).toBe("Filtro non indicato")
  })

  it("i frame senza filtro accanto agli altri si dicono per ultimi", () => {
    const misti: Notte = {
      ...PIENA,
      filters: [
        ...PIENA.filters,
        { name: "__no_filter__", passband: "UNKNOWN", frames: 1, integration_s: 60, untimed: 0 },
      ],
    }
    const r = riga(confronto([misti]), 0)
    expect(una(colonna(r, 3), ".al-comune__blocco-3").textContent).toBe(
      "Ha · OIII · Filtro non indicato",
    )
  })

  it("la riga scelta e' quella corrente, sulla carta; le altre no", () => {
    const carta = confronto([PIENA, SENZA_FUSO], { scelta: 6 })
    const [a, b] = [riga(carta, 0), riga(carta, 1)]
    expect(a.getAttribute("aria-current")).toBeNull()
    expect(b.getAttribute("aria-current")).toBe("true")
    expect(una(b, ".al-pillola").className).toContain("al-pillola--su-carta")
    expect(una(a, ".al-pillola").className).not.toContain("al-pillola--su-carta")
  })

  it("toccare una riga sceglie quella notte", () => {
    const scegli = vi.fn()
    const carta = confronto([PIENA, SENZA_FUSO], { onScegli: scegli })
    fireEvent.click(riga(carta, 1))
    expect(scegli).toHaveBeenCalledWith(6)
  })

  it("senza notti lo dice", () => {
    const carta = confronto([])
    expect(una(carta, ".al-notti__colonna-9 .al-pannello__titolo").textContent).toBe(
      "Nessuna notte con questi criteri",
    )
    pulisci()
    expect(confronto([PIENA]).querySelector(".al-notti__colonna-9")).toBeNull()
  })

  it("Carica altre chiama, ed e' ne' spento ne' occupato", () => {
    const altre = vi.fn()
    const carta = confronto([PIENA], {
      altre: {
        testo: "Carica altre",
        spento: false,
        occupato: false,
        errore: false,
        onAltre: altre,
      },
    })
    const bottone = within(carta).getByText("Carica altre")
    expect(bottone.getAttribute("aria-disabled")).toBe("false")
    expect(bottone.getAttribute("aria-busy")).toBe("false")
    fireEvent.click(bottone)
    expect(altre).toHaveBeenCalledTimes(1)
    expect(within(carta).queryByText(t("nights.more.failed"))).toBeNull()
  })

  it("Carica altre spento e occupato non chiama; un errore lo dice sotto", () => {
    const altre = vi.fn()
    const carta = confronto([PIENA], {
      altre: { testo: "Carico altre", spento: true, occupato: true, errore: true, onAltre: altre },
    })
    const bottone = within(carta).getByText("Carico altre")
    expect(bottone.getAttribute("aria-disabled")).toBe("true")
    expect(bottone.getAttribute("aria-busy")).toBe("true")
    fireEvent.click(bottone)
    expect(altre).not.toHaveBeenCalled()
    const errore = within(carta).getByRole("alert")
    expect(errore.textContent).toContain(t("nights.more.failed"))
    expect(errore.querySelector(".al-segno--non-adatta")?.textContent).toBe("!")
  })
})

const TOTALI: NonNullable<Elenco["totals"]> = {
  nights: 12,
  frames: 400,
  integration_s: 36000,
  untimed: 0,
  objects: 5,
}

const FUORI: VoceFuori[] = [
  { chiave: "review", n: 37, a: "/da-confermare" },
  { chiave: "site", n: 112, a: "/impostazioni/siti" },
  { chiave: "date", n: 9, a: "/da-confermare?sezione=senza-data" },
]

function archivio(formato: Formato, tot = TOTALI, fuori = FUORI) {
  conRouter(
    formato === "desktop" ? (
      <TuttoLArchivio tot={tot} fuori={fuori} />
    ) : (
      <TuttoLArchivioTelefono tot={tot} fuori={fuori} />
    ),
  )
  return screen.getByRole("region", { name: "Tutto l’archivio" })
}

describe("Tutto l'archivio", () => {
  it("sul desktop: le notti, i totali e le voci fuori", () => {
    const carta = archivio("desktop")
    expect(carta.style.getPropertyValue("--carta-colonna")).toBe("span 12")
    expect(una(carta, ".al-colonna > .al-testo--piccolo").textContent).toBe("tutto l’archivio")
    expect(una(carta, ".al-testo--numero-enorme").textContent).toBe("12")
    expect(una(carta, ".al-riga--base > .al-testo--medio").textContent).toBe("notti")
    expect(una(carta, ".al-notti__blocco-8").textContent).toBe("5 oggetti · 400 frame · 10 h")
    expect(within(carta).queryByText("Le copie calibrate non sono contate.")).toBeNull()
    expect(una(carta, ".al-notti__colonna-11 > .al-testo--piccolo").textContent).toBe(
      "fuori da ogni notte",
    )
    expect(una(carta, ".al-comune__griglia-4").children).toHaveLength(3)
  })

  it("ogni voce dice cosa e perche', ed e' un link con la freccia", () => {
    const carta = archivio("desktop")
    const voci = [...una(carta, ".al-comune__griglia-4").children] as HTMLElement[]
    expect(
      voci.map((v) => v.querySelector(".al-flessibile > .al-testo--testo")?.textContent),
    ).toEqual(["da confermare", "senza sito", "senza data"])
    expect(
      voci.map((v) => v.querySelector(".al-flessibile > .al-testo--piccolo")?.textContent),
    ).toEqual([
      "aspettano una risposta",
      "seleziona il sito: entrano nelle notti",
      "scrivi la data o la notte della cartella",
    ])
    expect(voci.map((v) => v.querySelector("b")?.textContent)).toEqual(["37", "112", "9"])
    expect(voci.map((v) => v.tagName)).toEqual(["A", "A", "A"])
    expect(voci[0]?.className).toBe("al-notti__riga-20 al-interno al-riga al-spazio-3")
    expect(voci[0]?.getAttribute("aria-label")).toBe(
      "Apri Da confermare: 37 da confermare, aspettano una risposta",
    )
    expect(voci[1]?.getAttribute("href")).toBe("/impostazioni/siti")
    expect(voci[2]?.getAttribute("href")).toBe("/da-confermare?sezione=senza-data")
    expect(voci[0]?.querySelector("use")?.getAttribute("href")).toBe("#ico-su-destra")
  })

  it("senza ore non scrive zero ore; i frame senza durata si contano", () => {
    const carta = archivio("desktop", { ...TOTALI, integration_s: 0, untimed: 4 })
    expect(una(carta, ".al-notti__blocco-8").textContent).toBe(
      "5 oggetti · 400 frame · 4 frame senza durata",
    )
  })

  it("senza voci fuori non c'e' la sezione", () => {
    const carta = archivio("desktop", TOTALI, [])
    expect(carta.querySelector(".al-notti__colonna-11")).toBeNull()
    expect(within(carta).queryByText("fuori da ogni notte")).toBeNull()
  })

  it("sul telefono: le stesse cose nei posti del telefono", () => {
    const carta = archivio("telefono")
    expect(carta.style.getPropertyValue("--carta-colonna")).toBe("")
    expect(carta.querySelector(".al-notti__blocco-8")).toBeNull()
    expect(testi(carta, ":scope > .al-notti__testo-11")).toEqual(["tutto l’archivio"])
    expect(una(carta, ".al-notti__riga-33 .al-notti__testo-30").textContent).toBe("12")
    expect(una(carta, ".al-notti__riga-33 .al-notti__testo-26").textContent).toBe("notti")
    expect(una(carta, ":scope > .al-notti__testo-18").textContent).toBe(
      "5 oggetti · 400 frame · 10 h",
    )
    expect(una(carta, ".al-notti__testo-31").textContent).toBe("fuori da ogni notte")
    const voci = [...carta.querySelectorAll<HTMLElement>(".al-notti__riga-34")]
    expect(voci.map((v) => v.tagName)).toEqual(["A", "A", "A"])
  })

  it("sul telefono, senza voci fuori, niente titolo delle voci", () => {
    const carta = archivio("telefono", TOTALI, [])
    expect(carta.querySelector(".al-notti__testo-31")).toBeNull()
  })

  it("una voce sola fuori basta per la sezione", () => {
    const carta = archivio("telefono", TOTALI, [{ chiave: "date", n: 1, a: "/da-confermare" }])
    expect(una(carta, ".al-notti__testo-31").textContent).toBe("fuori da ogni notte")
  })
})
