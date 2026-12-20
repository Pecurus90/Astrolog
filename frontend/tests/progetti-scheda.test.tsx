// @vitest-environment jsdom
/**
 * La **scheda di un progetto** (tavola v139, `s` 222-299): la pillola del gruppo, il nome, le
 * azioni e il menu, l'anello con le barre per filtro, il mosaico e le misure. Ogni numero arriva
 * dall'API: qui si guarda come la scheda lo scrive e cosa manda quando si tocca.
 */
import { fireEvent, screen, waitFor, within } from "@testing-library/react"
import { afterEach, describe, expect, it, vi } from "vitest"

import { chiamate, pulisci, scritture } from "./banco"
import { type Campi, RIGA, apri, cartaDi, progetti, riga, scheda } from "./progetti-banco"

afterEach(pulisci)

const testoDi = (el: Element | null): string | null => el?.textContent ?? null
/** The rig line under the name (board 51). */
const setupDi = (carta: HTMLElement): Element | null =>
  carta.querySelector(".al-colonna.al-spazio-2 > .al-testo--testo:not(.al-testo--tenue)")

/** The card of `r`, opened from its address. */
async function apriScheda(r: Campi, altro: Parameters<typeof progetti>[1] = {}) {
  progetti([r], altro)
  await apri(`/progetti?p=${String(r.id)}`)
  return cartaDi(((r.name as string | null) ?? r.object_name) as string)
}

describe("la pillola del gruppo", () => {
  it.each([
    [{}, "●", "In corso", "buona"],
    [{ goal_s: null, done_pct: null }, "●", "In corso · obiettivo da scrivere", "buona"],
    [{ group: "waiting", back_month: 3 }, "◷", "In attesa · torna buono a marzo", "neutra"],
    [{ group: "waiting" }, "◷", "In attesa · mai nei mesi buoni", "neutra"],
    [
      {
        group: "stalled",
        stalled: {
          since: "2025-01-10",
          first_month: "2026-01",
          last_month: "2026-04",
          for_months: 17,
        },
      },
      "!",
      "Fermo da 1 anno e 5 mesi",
      "incerta",
    ],
    [{ group: "stalled" }, "!", "Fermo da meno di un mese", "incerta"],
    [
      { group: "finished", finished_at: "2026-02-12T20:00:00+00:00" },
      "✓",
      "Finito il 12 febbraio 2026",
      "neutra",
    ],
  ])("%o: segno, parole ed esito", async (campi, segno, testo, esito) => {
    const carta = await apriScheda(riga(campi))
    // `GRd` (222): the group's Pillola with its outcome
    const p = carta.querySelector(".al-pillola") as HTMLElement
    expect(testoDi(p)).toBe(`${segno} ${testo}`)
    expect(p.classList.contains(`al-pillola--${esito}`)).toBe(true)
  })
})

