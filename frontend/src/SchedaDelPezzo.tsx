import type { GearList, InstrumentKind } from "./api/tipi"
import type { Chiave } from "./i18n"

/**
 * La **scheda di uno strumento**: i suoi campi e il nome di ogni genere. **Quali campi** chiedere
 * non si decide qui: li manda l'API per genere (`cards`), perche' si scrive anche il primo strumento di
 * un genere che non possiedi. I moduli che li disegnano sono `ModuloDelPezzo` e `NuovoPezzo`.
 */

/** One field a piece's card asks for, as `GET /gear` lists them per kind in reading order. */
export type CampoScheda = GearList["cards"][string][number]

/** Come si chiama **uno** strumento di ogni genere -- al singolare: e' il nome di una cosa sola, non
 *  del gruppo che la pagina Attrezzatura intitola. Un `Record` sul tipo generato: un genere nuovo
 *  nello schema fa fallire la compilazione invece di sparire in silenzio. */
export const GENERE: Record<InstrumentKind, Chiave> = {
  optics: "kind.optics",
  camera: "kind.camera",
  mount: "kind.mount",
  reducer: "kind.reducer",
  filter_wheel: "kind.filter_wheel",
  guide_scope: "kind.guide_scope",
  guide_camera: "kind.guide_camera",
  focuser: "kind.focuser",
  oag: "kind.oag",
  spacer: "kind.spacer",
}
