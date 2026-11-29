// Internal helper for architecture-imports.py. Use the desktop lock's compiler.
const fs = require('node:fs');
const path = require('node:path').posix;
const ts = require('../desktop/node_modules/typescript');
const files = new Set(JSON.parse(fs.readFileSync(0, 'utf8')));
const sources = [...files].filter(f => /\.(?:[cm]?[jt]sx?|vue|astro)$/.test(f));
const edges = [];

for (const source of sources) {
  let code = fs.readFileSync(source, 'utf8');
  if (source.endsWith('.vue') || source.endsWith('.astro')) {
    const scripts = [...code.matchAll(/<script\b[^>]*>([\s\S]*?)<\/script>/gi)].map(match => match[1]);
    const frontmatter = source.endsWith('.astro') && code.match(/^---\r?\n([\s\S]*?)\r?\n---/);
    code = [frontmatter ? frontmatter[1] : '', ...scripts].join('\n');
  }
  for (const ref of ts.preProcessFile(code, true, true).importedFiles) {
    if (!ref.fileName.startsWith('.')) continue;
    const base = path.join(path.dirname(source), ref.fileName);
    const candidates = [base];
    if (base.endsWith('.js')) candidates.push(base.slice(0, -3) + '.ts', base.slice(0, -3) + '.tsx');
    for (const ext of ['.ts', '.tsx', '.js', '.jsx', '.mjs', '.cjs', '.vue']) {
      candidates.push(base + ext, path.join(base, 'index' + ext));
    }
    const target = candidates.find(candidate => files.has(candidate));
    if (target && target !== source) edges.push([source, target]);
  }
}
process.stdout.write(JSON.stringify([sources, edges]));
