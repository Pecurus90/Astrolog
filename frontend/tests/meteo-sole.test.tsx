// @vitest-environment jsdom
/**
 * Il **Meteo in modo Sole** (tavola v139, obiettivo Sole): i giorni al posto delle notti, le ore
 * buone, il seeing migliore, le parole di giorno, e l'Impostazione «Meteo apre su».
 */
import { cleanup, fireEvent, screen, waitFor, within } from "@testing-library/react"
import { afterEach, describe, expect, it } from "vitest"

import type { WeatherOut } from "../src/api/tipi"
import { datiDelCielo, oreSotto } from "../src/MeteoCielo"
import { nomeDellaMisura, picco, sotto } from "../src/MeteoDati"
import {
  capiDelSole,
  chiaveDelGiorno,
  fattiDelGiorno,
  giornoDelSole,
  protagonistaDelGiorno,
  tesseraDelGiorno,
} from "../src/MeteoGiorno"
import { datiDelleMisure, datiDiComeVa } from "../src/MeteoMisure"
import type { Giorno } from "../src/MeteoPeriodo"
import { disegna, impostazioni, pulisci, scritture, vai } from "./banco"
import {
  GIORNO,
  GIORNO_DI_TENDENZA,
  NOTTE,
  apriMeteo,
  apriMeteoTelefono,
  comeVa,
  meteo,
  misura,
  scheda,
} from "./meteo-banco"

afterEach(cleanup)
afterEach(pulisci)

const giorno = (campi: Record<string, unknown> = {}) =>
  ({ ...GIORNO, ...campi }) as unknown as Giorno
const tendenza = (campi: Record<string, unknown> = {}) =>
  ({ ...GIORNO_DI_TENDENZA, ...campi }) as unknown as Giorno
const m = (code: string, campi: Record<string, unknown> = {}) =>
  misura(code, campi) as unknown as Giorno["measures"][number]
const T = (ora: string) => `2026-09-26T${ora}:00+02:00`
const detto = {
  seeing: { key: false, source: null, meteoblue: null },
  scales: [],
} as unknown as WeatherOut
const sguardo = {
  ora: null,
  scegliOra: () => {},
  accese: [],
  accendi: () => {},
  fisse: {},
  fissa: () => {},
  aperta: null,
  apri: () => {},
}

