/**
 * Cio' che ogni elenco impaginato dell'app ripete: **dove comincia la pagina dopo**.
 *
 * Nasce quando il secondo elenco arriva (l'Archivio e le Notti): le cinque righe di
 * `getNextPageParam` erano identiche byte per byte.
 *
 * Vincolo non ovvio: **il totale lo dichiara il backend**, e la pagina dopo comincia dove
 * l'ultima e' finita. Contare le righe gia' viste sul client darebbe un numero diverso appena una
 * riga nasce o muore fra due chiamate.
 */

/** La forma che una pagina qualunque ha: cio' che serve per sapere se ce n'e' un'altra. */
type Pagina = { items: unknown[]; total: number; offset: number }

/** L'inizio della pagina dopo, o `undefined` quando si e' arrivati in fondo. */
export function paginaDopo(ultima: Pagina): number | undefined {
  const dopo = ultima.offset + ultima.items.length
  return dopo < ultima.total ? dopo : undefined
}
