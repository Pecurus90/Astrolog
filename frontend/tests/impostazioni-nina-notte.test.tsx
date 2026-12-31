// @vitest-environment jsdom
/**
 * Impostazioni › N.I.N.A., la carta *Piano della notte* per setup (passo 44.4.2.2, Marco 21/12:
 * tutto cio' che entra nel piano in un posto solo). Avvio e fine come evento piu' scarto; tempi,
 * flip, flat, Sole dei flat al cielo, temperatura per stagione. Ogni campo scrive la notte intera
 * (il PUT azzera cio' che non riceve) e si rilegge dalla risposta.
 */
import { fireEvent, screen, waitFor, within } from "@testing-library/react"
import { afterEach, describe, expect, it } from "vitest"

import type { components } from "../src/api/schema"
import {
  SALUTE,
  SPINA,
  STANOTTE,
  adesso,
  apriImpostazioni,
  cambia,
  disegna,
  impostazioni,
  pulisci,
  rispondi,
  scritture,
  vai,
} from "./banco"

afterEach(pulisci)

type Notte = components["schemas"]["NightSetupOut"]

// the night as the PUT takes it, nothing written
const SCRITTA: Omit<
  Notte,
  "rig_id" | "auto" | "from_profile" | "guide_at_least" | "measured"
> = {
  start_event: null, start_offset_min: null, end_event: null, end_offset_min: null,
  cool_s: null, unpark_s: null, open_s: null, park_s: null, close_s: null,
  warm_s: null, slew_s: null, focus_s: null, filter_s: null, dither_s: null,
  download_s: null, focus_every_h: null, flip_s: null, panel_s: null, flat_s: null,
  flat_on: null, flip_pause_min: null, flip_after_min: null, flip_max_min: null,
  winter_temp_c: null, spring_temp_c: null, summer_temp_c: null, autumn_temp_c: null,
  sky_flat_sun_deg: null, flat_panel: null,
} // prettier-ignore

// the same as the GET answers it, before any ask of the plugin
const VUOTA: Omit<Notte, "rig_id"> = {
  ...SCRITTA,
  auto: {},
  from_profile: {},
  guide_at_least: false,
  measured: {},
}

const libero = { min: 0, min_in: true, max: null, max_in: true }
const ELENCO: components["schemas"]["NightSetups"] = {
  setups: [
    { id: 1, name: "FRA400", sub_line: "mono · ruota 7 filtri" },
    { id: 2, name: "RedCat", sub_line: "a colori · senza ruota" },
  ],
  limits: {
    start_offset_min: { min: -180, min_in: true, max: 180, max_in: true },
    end_offset_min: { min: -180, min_in: true, max: 180, max_in: true },
    cool_s: libero, slew_s: libero, filter_s: libero, flat_s: libero,
    focus_every_h: { min: 0, min_in: false, max: null, max_in: true },
    winter_temp_c: { min: -50, min_in: true, max: 30, max_in: true },
    sky_flat_sun_deg: { min: -20, min_in: true, max: 0, max_in: false },
  },
  auto: { start_event: "civil", end_event: "civil", sky_flat_sun_deg: -10 },
} // prettier-ignore

async function vaiANotte(notte: Partial<Notte> = {}, percorso?: string) {
  const di = (id: number) => ({ stato: 200, corpo: { ...VUOTA, ...notte, rig_id: id } })
  rispondi({
    ...STANOTTE,
    // le rotte della notte prima: il banco abbina la prima che la contiene
    "/api/v1/settings/setup/night": { stato: 200, corpo: ELENCO },
    "/api/v1/settings/setup/1/night": di(1),
    "/api/v1/settings/setup/2/night": di(2),
    "/api/v1/settings/nina/cameras": { stato: 200, corpo: { cameras: [] } },
    "/api/v1/settings/nina/computers": {
      stato: 200,
      corpo: { needs_key: true, addresses: [], computers: [] },
    },
    "/api/v1/settings": { stato: 200, corpo: impostazioni(true) },
    "/api/v1/review": { stato: 200, corpo: { to_confirm: 0 } },
    "/api/health": { stato: 200, corpo: SALUTE },
    ...SPINA,
  })
  await disegna()
  if (percorso) vai(percorso)
  else {
    await apriImpostazioni()
    fireEvent.click(await screen.findByRole("tab", { name: "N.I.N.A." }))
  }
  return screen.findByRole("region", { name: "Piano della notte" })
}

