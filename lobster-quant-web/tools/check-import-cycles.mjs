import path from 'node:path'
import ts from 'typescript'

const root = path.resolve('src')
const configPath = path.resolve('tsconfig.json')
const config = ts.readConfigFile(configPath, ts.sys.readFile)
const { options } = ts.parseJsonConfigFileContent(config.config, ts.sys, path.dirname(configPath))
const files = ts.sys.readDirectory(root, ['.ts', '.tsx'], ['**/*.test.*', '**/*.spec.*', '**/*.d.ts'])
const graph = new Map(files.map(file => [path.normalize(file), new Set()]))
const resolutionCache = ts.createModuleResolutionCache(root, file => file, options)

for (const [file, dependencies] of graph) {
  const source = ts.createSourceFile(file, ts.sys.readFile(file), ts.ScriptTarget.Latest, true)
  function visit(node) {
    let specifier
    if (ts.isImportDeclaration(node) || ts.isExportDeclaration(node)) {
      const clause = ts.isImportDeclaration(node) ? node.importClause : node
      if (clause?.isTypeOnly) return
      const bindings = ts.isImportDeclaration(node) ? clause?.namedBindings : node.exportClause
      if (!clause?.name && bindings?.elements?.length && bindings.elements.every(item => item.isTypeOnly)) return
      specifier = node.moduleSpecifier
    } else if (ts.isCallExpression(node) && node.expression.kind === ts.SyntaxKind.ImportKeyword) {
      specifier = node.arguments[0]
    }
    if (specifier && ts.isStringLiteralLike(specifier)) {
      const { resolvedModule } = ts.resolveModuleName(specifier.text, file, options, ts.sys, resolutionCache)
      const target = resolvedModule && path.normalize(resolvedModule.resolvedFileName)
      if (graph.has(target)) dependencies.add(target)
    }
    ts.forEachChild(node, visit)
  }
  visit(source)
}

const stack = []
const active = new Set()
const checked = new Set()

function check(file) {
  if (active.has(file)) {
    const cycle = [...stack.slice(stack.indexOf(file)), file]
    console.error(cycle.map(member => path.relative(root, member)).join(' -> '))
    process.exitCode = 1
    return
  }
  if (checked.has(file)) return
  active.add(file)
  stack.push(file)
  for (const dependency of graph.get(file)) check(dependency)
  stack.pop()
  active.delete(file)
  checked.add(file)
}

for (const file of graph.keys()) check(file)
if (!process.exitCode) console.log(`No runtime import cycles across ${graph.size} web source files`)
