import { useEffect, useState } from "react"

/** How a picture is asked, with the page's key: an `<img>` sends no header. */
export type Chiede = (via: AbortSignal) => Promise<{ data?: unknown }>

/** A picture of the API shown from memory, read again when `chiave` changes; `chiave` null: none. */
export function useImmagine(chiave: string | null, chiede: Chiede): string | null {
  const [src, setSrc] = useState<string | null>(null)
  useEffect(() => {
    if (chiave === null) {
      setSrc(null)
      return undefined
    }
    const via = new AbortController()
    let fatto: string | null = null
    let spento = false
    void chiede(via.signal)
      .then(({ data }) => {
        // a reading that lands after the cleanup would leave a blob: nobody revokes
        if (spento || !(data instanceof Blob)) return
        fatto = URL.createObjectURL(data)
        setSrc(fatto)
      })
      .catch(() => undefined)
    return () => {
      spento = true
      via.abort()
      if (fatto) URL.revokeObjectURL(fatto)
    }
    // eslint-disable-next-line react-hooks/exhaustive-deps -- the key says what is asked
  }, [chiave])
  return src
}
