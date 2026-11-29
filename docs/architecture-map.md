# Architecture and ownership

The supported product enrolls a Windows installation, dispatches an authorized operation to the selected device and returns a receipt. The task system owns scheduling and delivery. Keep the service entry points, wire protocol, storage identifiers and local consent stable across changes. The [runtime specification](spec.md) defines those contracts.

## Dependency map

```mermaid
flowchart LR
  Browser --> Portal[Download portal]
  Portal -->|restricted invitation interface| Service[Relay service]
  Task[Task system] -->|selected device| Service
  Service <-->|authenticated WSS| Node[Windows connector]
  Node -->|local capability decision| Device[Device operations]
  Hermes[Hermes registry] --> DesktopTools[Desktop tool adapter]
  DesktopTools -->|loopback dispatch| Service
  Calendar[Calendar tool] -->|explicit device| Bridge[Relay phone bridge]
  Bridge <--> Phone
  Dashboard[Dashboard host] -->|manifest and buffered API| DashboardPlugin[Dashboard plugin]
  DashboardPlugin --> Service
  Proxy[Secure Link proxy] --> Sessions[Session HTTP policy]
  Service --> Sessions
  CLI[Interactive CLI] -->|chat and terminal| Service
  Service --> Voice[Voice session services]
  Voice --> Providers[Provider adapters]
  Tray[Windows tray] --> CLI
  Screens[Canonical screenshot assets] --> Website
  Tray -->|UI source fingerprint| Website
  Website -->|image build also packages| Guides[VitePress guides]
```

For file-level imports, install the locked desktop development dependencies and run `python scripts/architecture-imports.py > imports.dot`. The graph uses Python AST imports and the TypeScript compiler's import scanner, including relative imports in Vue scripts and Astro frontmatter. It includes tests, type annotations and deferred imports. Manifest loading, calculated module names, shell execution, Rust commands, network protocols and assets require the contracts below. A missing edge alone cannot establish removability. Run `python scripts/architecture-imports.py --check-desktop` to enforce the desktop source boundary.

### Interpreting cycles

The desktop source graph has no cycles under the local import check, including type-only edges. Python has two groups of mutually reachable files in the broader syntactic graph. The Relay group includes package re-exports, version reads, type-checking references to the server and delayed imports. A fresh-interpreter test constructs the proxy app and imports configuration without loading the server. The Voice Lab console loads Textual only when an interactive session can use it. Textual imports the shared session state and helpers. Preserve the optional dependency and console fallback when editing that boundary. A syntactic cycle here warrants checking import timing before changing package structure.

## Working boundaries

| Change | Owner and interface | What crosses the boundary | Verification |
| --- | --- | --- | --- |
| Portal and enrollment | `plugin/connector_portal.py`, `desktop/src/lib/connectorSetup.ts`, browser enrollment and the connector command | Authenticated invitation, versioned setup document, enrollment destination and device identity | Portal, browser enrollment, connector and packaging suites |
| Session policy | `plugin/relay/auth.py` owns grants and session persistence. `session_api.py` owns session HTTP representations and checks. | Both HTTP ingress paths use the same handlers. The Relay object owns socket and broker teardown on revocation. | Session routes, policy, proxy sessions and multi-device tests |
| Node operations | `plugin/relay/channels/desktop.py` selects the connected device and correlates requests. `desktop/src/tools/router.ts` and its handlers execute the operation. | Target device, request ID, result and transfer completion. The node enforces local permissions. | Desktop multi-device, transfer interop, router and consent suites |
| Transport and recovery | `desktop/src/transport/RelayTransport.ts` owns socket state, terminal auth failures and reconnect backoff. `commands/daemon.ts` owns process lifetime and status. | Connection events and channel messages. Installation and trial rollback belong to the Windows launcher. | Reconnect, daemon recovery and Windows launcher tests |
| Release and rollout | `node_release.py` validates the offer, `desktop_rollout.py` evaluates observations, `rollout_state.py` persists activation and receipts. | Version, digest, target IDs and observed result. `desktop/src/relayUpdate.ts` stages a verified update. | Signed-package, rollout, recovery and native Windows trials |
| Phone and Hermes | `plugin/__init__.py` registers tools. `plugin/tools/android_calendar.py` calls the calendar route. `plugin/tools/desktop_tool.py` consumes desktop dispatch. | Existing tool names, schemas, bearer grants, explicit selection and result shapes | Native calendar, desktop-tool availability, bridge and native-layout tests |
| Interactive clients | `desktop/src/cliArgs.ts` owns parsing. `cli.ts` dispatches. Chat, shell and optional tray retain their own interaction models. | Default shell, free-text chat and documented verbs. The tray consumes CLI and grant-bridge interfaces. | Desktop CLI tests, build, binary smoke and Windows UI lane |
| Voice | Text/audio, output, realtime voice and realtime agent handlers own their distinct behaviour. The application factory binds handler methods to HTTP paths. | Ordered method/path pairs, authenticated WS events, provider configuration and results | Four route suites and provider-native tool-loop coverage |
| Web surfaces | Dashboard JSX/CSS builds to manifest-named assets. Astro and VitePress have separate routes and build outputs. | Upstream plugin SDK, static public URLs, locale registry, canonical screenshots and source fingerprints | Dashboard rebuild/tests, website built-site validation, docs route and locale checks |
| Build and delivery | Python dependencies and version live in `pyproject.toml`. The server bump command refreshes `uv.lock`. Desktop release metadata starts in `desktop/package.json`. | Wheel entry points, platform artifacts, immutable versions and signing trust | Lock check, version checks, installed-wheel smoke, desktop build and native release gates |