describe("il giorno in parole", () => {
  it("le ore buone, quando, il seeing migliore e i modelli", () => {
    const p = protagonistaDelGiorno(giorno())
    expect(p.top).toBe("Ore buone · giorno di sabato 26 · oggi")
    expect(p.valore).toBe("2 ore")
    expect(p.pillola).toEqual({ esito: 0, testo: "buona" })
    expect(p.sotto).toBe(
      "dalle 08:00 alle 10:00 · seeing migliore 09:00–10:00 · 3 modelli d'accordo su 4",
    )
    expect([p.grande, p.grafico, p.ripresa]).toEqual([true, true, null])
  })
  it("un'ora sola, nessuna, e due tratti", () => {
    expect(protagonistaDelGiorno(giorno({ good_hours: 1 })).valore).toBe("1 ora")
    const niente = protagonistaDelGiorno(
      giorno({
        good_hours: 0,
        good_spans: [],
        seeing_best: null,
        verdict: "nogo",
        without_aerosol: true,
      }),
    )
    expect(niente.valore).toBe("Nessuna ora")
    expect(niente.sotto).toBe(
      "nessuna ora buona di giorno · 0 modelli d'accordo su 4 · senza aerosol",
    )
    const due = giorno({
      good_spans: [
        { level: "go", since: T("08:00"), until: T("10:00"), hours: 2 },
        { level: "go", since: T("16:00"), until: T("18:00"), hours: 2 },
      ],
    })
    expect(protagonistaDelGiorno(due).sotto).toContain(
      "dalle 08:00 alle 10:00 e dalle 16:00 alle 18:00",
    )
    expect(tesseraDelGiorno(due, false, () => {}).range).toBe("08–10 · 16–18")
  })
  it("senza tutte le nuvole non si valuta; dove il Sole non sorge lo dice", () => {
    const ignoto = protagonistaDelGiorno(
      giorno({ verdict: null, good_hours: null, good_spans: [] }),
    )
    expect([ignoto.valore, ignoto.sotto, ignoto.pillola]).toEqual([
      "Non disponibile",
      "Non valutabile: nuvole incomplete.",
      null,
    ])
    expect([ignoto.top, ignoto.grande, ignoto.grafico]).toEqual([
      "Giorno di sabato 26 · oggi",
      false,
      true,
    ])
    const buio = protagonistaDelGiorno(giorno({ window_hours: 0, relative: null }))
    expect([buio.top, buio.valore, buio.sotto, buio.grafico]).toEqual([
      "Giorno di sabato 26",
      "Nessun Sole",
      "Il Sole non sorge: nessuna ora di luce.",
      false,
    ])
  })
  it("la tendenza dice le ore di Sole e il cielo di giorno", () => {
    const p = protagonistaDelGiorno(tendenza())
    expect([p.top, p.valore]).toEqual(["Ore di Sole · giorno di martedì 29 · tendenza", "11 h 58"])
    expect(p.sotto).toBe("Nuvole sparse di giorno, 45% · 3 modelli d'accordo su 4")
    expect(
      protagonistaDelGiorno(tendenza({ sky_word: null, cloud_shown_pct: null })).sotto,
    ).toMatch(/^Nubi non disponibili di giorno · /)
  })
  it("la tessera della striscia: ore, quando, e le nuvole colorate solo dove si giudica", () => {
    const t = tesseraDelGiorno(giorno(), true, () => {})
    expect([t.day, t.tag, t.tagS, t.sel, t.esito, t.hours, t.range]).toEqual([
      "sab 26",
      "oggi",
      "oggi",
      true,
      0,
      "2 ore",
      "08–10",
    ])
    expect(t.cells?.map((c) => c.esito)).toEqual([null, 0, 0, 0])
    const domani = tesseraDelGiorno(
      giorno({
        relative: "tomorrow",
        verdict: "nogo",
        good_hours: 0,
        good_spans: [],
        sky_word: "overcast",
      }),
      false,
      () => {},
    )
    expect([domani.tag, domani.esito, domani.hours, domani.range]).toEqual([
      "domani",
      2,
      "nessuna ora",
      "coperto",
    ])
    const ignoto = tesseraDelGiorno(
      giorno({ relative: null, verdict: null, good_hours: null, good_spans: [], sky_word: null }),
      false,
      () => {},
    )
    expect([ignoto.tag, ignoto.esito, ignoto.pillT, ignoto.hours, ignoto.range]).toEqual([
      "",
      "mancante",
      "non disponibile",
      "—",
      "",
    ])
    const lontano = tesseraDelGiorno(tendenza(), false, () => {})
    expect([lontano.tend, lontano.tagS, lontano.hours, lontano.range, lontano.cells]).toEqual([
      true,
      "tendenza",
      "11 h 58 di Sole",
      "Nuvole sparse · 45%",
      [],
    ])
  })
  it("senza Sole la tessera lo dice; col Sole sempre su e sereno, tutto il giorno", () => {
    const notte = giorno({
      window_hours: 0,
      verdict: null,
      good_hours: null,
      good_spans: [],
      sky_word: null,
    })
    const buia = tesseraDelGiorno(notte, false, () => {})
    expect([buia.pillT, buia.hours, buia.range]).toEqual(["nessun Sole", "nessuna ora", ""])
    const lontana = { ...notte, trend: true, sun_up_s: 0 } as Giorno
    expect(tesseraDelGiorno(lontana, false, () => {}).hours).toBe("nessuna ora")
    const estate = giorno({
      sunrise: null,
      sunset: null,
      window_hours: 24,
      good_hours: 24,
      good_spans: [
        { level: "go", since: T("00:00"), until: "2026-09-27T00:00:00+02:00", hours: 24 },
      ],
    })
    expect(tesseraDelGiorno(estate, false, () => {}).range).toBe("tutto il giorno")
    expect(protagonistaDelGiorno(estate).sotto).toMatch(/^tutto il giorno · /)
    expect(tesseraDelGiorno({ ...estate, good_hours: 23 }, false, () => {}).range).toBe("00–00")
  })
  it("dall'alba al tramonto; in alto al nord solo cio' che succede", () => {
    expect(capiDelSole(giorno())).toBe("07:05–19:03")
    expect(capiDelSole(giorno({ sunset: null }))).toBe("dalle 07:05")
    expect(capiDelSole(giorno({ sunrise: null }))).toBe("fino alle 19:03")
    expect(capiDelSole(giorno({ sunrise: null, sunset: null }))).toBe("tutto il giorno")
  })
  it("la chiave delle fasce: il giorno, poi i crepuscoli che ha", () => {
    expect(chiaveDelGiorno(giorno())).toEqual([
      { n: "giorno · Sole 07:05–19:03", o: 0 },
      { n: "crepuscolo civile", o: 1 },
    ])
  })
  it("i fatti: il Sole sopra l'orizzonte, e la Trasparenza fuori dalla tendenza", () => {
    expect(fattiDelGiorno(giorno())).toEqual([
      { k: "Sole sopra l'orizzonte", v: "07:05–19:03", s: "11 h 58" },
      { k: "Trasparenza del giorno", v: "48/100", s: "media di giorno" },
    ])
    expect(fattiDelGiorno(tendenza())).toHaveLength(1)
    expect(fattiDelGiorno(giorno({ transparency: null }))).toHaveLength(1)
    expect(giornoDelSole(tendenza())).toBe("martedì 29")
  })
})

