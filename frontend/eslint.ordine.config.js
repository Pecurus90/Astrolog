// Run by tools/ordine.py against tools/ordine_elenco.txt (the list only shrinks): what is there
// today is listed, anything new is red. Three tools in one run, told apart by rule and message.

import tseslint from "typescript-eslint"

const STYLE = "JSXAttribute[name.name='style'] > JSXExpressionContainer"
// A key that is not a quoted CSS custom property (`"--peso"`).
const NOT_VAR =
  ":matches(:has(> SpreadElement), :has(> Property[key.type!='Literal']), " +
  ":has(> Property[key.type='Literal'][key.value!=/^--/]))"
// Words a user reads: three or more, letters only (an SVG path or a CSS value has digits) [T].
const PROSE = "/^[A-Za-zÀ-ÿ][A-Za-zÀ-ÿ',]*( [A-Za-zÀ-ÿ',.:?!()]+){2,}$/"
// A literal compared is a value of the code (a state), not a text shown.
const SHOWN = ":not(BinaryExpression > Literal, SwitchCase > Literal)"
// A template with nothing to fill in is a literal too.
const TEMPLATE = `TemplateLiteral[expressions.length=0] > TemplateElement[value.raw=${PROSE}]`
const SORTING = "/^(reduce|reduceRight|sort|toSorted)$/"

export default tseslint.config(
  {
    files: ["src/**/*.{ts,tsx}"],
    ignores: ["src/api/schema.d.ts"],
    languageOptions: { parser: tseslint.parser },
    linterOptions: { reportUnusedDisableDirectives: "off" },
    // limiti: the backend's ruff limits. Complexity 10 [C McCabe 1976, IEEE TSE SE-2(4) p. 314];
    // params 5 and statements 50 [C pylint max-args, max-statements: ruff's PLR0913, PLR0915];
    // depth 4 [C ESLint max-depth default].
    rules: {
      complexity: ["error", 10],
      "max-params": ["error", 5],
      "max-statements": ["error", 50],
      "max-depth": ["error", 4],
    },
  },
  {
    files: ["src/**/*.tsx"],
    rules: {
      "no-restricted-syntax": [
        "error",
        // stile: style= only sets CSS custom properties; every other style is a class of the sheet
        {
          selector: `${STYLE} > :not(ObjectExpression, TSAsExpression, JSXEmptyExpression)`,
          message: "stile: style= con un valore che non e' un oggetto di sole --proprieta'.",
        },
        {
          selector: `${STYLE} > TSAsExpression[expression.type!='ObjectExpression']`,
          message: "stile: style= con un valore che non e' un oggetto di sole --proprieta'.",
        },
        {
          selector: `${STYLE} > ObjectExpression${NOT_VAR}, ${STYLE} > TSAsExpression > ObjectExpression${NOT_VAR}`,
          message: "stile: style= solo con --proprieta'; il resto e' una classe del foglio.",
        },
        // conti: a component formats; sums, orders, extremes and means are computed elsewhere
        {
          selector: `CallExpression[callee.property.name=${SORTING}]`,
          message: "conti: un conto nel componente; lo fa il backend o un file *Dati.ts.",
        },
        {
          selector: "CallExpression[callee.object.name='Math'][callee.property.name=/^(max|min)$/]",
          message: "conti: un conto nel componente; lo fa il backend o un file *Dati.ts.",
        },
        {
          selector: "BinaryExpression[operator='/'][right.property.name='length']",
          message: "conti: una media nel componente; la fa il backend o un file *Dati.ts.",
        },
        // testi: JSXText and read attributes are red in eslint.config.js; here a literal
        // in braces, or picked by a condition, that reads as words
        {
          selector: `JSXExpressionContainer :matches(Literal[value=${PROSE}]${SHOWN}, ${TEMPLATE})`,
          message: "testi: un testo per l'utente fuori da t().",
        },
      ],
    },
  },
  {
    // testi: a sentence in plain code, outside the translations and the generated types
    files: ["src/**/*.ts"],
    ignores: ["src/api/schema.d.ts", "src/i18n/**"],
    rules: {
      "no-restricted-syntax": [
        "error",
        {
          selector: `:matches(Literal[value=${PROSE}]${SHOWN}, ${TEMPLATE})`,
          message: "testi: un testo per l'utente fuori da t().",
        },
      ],
    },
  },
)
