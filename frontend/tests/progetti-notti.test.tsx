// @vitest-environment jsdom
/**
 * **Le notti** di un progetto (tavola v82, `notti` 256-261): l'ultima notte e cio' che il gruppo
 * dice dopo, poi il calendario delle notti riprese, un mese alla volta, col giorno che si apre.
 */
import { fireEvent, screen, waitFor, within } from "@testing-library/react"
import { afterEach, describe, expect, it } from "vitest"

import { pulisci } from "./banco"
import { type Campi, apri, progetti, riga, scheda } from "./progetti-banco"

afterEach(pulisci)

const notte = (night_id: number, night_date: string, campi: Campi = {}) => ({
  night_id,
  night_date,
  site: "Casa",
  integration_s: 6000,
  frames: 20,
  shooting: "narrowband",
  ...campi,
})

async function notti(r: Campi, campi: Campi = {}, casa: string | null = "Casa") {
  progetti([r], { schede: { 1: scheda(r, campi) }, casa })
  await apri("/progetti?p=1")
  return screen.findByRole("region", { name: "Le notti" })
}

/** Each row of the card: label, value and, when there is one, the small line. */
const righe = (carta: HTMLElement) =>
  [...carta.querySelectorAll(".al-prog__colonna-17")].map((r) =>
    [...r.children].map((x) => x.textContent),
  )

describe("le righe delle notti", () => {
  it("in corso: l'ultima notte e la prossima con le ore visibili", async () => {
    const c = await notti(riga())
    expect(c.style.getPropertyValue("--carta-pad")).toBe("24px 28px")
    expect(c.dataset.gap).toBe("0")
    expect(c.querySelector(".al-prog__testo-29")?.textContent).toBe("Le notti")
    expect(righe(c)).toEqual([
      ["Ultima notte", "venerdì 20 novembre"],
      ["Prossima notte", "sabato 5 dicembre", "4 h 45 visibili"],
    ])
    const prima = c.querySelector(".al-prog__colonna-17") as HTMLElement
    expect(prima.style.borderTop).toBe("1px solid var(--linea)")
  })

  it("in corso senza notti: nessuna, ancora; nessuna entro un anno", async () => {
    const c = await notti(riga({ last_night: null, next_night: null }), { nights: [] })
    expect(righe(c)).toEqual([
      ["Ultima notte", "nessuna, ancora"],
      ["Prossima notte", "nessuna entro un anno"],
    ])
    // no nights shot: no calendar
    expect(within(c).queryByRole("link", { name: "Mese prima" })).toBeNull()
  })

  it("in attesa: il mese in cui torna buono e la regola del mese buono", async () => {
    const c = await notti(riga({ group: "waiting", next_night: null, back_month: 3 }))
    expect(righe(c)).toEqual([
      ["Ultima notte", "venerdì 20 novembre"],
      ["Mesi buoni", "Torna buono a marzo", "mese buono: almeno 3 ore visibili"],
    ])
    pulisci()
    const c2 = await notti(riga({ group: "waiting", next_night: null }), {}, null)
    // the missing home site only changes a running project's next night
    expect(righe(c2)[1]).toEqual([
      "Mesi buoni",
      "Nessun mese buono",
      "mese buono: almeno 3 ore visibili",
    ])
  })

  it("fermo: da quanto e in quali mesi buoni", async () => {
    const c = await notti(
      riga({
        group: "stalled",
        next_night: null,
        stalled: {
          since: "2025-01-10",
          first_month: "2026-01",
          last_month: "2026-04",
          for_months: 17,
        },
      }),
    )
    expect(righe(c)[1]).toEqual([
      "Fermo",
      "da 1 anno e 5 mesi",
      "mesi buoni gennaio–aprile 2026 passati senza frame",
    ])
    pulisci()
    const c2 = await notti(riga({ group: "stalled", next_night: null }))
    expect(righe(c2)[1]).toEqual(["Fermo", "da meno di un mese", "mesi buoni  passati senza frame"])
  })

  it("finito: il giorno, segnato da te", async () => {
    const c = await notti(
      riga({ group: "finished", next_night: null, finished_at: "2026-02-12T20:00:00+00:00" }),
    )
    expect(righe(c)[1]).toEqual(["Finito", "12 febbraio 2026", "segnato da te"])
  })
})

