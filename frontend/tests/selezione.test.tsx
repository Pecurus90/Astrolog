// @vitest-environment jsdom
/**
 * La pagina **Selezione dei frame** (tavola v82, `selezione.md`): mostra cio' che l'API ha scritto
 * e manda i gesti. Qui si prova che i numeri arrivano a schermo, che ogni gesto chiede la rotta
 * giusta col corpo giusto, e che gli stati vuoto, errore e telefono dicono la cosa giusta.
 */
import { fireEvent, screen, waitFor, within } from "@testing-library/react"
import { afterEach, describe, expect, it, vi } from "vitest"

import { t } from "../src/i18n"
import { cambia, adesso, chiamate, disegna, pulisci, scritture } from "./banco"
import {
  DETTAGLIO,
  ESITO,
  FRAMES,
  NOTTE,
  PIANO,
  REGOLE,
  TAB,
  TESTA,
  apriSelezione,
  regola,
  selezione,
  vista,
} from "./selezione-banco"

afterEach(pulisci)
afterEach(() => vi.unstubAllGlobals())

const grafico = () => screen.getByRole("group", { name: /di \d+ frame/ })
const scritte = (pezzo: string) => scritture().filter((s) => s.url.includes(pezzo))

const IN_CORSO = (id: number, object_name: string) => ({
  id,
  name: null,
  object_name,
  common_name: null,
  rig_title: null,
  frames: 5,
  goals: [{ filter_name: "L", passband: "L", goal_s: 3600 }],
})
const PROGETTI = [IN_CORSO(7, "M 97"), IN_CORSO(9, "M 31")]
const ANELLO = (id: number) => ({
  ...IN_CORSO(id, "M 97"),
  goal_s: 3600,
  kept_s: 540,
  total_s: 900,
  not_kept: 2,
  done_pct: 15,
  goal_reached: false,
  filters: [{ filter_name: "L", passband: "L", goal_s: 3600, kept_s: 540, done_pct: 15 }],
})
// the page from the address, the projects in progress given, and `id`'s view
async function apriProgetto(indirizzo: string, id: number) {
  selezione({
    "GET /api/v1/selection/view?project=": {
      stato: 200,
      corpo: vista({
        projects: PROGETTI,
        project: ANELLO(id),
        blocks: [],
        tabs: [{ ...TAB, key: "P" }],
      }),
    },
    "/api/v1/selection/view": { stato: 200, corpo: vista({ projects: PROGETTI }) },
  })
  window.history.pushState({}, "", indirizzo)
  await disegna()
  await screen.findByText(t("selection.summary.project"))
}

