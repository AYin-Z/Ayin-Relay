import assert from 'node:assert/strict'
import { test } from 'node:test'
import { parseArgs } from '../src/cliArgs.js'

test('CLI options preserve boolean, positional, value and passthrough arguments', () => {
  assert.deepEqual(parseArgs(['node', 'cli', '-q', 'chat', '--remote', 'example', '--no-tools', '--', '-v']), {
    command: 'chat', flags: { quiet: true, remote: 'example', 'no-tools': true }, positional: ['-v']
  })
  assert.deepEqual(parseArgs(['node', 'cli', '--', 'free text']), {
    command: '', flags: {}, positional: ['free text']
  })
})
