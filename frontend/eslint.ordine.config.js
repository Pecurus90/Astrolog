// One rule only, run by tools/ordine.py against tools/ordine_elenco.txt (the list only shrinks).
// A style= whose values are all fixed belongs to a class of the sheet, not to the element.

import tseslint from "typescript-eslint"

const FIXED =
  "Literal, UnaryExpression[argument.type='Literal'], TemplateLiteral[expressions.length=0]"

export default tseslint.config({
  files: ["src/**/*.tsx"],
  languageOptions: { parser: tseslint.parser },
  linterOptions: { reportUnusedDisableDirectives: "off" },
  rules: {
    "no-restricted-syntax": [
      "error",
      {
        selector:
          "JSXAttribute[name.name='style'] > JSXExpressionContainer > " +
          `ObjectExpression:not(:has(SpreadElement)):not(:has(Property > :not(${FIXED}).value))`,
        message: "style= con soli valori fissi: una classe del foglio.",
      },
    ],
  },
})
