import { useState } from "react"

import { Eventi, type RigaEvento } from "./componenti/Eventi"
import type { Formato } from "./componenti/Tema"
import { numero, t } from "./i18n"
import type { Sguardo } from "./Meteo"
import type { Notte } from "./MeteoDati"
import { oraDellEvento, type Punto, rigaDellEvento } from "./MeteoEventiDati"
import { RaccontoTelefono } from "./MeteoEventiTelefono"

// [T] Meteo v139 `pesa.ev`: a verdict is the Sign, Sun and Moon a full dot, the rest a ring
const SEGNO_DEL_PUNTO: Record<Punto, Pick<RigaEvento, "tipo" | "esito" | "colore">> = {
  go: { tipo: "esito", esito: "ok" },
  marginal: { tipo: "esito", esito: "inc" },
  nogo: { tipo: "esito", esito: "no" },
  ignoto: { tipo: "esito", esito: "ignoto" },
  sole: { tipo: "punto", colore: "var(--sole)" },
  luna: { tipo: "punto", colore: "var(--luna-linea)" },
  anello: { tipo: "anello" },
}

/** The night's story under the other factors (board v139 `pesa.ev`): every event on the desktop;
 *  on the phone the moments that matter (`RaccontoTelefono`). A tap moves the chart. */
export function RaccontoDellaNotte({
  notte: n,
  formato,
  sguardo: g,
}: {
  notte: Notte
  formato: Formato
  sguardo: Sguardo
}) {
  // the touched event, not its hour: three events at 22:00 light one row (board `hover === e.at`)
  const [toccato, setToccato] = useState<string | null>(null)
  if (formato === "telefono") return <RaccontoTelefono notte={n} sguardo={g} />
  const righe = n.events.map((e): RigaEvento => {
    const r = rigaDellEvento(e)
    const i = oraDellEvento(n, e.at)
    return {
      chiave: r.chiave,
      ora: r.ora,
      nome: r.nome,
      sotto: r.sotto,
      ...SEGNO_DEL_PUNTO[r.punto],
      forte: r.esito,
      su: toccato === r.chiave && g.ora === i,
      aria: r.aria,
      onPremi: () => {
        setToccato(r.chiave)
        g.scegliOra(i)
      },
    }
  })
  // [T] Meteo.dc.html 59
  return (
    <div className="al-meteo__eventi al-separato">
      <Eventi titolo={t("meteo.events.lab", { n: numero(righe.length) })} righe={righe} scorre />
    </div>
  )
}