describe("il calendario delle notti riprese", () => {
  const TRE = [
    notte(11, "2026-11-20"),
    notte(12, "2026-10-03", { integration_s: 9000, shooting: "broadband" }),
    notte(13, "2026-11-22", { shooting: null }),
  ]

  it("una notte in un mese lo dice al singolare", async () => {
    const c = await notti(riga())
    expect(c.querySelector(".al-prog__colonna-18 > .al-prog__testo-16")?.textContent).toBe(
      "1 notte in 1 mese · tocca un giorno acceso",
    )
    expect(within(c).getByText("Novembre 2026")).toBeDefined()
    expect(within(c).getByText("notte di ripresa per questo progetto")).toBeDefined()
    const prima = within(c).getByRole("link", { name: "Mese prima" })
    const dopo = within(c).getByRole("link", { name: "Mese dopo" })
    expect(prima.getAttribute("aria-disabled")).toBe("true")
    expect(dopo.getAttribute("aria-disabled")).toBe("true")
  })

  it("parte dal mese piu' recente, e le frecce vanno fra i mesi con notti", async () => {
    const c = await notti(riga(), { nights: TRE })
    expect(c.querySelector(".al-prog__colonna-18 > .al-prog__testo-16")?.textContent).toBe(
      "3 notti in 2 mesi · tocca un giorno acceso",
    )
    expect(within(c).getByText("Novembre 2026")).toBeDefined()
    // every day of the month, the shot ones as buttons
    const giorni = [...c.querySelectorAll(".al-c-calendario-notti__colonna-4:not([aria-hidden])")]
    expect(giorni.map((g) => g.firstChild?.textContent)).toEqual(
      Array.from({ length: 30 }, (_, i) => String(i + 1)),
    )
    expect(
      within(c)
        .getAllByRole("button")
        .map((b) => b.getAttribute("aria-label")),
    ).toEqual(["venerdì 20 novembre, 1 h 40", "domenica 22 novembre, 1 h 40"])
    const spento = giorni[0] as HTMLElement
    expect(spento.style.background).toBe("var(--carta-2)")
    expect(spento.style.color).toBe("var(--testo)")
    const prima = within(c).getByRole("link", { name: "Mese prima" })
    const dopo = within(c).getByRole("link", { name: "Mese dopo" })
    expect(prima.getAttribute("aria-disabled")).toBeNull()
    expect(dopo.getAttribute("aria-disabled")).toBe("true")
    fireEvent.click(prima)
    expect(within(c).getByText("Ottobre 2026")).toBeDefined()
    expect(
      within(c)
        .getAllByRole("button")
        .map((b) => b.getAttribute("aria-label")),
    ).toEqual(["sabato 3 ottobre, 2 h 30"])
    expect(prima.getAttribute("aria-disabled")).toBe("true")
    expect(dopo.getAttribute("aria-disabled")).toBeNull()
    // the first month: back does nothing
    fireEvent.click(prima)
    expect(within(c).getByText("Ottobre 2026")).toBeDefined()
    fireEvent.click(dopo)
    expect(within(c).getByText("Novembre 2026")).toBeDefined()
    fireEvent.click(dopo)
    expect(within(c).getByText("Novembre 2026")).toBeDefined()
  })

  it("un giorno acceso si apre con le ore, la ripresa e il rimando alla notte", async () => {
    const c = await notti(riga(), { nights: TRE })
    const venti = within(c).getByRole("button", { name: "venerdì 20 novembre, 1 h 40" })
    expect(venti.getAttribute("aria-pressed")).toBe("false")
    expect(venti.style.background).toBe("var(--giorno-su)")
    expect(venti.style.color).toBe("var(--giorno-su-testo)")
    expect(venti.lastChild?.textContent).toBe("✓")
    expect(c.querySelector(".al-prog__griglia-2")).toBeNull()
    fireEvent.click(venti)
    expect(venti.getAttribute("aria-pressed")).toBe("true")
    expect(venti.style.background).toBe("var(--testo)")
    expect(venti.style.color).toBe("var(--carta)")
    const giorno = c.querySelector(".al-prog__griglia-2") as HTMLElement
    expect(giorno.querySelector(".al-prog__testo-31")?.textContent).toBe("venerdì 20 novembre")
    expect(giorno.querySelector(".al-prog__testo-32")?.textContent).toBe("1 h 40")
    expect(giorno.querySelector(".al-prog__riga-24")?.textContent).toBe("consigliata banda stretta")
    const campione = giorno.querySelector(".al-prog__pillola-3") as HTMLElement
    expect(campione.getAttribute("style")).toContain("background: none;")
    const apriNotte = within(giorno).getByRole("link", { name: "Apri in Notti ↗" })
    expect(apriNotte.getAttribute("href")).toBe("/notti?notte=11")
    expect(apriNotte.style.minHeight).toBe("34px")
    // another day takes its place; the same day again closes it
    const ventidue = within(c).getByRole("button", { name: "domenica 22 novembre, 1 h 40" })
    fireEvent.click(ventidue)
    expect(venti.getAttribute("aria-pressed")).toBe("false")
    expect(ventidue.getAttribute("aria-pressed")).toBe("true")
    expect(c.querySelector(".al-prog__testo-31")?.textContent).toBe("domenica 22 novembre")
    // a night without the shooting known says nothing of it
    expect(c.querySelector(".al-prog__riga-24")).toBeNull()
    fireEvent.click(ventidue)
    expect(ventidue.getAttribute("aria-pressed")).toBe("false")
    expect(c.querySelector(".al-prog__griglia-2")).toBeNull()
    // a month change closes the day
    fireEvent.click(venti)
    fireEvent.click(within(c).getByRole("link", { name: "Mese prima" }))
    expect(c.querySelector(".al-prog__griglia-2")).toBeNull()
    const tre = within(c).getByRole("button", { name: "sabato 3 ottobre, 2 h 30" })
    fireEvent.click(tre)
    expect(c.querySelector(".al-prog__riga-24")?.textContent).toBe("banda larga")
    fireEvent.click(within(c).getByRole("link", { name: "Apri in Notti ↗" }))
    await waitFor(() =>
      expect(window.location.pathname + window.location.search).toBe("/notti?notte=12"),
    )
  })

  it("le tre riprese hanno parole e campioni diversi", async () => {
    const c = await notti(riga(), {
      nights: [
        notte(11, "2026-11-01", { shooting: "broadband" }),
        notte(12, "2026-11-02", { shooting: "mixed" }),
        notte(13, "2026-11-03", { shooting: "narrowband" }),
      ],
    })
    const viste = []
    for (const b of within(c).getAllByRole("button")) {
      fireEvent.click(b)
      const pezzo = c.querySelector(".al-prog__riga-24") as HTMLElement
      viste.push([
        pezzo.textContent,
        (pezzo.querySelector(".al-prog__pillola-3") as HTMLElement).getAttribute("style"),
      ])
    }
    expect(viste.map((v) => v[0])).toEqual([
      "banda larga",
      "banda larga, poi consigliata banda stretta",
      "consigliata banda stretta",
    ])
    expect(viste[0]?.[1]).toContain("color-mix(in srgb, var(--testo) 55%, transparent)")
    expect(viste[0]?.[1]).toContain("box-shadow: none")
    expect(viste[1]?.[1]).toContain(
      "linear-gradient(90deg, color-mix(in srgb, var(--testo) 55%, transparent) 50%, transparent 50%)",
    )
    expect(viste[1]?.[1]).toContain(
      "box-shadow: inset 0 0 0 1px color-mix(in srgb, var(--testo) 55%, transparent)",
    )
    expect(viste[2]?.[1]).toContain("background: none;")
    expect(viste[2]?.[1]).toContain(
      "box-shadow: inset 0 0 0 1px color-mix(in srgb, var(--testo) 55%, transparent)",
    )
  })
})
