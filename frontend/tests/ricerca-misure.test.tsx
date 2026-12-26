// @vitest-environment jsdom
/**
 * La **Ricerca**, scheda Misure (tavola `Ricerca` del 24/12, contratto `ricerca-registro.md`, passo 44.6.1.4):
 * i residui sul bersaglio, i posti, le serie di luce, i file, i filtri nell'indirizzo.
 */
import { fireEvent, screen, waitFor, within } from "@testing-library/react"
import { afterEach, describe, expect, it, vi } from "vitest"

import type { LuoghiMisurati, LuogoMisurato, Medie, SerieDiLuce } from "../src/api/registro"
import { cieloFine } from "../src/i18n"
import {
  confrontoDetto,
  fonteDeiResidui,
  genereDetto,
  istante,
  luoghiInCsv,
  quanteGiudicate,
  righeDelleMedie,
  serieInCsv,
} from "../src/RicercaMisureDati"
import { type Voce, disegna, letto, pulisci, scritture, violazioni } from "./banco"
import { PIANO, rispondiPiano } from "./piano-banco"

afterEach(pulisci)

const REGISTRO = "/api/v1/research/register"
const POSTI = `GET ${REGISTRO}/measures/places`
const SERIE = `GET ${REGISTRO}/measures/series`
const ELENCO = `GET ${REGISTRO}/objects`

const LUOGO: LuogoMisurato = {
  id: 1,
  object_id: 7,
  name: "2026 XA912",
  station: "X99",
  at_utc: "2026-12-09T02:08:11.400Z",
  ra_deg: 48.166958,
  dec_deg: 19.735639,
  mag: 18.4,
  band: "G",
  state: "confirmed",
  published_in: "MPEC 2026-X908",
  residual_arcsec: 0.314,
  others_arcsec: 0.12,
  their_measures: 14,
  their_stations: 5,
  residual_ra: 0.25,
  residual_dec: -0.19,
  far: false,
}
const LONTANO: LuogoMisurato = {
  ...LUOGO,
  id: 2,
  dec_deg: -0.001,
  mag: null,
  band: null,
  residual_arcsec: 1.36,
  others_arcsec: null,
  their_measures: 0,
  their_stations: 0,
  far: true,
}
const SENZA: LuogoMisurato = {
  ...LUOGO,
  id: 3,
  residual_arcsec: null,
  others_arcsec: null,
  their_measures: 0,
  their_stations: 0,
  residual_ra: null,
  residual_dec: null,
}
const MEDIE: Medie = {
  count: 33,
  rms: 0.345,
  ra: 0.05,
  dec: -0.03,
  clock_s: 0.24,
  clock_unsure_s: 0.31,
  clock_off: false,
  others: 0,
  grade: "good",
}
const LETTI: LuoghiMisurati = {
  years: [2026, 2025],
  places: [LUOGO, LONTANO, SENZA],
  dots: [
    { id: 1, x: 0.8, y: -0.4, far: false },
    { id: 2, x: 1.6, y: 1.6, far: true },
  ],
  shown_arcsec: 1.6,
  summary: MEDIE,
  unsure: 2,
  check: { attempted_at: "2026-12-20T07:12:00Z", status: "ok" },
}
const CURVA: SerieDiLuce = {
  object_id: 8,
  name: "AR LAC",
  night: "2026-12-21",
  band: "V",
  count: 148,
  mag_err: 0.006,
  brightest: 6.124,
  faintest: 6.792,
  state: "provisional",
}
const OGGETTO = {
  id: 7, kind: "asteroid", name: "2026 XA912", names: [], note: "", own_names: "",
  marks: { watched: false, priority: false, archived: false, uncounted: false }, measures: 3,
  state: "confirmed", states: { provisional: 0, confirmed: 3, rejected: 0 }, nights: 1,
  first_night: "2026-12-08", last_night: "2026-12-08", mag_min: 18.4, mag_max: 18.4, band: "G",
} // prettier-ignore
const MIA = { code: "X99", site: "Casa", measures: 3 }
const ALTRUI = { code: "Y88", site: null, measures: 1 }

