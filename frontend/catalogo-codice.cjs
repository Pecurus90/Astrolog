// Top-level functions, components and constants of the given files, for tools/catalogo_codice.py.
// Prints one JSON array: {file, name, kind, start, end}, 1-based lines; the comments Python reads.
const fs = require("fs")
const ts = require("typescript")

function isFunctionLike(node) {
  if (!node) return false
  if (ts.isArrowFunction(node) || ts.isFunctionExpression(node)) return true
  // memo(...), forwardRef(...): a component wrapped in a call
  return ts.isCallExpression(node) && node.arguments.some(isFunctionLike)
}

function hasJsx(node) {
  if (ts.isJsxElement(node) || ts.isJsxSelfClosingElement(node) || ts.isJsxFragment(node))
    return true
  return ts.forEachChild(node, hasJsx) || false
}

// A component: capitalised and drawing JSX; a capitalised helper returning a number is a function.
function kindOf(node, name, isFunction) {
  if (!isFunction) return "constant"
  return /^[A-Z]/.test(name) && hasJsx(node) ? "component" : "function"
}

function declarations(file) {
  const text = fs.readFileSync(file, "utf8")
  const source = ts.createSourceFile(file, text, ts.ScriptTarget.Latest, true)
  const lineOf = (pos) => source.getLineAndCharacterOfPosition(pos).line + 1
  // the parser's own end-of-line comment: a // inside a string is not one
  const trailingOf = (node) =>
    (ts.getTrailingCommentRanges(text, node.getEnd()) || [])
      .map((r) => text.slice(r.pos, r.end).replace(/^\/\/|^\/\*|\*\/$/g, ""))
      .join(" ")
      .trim()
  const found = []
  const push = (node, name, isFunction) =>
    found.push({
      file,
      name,
      kind: kindOf(node, name, isFunction),
      start: lineOf(node.getStart(source)),
      end: lineOf(node.getEnd()),
      trailing: trailingOf(node),
    })
  for (const statement of source.statements) {
    if (ts.isFunctionDeclaration(statement) && statement.body) {
      push(statement, statement.name ? statement.name.text : "default", true)
    } else if (ts.isVariableStatement(statement)) {
      for (const declaration of statement.declarationList.declarations) {
        if (!ts.isIdentifier(declaration.name)) continue
        push(statement, declaration.name.text, isFunctionLike(declaration.initializer))
      }
    }
  }
  return found
}

process.stdout.write(JSON.stringify(process.argv.slice(2).flatMap(declarations)))
