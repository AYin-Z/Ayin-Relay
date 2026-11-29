import { DEVICE_ID_PATTERN } from '../deviceIdentity.js'
import { canonicalRelayUrl } from './hostAccessPolicy.js'

interface ConnectorInvitation {
  relay_url: string
  invite: string
  expires_at: number
}

export type ConnectorSetup = ConnectorInvitation & (
  { version: 1; enrollment_verifier?: never; migration_device_id?: never } |
  { version: 2; enrollment_verifier: string; migration_device_id?: never } |
  { version: 3; enrollment_verifier: string; migration_device_id: string }
)

export function validateConnectorSetup(value: unknown): ConnectorSetup {
  if (!value || typeof value !== 'object' || Array.isArray(value)) throw new Error('Invalid setup file')
  const setup = value as Record<string, unknown>
  const url = typeof setup.relay_url === 'string' ? canonicalRelayUrl(setup.relay_url) : null
  if (!url || !url.startsWith('wss://') ||
      typeof setup.invite !== 'string' || !/^[A-Fa-f0-9]{64}$/.test(setup.invite) ||
      typeof setup.expires_at !== 'number' || !Number.isFinite(setup.expires_at) || setup.expires_at <= 0) {
    throw new Error('Invalid secure connector setup file')
  }
  const invitation = { relay_url: url, invite: setup.invite, expires_at: setup.expires_at }
  if (setup.version === 1 && !('enrollment_verifier' in setup) && !('migration_device_id' in setup)) {
    return { version: 1, ...invitation }
  }
  const verifier = setup.enrollment_verifier
  if (typeof verifier === 'string' && /^[0-9a-f]{64}$/.test(verifier)) {
    if (setup.version === 2 && !('migration_device_id' in setup)) {
      return { version: 2, ...invitation, enrollment_verifier: verifier }
    }
    const migrationDevice = setup.migration_device_id
    if (setup.version === 3 && typeof migrationDevice === 'string' && DEVICE_ID_PATTERN.test(migrationDevice) &&
        migrationDevice === migrationDevice.toLowerCase() && new URL(url).port === '') {
      return { version: 3, ...invitation, enrollment_verifier: verifier, migration_device_id: migrationDevice }
    }
  }
  throw new Error('Invalid connector enrollment proof')
}
