/**
 * Il vetro nel build: lightningcss (minificatore CSS di Vite 8) fonde `backdrop-filter` e
 * `-webkit-backdrop-filter` della stessa regola e tiene l'ultimo, il prefissato, che Chrome
 * ignora. Si toglie il prefissato dove c'e' anche l'altro: lightningcss lo rimette per Safari.
 */

const DOPPIONE = /-webkit-backdrop-filter\s*:[^;}]*;?/g

/** The sheet without `-webkit-backdrop-filter` in rules that also write `backdrop-filter`. */
export function senzaDoppioneWebkit(css: string): string {
  return css.replace(/\{[^{}]*\}/g, (regola) =>
    /(?<![-\w])backdrop-filter\s*:/.test(regola) ? regola.replace(DOPPIONE, "") : regola,
  )
}

/** Vite plugin: the fix above on every stylesheet, before the build's own CSS steps. */
export function vetroNelBuild() {
  return {
    name: "astrolog-vetro-nel-build",
    apply: "build" as const,
    enforce: "pre" as const,
    transform(codice: string, id: string) {
      return id.endsWith(".css") ? { code: senzaDoppioneWebkit(codice), map: null } : null
    },
  }
}
