export interface ParsedArgs {
  command: string
  flags: Record<string, string | true>
  positional: string[]
}

const SHORT_FLAGS: Record<string, string> = {
  h: 'help',
  v: 'version',
  q: 'quiet'
}

const BOOLEAN_FLAGS = new Set([
  'help',
  'version',
  'quiet',
  'verbose',
  'json',
  'no-color',
  'non-interactive',
  'reveal-tokens',
  'raw',
  'no-tools',
  'relay-chat',
  'grant-tools',
  'auto-grant-tools',
  'log-human',
  'log-json',
  'status',
  'detach',
  'administrator',
  'user',
  'elevation-child',
  'allow-tools',
  'allow-computer-use',
  'experimental-computer-use',
  'no-computer-use',
  'no-voice',
  'no-open',
  'check',
  'from-relay',
  'verify-rollout',
  'installer',
  'download-only',
  'force',
  'yes',
  'new',
  'watch-editor',
  'clear'
])

export function parseArgs(argv: string[]): ParsedArgs {
  const args = argv.slice(2)
  const positional: string[] = []
  const flags: Record<string, string | true> = {}
  let command = ''

  for (let i = 0; i < args.length; i++) {
    const a = args[i]!

    if (a === '--') {
      // Rest is positional.
      for (let j = i + 1; j < args.length; j++) {
        positional.push(args[j]!)
      }
      break
    }

    if (a.startsWith('--')) {
      const eq = a.indexOf('=')
      if (eq >= 0) {
        flags[a.slice(2, eq)] = a.slice(eq + 1)
        continue
      }
      const name = a.slice(2)
      if (BOOLEAN_FLAGS.has(name)) {
        flags[name] = true
        continue
      }
      // Value-taking flag: consume next arg if present and not a flag.
      const next = args[i + 1]
      if (next !== undefined && !next.startsWith('-')) {
        flags[name] = next
        i++
      } else {
        flags[name] = true
      }
      continue
    }

    if (a.startsWith('-') && a.length === 2) {
      const k = a[1]!
      flags[SHORT_FLAGS[k] ?? k] = true
      continue
    }

    if (!command) {
      command = a
    } else {
      positional.push(a)
    }
  }

  return { command, flags, positional }
}
