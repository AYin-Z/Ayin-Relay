// Internal helper for architecture-imports.py. Use the desktop lock's compiler.
const fs = require('node:fs');
const path = require('node:path');
const ts = require('../desktop/node_modules/typescript');
const files = new Set(JSON.parse(fs.readFileSync(0, 'utf8')));
const sources = [...files].filter(f => /\.(?:[cm]?[jt]sx?|vue|astro)$/.test(f));
const edges = [];
const compilerOptions = { moduleResolution: ts.ModuleResolutionKind.NodeNext, allowJs: true };
const cache = ts.createModuleResolutionCache(process.cwd(), name => name, compilerOptions);

for (const source of sources) {
  let code = fs.readFileSync(source, 'utf8');
  if (source.endsWith('.vue') || source.endsWith('.astro')) {
    const scripts = [...code.matchAll(/<script\b[^>]*>([\s\S]*?)<\/script>/gi)].map(match => match[1]);
    const frontmatter = source.endsWith('.astro') && code.match(/^---\r?\n([\s\S]*?)\r?\n---/);
    code = [frontmatter ? frontmatter[1] : '', ...scripts].join('\n');
  }
  for (const ref of ts.preProcessFile(code, true, true).importedFiles) {
    if (!ref.fileName.startsWith('.')) continue;
    const { resolvedModule } = ts.resolveModuleName(
      ref.fileName, path.resolve(source), compilerOptions, ts.sys, cache,
    );
    const base = path.posix.join(path.posix.dirname(source), ref.fileName);
    const resolved = resolvedModule && path.relative(process.cwd(), resolvedModule.resolvedFileName)
      .split(path.sep).join('/');
    // Asset and component imports can be provided by bundler plugins.
    const target = [resolved, base, base + '.vue', path.posix.join(base, 'index.vue')]
      .find(candidate => files.has(candidate));
    if (target) edges.push([source, target]);
  }
}
process.stdout.write(JSON.stringify([sources, edges]));