describe("le misure di giorno", () => {
  it("si dicono di giorno; la temperatura e' la massima con la sua ora, senza punto di rugiada", () => {
    const g = giorno()
    expect(sotto(m("cloud"), g)).toBe("media di giorno")
    expect(sotto(m("rain"), g)).toBe("totale di giorno")
    expect(sotto(m("visibility"), g)).toBe("minima di giorno")
    // the nights' usual wind is not compared with a day
    expect(sotto(m("wind_700"), g)).toBe("media di giorno")
    expect(sotto(m("temperature", { peak_at: T("14:00") }), g)).toBe(
      "massima di giorno, alle 14:00",
    )
    expect(sotto(m("temperature"), g)).toBe("")
    expect(sotto(m("condensation"), g)).toBe("")
    expect(picco(m("condensation"), g)).toBe("")
    expect([nomeDellaMisura("temperature", g), nomeDellaMisura("temperature")]).toEqual([
      "Temperatura",
      "Temperatura e punto di rugiada",
    ])
  })
  it("niente condensa fra le carte ne' fra i fattori", () => {
    const d = datiDelleMisure(giorno(), detto, sguardo)
    expect(d.carte.map((c) => c.code)).toEqual(["cloud", "cloud_low", "rain", "wind", "seeing"])
    expect(d.altre.map((a) => a.k)).toEqual(["Temperatura", "Vento a 700 hPa"])
    const c = datiDiComeVa(giorno(), detto, true)
    const fattori = [...c.vista, ...c.resto]
    expect(fattori.map((f) => f.code)).not.toContain("condensation")
    expect(fattori.find((f) => f.code === "cloud_low")?.testo).toBe(
      "tutto il giorno · 5% media di giorno",
    )
    expect(fattori.find((f) => f.code === "wind")?.testo).toBe(
      "dalle 10:00 alle 11:00, 1 ora · 14 km/h media di giorno",
    )
    expect([c.giorno, c.racconto]).toEqual(["oggi", false])
    const t = datiDiComeVa(tendenza(), detto, false)
    expect([t.vista, t.vuoto]).toEqual([[], "Tendenza: senza dettaglio orario."])
  })
})

