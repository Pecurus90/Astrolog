// A mark that could begin a formula, whatever a spreadsheet splits at: any that does not follow a
// letter or a figure. A file may come from anybody.
const FORMULA = /(?<![\p{L}\p{N}] *)[=+\-@]/gu

// A field of CSV: words with no formula in them, quoted when they hold a mark. [C RFC 4180]
const campo = (v: string | number | null) => {
  const s = typeof v === "string" ? v.replace(FORMULA, "'$&") : String(v ?? "")
  return /[",;\t\r\n]/.test(s) ? `"${s.replace(/"/g, '""')}"` : s
}

/** A table as CSV, its heading first: dates and numbers bare, for another program to read. */
export function csv(testa: readonly string[], righe: readonly (string | number | null)[][]): Blob {
  const linee = [testa, ...righe].map((r) => r.map(campo).join(","))
  // the mark at the start tells a spreadsheet the letters are UTF-8
  return new Blob(["\ufeff", [...linee, ""].join("\r\n")], { type: "text/csv;charset=utf-8" })
}
