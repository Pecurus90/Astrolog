import { Avviso } from "./componenti/Avviso"
import { useFormato } from "./componenti/formato"
import { Pagina } from "./componenti/Pagina"
import { type Chiave, t } from "./i18n"

/** La pagina di una voce che c'e' nel telaio e non ancora nell'app (Marco, 7/10/2026): la voce
 *  resta al suo posto, e chi la apre legge che la pagina arriva, invece di un vuoto muto. */
export function ComingSoon({ pagina }: { pagina: Chiave }) {
  const formato = useFormato()
  return (
    <Pagina formato={formato}>
      <Avviso
        tipo="pagina"
        formato={formato}
        segno="?"
        titolo={t("soon.title", { pagina: t(pagina) })}
        testo={t("soon.why")}
      />
    </Pagina>
  )
}