describe("il grafico del giorno", () => {
  const riga = (ora: number, nome: string) =>
    datiDelCielo(giorno(), [], ora).righe.find((r) => r.n === nome)?.v
  it("la curva del Sole sta sopra l'orizzonte, 90 gradi in cima", () => {
    const c = datiDelCielo(giorno(), [], null)
    expect(c.sole.map((p) => p.v)).toEqual([null, (9.4 / 90) * 100, (41.6 / 90) * 100])
    expect(c.sole.map((p) => Math.round(p.x))).toEqual([0, 200, 1000])
    expect(datiDelCielo(NOTTE as never, [], null).sole).toEqual([])
  })
  it("alba e tramonto sono i confini forti, e la tendenza va dal giorno al giorno", () => {
    const c = datiDelCielo(giorno(), [], null)
    expect(c.confini).toEqual([{ x: expect.closeTo(16.67, 1), l: "07:05", forte: true }])
    expect(c.primoBuio?.kind).toBe("day")
  })
  it("le ore sotto stanno al loro posto anche se si parte da un'ora dispari; in tendenza ci sono", () => {
    // 07:00 to 12:00: 08 is a fifth of the way, not on the edge
    const attese = [
      { h: "08", x: 20 },
      { h: "12", x: 100 },
    ]
    expect(oreSotto(giorno(), false)).toEqual(attese)
    expect(oreSotto(giorno(), true)).toEqual(attese)
    const su = (g: string) => `2026-09-29T${g}:00+02:00`
    const lontano = tendenza({
      shown_from: su("07:00"),
      shown_until: su("12:00"),
      sun_track: ["07:00", "08:00", "08:15", "09:00", "10:00", "12:00"].map((o) => ({
        at: su(o),
        altitude_deg: 9,
      })),
    })
    expect(oreSotto(lontano, false)).toEqual([
      { h: "08", x: 20 },
      { h: "10", x: 60 },
      { h: "12", x: 100 },
    ])
  })
  it("a un'ora: l'altezza del Sole e la parola del cielo", () => {
    expect([riga(0, "Sole"), riga(0, "Cielo")]).toEqual(["sotto l'orizzonte", "fuori dal giorno"])
    expect([riga(1, "Sole"), riga(1, "Cielo")]).toEqual(["9°", "buona"])
    // an hour without its point on the curve says nothing of the Sun
    expect([riga(2, "Sole"), riga(2, "Cielo")]).toEqual([undefined, "incerta"])
    expect(riga(3, "Cielo")).toBe("Non disponibile")
  })
})

const conGiorni = (campi: Record<string, unknown> = {}) =>
  meteo({
    fetched_at: "2026-09-25T15:00:00.000Z",
    nights: [NOTTE],
    days: [GIORNO, GIORNO_DI_TENDENZA],
    ...campi,
  })
const ilGiorno = () => screen.findByRole("region", { name: "Il giorno" })
const scegli = (nome: string) => fireEvent.click(screen.getByRole("tab", { name: nome }))

