import assert from 'node:assert/strict'
import { readdirSync, readFileSync } from 'node:fs'
import { test } from 'node:test'
import ts from 'typescript'
import { parseArgs } from '../src/cliArgs.js'

test('CLI options preserve boolean, positional, value and passthrough arguments', () => {
  assert.deepEqual(parseArgs(['node', 'cli', '-q', 'chat', '--remote', 'example', '--no-tools', '--', '-v']), {
    command: 'chat', flags: { quiet: true, remote: 'example', 'no-tools': true }, positional: ['-v']
  })
  assert.deepEqual(parseArgs(['node', 'cli', '--', 'free text']), {
    command: '', flags: {}, positional: ['free text']
  })
})

test('commands consume the argument contract independently of the CLI dispatcher', () => {
  const commands = new URL('../src/commands/', import.meta.url)
  for (const name of readdirSync(commands).filter(file => file.endsWith('.ts'))) {
    const source = readFileSync(new URL(name, commands), 'utf8')
    const imports = ts.preProcessFile(source, true, true).importedFiles
    assert.ok(imports.every(ref => !/\/cli(?:\.js|\.ts)?$/.test(ref.fileName)), name)
  }
})
