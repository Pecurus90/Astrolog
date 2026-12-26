/** Gives the user a file made here, with its name. */
export function scarica(nome: string, contenuto: Blob): void {
  const link = document.createElement("a")
  link.href = URL.createObjectURL(contenuto)
  link.download = nome
  link.click()
  URL.revokeObjectURL(link.href)
}