async function apri(porte: Record<string, Voce> = {}, resto = "", stazioni = [MIA, ALTRUI]) {
  window.history.pushState({}, "", `/ricerca?scheda=misure${resto}`)
  rispondiPiano(PIANO, {
    [POSTI]: { stato: 200, corpo: LETTI },
    [SERIE]: { stato: 200, corpo: { years: [2026, 2025], series: [CURVA] } },
    [`GET ${REGISTRO}/files`]: { stato: 200, corpo: [] },
    [`GET ${REGISTRO}/objects/7`]: {
      stato: 200,
      corpo: { object: OGGETTO, measures: [], curves: [] },
    },
    ...porte,
    // the bench takes the first address that fits: the shortest goes last
    [ELENCO]: porte[ELENCO] ?? {
      stato: 200,
      corpo: { objects: [OGGETTO], stations: stazioni },
    },
  })
  return disegna()
}
const scrivi = (campo: HTMLElement, value: string) => fireEvent.change(campo, { target: { value } })

describe("la Ricerca, Misure", () => {
  it("il bersaglio, le medie e i posti coi loro residui", async () => {
    const { container } = await apri()
    const bersaglio = await screen.findByRole("img", { name: /^Residui di 2 misure/ })
    const punti = [...bersaglio.querySelectorAll("circle[r='3.5']")]
    expect(punti.map((p) => [p.getAttribute("cx"), p.getAttribute("cy")])).toEqual([
      ["348.5", "291.8"],
      ["462.0", "8.0"],
    ])
    expect(punti.map((p) => p.getAttribute("fill"))).toEqual(["var(--accento)", "var(--male)"])
    expect(screen.getByText("0,35″")).toBeDefined()
    expect(
      screen.getByText(/^scarto quadratico medio di 33 misure; 2 fuori, con l.orbita incerta$/),
    ).toBeDefined()
    expect(screen.getByText("+0,2 ± 0,3 s")).toBeDefined()
    expect(screen.getByText("Orbite di JPL Horizons, chieste il 20 dic 2026.")).toBeDefined()
    const righe = [...screen.getByRole("table").querySelectorAll("tbody tr")].map((r) =>
      [...(r as HTMLTableRowElement).cells].map((c) => c.textContent),
    )
    expect(righe).toEqual([
      ["2026 XA912", "9 dic 2026, 02:08:11", "03 12 40,07", "+19 44 08,3", "18,4 G", "0,12″", "0,31″", "✓ confermata"],
      ["2026 XA912", "9 dic 2026, 02:08:11", "03 12 40,07", "−00 00 03,6", "", "—", "1,36″", "✓ confermata"],
      ["2026 XA912", "9 dic 2026, 02:08:11", "03 12 40,07", "+19 44 08,3", "18,4 G", "—", "—", "✓ confermata"],
    ]) // prettier-ignore
    expect(await violazioni(container)).toEqual([])
  })

  it("il nome apre la finestra dell'oggetto", async () => {
    await apri()
    const nomi = await screen.findAllByRole("link", { name: "2026 XA912" })
    fireEvent.click(nomi[0] as HTMLElement)
    expect(await screen.findByRole("dialog", { name: "2026 XA912" })).toBeDefined()
    expect(window.location.search).toContain("oggetto=7")
  })

  it("oggetto, anno e genere stanno nell'indirizzo e nella domanda", async () => {
    await apri()
    scrivi(await screen.findByRole("combobox", { name: "Oggetto" }), "7")
    await waitFor(() =>
      expect(
        within(screen.getByRole("combobox", { name: "Anno" })).getAllByRole("option"),
      ).toHaveLength(3),
    )
    scrivi(screen.getByRole("combobox", { name: "Anno" }), "2025")
    scrivi(screen.getByRole("combobox", { name: "Stazione" }), "Y88")
    await waitFor(() => expect(window.location.search).toContain("stazione=Y88"))
    expect(window.location.search).toContain("misurato=7&anno=2025")
    fireEvent.click(await screen.findByText("Curve di luce"))
    expect(await screen.findByRole("link", { name: "AR LAC" })).toBeDefined()
    expect(window.location.search).toContain("genere=curve")
    fireEvent.click(screen.getByText("Astrometria"))
    scrivi(await screen.findByRole("combobox", { name: "Oggetto" }), "")
    await waitFor(() =>
      expect(window.location.search).toBe("?scheda=misure&anno=2025&stazione=Y88"),
    )
  })

  it("le serie di luce, una riga per notte e filtro", async () => {
    const mai = {
      ...CURVA,
      night: null,
      band: null,
      mag_err: null,
      brightest: null,
      faintest: null,
    }
    const sola = { ...CURVA, night: "2026-12-20", brightest: 11.8, faintest: 11.8 }
    await apri(
      { [SERIE]: { stato: 200, corpo: { years: [2026], series: [CURVA, sola, mai] } } },
      "&genere=curve",
    )
    await screen.findAllByRole("link", { name: "AR LAC" })
    const righe = [...screen.getByRole("table").querySelectorAll("tbody tr")].map((r) =>
      [...(r as HTMLTableRowElement).cells].slice(1, 6).map((c) => c.textContent),
    )
    expect(righe).toEqual([
      ["21 dic 2026", "V", "148", "0,006", "6,124–6,792"],
      ["20 dic 2026", "V", "148", "0,006", "11,8"],
      ["", "", "148", "", "non vista"],
    ])
  })

  it("senza il codice di una stazione dice dove si scrive", async () => {
    await apri({}, "", [ALTRUI])
    const siti = await screen.findByRole("link", { name: "Apri i siti" })
    expect(siti.getAttribute("href")).toBe("/impostazioni/siti")
    expect(screen.queryByRole("img", { name: /^Residui/ })).toBeNull()
  })

  it("i residui si chiedono a richiesta; se il JPL tace lo dice", async () => {
    await apri({
      [`POST ${REGISTRO}/measures/residuals`]: {
        stato: 200,
        corpo: { attempted_at: "2026-12-20T08:00:00Z", status: "unreachable" },
      },
      [POSTI]: { stato: 200, corpo: { ...LETTI, summary: null } },
    })
    fireEvent.click(await screen.findByRole("button", { name: "Chiedi ora" }))
    expect(
      await screen.findByText("JPL Horizons non ha risposto. AstroLog riprova da solo."),
    ).toBeDefined()
    expect(scritture()).toHaveLength(1)
    expect(screen.queryByText("Media in AR")).toBeNull()
  })

  it("niente con questi criteri, niente del tutto, e quando non si legge", async () => {
    await apri({ [POSTI]: { stato: 200, corpo: { ...LETTI, places: [] } } })
    expect(await screen.findByText("Nessuna misura con questi criteri.")).toBeDefined()
    pulisci()
    await apri({ [ELENCO]: { stato: 200, corpo: { objects: [], stations: [] } } })
    expect(await screen.findByText("Nessuna misura, ancora.")).toBeDefined()
    pulisci()
    await apri({ [POSTI]: { stato: 500, corpo: {} } })
    expect(
      await screen.findByText("Il registro non si legge.", {}, { timeout: 9000 }),
    ).toBeDefined()
  }, 15000)

  it("un oggetto o un anno spariti lasciano l'indirizzo, e si vede tutto", async () => {
    await apri({}, "&misurato=99&anno=1999")
    expect(await screen.findByRole("img", { name: /^Residui/ })).toBeDefined()
    await waitFor(() => expect(window.location.search).toBe("?scheda=misure"))
  })

  it("la stazione resta passando fra le schede, il resto no", async () => {
    await apri({}, "&stazione=X99&misurato=7")
    fireEvent.click(await screen.findByText("Oggetti", { selector: ".al-scelta__voce" }))
    await waitFor(() => expect(window.location.search).toBe("?stazione=X99&scheda=oggetti"))
    fireEvent.click(await screen.findByText("Misure", { selector: ".al-scelta__voce" }))
    await waitFor(() => expect(window.location.search).toBe("?stazione=X99&scheda=misure"))
  })

  it("se e' AstroLog a non rispondere, lo dice anche li'", async () => {
    await apri({ [`POST ${REGISTRO}/measures/residuals`]: { stato: 500, corpo: {} } })
    fireEvent.click(await screen.findByRole("button", { name: "Chiedi ora" }))
    expect(await screen.findByText(/^JPL Horizons non ha risposto/)).toBeDefined()
  })

  it("i file importati stanno anche qui", async () => {
    const file = {
      id: 4, name: "vecchio.psv", format: "ades_psv", imported_at: "2026-12-10T10:00:00Z",
      measures: 5, unread: 0,
    } // prettier-ignore
    await apri({ [`GET ${REGISTRO}/files`]: { stato: 200, corpo: [file] } }, "&genere=file")
    expect(await screen.findByText("vecchio.psv")).toBeDefined()
    expect(screen.queryByRole("combobox", { name: "Anno" })).toBeNull()
    fireEvent.click(screen.getByRole("button", { name: "Importa" }))
    expect(await screen.findByRole("dialog", { name: "Importa misure" })).toBeDefined()
  })

  it("venti per pagina, e tutte nel CSV", async () => {
    const creato = vi.fn((_: Blob) => "blob:x")
    vi.stubGlobal("URL", Object.assign(URL, { createObjectURL: creato, revokeObjectURL: vi.fn() }))
    const places = Array.from({ length: 45 }, (_, i) => ({ ...LUOGO, id: i }))
    await apri({ [POSTI]: { stato: 200, corpo: { ...LETTI, places } } })
    const avanti = await screen.findByRole("button", { name: "Avanti \u203a" })
    const indietro = screen.getByRole("button", { name: "\u2039 Indietro" })
    const viste = () => screen.getAllByRole("link", { name: "2026 XA912" }).length
    expect([viste(), indietro.getAttribute("aria-disabled")]).toEqual([20, "true"])
    fireEvent.click(indietro)
    expect(screen.getByText("1\u201320 di 45")).toBeDefined()
    fireEvent.click(avanti)
    expect(screen.getByText("21\u201340 di 45")).toBeDefined()
    expect([indietro, avanti].map((b) => b.getAttribute("aria-disabled"))).toEqual([null, null])
    fireEvent.click(avanti)
    expect([viste(), avanti.getAttribute("aria-disabled")]).toEqual([5, "true"])
    fireEvent.click(avanti)
    expect(screen.getByText("41\u201345 di 45")).toBeDefined()
    fireEvent.click(indietro)
    expect(screen.getByText("21\u201340 di 45")).toBeDefined()
    fireEvent.click(screen.getByRole("button", { name: "Esporta in CSV" }))
    const righe = (await letto(creato.mock.calls[0]?.[0] as Blob)).split("\r\n")
    expect(righe).toHaveLength(47)
  })
})

