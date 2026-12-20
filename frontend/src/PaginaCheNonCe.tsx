import { Avviso } from "./componenti/Avviso"
import { useFormato } from "./componenti/formato"
import { Pagina } from "./componenti/Pagina"
import { t } from "./i18n"

/** La pagina di un indirizzo che non esiste -- scritto a mano, o tenuto nei preferiti da una pagina
 *  che non c'e' piu': dice cos'e' successo e riporta alla Dashboard, invece di un vuoto senza uscita. */
export function PaginaCheNonCe() {
  const formato = useFormato()
  return (
    <Pagina formato={formato}>
      <Avviso
        tipo="pagina"
        formato={formato}
        segno="?"
        titolo={t("notFound.title")}
        testo={t("notFound.why")}
        azione={t("notFound.home")}
        a="/"
      />
    </Pagina>
  )
}
