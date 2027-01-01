import type { Chiave } from "./i18n"

/**
 * Le sezioni di *Da confermare*, nell'ordine della pagina: come si chiamano e a che ancora
 * rispondono. Le leggono l'indice e la sezione stessa, cosi' il nome e l'ancora hanno una casa.
 */
export const SEZIONI = {
  // la prima: dopo la prima scansione si chiede una volta (DECISIONI 286, tavola `finiti`)
  projects: { ancora: "finiti", titolo: "review.projects" },
  lookalikes: { ancora: "strumenti-duplicati", titolo: "review.lookalikes" },
  filters: { ancora: "filtri", titolo: "ui.word.filters" },
  gear: { ancora: "attrezzatura-da-completare", titolo: "review.gear" },
  objects: { ancora: "oggetti", titolo: "ui.word.objects" },
  typeless: { ancora: "frame-senza-tipo", titolo: "review.typeless" },
  unclear: { ancora: "frame-senza-sito", titolo: "review.unclear" },
  undated: { ancora: "frame-senza-data", titolo: "review.undated" },
  gone: { ancora: "frame-senza-file", titolo: "review.gone" },
  mosaics: { ancora: "mosaici-proposti", titolo: "review.mosaics" },
} as const satisfies Record<string, { ancora: string; titolo: Chiave }>

// A Da confermare section by its API name: projects, lookalikes, filters, ..., mosaics.
export type QualeSezione = keyof typeof SEZIONI