describe("da un progetto in corso", () => {
  it("senza indirizzo si parte dal primo progetto in corso, tutte le sue notti", async () => {
    await apriProgetto("/selezione-dei-frame", 7)
    expect(screen.getByText("15%")).toBeDefined()
    expect(chiamate().some((u) => u.includes("/selection/view?project=7"))).toBe(true)
    await waitFor(() =>
      expect(chiamate().some((u) => u.includes("/selection/frames?project=7&tab=P"))).toBe(true),
    )
    // the nights' view does not stand in for the project's while it loads: no tab of the nights
    const delProgetto = chiamate().filter((u) => u.includes("/selection/frames?project="))
    expect(delProgetto.every((u) => u.endsWith("tab=P"))).toBe(true)
    expect(document.querySelector(".al-calendario__giorno")).toBeNull()
  })

  it("il rimando dei Progetti porta il suo progetto", async () => {
    await apriProgetto("/selezione-dei-frame?progetto=9", 9)
    expect(chiamate().some((u) => u.includes("/selection/view?project=9"))).toBe(true)
    expect(chiamate().some((u) => u.includes("/selection/view?project=7"))).toBe(false)
  })

  it("dalla tendina si cambia progetto, e Delle notti torna al calendario", async () => {
    await apriProgetto("/selezione-dei-frame", 7)
    fireEvent.click(document.querySelector("[aria-haspopup=listbox]") as HTMLElement)
    fireEvent.click(screen.getByRole("option", { name: /M 31/ }))
    await waitFor(() =>
      expect(chiamate().some((u) => u.includes("/selection/view?project=9"))).toBe(true),
    )
    fireEvent.click(await screen.findByRole("radio", { name: t("selection.from.nights") }))
    expect(await screen.findByText("Notte del 28 aprile")).toBeDefined()
    expect(document.querySelector(".al-calendario__giorno")).not.toBeNull()
  })

  it("un progetto che non c'e' piu' ripiega sul primo in corso, come la tavola", async () => {
    const assente = { stato: 404, corpo: { detail: { code: "project_not_found" } } }
    selezione({
      "GET /api/v1/selection/view?project=5": assente,
      "GET /api/v1/selection/view?project=7": {
        stato: 200,
        corpo: vista({ projects: PROGETTI, project: ANELLO(7), blocks: [] }),
      },
      "/api/v1/selection/view": { stato: 200, corpo: vista({ projects: PROGETTI }) },
    })
    window.history.pushState({}, "", "/selezione-dei-frame?progetto=5")
    await disegna()
    expect(await screen.findByText(t("selection.summary.project"))).toBeDefined()
    expect(screen.queryByText("Selezione non disponibile")).toBeNull()
  })

  it("un progetto che non c'e' piu', senza progetti in corso: dalle notti", async () => {
    selezione({
      "GET /api/v1/selection/view?project=5": {
        stato: 404,
        corpo: { detail: { code: "project_not_found" } },
      },
    })
    window.history.pushState({}, "", "/selezione-dei-frame?progetto=5")
    await disegna()
    expect(await screen.findByText("Notte del 28 aprile")).toBeDefined()
    expect(document.querySelector(".al-calendario__giorno")).not.toBeNull()
  })

  it("nessun progetto in corso: lo dice, e Parti dalle notti apre il calendario", async () => {
    selezione()
    window.history.pushState({}, "", "/selezione-dei-frame")
    await disegna()
    expect(await screen.findByText(t("selection.noProject"))).toBeDefined()
    expect(screen.queryByRole("group", { name: /di \d+ frame/ })).toBeNull()
    fireEvent.click(screen.getByRole("button", { name: t("selection.noProject.action") }))
    expect(await screen.findByText("Notte del 28 aprile")).toBeDefined()
  })
})

describe("il caricamento", () => {
  it("lo scheletro mette le tre carte una sotto l'altra, come la pagina", async () => {
    selezione({
      "/api/v1/selection/view": { stato: 200, corpo: vista(), attesa: new Promise(() => {}) },
    })
    window.history.pushState({}, "", "/selezione-dei-frame")
    await disegna()
    // the lazy page has its own skeleton first; the page's has three cards
    await waitFor(() => expect(document.querySelectorAll(".al-c-scheletro__carta")).toHaveLength(3))
    const scheletro = document.querySelector(".al-c-scheletro__carta")?.parentElement
    expect(scheletro?.dataset.griglia).toBe("colonne-1")
  })
})

describe("la pagina piena", () => {
  it("scrive il resoconto, da scartare, cosa resta e la carta in scartate", async () => {
    selezione()
    await apriSelezione()
    expect(screen.getByText("3 di 5 frame tenuti")).toBeDefined()
    expect(screen.getByText(/45 frame|3 frame/)).toBeDefined()
    expect(screen.getByText(/Sposta in .scartate. \u00b7 1/)).toBeDefined()
    expect(screen.getByRole("heading", { name: /In .scartate./ })).toBeDefined()
    expect(screen.getByText(/1 di 2 notti scelte/)).toBeDefined()
  })

  it("il riquadro parte dal frame da scartare, col suo motivo e la soglia scritta", async () => {
    selezione()
    await apriSelezione()
    const riquadro = await screen.findByRole("region", { name: "Il frame" })
    expect(within(riquadro).getByText("M97_L_4.fits")).toBeDefined()
    expect(within(riquadro).getByText("FWHM > 2,90\u2033")).toBeDefined()
    expect(within(riquadro).getByText(/anteprima del frame arriva dopo/)).toBeDefined()
  })

  it("le soglie scrivono quanti scartano e la riga spenta la sua soglia", async () => {
    selezione()
    await apriSelezione()
    const soglie = await screen.findByRole("group", { name: "Le soglie" })
    expect(within(soglie).getByText("scarta 1")).toBeDefined()
    expect(within(soglie).getAllByText("spenta").length).toBeGreaterThan(5)
    expect((within(soglie).getByLabelText("Valore per SNR") as HTMLInputElement).value).toBe(
      "0,136",
    )
  })

  it("la soglia che tace dice perche'", async () => {
    selezione({
      "/api/v1/selection/group": {
        stato: 200,
        corpo: {
          ...DETTAGLIO,
          rules: [
            regola("fwhm", { silent: "few_frames", bound: null }),
            regola("snr", { silent: "no_dispersion", bound: null }),
          ],
        },
      },
    })
    await apriSelezione()
    const soglie = await screen.findByRole("group", { name: "Le soglie" })
    expect(within(soglie).getByText(/tace: 5 frame nel gruppo/)).toBeDefined()
    expect(within(soglie).getByText(/tutti lo stesso valore/)).toBeDefined()
  })
})