describe("la testa della scheda", () => {
  it("il nome dato in grande, l'oggetto sotto; il setup e l'inquadratura", async () => {
    const carta = await apriScheda(
      riga({
        name: "Spada",
        framing: {
          ra_deg: 83.8,
          dec_deg: -5.4,
          rotation_deg: 12.4,
          cols: 1,
          rows: 1,
          overlap_pct: 10,
        },
      }),
    )
    const [nome, altro] = carta.querySelectorAll(".al-riga--base > span")
    expect(testoDi(nome ?? null)).toBe("Spada")
    expect(nome?.classList.contains("al-testo--numero")).toBe(true)
    expect(testoDi(altro ?? null)).toBe("M 42")
    expect(testoDi(setupDi(carta))).toBe("Rifrattore 80 · Mono 26")
    expect(testoDi(carta.querySelector(".al-prog__mini .al-prog__strato-2"))).toBe("rotazione 12°")
    expect(carta.dataset.pad).toBe("s-6 s-7")
    expect(carta.dataset.gap).toBe("s-5")
  })

  it("senza nome dato: il nome comune sotto; senza nome comune ne' setup, niente", async () => {
    let carta = await apriScheda(riga())
    expect(testoDi(carta.querySelectorAll(".al-riga--base > span")[1] ?? null)).toBe(
      "Great Orion Nebula",
    )
    expect(testoDi(carta.querySelector(".al-prog__mini .al-prog__strato-2"))).toBe(
      "nessuna inquadratura: i frame contano per nome",
    )
    pulisci()
    carta = await apriScheda(riga({ common_name: null, rig_title: null }))
    expect(testoDi(carta.querySelectorAll(".al-riga--base > span")[1] ?? null)).toBe("")
    expect(testoDi(setupDi(carta))).toBe("")
  })

  it("la miniatura: la foto dell'Archivio se c'e', letta con la chiave; senza, il cielo", async () => {
    vi.stubGlobal(
      "URL",
      Object.assign(URL, { createObjectURL: () => "blob:foto", revokeObjectURL: () => undefined }),
    )
    const r = riga()
    const photo = {
      url: "/api/v1/archive/preview?key=m-42&production=1%3A2",
      at: "2026-11-18T10:00:00Z",
    }
    progetti([r], {
      schede: { 1: scheda(r, { picture: photo }) },
      porte: { "GET /api/v1/archive/preview": { stato: 200, corpo: "jpeg" } },
    })
    await apri("/progetti?p=1")
    const riquadro = await screen.findByRole("img", { name: /^Inquadratura di M 42: / })
    await waitFor(() =>
      expect(riquadro.querySelector("img.al-prog__mini-foto")?.getAttribute("src")).toBe(
        "blob:foto",
      ),
    )
    expect(chiamate().some((u) => u.includes("/archive/preview?key=m-42"))).toBe(true)
    pulisci()
    const carta = await apriScheda(riga())
    expect(carta.querySelector(".al-prog__riquadro-1.al-fondo--cielo")).not.toBeNull()
    expect(carta.querySelector("img.al-prog__mini-foto")).toBeNull()
  })

  it("un mosaico dice colonne, righe e rotazione, e le barre sono di tutto il mosaico", async () => {
    const carta = await apriScheda(
      riga({
        framing: {
          ra_deg: 83.8,
          dec_deg: -5.4,
          rotation_deg: 89.6,
          cols: 1,
          rows: 2,
          overlap_pct: 10,
        },
      }),
    )
    expect(testoDi(carta.querySelector(".al-prog__mini .al-prog__strato-2"))).toBe(
      "1 × 2 · rotazione 90°",
    )
    expect(within(carta).getByText("Per filtro · in tutto il mosaico")).toBeDefined()
    expect(within(carta).queryByText("Per filtro")).toBeNull()
  })
})

const PIANO_DEL_PROGETTO = "/planner?sel=m-42&piano=m-42&setup=7"