## State ownership

| State | Writer and lifetime | Consumers and constraints |
| --- | --- | --- |
| Pairing invitations | Relay pairing manager, short-lived and single use | Portal and initial handshake. Portal download limits and CSRF state remain local to the portal. |
| Server authorization | Session manager, persisted at the configured sessions path or kept in memory by explicit configuration | Grant checks, session HTTP and WSS authentication. Revocation also disconnects live consumers. |
| Device identity and credentials | `deviceIdentity.ts` owns the installation UUID. `remoteSessions.ts` owns enrolled endpoints and credentials in the established per-user store. | Connector setup, daemon, local commands and updater. Preserve old persisted forms and approved origin. |
| Local consent and process state | Host access policy and per-operation grants own permission decisions. Daemon status and audit log record observations. | Tray and operator clients read status. A status observation cannot grant capability. |
| Operations in flight | Desktop channel owns socket associations, pending commands, recent receipts and transfer sessions. | Dispatch, transfer polling and disconnect cleanup share this lifecycle. A new connection must establish valid ownership. |
| Release and rollout state | Operator selects the signed offer. RolloutStore persists approved scope and receipts. The local launcher owns staged, trial and rollback files. | Preflight, download authorization, local verification and authenticated reconnect each supply separate evidence. |
| Media, provider and UI state | MediaRegistry owns token lifetime and retention. Voice handlers own their sessions. Provider adapters read scoped profile configuration. UI state stays in its own host. | Distinguish persisted user preferences, bounded process caches and rendering state. Check retries and logging against that owner. |

## Deletion evidence

The [file inventory](audits/2026-11-29-peripheral-inventory.tsv) reconstructs the 305 files and 88,594 physical text lines at `24543fb8`. Each row assigns the remaining file to a surface and records lines removed directly. It does not measure external traffic. Replacing an import or moving a handler does not count as removing a feature.

| Disposition of original lines | Lines | Evidence and retirement condition |
| --- | ---: | --- |
| Direct deletion | 462 | The provider-native tool loop replaced an unreachable forced-preamble state machine. Its sole activating method had no caller. This and unused private voice helpers account for 424 lines. The retired Android catalog skill referenced a missing harness and app resources (37). A machine-specific npm cache override wrote a spurious directory on Linux (1). |
| Split dependencies before considering retirement | 37,677 | Server startup constructs the voice services, provider configuration imports Voice Lab, desktop commands expose voice, and phone tools share bridge dispatch. Preserve routes and tool schemas while changing package boundaries. |
| Published client or plugin contract | 32,917 | CLI defaults to shell and routes free text to chat. The tray ships in the CLI/UI release and participates in installer migration. The Dashboard host loads its manifest, tracked bundle and backend. Existing callers may depend on all three. |
| Website product decision | 10,520 | Separate static build, CI, public routes and a container that also serves the guides. Retirement requires a destination and decision for both sets of public links. |
| Historical or user-facing documentation and design evidence | 7,018 | Includes design comparisons, feature guides and plans. Review incoming links, retained-device instructions and evidence-retention needs by document. |

The inventory assigns tests and assets to their surface. Retaining a contract preserves observable behaviour and permits changes to its implementation. Outside this denominator, three stale bootstrap implementation files accounted for another 1,779 lines. Both historical and plugin-qualified imports now resolve to the same module objects. Current native plugin loading and the managed startup hook remain supported.

## Decisions when editing shared code

- Change a protocol at both language boundaries in one batch and run its interop fixture. Server authorization and Windows consent have different authorities and both must succeed.
- Keep independent visual hosts independent. The dashboard manifest requires its built assets at fixed paths. Website deployment copies have content drift checks. Identical bytes across those deployment boundaries have named producers and consumers.
- Keep the first-class server entry point independent of compatibility environment loading. Both historical module launchers share the env-first startup function. Importing configuration or constructing the proxy app leaves the main HTTP server unloaded.
- Use the existing per-surface config, persistence and retry owners. A common helper is justified when it can preserve each caller's failure, ordering and recovery semantics.
- Check cross-surface changes with the tests in the table. Use [the task pool](project/TODO.md) for product decisions and remaining work, and [the decision record](decisions.md) for accepted boundaries.