const messi = () => scritture().filter((s) => s.metodo === "PUT")

describe("Impostazioni › N.I.N.A., Piano della notte", () => {
  it("un tempo scritto manda la notte intera del setup scelto", async () => {
    const carta = await vaiANotte({ slew_s: 120 })
    const campo = await within(carta).findByLabelText("Raffreddamento della camera, in secondi")
    fireEvent.change(campo, { target: { value: "45,5" } })
    fireEvent.blur(campo)
    await waitFor(() => expect(messi()).toHaveLength(1))
    expect(messi()[0]?.url).toContain("/api/v1/settings/setup/1/night")
    expect(messi()[0]?.corpo).toEqual({ ...SCRITTA, slew_s: 120, cool_s: 45.5 })
  })

  it("un secondo campo scritto prima della risposta porta anche il primo", async () => {
    const carta = await vaiANotte()
    const park = await within(carta).findByLabelText("Park, in secondi")
    const fuoco = within(carta).getByLabelText("Autofocus, in secondi")
    // the server holds its answers: a slow network (NAS over Tailscale, phone)
    let lascia = () => {}
    const attesa = new Promise<void>((r) => (lascia = r))
    const scritta = { ...VUOTA, park_s: 300, focus_s: 420, rig_id: 1 }
    cambia({
      "PUT /api/v1/settings/setup/1/night": { stato: 200, corpo: scritta, attesa },
      ...adesso(),
    })
    fireEvent.change(park, { target: { value: "300" } })
    fireEvent.blur(park)
    await waitFor(() => expect(messi()).toHaveLength(1))
    fireEvent.change(fuoco, { target: { value: "420" } })
    fireEvent.blur(fuoco)
    expect((park as HTMLInputElement).value).toBe("300")
    lascia()
    await waitFor(() => expect(messi()).toHaveLength(2))
    expect(messi()[1]?.corpo).toMatchObject({ park_s: 300, focus_s: 420 })
    await waitFor(() => expect((fuoco as HTMLInputElement).value).toBe("420"))
  })

  it("ogni campo si rilegge dalla notte salvata", async () => {
    const carta = await vaiANotte({
      cool_s: 600, flip_pause_min: 4, flat_on: true, flat_s: 120,
      sky_flat_sun_deg: -8, winter_temp_c: -15, start_event: "nautical", start_offset_min: 20,
    }) // prettier-ignore
    const valore = (l: string) => (within(carta).getByLabelText(l) as HTMLInputElement).value
    await waitFor(() => expect(valore("Raffreddamento della camera, in secondi")).toBe("600"))
    expect(valore("Pausa prima del meridiano, in minuti")).toBe("4")
    expect(valore("Flat per filtro, in secondi")).toBe("120")
    expect(valore("Sole per i flat al cielo, in gradi")).toBe("-8")
    expect(valore("Inverno, in °C")).toBe("-15")
    expect(valore("Avvio, scarto in minuti")).toBe("20")
    expect((within(carta).getByLabelText("Avvio") as HTMLSelectElement).value).toBe("nautical")
  })

  it("un evento scelto parte con lo scarto zero; automatico toglie tutti e due", async () => {
    const carta = await vaiANotte()
    const avvio = await within(carta).findByLabelText("Avvio")
    expect(within(avvio).getByRole("option", { selected: true }).textContent).toBe(
      "automatico (fine del civile · Sole −6°)",
    )
    fireEvent.change(avvio, { target: { value: "sunset" } })
    await waitFor(() => expect(messi()).toHaveLength(1))
    expect(messi()[0]?.corpo).toMatchObject({ start_event: "sunset", start_offset_min: 0 })
    fireEvent.change(avvio, { target: { value: "" } })
    await waitFor(() => expect(messi()).toHaveLength(2))
    expect(messi()[1]?.corpo).toMatchObject({ start_event: null, start_offset_min: null })
  })

  it("lo scarto si scrive solo con un evento", async () => {
    const carta = await vaiANotte()
    const scarto = await within(carta).findByLabelText("Fine, scarto in minuti")
    expect((scarto as HTMLInputElement).disabled).toBe(true)
  })

  it("fuori dai limiti del setup dice il limite e non scrive", async () => {
    const carta = await vaiANotte({ flat_on: true })
    const sole = await within(carta).findByLabelText("Sole per i flat al cielo, in gradi")
    fireEvent.change(sole, { target: { value: "3" } })
    fireEvent.blur(sole)
    expect(await within(carta).findByText(/da −20 a meno di 0/)).toBeTruthy()
    expect(messi()).toHaveLength(0)
  })

  it("il pannello flat si scrive a mano coi flat accesi, e detto dal profilo si legge e basta", async () => {
    const carta = await vaiANotte({ flat_on: true })
    const gruppo = await within(carta).findByRole("radiogroup", { name: "Pannello flat" })
    fireEvent.click(within(gruppo).getByRole("radio", { name: "Sì" }))
    await waitFor(() => expect(scritture()[0]?.corpo).toMatchObject({ flat_panel: true }))
    pulisci()

    const letta = await vaiANotte({
      flat_on: true,
      flat_panel: false,
      from_profile: { flat_panel: false },
    })
    const riga = (await within(letta).findByText("Pannello flat")).parentElement
    expect(riga?.textContent).toBe("Pannello flatNodal profilo di N.I.N.A.")
    expect(within(letta).queryByRole("radiogroup", { name: "Pannello flat" })).toBeNull()
  })

  it("Flat a fine notte Si' mostra i flat per filtro e il Sole dei flat al cielo", async () => {
    const carta = await vaiANotte({ flat_on: false })
    const flat = await within(carta).findByRole("radiogroup", { name: "Flat a fine notte" })
    const si = within(flat).getByRole("radio", { name: "Sì" })
    expect(within(carta).queryByLabelText("Flat per filtro, in secondi")).toBeNull()
    const scritta = { ...VUOTA, flat_on: true, rig_id: 1 }
    cambia({ "PUT /api/v1/settings/setup/1/night": { stato: 200, corpo: scritta }, ...adesso() })
    fireEvent.click(si)
    await waitFor(() => expect(messi()[0]?.corpo).toMatchObject({ flat_on: true }))
    const sole = await within(carta).findByLabelText("Sole per i flat al cielo, in gradi")
    expect((sole as HTMLInputElement).placeholder).toBe("−10")
    expect(within(carta).getByText(/^automatico \(−10\) · senza pannello/)).toBeTruthy()
    expect(within(carta).getByText(/numero × \(posa \+ 3 s\)/)).toBeTruthy()
  })

  it("il flip nelle serie di Ricerca: non scritto e' No, Si' si salva", async () => {
    const carta = await vaiANotte({})
    const nome = "Flip al meridiano durante le serie di Ricerca"
    const gruppo = await within(carta).findByRole("radiogroup", { name: nome })
    const voce = (v: string) => within(gruppo).getByRole("radio", { name: v })
    expect([voce("Sì"), voce("No")].map((r) => r.getAttribute("aria-checked"))).toEqual([
      "false",
      "true",
    ])
    fireEvent.click(voce("Sì"))
    await waitFor(() => expect(messi()[0]?.corpo).toMatchObject({ research_flip: true }))
  })

  it("scia e parte del campo per NEO e comete: vuote dicono l'automatico, scritte si salvano", async () => {
    const carta = await vaiANotte({ auto: { streak_px: 4, field_pct: 80 } })
    const scia = await within(carta).findByLabelText("Scia ammessa su un frame, in pixel")
    const campo = within(carta).getByLabelText("Parte del campo che può attraversare, in per cento")
    expect(within(carta).getByText("automatico (4) · dalla scala e dai tuoi frame")).toBeTruthy()
    expect(within(carta).getByText("automatico (80) · del lato corto")).toBeTruthy()
    fireEvent.change(scia, { target: { value: "2" } })
    fireEvent.blur(scia)
    await waitFor(() => expect(messi()[0]?.corpo).toMatchObject({ streak_px: 2 }))
    fireEvent.change(campo, { target: { value: "60" } })
    fireEvent.blur(campo)
    await waitFor(() => expect(messi()[1]?.corpo).toMatchObject({ field_pct: 60 }))
  })

  it("il limite della guida: la perdita, la soglia che ne esce, e l'attesa delle notti", async () => {
    const carta = await vaiANotte({ auto: { guide_loss_pct: 30 } })
    const perdita = await within(carta).findByLabelText(
      "Stelle più larghe, al massimo, in per cento",
    )
    expect(within(carta).getByText("automatico (30) · rispetto alla guida perfetta")).toBeTruthy()
    expect(
      within(carta).getByText("automatico dopo 3 notti col plugin, lette dalla scansione"),
    ).toBeTruthy()
    fireEvent.change(perdita, { target: { value: "20" } })
    fireEvent.blur(perdita)
    await waitFor(() => expect(messi()[0]?.corpo).toMatchObject({ guide_loss_pct: 20 }))
  })

  it("la soglia della guida automatica si legge coi centesimi e si scrive a mano", async () => {
    const carta = await vaiANotte({ auto: { guide_loss_pct: 30, guide_limit_arcsec: 1.02 } })
    const soglia = await within(carta).findByLabelText("RMS che ferma il frame, in secondi d’arco")
    expect(within(carta).getByText("automatico (1,02) · dalle tue ultime notti")).toBeTruthy()
    fireEvent.change(soglia, { target: { value: "1,2" } })
    fireEvent.blur(soglia)
    await waitFor(() => expect(messi()[0]?.corpo).toMatchObject({ guide_limit_arcsec: 1.2 }))
  })

  it("un tempo misurato vale nel campo vuoto e dice da dove viene, notti o prova", async () => {
    const carta = await vaiANotte({
      auto: { slew_s: 84, focus_s: 170, open_s: 40 },
      measured: {
        slew_s: { seconds: 84, nights: 7, propose: false },
        focus_s: { seconds: 170, nights: 0, propose: false },
        open_s: { seconds: 40, nights: 1, propose: false },
      },
    })
    expect(await within(carta).findByText("automatico (84) · dalle tue ultime notti")).toBeTruthy()
    expect(within(carta).getByText("automatico (170) · dalla prova dei tempi")).toBeTruthy()
    expect(within(carta).getByText("automatico (40) · dalle tue ultime notti")).toBeTruthy()
    expect(within(carta).queryByRole("button", { name: /^Usa/ })).toBeNull()
  })

  it("un numero lontano dal misurato lo dice accanto, e solo Usa lo cambia", async () => {
    const carta = await vaiANotte({
      slew_s: 180,
      focus_s: 60,
      filter_s: 8,
      auto: { slew_s: 84, focus_s: 170, filter_s: 7 },
      measured: {
        slew_s: { seconds: 84, nights: 7, propose: true },
        focus_s: { seconds: 170, nights: 0, propose: true },
        filter_s: { seconds: 7, nights: 7, propose: false },
      },
    })
    expect(await within(carta).findByText("le tue ultime notti: 84 s")).toBeTruthy()
    expect(within(carta).getByText("la prova dei tempi: 170 s")).toBeTruthy()
    expect(within(carta).getByText("vuoto: automatico (7)")).toBeTruthy()
    expect(within(carta).getAllByRole("button", { name: /^Usa/ })).toHaveLength(2)
    expect(messi()).toHaveLength(0)
    fireEvent.click(
      within(carta).getByRole("button", { name: "Usa 84 s per Puntamento e centratura" }),
    )
    await waitFor(() => expect(messi()).toHaveLength(1))
    expect(messi()[0]?.corpo).toEqual({ ...SCRITTA, slew_s: 84, focus_s: 60, filter_s: 8 })
  })

  it("la soglia al suo minimo lo dice: la perdita chiesta la vorrebbe piu' bassa", async () => {
    const carta = await vaiANotte({
      guide_loss_pct: 20,
      guide_at_least: true,
      auto: { guide_loss_pct: 30, guide_limit_arcsec: 0.9 },
    })
    expect(
      await within(carta).findByText(
        "automatico (0,9) · il minimo: 1,5 volte la tua guida di sempre, mai sotto 0,8",
      ),
    ).toBeTruthy()
  })

  it("un campo vuotato manda null", async () => {
    const carta = await vaiANotte({ slew_s: 120 })
    const campo = await within(carta).findByLabelText("Puntamento e centratura, in secondi")
    await waitFor(() => expect((campo as HTMLInputElement).value).toBe("120"))
    fireEvent.change(campo, { target: { value: "" } })
    fireEvent.blur(campo)
    await waitFor(() => expect(messi()[0]?.corpo).toMatchObject({ slew_s: null }))
  })

  it("il flip del profilo si legge e non si scrive; gli altri sono automatici", async () => {
    const carta = await vaiANotte({
      focus_s: 180, flip_pause_min: 9,
      from_profile: { flip_pause_min: 5, flip_after_min: 6 },
      auto: { focus_s: 90, slew_s: 60, download_s: 2.1, winter_temp_c: -10 },
    }) // prettier-ignore
    const campo = (l: string) => within(carta).getByLabelText(l) as HTMLInputElement
    expect(await within(carta).findByText("5 min")).toBeTruthy()
    expect(within(carta).queryByLabelText("Pausa prima del meridiano, in minuti")).toBeNull()
    expect(campo("Minuti massimi dopo il meridiano, in minuti")).toBeTruthy()
    expect(campo("Puntamento e centratura, in secondi").placeholder).toBe("60")
    expect(
      within(carta).getByText("automatico (60) · dal profilo di N.I.N.A., solo i frame"),
    ).toBeTruthy()
    expect(within(carta).getByText("automatico (2,1) · dai frame annunciati")).toBeTruthy()
    expect(campo("Inverno, in °C").placeholder).toBe("−10")
    expect(campo("Autofocus, in secondi").value).toBe("180")
    expect(within(carta).getByText("vuoto: automatico (90)")).toBeTruthy()
    expect(within(carta).queryByText(/Nessun tempo scritto/)).toBeNull()
    fireEvent.change(campo("Autofocus, in secondi"), { target: { value: "" } })
    fireEvent.blur(campo("Autofocus, in secondi"))
    await waitFor(() => expect(messi()).toHaveLength(1))
    // the PUT carries the written night alone: neither the profile's flip nor the automatics
    expect(messi()[0]?.corpo).toEqual({ ...SCRITTA, flip_pause_min: 9 })
  })

  it("il setup viene dall'indirizzo, e la scelta lo cambia", async () => {
    const carta = await vaiANotte({}, "/impostazioni/nina?setup=2")
    const scelta = await within(carta).findByRole("radiogroup", { name: "Setup" })
    expect(within(scelta).getByRole("radio", { name: "RedCat" }).getAttribute("aria-checked")).toBe(
      "true",
    )
    const campo = await within(carta).findByLabelText("Autofocus, in secondi")
    fireEvent.change(campo, { target: { value: "3" } })
    fireEvent.blur(campo)
    await waitFor(() => expect(messi()[0]?.url).toContain("/api/v1/settings/setup/2/night"))
  })
})