describe("le azioni", () => {
  it("con l'obiettivo: Reinquadra porta al Planner col progetto", async () => {
    const carta = await apriScheda(riga())
    const azioni = carta.querySelector(".al-prog__azioni") as HTMLElement
    const prima = within(azioni).getByRole("link", { name: "Reinquadra ↗" })
    expect(prima.className).toBe("al-bottone al-bottone--pieno")
    expect(prima.getAttribute("href")).toBe("/planner?p=1")
    fireEvent.click(prima)
    // the Planner reads `p` once: the plan of its object on its setup
    await waitFor(() =>
      expect(window.location.pathname + window.location.search).toBe(PIANO_DEL_PROGETTO),
    )
  })

  it("senza obiettivo: Scrivi l'obiettivo apre Modifica, Reinquadra e' il tondo ↗ (tavola 229-236)", async () => {
    const carta = await apriScheda(riga({ goal_s: null, done_pct: null }))
    const azioni = carta.querySelector(".al-prog__azioni") as HTMLElement
    const prima = within(azioni).getByRole("link", { name: "Scrivi l'obiettivo" })
    expect(prima.className).toBe("al-bottone al-bottone--pieno")
    const tondo = within(azioni).getByRole("link", { name: "Apri il Planner: Reinquadra" })
    expect(tondo.textContent).toBe("↗")
    expect(tondo.getAttribute("title")).toBe("Reinquadra")
    expect(tondo.getAttribute("href")).toBe("/planner?p=1")
    fireEvent.click(within(carta).getByRole("button", { name: "Altre azioni sul progetto" }))
    const voci = within(screen.getByRole("menu")).getAllByRole("menuitem")
    expect(voci.map((v) => v.textContent)).toEqual(["Segna come finito", "Elimina"])
    fireEvent.click(prima)
    expect(await screen.findByRole("form", { name: "Modifica il progetto" })).toBeDefined()
    fireEvent.click(tondo)
    await waitFor(() =>
      expect(window.location.pathname + window.location.search).toBe(PIANO_DEL_PROGETTO),
    )
  })

  it("in corso: il tondo Seleziona i frame porta alla Selezione col progetto (tavola 230)", async () => {
    const carta = await apriScheda(riga())
    const azioni = carta.querySelector(".al-prog__azioni") as HTMLElement
    const tondo = within(azioni).getByRole("link", {
      name: "Apri Selezione dei frame: Seleziona i frame",
    })
    expect(tondo.textContent).toBe("↗")
    expect(tondo.getAttribute("title")).toBe("Seleziona i frame")
    expect(tondo.getAttribute("href")).toBe("/selezione-dei-frame?progetto=1")
    expect(tondo.className).toBe("al-bottone al-bottone--tenue al-bottone--icona")
  })

  it("un progetto finito: Reinquadra resta l'azione piena, nessun tondo, Riapri nel menu", async () => {
    const carta = await apriScheda(
      riga({ group: "finished", finished_at: "2026-02-12T20:00:00+00:00" }),
    )
    const azioni = carta.querySelector(".al-prog__azioni") as HTMLElement
    expect(within(azioni).getByRole("link", { name: "Reinquadra ↗" }).className).toBe(
      "al-bottone al-bottone--pieno",
    )
    expect(within(azioni).queryByText("↗")).toBeNull()
    fireEvent.click(within(carta).getByRole("button", { name: "Altre azioni sul progetto" }))
    const voci = within(screen.getByRole("menu")).getAllByRole("menuitem")
    expect(voci.map((v) => v.textContent)).toEqual(["Modifica", "Riapri", "Elimina"])
  })

  it("il menu: si apre e si chiude, le voci in ordine, Elimina in rosso e staccata", async () => {
    const carta = await apriScheda(riga())
    const altro = within(carta).getByRole("button", { name: "Altre azioni sul progetto" })
    expect(altro.getAttribute("aria-haspopup")).toBe("menu")
    expect(altro.getAttribute("title")).toBe("Altro")
    expect(altro.textContent).toBe("⋯")
    expect(altro.className).toBe(
      "al-bottone al-bottone--tenue al-bottone--icona al-testo al-testo--grande",
    )
    expect(altro.getAttribute("aria-expanded")).toBe("false")
    expect(screen.queryByRole("menu")).toBeNull()
    fireEvent.click(altro)
    expect(altro.getAttribute("aria-expanded")).toBe("true")
    const menu = screen.getByRole("menu", { name: "Altre azioni sul progetto" })
    expect(menu.className).toBe("al-pannello al-pannello--sopra al-prog__menu")
    expect(menu.dataset.su).toBe("false")
    const voci = within(menu).getAllByRole("menuitem")
    expect(voci.map((v) => v.textContent)).toEqual(["Modifica", "Segna come finito", "Elimina"])
    expect(voci.map((v) => v.dataset.elimina)).toEqual([undefined, undefined, "true"])
    // a second touch closes it
    fireEvent.click(altro)
    expect(screen.queryByRole("menu")).toBeNull()
    // a voice closes the menu and does its thing
    fireEvent.click(altro)
    fireEvent.click(screen.getByRole("menuitem", { name: "Modifica" }))
    expect(screen.queryByRole("menu")).toBeNull()
    expect(altro.getAttribute("aria-expanded")).toBe("false")
    expect(await screen.findByRole("form", { name: "Modifica il progetto" })).toBeDefined()
  })

  it("Segna come finito manda finished, senza conferma", async () => {
    const carta = await apriScheda(riga())
    const prima = chiamate().filter((u) => u.endsWith("/api/v1/projects")).length
    fireEvent.click(within(carta).getByRole("button", { name: "Altre azioni sul progetto" }))
    fireEvent.click(screen.getByRole("menuitem", { name: "Segna come finito" }))
    await waitFor(() =>
      expect(scritture()).toEqual([
        {
          url: "http://localhost:3000/api/v1/projects/1",
          metodo: "PATCH",
          corpo: { finished: true, confirm: false },
        },
      ]),
    )
    // the list is read again
    await waitFor(() =>
      expect(chiamate().filter((u) => u.endsWith("/api/v1/projects")).length).toBeGreaterThan(
        prima,
      ),
    )
  })

  it("un progetto finito si riapre", async () => {
    const carta = await apriScheda(
      riga({ group: "finished", finished_at: "2026-02-12T20:00:00+00:00" }),
    )
    fireEvent.click(within(carta).getByRole("button", { name: "Altre azioni sul progetto" }))
    const voci = screen.getAllByRole("menuitem")
    expect(voci.map((v) => v.textContent)).toEqual(["Modifica", "Riapri", "Elimina"])
    fireEvent.click(screen.getByRole("menuitem", { name: "Riapri" }))
    await waitFor(() =>
      expect(scritture().map((s) => s.corpo)).toEqual([{ finished: false, confirm: false }]),
    )
  })

  it("un gesto che non arriva lo dice", async () => {
    const carta = await apriScheda(riga(), {
      porte: { "PATCH /api/v1/projects/1": { stato: 500, corpo: { detail: "no" } } },
    })
    expect(within(carta).queryByText("Non salvato: AstroLog non risponde, riprova.")).toBeNull()
    fireEvent.click(within(carta).getByRole("button", { name: "Altre azioni sul progetto" }))
    fireEvent.click(screen.getByRole("menuitem", { name: "Segna come finito" }))
    expect(
      await within(carta).findByText("Non salvato: AstroLog non risponde, riprova."),
    ).toBeDefined()
  })
})

