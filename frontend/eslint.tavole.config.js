// Run by tools/ordine.py (tavole-codice) against tools/ordine_elenco.txt: the code of the desktop
// boards, their <script type="text/x-dc"> and componenti/*.js, under the app's limits.

import html from "eslint-plugin-html"

// A colour written in the code: it lives in the sheet as a token, the code reads var(--...).
const COLOUR = "/#[0-9a-fA-F]{3,8}\\b|\\b(rgba?|hsla?)\\(\\s*[\\d.]/"

export default [
  {
    files: ["handoff/desktop/pagine/**/*.html", "handoff/desktop/pagine/**/*.js"],
    // the generated runtime (support.js) and a minified library are not boards
    ignores: ["handoff/desktop/pagine/**/*.min.js", "handoff/desktop/pagine/**/support.js"],
    plugins: { html },
    settings: { "html/javascript-mime-types": "/^text\\/(x-dc|javascript)$/" },
    languageOptions: { ecmaVersion: "latest", sourceType: "script" },
    linterOptions: { reportUnusedDisableDirectives: "off" },
    // limiti: as the app (eslint.ordine.config.js), the backend's ruff limits
    rules: {
      complexity: ["error", 10],
      "max-params": ["error", 5],
      "max-statements": ["error", 50],
      "max-depth": ["error", 4],
      "no-restricted-syntax": [
        "error",
        {
          selector: `Literal[value=${COLOUR}]`,
          message: "colore: scritto nel codice; va nel foglio come token.",
        },
        {
          selector: `TemplateElement[value.raw=${COLOUR}]`,
          message: "colore: scritto nel codice; va nel foglio come token.",
        },
      ],
    },
  },
]