describe("le parole delle misure", () => {
  it("un posto come lo scrive un'osservazione", () => {
    expect(cieloFine(48.166958, 19.735639)).toEqual({ ra: "03 12 40,07", dec: "+19 44 08,3" })
    // 59,996 secondi sono il minuto dopo, mai 60,00; prima di mezzanotte si ricomincia
    expect(cieloFine(359.99999, -89.99999)).toEqual({ ra: "00 00 00,00", dec: "−90 00 00,0" })
    expect(cieloFine(14.99999, -0.000001)).toEqual({ ra: "01 00 00,00", dec: "+00 00 00,0" })
    expect(cieloFine(0.02, -5.5)).toEqual({ ra: "00 00 04,80", dec: "−05 30 00,0" })
  })

  it("il genere dell'indirizzo, l'istante, la fonte", () => {
    expect([genereDetto("curve"), genereDetto(null), genereDetto("altro")]).toEqual([
      "curve", "astrometria", "astrometria",
    ]) // prettier-ignore
    expect(istante("2026-12-09T23:59:58.900Z")).toBe("9 dic 2026, 23:59:58")
    expect(fonteDeiResidui(null)).toBe("Orbite di JPL Horizons, non ancora chieste.")
    expect(quanteGiudicate(MEDIE, 0)).toBe("scarto quadratico medio di 33 misure")
    expect(quanteGiudicate({ ...MEDIE, others: 30 }, 2)).toBe(
      "scarto quadratico medio di 33 misure, 30 confrontate con gli altri osservatori; 2 fuori, con l’orbita incerta",
    )
    expect(confrontoDetto(LUOGO)).toBe("Da 14 misure di 5 osservatori, negli stessi giorni")
    expect(confrontoDetto(LONTANO)).toMatch(/^In quei giorni gli altri/)
    expect(quanteGiudicate(MEDIE, 1)).toMatch(/; 1 fuori, con l.orbita incerta$/)
  })

  it("le medie col segno, l'orologio solo se si misura", () => {
    expect(righeDelleMedie(MEDIE).map((r) => r.v)).toEqual([
      "+0,05″", "−0,03″", "+0,2 ± 0,3 s",
    ]) // prettier-ignore
    const lenti = { ...MEDIE, ra: 0, clock_s: null, clock_unsure_s: null }
    expect(righeDelleMedie(lenti).map((r) => r.v)).toEqual([
      "0,00″", "−0,03″", "non si misura: oggetti troppo lenti o poche misure",
    ]) // prettier-ignore
  })

  it("il CSV dei posti e delle serie", async () => {
    expect((await letto(luoghiInCsv([LUOGO]))).split("\r\n")).toEqual([
      expect.stringMatching(
        /residual_dec_arcsec,others_arcsec,others_measures,others_stations,state/,
      ),
      "2026 XA912,X99,2026-12-09T02:08:11.400Z,48.166958,19.735639,18.4,G,0.25,-0.19,0.12,14,5,confirmed,MPEC 2026-X908",
      "",
    ])
    expect((await letto(serieInCsv([CURVA]))).split("\r\n")[1]).toBe(
      "AR LAC,2026-12-21,V,148,0.006,6.124,6.792,provisional",
    )
  })
})