describe("la proposta di finire", () => {
  const PROPOSTA = "Obiettivo raggiunto. Segnarlo come finito?"

  it("in corso con l'obiettivo raggiunto chiede, e il gesto segna finito", async () => {
    const carta = await apriScheda(riga({ goal_reached: true, done_pct: 100 }))
    const riga11 = carta.querySelector(".al-prog__riga-11") as HTMLElement
    expect(within(riga11).getByText(PROPOSTA)).toBeDefined()
    expect(testoDi(riga11.querySelector(".al-prog__tondo-6"))).toBe("✓")
    expect(riga11.getAttribute("role")).toBe("status")
    const fine = within(riga11).getByRole("link", { name: "Segna come finito" })
    expect(fine.className).toBe("al-bottone al-bottone--pieno")
    fireEvent.click(fine)
    await waitFor(() =>
      expect(scritture().map((s) => s.corpo)).toEqual([{ finished: true, confirm: false }]),
    )
  })

  it("non chiede se non e' in corso, se manca ancora, o con la modifica o l'Elimina aperti", async () => {
    let carta = await apriScheda(riga({ group: "waiting", goal_reached: true }))
    expect(within(carta).queryByText(PROPOSTA)).toBeNull()
    pulisci()
    carta = await apriScheda(riga())
    expect(within(carta).queryByText(PROPOSTA)).toBeNull()
    pulisci()
    carta = await apriScheda(riga({ goal_reached: true }))
    expect(within(carta).getByText(PROPOSTA)).toBeDefined()
    fireEvent.click(within(carta).getByRole("button", { name: "Altre azioni sul progetto" }))
    fireEvent.click(screen.getByRole("menuitem", { name: "Elimina" }))
    expect(within(carta).queryByText(PROPOSTA)).toBeNull()
    fireEvent.click(within(carta).getByText("Annulla"))
    expect(within(carta).getByText(PROPOSTA)).toBeDefined()
    fireEvent.click(within(carta).getByRole("button", { name: "Altre azioni sul progetto" }))
    fireEvent.click(screen.getByRole("menuitem", { name: "Modifica" }))
    await screen.findByRole("form", { name: "Modifica il progetto" })
    expect(within(carta).queryByText(PROPOSTA)).toBeNull()
  })
})

