// @vitest-environment jsdom
/**
 * La guardia di accessibilita': axe sulla pagina vera, a ogni giro del cancello.
 *
 * Una sezione e' fatta quando e' stata guidata nel browser **e passa questa guardia**: finche'
 * non esisteva, "fatta" non era una parola verificabile.
 *
 * La seconda prova e' la macchina che dimostra se stessa. Un elenco di violazioni vuoto direbbe
 * "tutto a posto" anche se axe non stesse guardando niente -- e una guardia mai vista rossa non
 * ha dimostrato nulla. Qui la dimostrazione resta nella suite per sempre, invece di essere un
 * esperimento fatto una volta e poi perso.
 */
import { fireEvent, render, screen, within } from "@testing-library/react"
import { afterEach, describe, expect, it } from "vitest"

import {
  SALUTE,
  SCHEDE,
  SITO_DI_CASA,
  SPINA,
  STANOTTE,
  cartellaSenzaData,
  cartellaSenzaTipo,
  daConfermare,
  disegna,
  doppione,
  filtroIgnoto,
  impostazioni,
  mosaicoProposto,
  postoIgnoto,
  pulisci,
  rispondi,
  schedaAttrezzatura,
  schedaOggetto,
  vai,
  violazioni,
} from "./banco"
import { NUMERI } from "./attrezzatura-banco"
import { CRITERI, INTERO, apriArchivioSu, archivio } from "./archivio-banco"

afterEach(pulisci)

