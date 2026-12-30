import { useFormato } from "./componenti/formato"
import { type Chiave, minuscola, t } from "./i18n"

/** One credit: a name with its site, who makes it, what the app uses it for. */
type Credito = { nome: string; chi: string; uso: Chiave; href: string }

/** Only what the app uses today: a source not read yet has no row (the board lists some to come).
 *  Names and wordings as each source asks them, not translated. */
const GRUPPI: readonly { titolo: Chiave; voci: readonly Credito[] }[] = [
  {
    titolo: "settings.credits.sky",
    voci: [
      {
        nome: "OpenNGC",
        chi: "Mattia Verga \u{00b7} CC BY-SA 4.0",
        uso: "credits.openngc",
        href: "https://github.com/mattiaverga/OpenNGC",
      },
      {
        nome: "VizieR",
        chi: "CDS, Strasbourg",
        uso: "credits.vizier",
        href: "https://vizier.cds.unistra.fr/",
      },
      {
        nome: "New planetary nebulae",
        chi: "Le D\u{00fb} et al. 2022, A&A 666, A152 \u{00b7} CC BY 4.0",
        uso: "credits.discoveries",
        href: "https://doi.org/10.1051/0004-6361/202243393",
      },
      {
        nome: "New supernova remnants",
        chi: "Fesen et al. 2024, ApJS 272, 36; Drechsler et al. 2023, RNAAS 7, 1 \u{00b7} CC BY 4.0",
        uso: "credits.discoveries",
        href: "https://doi.org/10.3847/1538-4365/ad410a",
      },
      {
        nome: "Mandel-Wilson Catalogue of Unexplored Nebulae",
        chi: "Steve Mandel, Michael Wilson",
        uso: "credits.discoveries",
        href: "https://web.archive.org/web/20051219085330/http://www.galaxyimages.com:80/MWCatalogue.html",
      },
      {
        nome: "Open cluster census",
        chi: "Hunt & Reffert 2024, A&A 686, A42 \u{00b7} CC BY 4.0",
        uso: "credits.clusters",
        href: "https://doi.org/10.1051/0004-6361/202348662",
      },
      {
        nome: "Galactic supernova remnants",
        chi: "D. A. Green 2024, Cavendish Laboratory, Cambridge",
        uso: "credits.remnants",
        href: "https://www.mrao.cam.ac.uk/surveys/snrs/",
      },
      {
        nome: "Stellarium",
        chi: "Stellarium developers \u{00b7} GPL-2.0-or-later",
        uso: "credits.stellarium",
        href: "https://stellarium.org/",
      },
      {
        nome: "HYG Database",
        chi: "David Nash \u{00b7} CC BY-SA 4.0",
        uso: "credits.hyg",
        href: "https://codeberg.org/astronexus/hyg",
      },
      {
        nome: "Constellation figures",
        chi: "Stellarium's team; Sky & Telescope for the IAU \u{00b7} CC BY-SA 4.0",
        uso: "credits.figures",
        href: "https://github.com/Stellarium/stellarium/tree/v26.3/skycultures/modern_iau",
      },
      {
        nome: "Deep Star Maps 2020",
        chi: "NASA/Goddard Space Flight Center Scientific Visualization Studio. Gaia DR2: ESA/Gaia/DPAC.",
        uso: "credits.milkyWay",
        href: "https://svs.gsfc.nasa.gov/4851",
      },
      {
        nome: "Sesame, SIMBAD",
        chi: "This research has made use of the SIMBAD database, operated at CDS, Strasbourg, France.",
        uso: "credits.sesame",
        href: "https://simbad.cds.unistra.fr/",
      },
      {
        nome: "DE421",
        chi: "Jet Propulsion Laboratory, NASA",
        uso: "credits.de421",
        href: "https://ssd.jpl.nasa.gov/planets/eph_export.html",
      },
      {
        nome: "Gaia DR3",
        chi: "ESA/Gaia/DPAC \u{00b7} Clementini et al. 2023",
        uso: "credits.gaia",
        href: "https://www.cosmos.esa.int/gaia",
      },
      {
        nome: "Digitized Sky Survey",
        chi: "STScI/NASA, colored & healpixed by CDS \u{00b7} ODbL 1.0",
        uso: "credits.maps",
        href: "https://alasky.cds.unistra.fr/DSS/DSSColor/",
      },
      {
        nome: "Pan-STARRS DR1",
        chi: "PS1 Science Consortium \u{00b7} ODbL 1.0",
        uso: "credits.maps",
        href: "https://alasky.cds.unistra.fr/Pan-STARRS/DR1/color-i-r-g/",
      },
      {
        nome: "Northern Sky Narrowband Survey",
        chi: "Stefan Ziegenbalg \u{00b7} CC BY-NC-SA 4.0",
        uso: "credits.mapsNarrow",
        href: "http://www.simg.de/nebulae3/dr0_2",
      },
      {
        nome: "SHASSA",
        chi: "By courtesy of Swarthmore College Incorporated \u{00b7} ODbL 1.0",
        uso: "credits.mapsNarrow",
        href: "http://amundsen.astro.swarthmore.edu/SHASSA/",
      },
      {
        nome: "WISE 12 \u{00b5}m (WSSA)",
        chi: "Meisner & Finkbeiner, 2014, ApJ 781, 5 \u{00b7} ODbL 1.0",
        uso: "credits.maps",
        href: "https://alasky.cds.unistra.fr/WSSA/",
      },
    ],
  },
  {
    titolo: "settings.credits.data",
    voci: [
      {
        nome: "OpenStreetMap",
        chi: "\u{00a9} OpenStreetMap contributors \u{00b7} ODbL 1.0",
        uso: "credits.streets",
        href: "https://www.openstreetmap.org/copyright",
      },
      {
        nome: "CelesTrak",
        chi: "T.S. Kelso",
        uso: "credits.satellites",
        href: "https://celestrak.org/",
      },
      {
        nome: "Cloudflare Time Services",
        chi: "Cloudflare, Inc. \u{00b7} Website and Online Services Terms of Use",
        uso: "credits.clock",
        href: "https://developers.cloudflare.com/time-services/tos/",
      },
      {
        nome: "NIST Internet Time Service",
        chi: "National Institute of Standards and Technology, U.S. Department of Commerce",
        uso: "credits.clockSpare",
        href: "https://tf.nist.gov/tf-cgi/servers.cgi",
      },
      {
        nome: "Up-to-date linear elements of close binaries",
        chi: "J. M. Kreiner, 2004, Acta Astronomica 54, 207",
        uso: "credits.cracow",
        href: "https://www.as.up.krakow.pl/ephem/",
      },
      {
        nome: "General Catalogue of Variable Stars",
        chi: "N. N. Samus et al. \u{00b7} VizieR B/gcvs",
        uso: "credits.gcvs",
        href: "https://cdsarc.cds.unistra.fr/viz-bin/cat/B/gcvs",
      },
      {
        nome: "ExoClock",
        chi: "Kokori et al. 2025",
        uso: "credits.exoclock",
        href: "https://www.exoclock.space/",
      },
      {
        nome: "NASA Exoplanet Archive",
        chi: "This research has made use of the NASA Exoplanet Archive, which is operated by the California Institute of Technology, under contract with the National Aeronautics and Space Administration under the Exoplanet Exploration Program.",
        uso: "credits.nasa",
        href: "https://exoplanetarchive.ipac.caltech.edu/",
      },
      {
        nome: "AAVSO",
        chi: "American Association of Variable Star Observers \u{00b7} VSX, Watson et al. 2006 \u{00b7} VizieR B/vsx \u{00b7} Target Tool",
        uso: "credits.vsx",
        href: "https://www.aavso.org/",
      },
      {
        nome: "Bright Supernova",
        chi: "David Bishop \u{00b7} rochesterastronomy.org",
        uso: "credits.supernovae",
        href: "https://www.rochesterastronomy.org/supernova.html",
      },
      {
        nome: "Minor Planet Center",
        chi: "International Astronomical Union",
        uso: "credits.mpc",
        href: "https://www.minorplanetcenter.net/",
      },
      {
        nome: "Space Weather Prediction Center",
        chi: "NOAA, National Weather Service \u{00b7} public domain",
        uso: "credits.swpc",
        href: "https://www.swpc.noaa.gov/",
      },
      {
        nome: "Helioviewer",
        chi: "Courtesy of NASA/SDO and the AIA, EVE, and HMI science teams \u{00b7} GONG, NISP/NSO/AURA/NSF, NOAA",
        uso: "credits.helioviewer",
        href: "https://helioviewer.org/",
      },
      {
        nome: "Open-Meteo",
        chi: "Weather data by Open-Meteo.com \u{00b7} CC BY 4.0",
        uso: "credits.openmeteo",
        href: "https://open-meteo.com/",
      },
      {
        nome: "meteoblue",
        chi: "meteoblue AG",
        uso: "credits.meteoblue",
        href: "https://www.meteoblue.com/",
      },
      {
        nome: "Copernicus Atmosphere Monitoring Service",
        chi: "Generated using Copernicus Atmosphere Monitoring Service information. Neither the European Commission nor ECMWF is responsible for any use that may be made of the Copernicus information or data it contains.",
        uso: "credits.cams",
        href: "https://atmosphere.copernicus.eu/",
      },
      {
        nome: "lightpollutionmap.info",
        chi: "Jurij Stare",
        uso: "sites.sky.card",
        href: "https://www.lightpollutionmap.info/",
      },
      {
        nome: "OpenStreetMap, Nominatim",
        chi: "\u{00a9} OpenStreetMap contributors \u{00b7} ODbL",
        uso: "credits.osm",
        href: "https://www.openstreetmap.org/copyright",
      },
    ],
  },
  {
    titolo: "settings.credits.programs",
    voci: [
      {
        nome: "ASTAP",
        chi: "Han Kleijn, hnsky.org",
        uso: "credits.astap",
        href: "https://www.hnsky.org/astap.htm",
      },
      {
        nome: "Skyfield",
        chi: "Brandon Rhodes \u{00b7} MIT",
        uso: "credits.skyfield",
        href: "https://rhodesmill.org/skyfield/",
      },
      {
        nome: "Aladin Lite",
        chi: "CDS, Unistra/CNRS \u{00b7} LGPL-3.0-or-later",
        uso: "credits.aladin",
        href: "https://github.com/cds-astro/aladin-lite",
      },
      {
        nome: "three.js",
        chi: "three.js authors \u{00b7} MIT",
        uso: "credits.three",
        href: "https://threejs.org/",
      },
    ],
  },
]

/** **Crediti** (tavola `SezioneCrediti`, 24/12): who makes the data and programs the app uses. */
export function Crediti() {
  const formato = useFormato()
  return (
    <div className="al-imp__tutta">
      <div className="al-crediti" data-formato={formato}>
        <p className="al-testo al-testo--testo al-testo--tenue">{t("settings.credits.intro")}</p>
        {GRUPPI.map((g) => (
          <section
            key={g.titolo}
            className="al-pannello al-crediti__gruppo"
            aria-label={t(g.titolo)}
          >
            <h2 className="al-pannello__titolo">{t(g.titolo)}</h2>
            {g.voci.map((v) => (
              <div
                key={v.nome}
                className="al-crediti__voce al-separato al-separato--riga al-testo al-testo--testo"
              >
                <span className="al-testo al-testo--forte">
                  <a href={v.href} target="_blank" rel="noopener">{`${v.nome} \u{2197}`}</a>
                </span>
                <span className="al-tinta--tenue">{v.chi}</span>
                <span className="al-tinta--testo">{minuscola(t(v.uso))}</span>
              </div>
            ))}
          </section>
        ))}
      </div>
    </div>
  )
}
