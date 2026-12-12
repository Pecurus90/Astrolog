// Top-level functions, components, constants, types and classes with their methods, for
// tools/catalogo_codice.py. One JSON array: {file, name, kind, start, end, fields}, 1-based lines.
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

const nameOf = (member) =>
  member.name && (ts.isIdentifier(member.name) || ts.isStringLiteral(member.name))
    ? member.name.text
    : null

// Own fields of a type: members of an object, strings of a union of literals; aliases have none.
function typeFields(node) {
  if (ts.isParenthesizedTypeNode(node)) return typeFields(node.type)
  if (ts.isTypeLiteralNode(node)) return node.members.map(nameOf).filter(Boolean)
  if (ts.isLiteralTypeNode(node) && ts.isStringLiteral(node.literal)) return [node.literal.text]
  if (ts.isUnionTypeNode(node) || ts.isIntersectionTypeNode(node))
    return node.types.flatMap(typeFields)
  return []
}

function fieldsOf(statement) {
  if (ts.isInterfaceDeclaration(statement)) return statement.members.map(nameOf).filter(Boolean)
  if (ts.isTypeAliasDeclaration(statement)) return typeFields(statement.type)
  if (ts.isEnumDeclaration(statement)) return statement.members.map(nameOf).filter(Boolean)
  return statement.members.filter(ts.isPropertyDeclaration).map(nameOf).filter(Boolean)
}

const isMethod = (member) =>
  ts.isMethodDeclaration(member) ||
  ts.isConstructorDeclaration(member) ||
  ts.isGetAccessorDeclaration(member) ||
  ts.isSetAccessorDeclaration(member)

const isType = (statement) =>
  ts.isInterfaceDeclaration(statement) ||
  ts.isTypeAliasDeclaration(statement) ||
  ts.isEnumDeclaration(statement)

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
  const span = (node) => [lineOf(node.getStart(source)), lineOf(node.getEnd())]
  const push = (node, name, kind, extra) => {
    const [start, end] = span(node)
    found.push({ file, name, kind, start, end, trailing: trailingOf(node), ...extra })
  }
  for (const statement of source.statements) {
    if (ts.isFunctionDeclaration(statement) && statement.body) {
      const name = statement.name ? statement.name.text : "default"
      push(statement, name, kindOf(statement, name, true))
    } else if (ts.isVariableStatement(statement)) {
      for (const declaration of statement.declarationList.declarations) {
        if (!ts.isIdentifier(declaration.name)) continue
        const name = declaration.name.text
        push(statement, name, kindOf(statement, name, isFunctionLike(declaration.initializer)))
      }
    } else if (isType(statement)) {
      push(statement, statement.name.text, "type", { fields: fieldsOf(statement) })
    } else if (ts.isClassDeclaration(statement) && statement.name) {
      const methods = statement.members.filter(isMethod)
      // a method is its own item: the class's body leaves its lines out
      push(statement, statement.name.text, "class", {
        fields: fieldsOf(statement),
        skip: methods.map(span),
      })
      for (const method of methods) {
        const own = ts.isConstructorDeclaration(method) ? "constructor" : nameOf(method)
        push(method, `${statement.name.text}.${own}`, "method")
      }
    }
  }
  return found
}

process.stdout.write(JSON.stringify(process.argv.slice(2).flatMap(declarations)))