describe("Elimina", () => {
  it("chiede, si annulla, e dopo l'eliminazione torna all'elenco", async () => {
    const carta = await apriScheda(riga(), {
      porte: {
        "DELETE /api/v1/projects/1": { stato: 200, corpo: { project_id: 1, deleted: true } },
      },
    })
    fireEvent.click(within(carta).getByRole("button", { name: "Altre azioni sul progetto" }))
    fireEvent.click(screen.getByRole("menuitem", { name: "Elimina" }))
    let dialogo = screen.getByRole("alertdialog", { name: "Eliminare il progetto?" })
    expect(testoDi(dialogo.querySelector(".al-prog__tondo-6--elimina"))).toBe("✕")
    expect(
      within(dialogo).getByText("Il progetto sparisce. I frame restano nell'archivio."),
    ).toBeDefined()
    expect(within(dialogo).getByText("Elimina").className).toBe("al-bottone al-bottone--pericolo")
    fireEvent.click(within(dialogo).getByText("Annulla"))
    expect(screen.queryByRole("alertdialog")).toBeNull()
    expect(scritture()).toEqual([])
    fireEvent.click(within(carta).getByRole("button", { name: "Altre azioni sul progetto" }))
    fireEvent.click(screen.getByRole("menuitem", { name: "Elimina" }))
    dialogo = screen.getByRole("alertdialog", { name: "Eliminare il progetto?" })
    fireEvent.click(within(dialogo).getByText("Elimina"))
    await waitFor(() => expect(window.location.search).toBe(""))
    expect(scritture()).toEqual([
      { url: "http://localhost:3000/api/v1/projects/1", metodo: "DELETE", corpo: null },
    ])
  })

  it("un'eliminazione che non arriva lo dice e offre di riprovare", async () => {
    const carta = await apriScheda(riga(), {
      porte: { "DELETE /api/v1/projects/1": { stato: 500, corpo: { detail: "no" } } },
    })
    fireEvent.click(within(carta).getByRole("button", { name: "Altre azioni sul progetto" }))
    fireEvent.click(screen.getByRole("menuitem", { name: "Elimina" }))
    const dialogo = screen.getByRole("alertdialog", { name: "Eliminare il progetto?" })
    expect(within(dialogo).queryByText("Non eliminato: AstroLog non risponde, riprova.")).toBeNull()
    fireEvent.click(within(dialogo).getByText("Elimina"))
    expect(
      await within(dialogo).findByText("Non eliminato: AstroLog non risponde, riprova."),
    ).toBeDefined()
    expect(within(dialogo).getByText("Riprova")).toBeDefined()
    expect(window.location.search).toBe("?p=1")
  })

  it("Annulla della modifica la chiude", async () => {
    const carta = await apriScheda(riga())
    fireEvent.click(within(carta).getByRole("button", { name: "Altre azioni sul progetto" }))
    fireEvent.click(screen.getByRole("menuitem", { name: "Modifica" }))
    const modulo = await screen.findByRole("form", { name: "Modifica il progetto" })
    fireEvent.click(within(modulo).getByText("Annulla"))
    expect(screen.queryByRole("form", { name: "Modifica il progetto" })).toBeNull()
  })
})