describe("la pagina in modo Sole", () => {
  it("si passa al Sole e si torna: giorni in testa, il giorno, le misure del giorno", async () => {
    conGiorni()
    await apriMeteo()
    await scheda()
    scegli("Sole")
    const carta = await ilGiorno()
    expect(carta.querySelector(".al-valore-entra")?.textContent).toBe("2 ore")
    expect(within(carta).getByRole("tab", { name: "Sole" }).getAttribute("aria-selected")).toBe(
      "true",
    )
    expect(carta.querySelector('[data-curva="sole"]')).not.toBeNull()
    expect(carta.textContent).toContain("Esc per tornare al giorno")
    expect(within(carta).getByRole("slider").getAttribute("aria-label")).toMatch(
      /^Il cielo, dall'alba al tramonto\./,
    )
    expect(within(carta).queryByRole("checkbox", { name: "condensa" })).toBeNull()
    expect(screen.getByRole("region", { name: "I prossimi giorni" })).toBeTruthy()
    expect(screen.getByRole("tablist", { name: "i sette giorni" })).toBeTruthy()
    expect(screen.getByText("Le misure del giorno")).toBeTruthy()
    expect(screen.getByText("di giorno, dall'alba al tramonto")).toBeTruthy()
    expect(comeVa().textContent).toContain("Sole sopra l'orizzonte")
    expect(screen.queryByRole("region", { name: "Campionamento" })).toBeNull()
    scegli("Deep sky")
    expect((await scheda()).querySelector('[data-curva="sole"]')).toBeNull()
    expect(screen.getByRole("region", { name: "Le prossime notti" })).toBeTruthy()
  })
  it("un giorno di tendenza ha il grafico senza le misure, e cambiando obiettivo si riparte dal primo", async () => {
    conGiorni({ opens: "sun" })
    await apriMeteo()
    await ilGiorno()
    fireEvent.click(screen.getByRole("tab", { name: /mar 29/ }))
    const carta = await ilGiorno()
    expect(carta.textContent).toContain("Nuvole sparse · 45% di giorno · senza dettaglio orario")
    expect([...carta.querySelectorAll(".al-dash__scala-voce")].map((h) => h.textContent)).toEqual([
      "08",
      "12",
    ])
    expect(screen.queryByRole("region", { name: "Le misure" })).toBeNull()
    scegli("Deep sky")
    await scheda()
    scegli("Sole")
    expect((await ilGiorno()).querySelector(".al-valore-entra")?.textContent).toBe("2 ore")
  })
  it("si apre sul Sole quando lo dice l'Impostazione; senza giorni resta sulle notti", async () => {
    conGiorni({ opens: "sun" })
    await apriMeteo()
    await ilGiorno()
    cleanup()
    conGiorni({ opens: "sun", days: [] })
    await apriMeteo()
    const notte = await scheda()
    expect(within(notte).getByRole("tab", { name: "Deep sky" }).getAttribute("aria-selected")).toBe(
      "true",
    )
  })
  it("dove il Sole non sorge la carta prende la riga, la striscia resta per gli altri giorni", async () => {
    conGiorni({ opens: "sun", days: [{ ...GIORNO, window_hours: 0 }, GIORNO] })
    await apriMeteo()
    expect((await ilGiorno()).textContent).toContain("Il Sole non sorge")
    expect(screen.queryByRole("region", { name: "Come va" })).toBeNull()
    expect(screen.getByRole("tablist", { name: "i sette giorni" })).toBeTruthy()
  })
  it("sul telefono: lo stesso giorno, con la curva del Sole", async () => {
    conGiorni({ opens: "sun" })
    await apriMeteoTelefono()
    const carta = await ilGiorno()
    expect(carta.textContent).toContain("2 ore")
    expect(carta.querySelector('[data-curva="sole"]')).not.toBeNull()
    expect(screen.getByText("Le misure del giorno")).toBeTruthy()
    expect(screen.getByRole("region", { name: "I prossimi giorni" })).toBeTruthy()
  })
})

describe("Impostazioni, Meteo apre su", () => {
  it("si sceglie Sole e si salva; ritoccare la scelta accesa non scrive", async () => {
    const con = (apre: string) => {
      const base = impostazioni(true)
      return { stato: 200, corpo: { ...base, values: { ...base.values, weather_opens: apre } } }
    }
    meteo({}, { "PATCH /api/v1/settings": con("sun"), "/api/v1/settings": con("deep_sky") })
    await disegna()
    vai("/impostazioni/meteo")
    const scelta = await screen.findByRole("radiogroup", { name: "Meteo apre su" })
    const voce = (nome: string) => within(scelta).getByRole("radio", { name: nome })
    await waitFor(() => expect(voce("Deep sky").getAttribute("aria-checked")).toBe("true"))
    fireEvent.click(voce("Deep sky"))
    expect(scritture()).toEqual([])
    fireEvent.click(voce("Sole"))
    await waitFor(() => expect(voce("Sole").getAttribute("aria-checked")).toBe("true"))
    expect(scritture().map((s) => s.corpo)).toEqual([{ values: { weather_opens: "sun" } }])
  })
})
