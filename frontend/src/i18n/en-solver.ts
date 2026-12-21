/** I testi del **riconoscitore**: cosa cambia senza, dove si prende, e dove dirgli che sta.
 *
 * File suo perche' li usano in due -- il primo avvio, che li mostra **solo** a chi ASTAP non ce
 * l'ha, e la sezione *Il riconoscitore* delle Impostazioni, dove si guarda e si corregge sempre.
 * Erano sotto `wizard.solver.*`, che fuori dal primo avvio sarebbe stato un nome che mente.
 */
export const enSolver = {
  "solver.withoutTitle": "Without ASTAP",
  "solver.without": "Files are catalogued and hours are counted, but imaged objects are not identified.",
  "solver.whereGroup": "Download",
  "solver.haveItGroup": "Already installed",
  "solver.noDownload": "The app does not download or install ASTAP.",
  "solver.placeholder": "C:\\Program Files\\astap\\astap_cli.exe",
  "solver.foundTitle": "ASTAP found",
  "solver.download": "Download ASTAP from the author's site",
  "solver.label": "ASTAP path",
  "solver.use": "Check path",
  "solver.found": "Imaged objects will be identified.",
  "solver.foundNoDatabase":
    "Star catalogue missing: without it, objects are not identified.",
  "solver.databaseTitle": "Star catalogue missing",
  "solver.databaseWhy":
    "ASTAP requires a star catalogue, which is downloaded separately. Without a catalogue, objects are not identified.",
  "solver.databaseGet": "Download the star catalogue",
}