describe("l'anello e le barre", () => {
  const anello = (carta: HTMLElement) =>
    within(carta).getByRole("img", { name: /^(?!Inquadratura)/ })
  /** Done and goal under the ring (board Avanzamento). */
  const sottoAnello = (carta: HTMLElement, cosa: string) =>
    carta.querySelector(`.al-c-avanzamento > .al-colonna > .al-colonna ${cosa}`)

  it("con l'obiettivo: percentuale, ore fatte di quante, e una barra per filtro", async () => {
    const carta = await apriScheda(riga())
    const a = anello(carta)
    expect(a.getAttribute("aria-label")).toBe("5 h 10 di 8 h, 65 per cento")
    expect(a.className).toBe("al-anello al-anello--grande")
    expect(a.style.getPropertyValue("--anello-parte")).toBe("65")
    expect(a.style.getPropertyValue("--anello-colore")).toBe("var(--anello)")
    expect(a.textContent).toBe("65%delle ore")
    expect(testoDi(sottoAnello(carta, "b"))).toBe("5 h 10")
    expect(testoDi(sottoAnello(carta, ".al-testo--tenue"))).toBe("di 8 h")
    const griglia = carta.querySelector(".al-prog__centro-2") as HTMLElement
    expect(griglia.dataset.vista).toBe("desktop")
    const colonne = carta.querySelector(".al-c-avanzamento__filtri") as HTMLElement
    expect(colonne.dataset.intera).toBe("true")
    expect(testoDi(colonne.firstElementChild)).toBe("Per filtro")
    const barra = colonne.querySelector(".al-c-avanzamento__filtro") as HTMLElement
    expect(testoDi(barra.querySelector("b"))).toBe("Hα 7nm")
    const pieno = barra.querySelector(".al-barra__pieno") as HTMLElement
    expect(pieno.style.getPropertyValue("--barra-parte")).toBe("70%")
    expect(pieno.style.getPropertyValue("--barra-colore")).toBe("var(--filtro-0)")
    expect(testoDi(barra.querySelector(".al-c-avanzamento__ore"))).toBe("3 h 30 di 5 h")
    expect(barra.dataset.frame).toBe("true")
    expect(testoDi(barra.querySelector(".al-c-avanzamento__frame"))).toBe("42 di 60 frame")
    expect(testoDi(barra.querySelector(".al-c-avanzamento__impostazioni"))).toBe(
      "posa 300 s \u00b7 gain 100 \u00b7 offset 50",
    )
  })

  it("sotto la barra solo cio' che il piano dice: senza obiettivo i frame fatti, senza gain niente gain", async () => {
    const [prima] = RIGA["bar"] as Campi[]
    const barra0 = { ...prima, goal_frames: null, gain: null, offset: null }
    const carta = await apriScheda(riga({ bar: [barra0] }))
    const barra = carta.querySelector(".al-c-avanzamento__filtro") as HTMLElement
    expect(testoDi(barra.querySelector(".al-c-avanzamento__frame"))).toBe("42 frame")
    expect(testoDi(barra.querySelector(".al-c-avanzamento__impostazioni"))).toBe("posa 300 s")
  })

  it("oltre l'obiettivo lo dice; senza obiettivo un trattino", async () => {
    let carta = await apriScheda(riga({ over_s: 3600, done_pct: 113, goal_reached: true }))
    expect(anello(carta).getAttribute("aria-label")).toBe(
      "5 h 10 di 8 h, 113 per cento, 1 h in più",
    )
    expect(testoDi(sottoAnello(carta, ".al-testo--tenue"))).toBe("di 8 h · + 1 h")
    pulisci()
    carta = await apriScheda(riga({ goal_s: null, done_pct: null }))
    expect(anello(carta).getAttribute("aria-label")).toBe("5 h 10, senza obiettivo")
    expect(testoDi(sottoAnello(carta, ".al-testo--tenue"))).toBe("di —")
    pulisci()
    carta = await apriScheda(riga({ done_pct: null }))
    expect(anello(carta).getAttribute("aria-label")).toBe("5 h 10 di 8 h, 0 per cento")
  })

  it("una barra senza filtro, senza banda, oltre il cento o senza obiettivo", async () => {
    const carta = await apriScheda(
      riga({
        bar: [
          {
            filter_key: "",
            filter_name: null,
            passband: null,
            done_s: 3600,
            goal_s: null,
            done_pct: null,
          },
          {
            filter_key: "l",
            filter_name: "L",
            passband: "L",
            done_s: 9000,
            goal_s: 7200,
            done_pct: 125,
          },
        ],
      }),
    )
    const barre = [...carta.querySelectorAll(".al-c-avanzamento__filtro")] as HTMLElement[]
    expect(barre.map((b) => testoDi(b.querySelector("b")))).toEqual(["nessun filtro", "L"])
    const strati = barre.map((b) => b.querySelector(".al-barra__pieno") as HTMLElement)
    expect(strati.map((s) => s.style.getPropertyValue("--barra-parte"))).toEqual(["0%", "100%"])
    expect(strati[0]?.style.getPropertyValue("--barra-colore")).toBe("transparent")
    expect(strati[1]?.style.getPropertyValue("--barra-colore")).not.toBe("transparent")
    expect(barre.map((b) => testoDi(b.querySelector(".al-c-avanzamento__ore")))).toEqual([
      "1 h",
      "2 h 30 di 2 h",
    ])
  })

  it("i frame senza durata di un filtro si dicono, come nell'Archivio (#141)", async () => {
    const ha = { filter_key: "ha", filter_name: "Ha", passband: "HA", done_s: 3600 }
    const carta = await apriScheda(
      riga({ bar: [{ ...ha, untimed: 2, goal_s: 7200, done_pct: 50 }], untimed: 2 }),
    )
    const barra = carta.querySelector(".al-c-avanzamento__filtro") as HTMLElement
    expect(testoDi(barra)).toContain("1 h · 2 senza durata")
  })
})

