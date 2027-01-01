/** Il banco della **Ricerca**: un piano con una serie, le proposte, le chiamate che la pagina fa. */
import { fireEvent, screen } from "@testing-library/react"

import type { Minimo, PianoRicerca, Serie, StellaTrovata } from "../src/api/ricerca"
import { type Voce, disegna, scritture } from "./banco"
import { PIANO, rispondiPiano } from "./piano-banco"

export const PAGINA = "/api/v1/research/tonight"
export const CERCA = "GET /api/v1/research/binaries/search"
export const ELENCO = "/api/v1/research/lists/binaries"

export const SERIE: Serie = {
  id: "minimo.3.100",
  kind: "minimo",
  planet: null,
  star_id: 3,
  cycle: 100,
  name: "U Cep",
  minimum: "2026-12-21T22:51:00+01:00",
  error_min: 4.2,
  start: "2026-12-21T21:05:00+01:00",
  end: "2026-12-22T00:35:00+01:00",
  altitude: [
    { at: "2026-12-21T21:05:00+01:00", deg: 58.3 },
    { at: "2026-12-22T00:35:00+01:00", deg: 43.6 },
  ],
  filter: "V",
  exposure_s: 45,
  exposure_from: "frames",
  frames: 256,
  binning: 1,
  filters: [{ name: "V", code: "V", exposure_s: 60 }],
  flip: null,
}

export const MINIMO: Minimo = {
  star_id: 3,
  cycle: 100,
  name: "U Cep",
  minimum: SERIE.minimum,
  kind: "minimo",
  first: "2026-12-21T21:20:00+01:00",
  last: "2026-12-22T00:22:00+01:00",
  planet: null,
  done: null,
  mag_max: 6.8,
  mag_min: 9.4,
  last_year: 2013,
  planned: true,
  clash: null,
}
export const LIBERO: Minimo = { ...MINIMO, star_id: 5, name: "Z Dra", planned: false }
export const COPERTO: Minimo = {
  ...LIBERO,
  star_id: 4,
  name: "RW Tau",
  clash: { name: "U Cep", overlap: true },
}

export const RICERCA: PianoRicerca = {
  ...PIANO,
  gap: null,
  unwritten: [],
  gain: null,
  to_confirm: [],
  blocks: [SERIE],
  proposals: [MINIMO, COPERTO, LIBERO],
  dropped: 0,
  transit_gap: null,
  moving_gap: null,
  moving_blocks: [],
  moving: [],
  moving_dropped: 0,
  visit_gap: null,
  visit_blocks: [],
  visits: [],
  visits_dropped: 0,
  campaign_gap: null,
  campaign_blocks: [],
  campaigns: [],
  campaigns_dropped: 0,
  supernova_gap: null,
  supernova_blocks: [],
  supernovae: [],
  supernovae_dropped: 0,
}

export const LETTO = {
  status: "ok",
  attempted_at: "2026-12-01T10:00:00Z",
  succeeded_at: "2026-12-01T10:00:00Z",
  next_at: null,
  key: "binaries",
  rows: 2591,
  source: "x",
}

export const NESSUNA: StellaTrovata = {
  kind: "minimo",
  name: "TV Cas",
  done: null,
  tonight: null,
  miss: null,
  minimum: null,
  next: null,
  due: null,
  back: null,
}

export async function apri(
  campi: Partial<PianoRicerca> = {},
  porte: Record<string, Voce> = {},
  indirizzo = "/ricerca?tipi=binarie",
) {
  window.history.pushState({}, "", indirizzo)
  rispondiPiano(PIANO, {
    [`POST ${PAGINA}`]: { stato: 200, corpo: { ...RICERCA, ...campi } },
    [ELENCO]: { stato: 200, corpo: LETTO },
    ...porte,
  })
  return disegna()
}

export const chieste = () =>
  scritture()
    .filter((s) => s.url.endsWith(PAGINA))
    .map((s) => s.corpo as Record<string, unknown>)

export function cerca(nome: string) {
  const campo = screen.getByRole("textbox", { name: "Aggiungi oggetto" })
  fireEvent.change(campo, { target: { value: nome } })
  fireEvent.submit(campo)
}