describe("l accessibilita della prima pagina", () => {
  it("la pagina non ha violazioni", async () => {
    // Il piede della barra si monta **pieno**, non nel suo stato vuoto: con la riserva del banco
    // axe guarderebbe due righe di scuse, e il markup coi numeri -- quello che si vede quasi
    // sempre -- non passerebbe mai di qui.
    rispondi({
      "/api/v1/tonight": {
        stato: 200,
        corpo: {
          night: "2026-09-19",
          site: { name: "Vicenza", sky_sqm: 20.8, bortle: 5 },
          moon: {
            phase_key: "waxing_gibbous",
            illumination_pct: 60,
            rise: "2026-09-19T15:49:26+02:00",
            set: null,
            highest: { at: "2026-09-19T19:48:00+02:00", altitude_deg: 16.1 },
            // una traccia vera: con l'elenco vuoto il grafico non si disegna, e axe non
            // guarderebbe mai il markup che l'utente vede quasi sempre
            track: [
              { at: "2026-09-19T12:00:00+02:00", altitude_deg: -35.8 },
              { at: "2026-09-19T19:48:00+02:00", altitude_deg: 16.1 },
              { at: "2026-09-20T12:00:00+02:00", altitude_deg: -43.4 },
            ],
            ceiling_deg: 75,
            lit_side: "right",
          },
          // Il piede si monta **pieno**, fasce comprese: senza, axe guarda una tela che nessun
          // utente vedra' mai -- l'API le manda sempre.
          planets: [],
          shooting: [],
          sky_bands: [
            { starts_at: "2026-09-19T12:00:00+02:00", ends_at: "2026-09-19T19:00:00+02:00", kind: "day" },
            { starts_at: "2026-09-19T19:00:00+02:00", ends_at: "2026-09-19T20:30:00+02:00", kind: "civil" },
            { starts_at: "2026-09-19T20:30:00+02:00", ends_at: "2026-09-20T05:00:00+02:00", kind: "dark" },
            { starts_at: "2026-09-20T05:00:00+02:00", ends_at: "2026-09-20T12:00:00+02:00", kind: "day" },
          ],
          weather: {
            verdict: "go",
            cloud_total_pct: 10,
            usable_hours: 6,
            window: "dark",
            window_hours: 8,
            agreement: { go: 3, marginal: 1, nogo: 0, unknown: 0, total: 4 },
            wind_700hpa_kmh: 30,
            wind_700hpa_tenths: 6,
          },
        },
      },
      "/api/v1/settings": { stato: 200, corpo: impostazioni(true) },
      "/api/v1/review": { stato: 200, corpo: { to_confirm: 7 } },
      "/api/health": { stato: 200, corpo: SALUTE },
      ...SPINA,
    })
    const { container } = await disegna()
    expect(await violazioni(container)).toEqual([])
  })

  it("e nemmeno Stanotte, aperta", async () => {
    // Un pannello che si apre e' il markup dove si sbaglia di piu': il nome del pannello, il
    // titolo che non e' un titolo, la scelta del sito senza nome. Chiuso, axe non vede niente.
    rispondi({
      "/api/v1/tonight": {
        stato: 200,
        corpo: {
          night: "2026-09-19",
          site: { name: "Vicenza", sky_sqm: 20.8, bortle: 5 },
          moon: {
            phase_key: "waxing_gibbous",
            illumination_pct: 60,
            rise: "2026-09-19T15:49:26+02:00",
            set: null,
            highest: { at: "2026-09-19T19:48:00+02:00", altitude_deg: 16.1 },
            track: [
              { at: "2026-09-19T12:00:00+02:00", altitude_deg: -35.8 },
              { at: "2026-09-19T19:48:00+02:00", altitude_deg: 16.1 },
              { at: "2026-09-20T12:00:00+02:00", altitude_deg: -43.4 },
            ],
            ceiling_deg: 75,
            lit_side: "right",
          },
          // Il piede si monta **pieno**, fasce comprese: senza, axe guarda una tela che nessun
          // utente vedra' mai -- l'API le manda sempre.
          planets: [],
          shooting: [],
          sky_bands: [
            { starts_at: "2026-09-19T12:00:00+02:00", ends_at: "2026-09-19T19:00:00+02:00", kind: "day" },
            { starts_at: "2026-09-19T19:00:00+02:00", ends_at: "2026-09-19T20:30:00+02:00", kind: "civil" },
            { starts_at: "2026-09-19T20:30:00+02:00", ends_at: "2026-09-20T05:00:00+02:00", kind: "dark" },
            { starts_at: "2026-09-20T05:00:00+02:00", ends_at: "2026-09-20T12:00:00+02:00", kind: "day" },
          ],
        },
      },
      "/api/v1/settings": { stato: 200, corpo: impostazioni(true) },
      // due siti: con uno solo la scelta non si monta, e axe non la guarderebbe
      "/api/v1/sites": {
        stato: 200,
        corpo: { items: [SITO_DI_CASA, { ...SITO_DI_CASA, id: 2, name: "Passo Giau", is_default: false }], total: 2, limit: 50, offset: 0 },
      },
      "/api/v1/review": { stato: 200, corpo: { to_confirm: 0 } },
      "/api/health": { stato: 200, corpo: SALUTE },
      ...SPINA,
    })
    const { container } = await disegna()
    fireEvent.click(await screen.findByRole("link", { name: /^stanotte a vicenza/i }))
    const pannello = await screen.findByRole("dialog", { name: "Stanotte" })
    expect(within(pannello).getAllByText("Vicenza")).toHaveLength(2)
    expect(await violazioni(container)).toEqual([])
  })

  it("e nemmeno i menu del telaio aperti, sul desktop e sul telefono", async () => {
    // Altro, l'ingranaggio con la scansione al lavoro e Da confermare: tre ruoli diversi (menu,
    // gruppo con la barra, dialogo con un elenco), ognuno con la sua occasione di sbagliare.
    const lavoro = {
      ...SPINA["/api/v1/pipeline/status"].corpo,
      action: "stop",
      worker: {
        ...SPINA["/api/v1/pipeline/status"].corpo.worker,
        state: "running",
        stage: "scan",
        stages: [{ name: "scan", state: "running", current: 3, total: 14, tally: {}, reason: null, pct: 21 }],
      },
    }
    const mappa = {
      ...STANOTTE,
      "/api/v1/settings": { stato: 200, corpo: impostazioni(true) },
      "/api/v1/review": { stato: 200, corpo: { to_confirm: 3, sections: [{ key: "filters", count: 3 }] } },
      "/api/health": { stato: 200, corpo: SALUTE },
      "/api/v1/pipeline/status": { stato: 200, corpo: lavoro },
    }
    rispondi(mappa)
    const desktop = await disegna()
    fireEvent.click(await screen.findByRole("link", { name: "Altro" }))
    await screen.findByRole("menu", { name: "Altre pagine" })
    expect(await violazioni(desktop.container)).toEqual([])
    fireEvent.click(screen.getByRole("link", { name: "Impostazioni · scansione in corso" }))
    await screen.findByRole("group", { name: "Scansione" })
    expect(await violazioni(desktop.container)).toEqual([])
    fireEvent.click(screen.getByRole("link", { name: "Da confermare, 3" }))
    await screen.findByRole("dialog", { name: "Da confermare" })
    expect(await violazioni(desktop.container)).toEqual([])
    pulisci()

    window.history.pushState({}, "", "/?formato=telefono")
    rispondi(mappa)
    const telefono = await disegna()
    const bolla = await screen.findByRole("navigation", { name: "Pagine dell'app" })
    fireEvent.click(within(bolla).getByRole("link", { name: "Dashboard: mostra le pagine dell'app" }))
    fireEvent.click(within(bolla).getByRole("link", { name: "Altro · scansione in corso" }))
    await screen.findByRole("menu", { name: "Altre pagine" })
    expect(await violazioni(telefono.container)).toEqual([])
  })

  it("e nemmeno l'ingranaggio a riposo con la ricevuta dell'ultima scansione aperta", async () => {
    // la ricevuta sta in un menu: dl, cartelle e bottone devono restare ammessi li' dentro
    const ultima = {
      ended_at: "2026-09-30T05:12:00Z",
      ended_day: "today",
      found: 6,
      new: 5,
      unchanged: 0,
      duplicates: 1,
      missing: 0,
      skipped: 0,
      not_read: 0,
      folders: [{ path: "D:/Astro", retired: false, new: 5, duplicates: 1, missing: 0, skipped: 0, not_read: 0 }],
    }
    rispondi({
      ...STANOTTE,
      "/api/v1/settings": { stato: 200, corpo: impostazioni(true) },
      "/api/v1/review": { stato: 200, corpo: { to_confirm: 0, sections: [] } },
      "/api/health": { stato: 200, corpo: SALUTE },
      "/api/v1/pipeline/status": { stato: 200, corpo: { ...SPINA["/api/v1/pipeline/status"].corpo, last_scan: ultima } },
    })
    const desktop = await disegna()
    fireEvent.click(await screen.findByRole("link", { name: "Impostazioni" }))
    const ricevuta = await screen.findByRole("group", { name: "Ultima scansione" })
    fireEvent.click(within(ricevuta).getByRole("menuitem", { name: /^Ricevuta/ }))
    expect(ricevuta.querySelector("dl")).not.toBeNull()
    expect(await violazioni(desktop.container)).toEqual([])
  })

  it("e nemmeno Da confermare, che e la pagina dove si lavora", async () => {
    // La superficie piu' fitta dell'app: gruppi di scelte, campi.
    // E' dove un'etichetta orfana o un bottone senza nome fa piu' danno, perche' qui non si
    // guarda e basta -- si risponde.
    rispondi({
      ...STANOTTE,
      // prima della pagina: il banco sceglie la prima rotta che l'indirizzo contiene
      "/api/v1/review/objects/settled": {
        stato: 200,
        corpo: { items: [schedaOggetto({ key: "object:m-1", name: "M 1", slug: "m-1", frames: 40 })], total: 12, limit: 5, offset: 0 },
      },
      "/api/v1/review": {
        stato: 200,
        corpo: daConfermare({
          to_confirm: 1,
          filters: [filtroIgnoto({ id: 7, name: "H", frames: 120 })],
          // due grafie della stessa camera: un gruppo di due scelte che nomina la coppia
          lookalikes: [doppione({ id: 7, name: "ATR 2600M", frames: 432, into_id: 4, into_name: "ATR2600M", into_frames: 6558 })],
          rig_choices: [{ id: 2, name: null, optics: "Askar 103Apo", camera: "ATR2600M", focal_mm: 560 }],
          // una scheda che chiede camera, ottica e filtro: tre gruppi di scelte in una domanda
          gear: [schedaAttrezzatura({ key: "firma-1", telescope: "EQ6-R", frames: 214, asks_camera: true, asks_optics: true, asks_filter: true })],
          // **Con un oggetto vero**: la sezione porta un gruppo di scelte per candidato e una
          // coppia etichetta/campo -- cioe' tutto cio' che axe deve guardare. Con `objects: []`
          // la guardia collaudava una pagina che quella roba non ce l'aveva.
          objects: [
            schedaOggetto({
              key: "ngc-7023",
              name: "NGC 7023",
              slug: "ngc-7023",
              method: "coord_review",
              confidence: "low",
              frames: 60,
              integration_s: 9720,
              untimed: 2,
              candidates: [{ slug: "ldn-1174", name: "LDN 1174", common_name: null, in_frame: false, source: "sky" }],
            }),
            // un gruppo di frame senza nome: il campo dell'oggetto e "non e' un oggetto"
            schedaOggetto({
              key: 'frames:["2024-06-01", null, null, null, null]',
              group: { night: "2024-06-01", camera: null, telescope: null, ra_deg: null, dec_deg: null, first_frame: "2024-06-01T22:10:00+02:00", last_frame: "2024-06-02T01:40:00+02:00" },
              frames: 4,
              untimed: 4,
            }),
          ],
          // gli oggetti identificati: un gesto che apre l'elenco
          settled_objects: 12,
          // un mosaico e un posto: due gruppi di scelte da guardare. Che ognuno nomini la
          // sua riga axe non lo vede: lo provano i test delle sezioni (confermare-cielo-tempo)
          mosaics: [mosaicoProposto({ key: "impronta-m42", ra_deg: 83.8, dec_deg: -5.4, object: "M 42", panels: 3, frames: 90, integration_s: 10800, names: ["M 42"], proposed: "M 42" })],
          unclear: [
            postoIgnoto({ key: "45.85,11.58", latitude: 45.85, longitude: 11.58, distance_km: 16.2, frames: 391, nights: ["2024-05-17"], candidates: [{ id: 1, name: "Casa", distance_km: 16.2 }] }),
          ],
          // una cartella senza data: la scelta fra scriverla e sceglierla
          undated: [cartellaSenzaData({ key: "D:/Astro/senza-data", frames: 12, rig_nights: ["2025-08-12"] })],
          filter_choices: [{ id: 3, name: "Lum", passband: "L", bands: [] }],
          optics_choices: ["Askar 103Apo"],
          // una cartella di file che non dicono che file sono: due scelte in un gruppo, una
          // risposta gia' data e una ancora da dare
          typeless: [
            cartellaSenzaTipo({ key: "D:/Astro/2024-05-17/dark", frames: 120 }),
            cartellaSenzaTipo({ key: "D:/Astro/2024-06-01/M51", frames: 30, answer: "light" }),
          ],
        }),
      },
      "/api/v1/settings": { stato: 200, corpo: impostazioni(true) },
      "/api/health": { stato: 200, corpo: SALUTE },
    })
    const { container } = await disegna()
    vai("/da-confermare")
    await screen.findByRole("region", { name: /filtri/i })
    expect(await violazioni(container)).toEqual([])
    // una domanda sola e' aperta alla volta: i controlli delle altre esistono solo dietro il loro
    // gesto, quindi si aprono tutte, una per una, e si guarda ogni volta
    const nomi = screen.queryAllByRole("button", { name: /^Rispondi: / }).map((g) => g.getAttribute("aria-label") as string)
    expect(nomi.length).toBeGreaterThan(6)
    for (const nome of nomi) {
      fireEvent.click(screen.getByRole("button", { name: nome }))
      expect(await violazioni(container)).toEqual([])
    }
    fireEvent.click(screen.getByRole("button", { name: "12 oggetti identificati" }))
    fireEvent.click(await screen.findByRole("button", { name: "Correggi: M 1" }))
    expect(await violazioni(container)).toEqual([])
  }, 30000)

  it("e nemmeno l Archivio, con tutte le forme che una riga puo' avere", async () => {
    // Le righe scelte portano ognuna una forma diversa -- col catalogo e coi filtri, senza
    // catalogo e con frame senza tempo -- piu' il pulsante per le altre pagine. E si guardano
    // **tutte e due le viste**: le carte e la tabella disegnano cose diverse, e una sola
    // passata lascerebbe meta' pagina mai vista da axe.
    const riga = {
      key: "m-31",
      name: "M 31",
      slug: "m-31",
      frames: 120,
      integration_s: 43200,
      untimed: 0,
      constellation: "And",
      type_code: "GALAXY",
      filters: [
        { name: "Lum", passband: "L", frames: 80, integration_s: 28800 },
        { name: "Ha", passband: "HA", frames: 40, integration_s: 14400 },
      ],
      productions: [{ optics: "Newton", camera: "ASI2600", frames: 1, integration_s: 1, untimed: 0, filters: [] }],
      panels: null,
      panel_list: [],
      previews: [{ url: "/api/v1/archive/preview?key=m-31&production=1%3A2", at: null }],
    }
    // e un mosaico, coi suoi pannelli: uno col suo oggetto, uno di cui il cielo non ne sa
    const mosaico = {
      ...riga,
      key: "impronta-ic405", // gitleaks:allow
      name: "IC 405",
      productions: [{ optics: "Newton", camera: "ASI2600", frames: 1, integration_s: 1, untimed: 0, filters: [] }],
      panels: 2,
      panel_list: [
        { object: "IC 405", ra_deg: 79.07, dec_deg: 34.25, frames: 40, integration_s: 14400, untimed: 0 },
        { object: null, ra_deg: 79.9, dec_deg: 33.1, frames: 20, integration_s: 7200, untimed: 2 },
      ],
    }
    rispondi({
      ...STANOTTE,
      "/api/v1/archive": {
        stato: 200,
        corpo: {
          items: [
            riga,
            {
              ...riga,
              key: "NGC 7000",
              name: "NGC 7000",
              slug: null,
              untimed: 4,
              constellation: null,
              type_code: null,
              filters: [],
            },
            mosaico,
          ],
          total: 300,
          limit: 2,
          offset: 0,
          found: { objects: 299, mosaics: 1 },
          whole: INTERO,
          criteria: CRITERI,
          unresolved: null,
        },
      },
      "/api/v1/settings": { stato: 200, corpo: impostazioni(true) },
      "/api/v1/review": { stato: 200, corpo: { to_confirm: 0 } },
      "/api/health": { stato: 200, corpo: SALUTE },
      ...SPINA,
    })
    const { container } = await disegna()
    fireEvent.click(await screen.findByRole("link", { name: /archivio/i }))
    await screen.findByRole("link", { name: /mostra altri/i })

    expect(await violazioni(container)).toEqual([])

    fireEvent.click(await screen.findByRole("radio", { name: /elenco/i }))
    await screen.findByRole("region", { name: /^elenco$/i })

    expect(await violazioni(container)).toEqual([])
  })

  it("e nemmeno l Archivio quando un filtro non trova niente", async () => {
    // Uno stato che la barra ha creato: barra accesa, elenco vuoto, il "non ho trovato niente"
    // **dentro** il pannello della vista. Le schede restano e devono continuare a governare due
    // pannelli veri -- e finora axe l'Archivio lo vedeva solo pieno.
    archivio([], { whole: INTERO })
    const { container } = await apriArchivioSu("/archivio?q=zzz")
    await screen.findByText(/^nessun oggetto con questi criteri$/i)

    expect(await violazioni(container)).toEqual([])
  })

  it("e nemmeno le Notti, con le due righe che spiegano un elenco corto", async () => {
    // La pagina si monta **piena** e con tutti e due i cappelli accesi: l'avviso d'attesa e il
    // paragrafo con dentro un collegamento sono proprio le forme che axe guarda, e con l'elenco
    // vuoto non ci sarebbero.
    rispondi({
      ...STANOTTE,
      "/api/v1/nights/calendar": {
        stato: 200,
        corpo: {
          month: "2024-05",
          days: [{ day: 18, verdict: "marginal", nights: [{ id: 7, site: "Cima Ekar", verdict: "marginal" }] }],
          nights: 1,
          good: 0,
          integration_s: 10800,
          untimed: 1,
          first_month: "2024-05",
          last_month: "2026-11",
          tonight: "2026-11-07",
        },
      },
      "/api/v1/nights": {
        stato: 200,
        corpo: {
          items: [
            {
              id: 7,
              night_date: "2024-05-18",
              site: "Cima Ekar",
              site_source: "declared",
              site_from: "answer",
              shooting: { kind: "mixed", broadband_s: 10800, dark_s: 28800 },
              frames: 3,
              integration_s: 10800,
              untimed: 1,
              objects: [{ key: "m-51", name: "M 51", frames: 3, integration_s: 10800, untimed: 0, bar_pct: 100 }],
              filters: [{ name: "Ha", passband: "HA", frames: 3, integration_s: 10800 }],
              moon: { phase_key: "waxing_gibbous", illumination_pct: 69, lit_side: "right" },
              weather: {
                state: "ok",
                arrives_on: null,
                verdict: "marginal",
                cloud_total_pct: 40,
                usable_hours: 3,
                window: "dark",
                window_hours: 8,
                transparency: 55,
                exposure_s: 15840,
                dark_s: 28800,
                without_aerosol: true,
                sky_word: "scattered",
              },
            },
          ],
          total: 300,
          limit: 1,
          offset: 0,
          criteria: [{ key: "year", options: [{ value: "2024", nights: 300, chosen: false }] }],
          months: [{ month: "2024-05", nights: 1, integration_s: 10800, untimed: 1 }],
          empty: null,
          totals: { nights: 300, frames: 900, integration_s: 360000, untimed: 1, objects: 40 },
          waiting: [{ answer_at: "review", frames: 12 }],
          waiting_frames: 0,
          still_reading: 431,
          reading_done_pct: 19,
        },
      },
      "/api/v1/settings": { stato: 200, corpo: impostazioni(true) },
      "/api/v1/review": { stato: 200, corpo: { to_confirm: 0 } },
      "/api/health": { stato: 200, corpo: SALUTE },
      ...SPINA,
    })
    const { container } = await disegna()
    fireEvent.click(await screen.findByRole("link", { name: /notti/i }))
    await screen.findByRole("link", { name: /carica altre/i })

    expect(await violazioni(container)).toEqual([])
  })

  it("e nemmeno il Meteo, con la scheda di una notte aperta", async () => {
    // Piena, col fattore che dice l'ora e la riga del servizio muto: il menu dei modelli, le
    // spunte "Sul grafico" e le barrette sono proprio le forme che axe guarda.
    const ora = (at: string, sky: string) => ({
      at,
      sky,
      cloud_total_pct: 10,
      cloud_low_pct: 0,
      cloud_mid_pct: null,
      cloud_high_pct: 5,
      temperature_c: 12,
      humidity_pct: 60,
      dew_point_c: 4,
      wind_kmh: 5,
      wind_gust_kmh: 31,
      precip_mm: 0,
      wind_700hpa_kmh: 30,
      wind_250hpa_kmh: 120,
      visibility_km: 12,
      seeing_arcsec: 1.25,
      aerosol_optical_depth: 0.1,
      dust_ugm3: 2,
      moon_illumination_pct: null,
      dew_spread_c: 8,
      shown: true,
      levels: {
        cloud: "go", cloud_low: "go", rain: "go", gust: "nogo", wind: "go", condensation: "go",
        jet: "go", seeing: "go", aerosol: null, moon: null, visibility: "go",
      },
    })
    rispondi({
      ...STANOTTE,
      "/api/v1/weather": {
        stato: 200,
        corpo: {
          site: "Casa",
          missing: null,
          model: "best_match",
          models: ["best_match", "ecmwf_ifs025", "icon_seamless", "gfs_seamless"],
          fetched_at: "2026-09-25T15:00:00.000Z",
          last_request: { at: "2026-09-25T18:00:00.000Z", status: "unreachable" },
          full_nights: 3,
          seeing: { key: true, source: null, meteoblue: "refused" },
          scales: [],
          sources: [{ source: "cams", fetched_at: "2026-09-25T15:00:00.000Z" }],
          nights: [
            {
              night: "2026-09-26",
              trend: false,
              agreement: { go: 4, marginal: 0, nogo: 0, unknown: 0, total: 4 },
              wind_700hpa_kmh: 30,
              wind_700hpa_tenths: 6,
              verdict: "go",
              cloud_total_pct: 10,
              usable_hours: 2,
              usable_since: "2026-09-26T22:00:00+02:00",
              usable_until: "2026-09-27T00:00:00+02:00",
              window: "dark",
              window_hours: 2,
              shown_from: "2026-09-26T22:00:00+02:00",
              shown_until: "2026-09-26T23:00:00+02:00",
              sky_bands: [{ kind: "dark", starts_at: "2026-09-26T22:00:00+02:00", ends_at: "2026-09-26T23:00:00+02:00" }],
              // il racconto pieno: axe guarda la lista, i tondi e il bottone del telefono
              events: [
                { at: "2026-09-26T22:00+02:00", kind: "dark_start", group: "sky", key_moment: true, level: null, value: null, bound: null, until: "2026-09-26T23:00+02:00", body: null, body_name: null },
                { at: "2026-09-26T22:00+02:00", kind: "verdict", group: "verdict", key_moment: true, level: "go", value: 90, bound: null, until: null, body: null, body_name: null },
                { at: "2026-09-26T22:00+02:00", kind: "gust_peak", group: "measure", key_moment: false, level: null, value: 31, bound: null, until: null, body: null, body_name: null },
                { at: "2026-09-26T22:30+02:00", kind: "planet_top", group: "planet", key_moment: false, level: null, value: 44, bound: null, until: null, body: "jupiter", body_name: "Giove" },
              ],
              dark_s: 7200,
              without_aerosol: false,
              exposure_s: 7200,
              transparency: 80,
              measures: [
                {
                  code: "wind", level: "go", weighs: false, value: 5, peak: 5,
                  peak_at: "2026-09-26T22:00:00+02:00", peak_until: "2026-09-26T23:00:00+02:00",
                  spans: [], axis_min: 0, axis_max: 45, axis_curve: "linear", since: "2026-09-26T22:00:00+02:00",
                  until: "2026-09-27T00:00:00+02:00", hours: 2, known_hours: 2,
                  known_since: "2026-09-26T22:00:00+02:00", known_until: "2026-09-27T00:00:00+02:00",
                },
                {
                  code: "gust", level: "nogo", weighs: true, value: 31, peak: 31,
                  peak_at: "2026-09-26T22:00:00+02:00", peak_until: "2026-09-26T23:00:00+02:00",
                  spans: [{ level: "nogo", since: "2026-09-26T22:00:00+02:00", until: "2026-09-27T00:00:00+02:00", hours: 2 }],
                  axis_min: 0, axis_max: 45, axis_curve: "linear", since: "2026-09-26T22:00:00+02:00",
                  until: "2026-09-27T00:00:00+02:00", hours: 2, known_hours: 2,
                  known_since: "2026-09-26T22:00:00+02:00", known_until: "2026-09-27T00:00:00+02:00",
                },
              ],
              hours: [ora("2026-09-26T22:00:00+02:00", "dark"), ora("2026-09-26T23:00:00+02:00", "dark")],
            },
          ],
        },
      },
      "/api/v1/settings": { stato: 200, corpo: impostazioni(true) },
      "/api/v1/review": { stato: 200, corpo: { to_confirm: 0 } },
      "/api/health": { stato: 200, corpo: SALUTE },
      ...SPINA,
    })
    const { container } = await disegna()
    fireEvent.click(await screen.findByRole("link", { name: /meteo/i }))
    // la carta della notte col grafico, gli altri fattori e le carte con le loro barrette
    await screen.findByRole("region", { name: "La notte" })
    await screen.findByRole("region", { name: "Le misure" })

    expect(await violazioni(container)).toEqual([])
  })

  it("e nemmeno l Attrezzatura, con gli strumenti che non hanno numeri", async () => {
    // La pagina si monta **piena** e con dentro i casi che parlano: la montatura senza ore e il
    // setup senza scala sono testo dentro una riga di dettagli, cioe' proprio il markup che
    // axe guarda -- e con l'elenco vuoto non ci sarebbero.
    const pezzo = {
      brand: null,
      model: null,
      camera_type: null,
      pixel_size_um: null,
      pixel_from_sky_um: null,
      aperture_mm: null,
      focal_mm: null,
      reducer_factor: null,
      weight_kg: null,
      payload_kg: null,
      slots: null,
      backfocus_mm: null,
      notes: null,
      numbers: {},
      detected: true,
      mergeable_into: [] as number[],
      biases: [],
      in_rigs: [],
      from_files: [],
      delete_refused: null,
      rig_for_mount: null,
      frames: 120,
      integration_s: 36000,
      untimed: 2,
      nights: 7,
      objects: [{ key: "m-31", name: "M 31", frames: 120, integration_s: 36000 }],
      counted: true,
    }
    rispondi({
      ...STANOTTE,
      "/api/v1/gear": {
        stato: 200,
        corpo: {
          instruments: [
            { ...pezzo, id: 1, kind: "optics", name: "TS 130 APO", aperture_mm: 130, focal_mm: 910 },
            {
              ...pezzo,
              id: 2,
              kind: "mount",
              name: "EQ6-R",
              no_hours: "no_rig",
              payload_kg: 20,
              frames: null,
              integration_s: null,
              untimed: null,
              nights: null,
              objects: [],
              counted: true,
            },
          ],
          rigs: [
            {
              id: 10,
              name: "Il grande",
              optics_id: 1,
              camera_id: null,
              numbers: NUMERI,
              optics: "TS 130 APO",
              camera: "ASI2600MM",
              focal_mm: 910,
              frames: 120,
              integration_s: 36000,
              untimed: 2,
              nights: 7,
              objects: [{ key: "m-31", name: "M 31", frames: 120, integration_s: 36000 }],
              counted: true,
              scale_arcsec_px: null,
              width_deg: null,
              height_deg: null,
              parts: [{ kind: "focuser", id: 9, name: "EAF", frames: 120 }],
              bar_pct: 100,
              title: "Il grande",
              slots: ["optics", "camera", "reducer", "filter_wheel", "spacer", "mount", "focuser", "guide", "guide_camera", "software"].map(
                (kind) => ({ kind, filled: ["optics", "camera", "focuser"].includes(kind) }),
              ),
              plan_missing: [
                { what: "slots", where: "piece", piece_id: 1, position: null },
                { what: "place", where: "rig", piece_id: null, position: 2 },
                { what: "focus_min", where: "night", piece_id: null, position: null },
              ],
              no_wheel: false,
              wheel_slots: 2,
              places: [
                { position: 1, nina_name: "Ha", nina_was: null, filter_id: 3, confirmed: true },
                { position: 2, nina_name: "Boh", nina_was: "L", filter_id: null, confirmed: false },
              ],
            },
          ],
          filters: [
            {
              id: 3,
              name: "Ha",
              brand: null,
              model: null,
              bands: [{ band: "HA", width_nm: 3 }],
              frames: 60,
              integration_s: 18000,
              untimed: 0,
              nights: 4,
              objects: [{ key: "m-42", name: "M 42", frames: 60, integration_s: 18000 }],
              counted: true,
            },
          ],
          cards: SCHEDE,
          moon_deg: 0.527,
          fields: [],
          moon_width_pct: null,
          brands: [],
        },
      },
      "/api/v1/settings": { stato: 200, corpo: impostazioni(true) },
      "/api/v1/review": { stato: 200, corpo: { to_confirm: 0 } },
      "/api/health": { stato: 200, corpo: SALUTE },
      ...SPINA,
    })
    const { container } = await disegna()
    vai("/attrezzatura")
    await screen.findByRole("region", { name: /^parti$/i })
    // l'indice e il setup aperto, poi una parte da selezionare, poi un gruppo
    expect(await violazioni(container)).toEqual([])
    fireEvent.click(screen.getByRole("button", { name: /^seleziona montatura$/i }))
    expect(await violazioni(container)).toEqual([])
    fireEvent.click(screen.getByRole("button", { name: /telescopi/i }))
    // Anche **i due gesti aperti**: una scheda che si corregge e una che nasce sono campi con le
    // loro etichette, ed e' li' che un modulo senza nomi farebbe danno a chi ascolta. Uno alla
    // volta: aprire *Aggiungi strumento* chiude il dettaglio (tavola v82).
    fireEvent.click((await screen.findAllByRole("button", { name: /^modifica /i }))[0] as HTMLElement)
    expect(await violazioni(container)).toEqual([])
    fireEvent.click(screen.getByRole("button", { name: /^aggiungi strumento$/i }))

    expect(await violazioni(container)).toEqual([])
  })

  it("e la guardia morde davvero quando una violazione c e", async () => {
    // Un bottone senza nome accessibile: chi usa un lettore di schermo sente "bottone" e basta.
    // Se questa prova diventasse verde, vorrebbe dire che axe non sta guardando -- e allora
    // anche il verde della prova qui sopra non varrebbe niente.
    const { container } = render(<button type="button" />)
    expect(await violazioni(container)).not.toEqual([])
  })
})