const MOSAICO = { ra_deg: 83.8, dec_deg: -5.4, rotation_deg: 0, cols: 2, rows: 1, overlap_pct: 10 }
const pannello = (panel: number, campi: Campi = {}) => ({
  panel,
  done_s: 3600,
  frames: 12,
  goal_s: 7200,
  done_pct: 50,
  ...campi,
})

describe("il mosaico", () => {
  async function apriMosaico(campi: Campi, framing: Campi | null = MOSAICO) {
    const r = riga({ framing })
    progetti([r], { schede: { 1: scheda(r, campi) } })
    await apri("/progetti?p=1")
    await cartaDi()
    await screen.findByRole("region", { name: "Le notti" })
  }

  it("la forma, la quota a pannello e ogni pannello con le sue ore", async () => {
    await apriMosaico({
      panels: [pannello(1), pannello(2, { done_s: 9000, done_pct: 125 })],
    })
    const m = screen.getByRole("region", { name: "Mosaico" })
    expect(testoDi(m.querySelector(".al-riga--base > .al-testo--grande"))).toBe("Mosaico · 2 × 1")
    expect(testoDi(m.querySelector(".al-riga--base > .al-testo--piccolo"))).toBe(
      "10% di sovrapposizione · 2 h a pannello",
    )
    const griglia = m.querySelector(".al-prog__centro-5") as HTMLElement
    expect(griglia.style.getPropertyValue("--prog-grid-template-columns")).toBe(
      "repeat(2,minmax(0,1fr))",
    )
    const pannelli = [...m.querySelectorAll(".al-prog__colonna-16")] as HTMLElement[]
    expect(pannelli.map((p) => testoDi(p.querySelector(".al-riga--estesa b")))).toEqual([
      "Pannello 1",
      "Pannello 2",
    ])
    expect(
      pannelli.map((p) => testoDi(p.querySelector(".al-riga--estesa .al-testo--tenue"))),
    ).toEqual(["50%", "125%"])
    expect(pannelli.map((p) => testoDi(p.querySelector(".al-testo--leggero")))).toEqual([
      "1 h di 2 h",
      "2 h 30 di 2 h",
    ])
    expect(
      pannelli.map((p) =>
        (p.querySelector(".al-prog__pillola-2") as HTMLElement).style.getPropertyValue(
          "--prog-width",
        ),
      ),
    ).toEqual(["50%", "100%"])
    expect(m.querySelector(".al-segno")).toBeNull()
  })

  it("quote diverse non si dicono; senza percentuale ne' obiettivo il pannello lo tace", async () => {
    await apriMosaico({
      panels: [pannello(1), pannello(2, { goal_s: null, done_pct: null })],
      unplaced_frames: 3,
    })
    const m = screen.getByRole("region", { name: "Mosaico" })
    expect(testoDi(m.querySelector(".al-riga--base > .al-testo--piccolo"))).toBe(
      "10% di sovrapposizione",
    )
    const secondo = m.querySelectorAll(".al-prog__colonna-16")[1] as HTMLElement
    expect(secondo.querySelector(".al-riga--estesa .al-testo--tenue")).toBeNull()
    expect(testoDi(secondo.querySelector(".al-testo--leggero"))).toBe("1 h ")
    expect(
      (secondo.querySelector(".al-prog__pillola-2") as HTMLElement).style.getPropertyValue(
        "--prog-width",
      ),
    ).toBe("0%")
    const fuori = m.querySelector(".al-segno")?.parentElement as HTMLElement
    expect(testoDi(fuori)).toBe("?3 frame senza pannello: non risolti.")
  })

  it("le colonne si fermano a quattro sul desktop", async () => {
    await apriMosaico(
      { panels: [1, 2, 3, 4, 5, 6].map((i) => pannello(i)) },
      { ...MOSAICO, cols: 6 },
    )
    const m = screen.getByRole("region", { name: "Mosaico" })
    expect(
      (m.querySelector(".al-prog__centro-5") as HTMLElement).style.getPropertyValue(
        "--prog-grid-template-columns",
      ),
    ).toBe("repeat(4,minmax(0,1fr))")
  })

  it("niente mosaico senza inquadratura o senza pannelli", async () => {
    await apriMosaico({ panels: [pannello(1)] }, null)
    expect(screen.queryByRole("region", { name: "Mosaico" })).toBeNull()
    pulisci()
    await apriMosaico({ panels: [] })
    expect(screen.queryByRole("region", { name: "Mosaico" })).toBeNull()
  })
})

