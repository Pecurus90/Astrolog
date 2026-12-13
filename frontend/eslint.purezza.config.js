// Run by tools/purezza.py (piano 44.3.2.7): a control outside src/componenti carries the class of
// a standard piece. The pieces come from the sheet, through PUREZZA_BASI: one home, the sheet.

import tseslint from "typescript-eslint"

const BASES = process.env.PUREZZA_BASI || "al-bottone"
const CONTROL = "/^(button|a|select|input|textarea)$/"
const BASE = `/(^| )(${BASES})( |$)/`
const DRESSED = `JSXAttribute[name.name='className'] :matches(Literal[value=${BASE}], TemplateElement[value.raw=${BASE}])`

export default tseslint.config({
  files: ["src/**/*.tsx"],
  ignores: ["src/componenti/**"],
  languageOptions: { parser: tseslint.parser },
  linterOptions: { reportUnusedDisableDirectives: "off" },
  rules: {
    "no-restricted-syntax": [
      "error",
      {
        selector: `JSXOpeningElement[name.name=${CONTROL}]:not(:has(${DRESSED}))`,
        message: "nudi: un controllo senza la classe di un pezzo standard.",
      },
    ],
  },
})