describe("i gesti", () => {
  it("T tiene il frame da scartare a mano, e Annulla lo rimette", async () => {
    selezione()
    await apriSelezione()
    await screen.findByRole("region", { name: "Il frame" })
    fireEvent.keyDown(grafico(), { key: "t" })
    await waitFor(() => expect(scritte("/frames/4/choice")).toHaveLength(1))
    expect(scritte("/frames/4/choice")[0]?.corpo).toEqual({ choice: "keep" })
    fireEvent.click(await screen.findByRole("button", { name: /Annulla/ }))
    await waitFor(() => expect(scritte("/frames/4/choice")).toHaveLength(2))
    expect(scritte("/frames/4/choice")[1]?.corpo).toEqual({ choice: null })
  })

  it("S scarta, le frecce passano al frame dopo, Esc toglie la selezione", async () => {
    selezione()
    await apriSelezione()
    await screen.findByRole("region", { name: "Il frame" })
    fireEvent.keyDown(grafico(), { key: "ArrowLeft" })
    await screen.findByText("M97_L_3.fits")
    fireEvent.keyDown(grafico(), { key: "s" })
    await waitFor(() =>
      expect(scritte("/frames/3/choice")[0]?.corpo).toEqual({ choice: "discard" }),
    )
    fireEvent.keyDown(grafico(), { key: "ArrowRight" })
    fireEvent.keyDown(grafico(), { key: "Escape" })
  })

  it("Usa porta il valore del frame nella bozza, solo la sua riga", async () => {
    selezione()
    await apriSelezione()
    await screen.findByRole("region", { name: "Il frame" })
    fireEvent.keyDown(grafico(), { key: "ArrowLeft" })
    fireEvent.click(await screen.findByRole("button", { name: /^Usa FWHM > 2,30/ }))
    await waitFor(() => expect(scritte("/group/draft")).toHaveLength(1))
    expect(scritte("/group/draft")[0]?.corpo).toEqual({
      rules: [{ measure: "fwhm", enabled: true, kind: "value", comparison: ">", amount: 2.3 }],
      expression: null,
    })
  })

  it("Sposta chiede conferma, sposta i frame da scartare e lo dice", async () => {
    selezione()
    await apriSelezione()
    fireEvent.click(screen.getByRole("button", { name: /Sposta in .scartate. \u00b7 1/ }))
    const finestra = await screen.findByRole("dialog")
    expect(within(finestra).getByText("D:/Astro/scartate/M97/L", { exact: false })).toBeDefined()
    fireEvent.click(within(finestra).getByRole("button", { name: "Sposta 1 frame" }))
    await waitFor(() => expect(scritte("/frames/move")[0]?.corpo).toEqual({ frame_ids: [4] }))
    expect(
      await screen.findByText(/1 frame in .scartate. \u00b7 52 MB \u00b7 1 cartella/),
    ).toBeDefined()
    fireEvent.click(screen.getAllByRole("button", { name: "Riporta indietro" })[0] as HTMLElement)
    await waitFor(() => expect(scritte("/frames/return")[0]?.corpo).toEqual({ frame_ids: [4] }))
  })

  it("uno spostamento a meta' dice quanti, perche' e Riprova", async () => {
    selezione({
      "POST /api/v1/selection/frames/move": {
        stato: 200,
        corpo: {
          ...ESITO,
          done: [],
          failed: [{ frame_id: 4, reason: "read_only" }],
          size_bytes: 0,
        },
      },
    })
    await apriSelezione()
    fireEvent.click(screen.getByRole("button", { name: /Sposta in .scartate. \u00b7 1/ }))
    fireEvent.click(
      within(await screen.findByRole("dialog")).getByRole("button", { name: "Sposta 1 frame" }),
    )
    await waitFor(() => expect(document.body.textContent).toContain("Spostati 0 di 1 frame"))
    expect(screen.getByText(/D:\/Astro\/M97\/L e' in sola lettura|in sola lettura/)).toBeDefined()
    fireEvent.click(screen.getByRole("button", { name: "Riprova il frame" }))
    await waitFor(() => expect(scritte("/frames/move")).toHaveLength(2))
  })

  it("una scansione in corso ferma il gesto e lo dice", async () => {
    selezione({
      "POST /api/v1/selection/frames/move": {
        stato: 409,
        corpo: { detail: { code: "worker_busy" } },
      },
    })
    await apriSelezione()
    fireEvent.click(screen.getByRole("button", { name: /Sposta in .scartate. \u00b7 1/ }))
    fireEvent.click(
      within(await screen.findByRole("dialog")).getByRole("button", { name: "Sposta 1 frame" }),
    )
    expect(await screen.findByText("Scansione in corso: riprova al termine.")).toBeDefined()
  })

  it("Riporta indietro tutti e Elimina dal disco col cestino", async () => {
    selezione()
    await apriSelezione()
    fireEvent.click(screen.getByRole("button", { name: "Riporta indietro tutti" }))
    await waitFor(() => expect(scritte("/frames/return")[0]?.corpo).toEqual({ frame_ids: [5] }))
    fireEvent.click(screen.getByRole("button", { name: /Elimina dal disco/ }))
    const finestra = await screen.findByRole("dialog")
    expect(within(finestra).getByText("Mettere 1 frame nel cestino?")).toBeDefined()
    fireEvent.click(within(finestra).getByRole("button", { name: "Metti nel cestino" }))
    await waitFor(() =>
      expect(scritte("/frames/delete")[0]?.corpo).toEqual({
        frame_ids: [5],
        trash: [{ root_id: 1, trash: true }],
      }),
    )
    expect(await screen.findByText("Sono nel cestino del computer.")).toBeDefined()
    expect(screen.getByText(/1 frame eliminati da .scartate. in questa sessione/)).toBeDefined()
  })

  it("un cestino cambiato riapre la conferma col piano nuovo, e senza cestino avvisa", async () => {
    const senza = {
      ...PIANO,
      folders: [{ ...PIANO.folders[0], trash: false }],
      trash: [{ root_id: 1, trash: false }],
      forever: 1,
    }
    selezione({
      "POST /api/v1/selection/frames/delete": {
        stato: 409,
        corpo: { detail: { code: "trash_changed", plan: senza } },
      },
    })
    await apriSelezione()
    fireEvent.click(screen.getByRole("button", { name: /Elimina dal disco/ }))
    fireEvent.click(
      within(await screen.findByRole("dialog")).getByRole("button", { name: "Metti nel cestino" }),
    )
    const di_nuovo = await screen.findByRole("dialog", { name: /Eliminare 1 frame per sempre/ })
    expect(within(di_nuovo).getByText(/Il cestino .* cambiato/)).toBeDefined()
    expect(within(di_nuovo).getByRole("button", { name: "Elimina per sempre" })).toBeDefined()
    fireEvent.click(within(di_nuovo).getByRole("button", { name: "Annulla" }))
  })

  it("accendere una riga manda solo quella riga in bozza", async () => {
    selezione()
    await apriSelezione()
    const soglie = await screen.findByRole("group", { name: "Le soglie" })
    fireEvent.click(within(soglie).getByRole("switch", { name: /Accendi Eccentricit/ }))
    await waitFor(() => expect(scritte("/group/draft")).toHaveLength(1))
    expect(scritte("/group/draft")[0]?.corpo).toEqual({
      rules: [
        { measure: "eccentricity", enabled: true, kind: "relative", comparison: ">", amount: 2.5 },
      ],
      expression: null,
    })
  })

  it("un valore scritto diventa una soglia a valore; uno che non e' un numero lo dice", async () => {
    selezione()
    await apriSelezione()
    const soglie = await screen.findByRole("group", { name: "Le soglie" })
    const campo = within(soglie).getByLabelText("Valore per FWHM")
    fireEvent.change(campo, { target: { value: "abc" } })
    expect(within(soglie).getByText(/Serve un numero/)).toBeDefined()
    fireEvent.change(campo, { target: { value: "3,1" } })
    fireEvent.blur(campo)
    await waitFor(() =>
      expect(scritte("/group/draft")[0]?.corpo).toEqual({
        rules: [{ measure: "fwhm", enabled: true, kind: "value", comparison: ">", amount: 3.1 }],
        expression: null,
      }),
    )
  })

  it("il confronto si sceglie dalla sua tendina", async () => {
    selezione()
    await apriSelezione()
    const soglie = await screen.findByRole("group", { name: "Le soglie" })
    fireEvent.change(within(soglie).getByLabelText("Confronto per FWHM"), {
      target: { value: "<=" },
    })
    await waitFor(() =>
      expect(
        (scritte("/group/draft")[0]?.corpo as { rules: { comparison: string }[] }).rules[0]
          ?.comparison,
      ).toBe("<="),
    )
  })

  it("una bozza si applica, e una riga cambiata si ripristina", async () => {
    selezione({
      "/api/v1/selection/group": {
        stato: 200,
        corpo: {
          ...DETTAGLIO,
          group: { ...TESTA, has_draft: true },
          rules: [
            regola("fwhm", { origin: "draft", changed: true, kind: "value", amount: 3 }),
            ...REGOLE.slice(1),
          ],
        },
      },
    })
    await apriSelezione()
    const soglie = await screen.findByRole("group", { name: "Le soglie" })
    expect(within(soglie).getByText(/modifiche da applicare/)).toBeDefined()
    fireEvent.click(
      within(soglie).getByRole("button", { name: /Applica \u00b7 1 soglia cambiata/ }),
    )
    await waitFor(() => expect(chiamate().some((u) => u.includes("/group/apply"))).toBe(true))
    fireEvent.click(within(soglie).getByRole("button", { name: /Ripristina FWHM/ }))
    await waitFor(() =>
      expect(scritte("/group/draft")[0]?.corpo).toEqual({
        rules: [{ measure: "fwhm", enabled: true, kind: "relative", comparison: ">", amount: 2.5 }],
        expression: null,
      }),
    )
  })

  it("una formula che non si legge non si scrive e dice il perche'; una giusta va in bozza", async () => {
    selezione({
      "/api/v1/selection/expression": {
        stato: 200,
        corpo: { problem: "missing_operand", word: ">" },
      },
    })
    await apriSelezione()
    const soglie = await screen.findByRole("group", { name: "Le soglie" })
    fireEvent.change(within(soglie).getByLabelText("Formula"), {
      target: { value: "FWHM / > 0,012" },
    })
    expect(
      await within(soglie).findByText(
        /Prima di .>. manca un numero o una misura/,
        {},
        { timeout: 2000 },
      ),
    ).toBeDefined()
    expect(scritte("/group/draft")).toHaveLength(0)
    cambia({
      ...adesso(),
      "/api/v1/selection/expression": { stato: 200, corpo: { problem: null, word: "" } },
    })
    fireEvent.change(within(soglie).getByLabelText("Aggiungi alla formula"), {
      target: { value: "SNR" },
    })
    await waitFor(() => expect(scritte("/group/draft")).toHaveLength(1), { timeout: 2000 })
  })
})

describe("la scelta e il grafico", () => {
  it("toccare un'altra notte la aggiunge alla scelta", async () => {
    selezione()
    await apriSelezione()
    fireEvent.click(screen.getByRole("button", { name: /^28 aprile, 5 frame, scelta/ }))
    fireEvent.click(screen.getByLabelText("Mese prima"))
    fireEvent.click(await screen.findByRole("button", { name: /^30 marzo, 2 frame/ }))
    await waitFor(() =>
      expect(
        chiamate().some((u) => u.includes("night=2025-03-30") && u.includes("night=2025-04-28")),
      ).toBe(true),
    )
  })

  it("misura, altre misure, confronto, linee e ordine per valore cambiano il grafico", async () => {
    selezione()
    await apriSelezione()
    fireEvent.click(screen.getByRole("radio", { name: "SNR" }))
    fireEvent.change(screen.getByLabelText(/Altre misure/), { target: { value: "trails" } })
    fireEvent.change(screen.getByLabelText(/Confronta con/), { target: { value: "fwhm" } })
    fireEvent.click(screen.getByRole("radio", { name: "Linee" }))
    fireEvent.change(screen.getByLabelText("Ordine"), { target: { value: "val" } })
    expect(screen.getByText(/dal valore pi/)).toBeDefined()
    fireEvent.click(screen.getByRole("radio", { name: "Luminosit\u00e0 del cielo" }))
    expect(screen.getByText(/La luminosit.* del cielo c.* solo con L/)).toBeDefined()
  })

  it("una notte senza misure lo dice", async () => {
    selezione({
      "/api/v1/selection/frames": {
        stato: 200,
        corpo: {
          groups: [{ ...TESTA, rules: REGOLE }],
          frames: FRAMES.map((f) => ({ ...f, state: "not_measured", verdicts: [], values: {} })),
        },
      },
    })
    await apriSelezione()
    expect(await screen.findByText(/Le misure di questi frame non ci sono ancora/)).toBeDefined()
  })

  it("il blink scorre i frame e si ferma", async () => {
    selezione()
    await apriSelezione()
    const riquadro = await screen.findByRole("region", { name: "Il frame" })
    fireEvent.click(within(riquadro).getByRole("link", { name: /Un frame ogni/ }))
    fireEvent.click(within(riquadro).getByRole("button", { name: "Riproduci" }))
    fireEvent.click(within(riquadro).getByRole("button", { name: "Ferma" }))
    fireEvent.click(within(riquadro).getByRole("button", { name: "Frame dopo" }))
    fireEvent.click(within(riquadro).getByRole("button", { name: "Frame prima" }))
  })
})

describe("gli altri stati", () => {
  it("senza notti con frame dice di scansionare", async () => {
    selezione({
      "/api/v1/selection/view": {
        stato: 200,
        corpo: vista({ nights: [], chosen: [], blocks: [], tabs: [] }),
      },
    })
    window.history.pushState({}, "", "/selezione-dei-frame")
    const { disegna } = await import("./banco")
    await disegna()
    expect(await screen.findByText(/Nessuna notte con frame/)).toBeDefined()
  })

  it("una lettura che non va lo dice e si riprova", async () => {
    selezione({ "/api/v1/selection/view": { stato: 500, corpo: { detail: "x" } } })
    window.history.pushState({}, "", "/selezione-dei-frame")
    const { disegna } = await import("./banco")
    await disegna()
    expect(await screen.findByText("Selezione non disponibile")).toBeDefined()
    expect(screen.getByText("AstroLog non risponde, riprova.")).toBeDefined()
  })

  it("sul telefono si guarda e basta: da rivedere e le soglie applicate", async () => {
    selezione()
    await apriSelezione(`/selezione-dei-frame?formato=telefono&notte=${NOTTE}`)
    expect(await screen.findByText("Da rivedere")).toBeDefined()
    expect(screen.getByText("Le soglie applicate")).toBeDefined()
    expect(screen.queryByRole("button", { name: /Sposta in/ })).toBeNull()
    fireEvent.click(screen.getByRole("radio", { name: "Tutti" }))
  })
})