describe("le misure", () => {
  async function misure(campi: Campi, r: Campi = riga()) {
    progetti([r], { schede: { 1: scheda(r, campi) } })
    await apri("/progetti?p=1")
    return screen.findByRole("region", { name: "Le misure" })
  }
  const valori = (m: HTMLElement) =>
    [...m.querySelectorAll(".al-prog__colonna-19")].map((c) =>
      [...c.children].map((x) => x.textContent),
    )

  it("le tre mediane coi numeri, il campionamento a parole e il rimando all'Archivio", async () => {
    const m = await misure({
      measures: {
        frames: 120,
        fwhm_arcsec: 2.43,
        fwhm_px: 3.08,
        eccentricity: 0.452,
        sqm: 20.84,
        sampling: "ideal",
      },
    })
    expect(testoDi(m.querySelector(".al-riga--base > .al-testo--grande"))).toBe("Le misure")
    expect(testoDi(m.querySelector(".al-riga--base > .al-testo--nota"))).toBe(
      "tutti i filtri · mediane di 120 frame",
    )
    expect(valori(m)).toEqual([
      ["FWHM", "2,4″ · 3,1 px", "ideale"],
      ["Eccentricità", "0,45"],
      ["Luminosità del cielo", "SQM 20,8"],
    ])
    expect((m.querySelector(".al-comune__centro-3") as HTMLElement).dataset.vista).toBe("desktop")
    const archivio = within(m).getByRole("link", {
      name: "Tutte le misure, per filtro e per notte, nell'Archivio ↗",
    })
    expect(archivio.getAttribute("href")).toBe("/archivio?q=M%2042")
    expect(archivio.classList.contains("al-prog__riga-27")).toBe(true)
    fireEvent.click(archivio)
    await waitFor(() =>
      expect(window.location.pathname + window.location.search).toBe("/archivio?q=M%2042"),
    )
  })

  it.each([
    ["under", "sottocampionata"],
    ["over", "sovracampionata"],
  ])("il campionamento %s si dice %s", async (classe, parole) => {
    const m = await misure({
      measures: {
        frames: 1,
        fwhm_arcsec: 2,
        fwhm_px: null,
        eccentricity: null,
        sqm: null,
        sampling: classe,
      },
    })
    expect(valori(m)[0]).toEqual(["FWHM", "2,0″", parole])
  })

  it("una misura che manca e' un trattino, e senza campionamento non c'e' la riga", async () => {
    let m = await misure({
      measures: {
        frames: 1,
        fwhm_arcsec: null,
        fwhm_px: null,
        eccentricity: null,
        sqm: null,
        sampling: null,
      },
    })
    expect(testoDi(m.querySelector(".al-riga--base > .al-testo--nota"))).toBe(
      "tutti i filtri · mediane di 1 frame",
    )
    expect(valori(m)).toEqual([
      ["FWHM", "—"],
      ["Eccentricità", "—"],
      ["Luminosità del cielo", "—"],
    ])
    pulisci()
    m = await misure({
      measures: {
        frames: 2,
        fwhm_arcsec: null,
        fwhm_px: 3.08,
        eccentricity: null,
        sqm: null,
        sampling: null,
      },
    })
    expect(valori(m)[0]).toEqual(["FWHM", "3,1 px"])
  })

  it("senza misure: dice se arriveranno coi frame o se i frame non sono misurati", async () => {
    let m = await misure({})
    expect(testoDi(m.querySelector(".al-testo--testo.al-testo--tenue"))).toBe(
      "Nessun frame misurato ancora.",
    )
    expect(m.querySelector(".al-riga--base > .al-testo--nota")).toBeNull()
    expect(within(m).queryByRole("link")).toBeNull()
    pulisci()
    m = await misure({}, riga({ done_s: 0, done_pct: 0 }))
    expect(testoDi(m.querySelector(".al-testo--testo.al-testo--tenue"))).toBe(
      "Le misure arrivano con i primi frame.",
    )
  })
})
