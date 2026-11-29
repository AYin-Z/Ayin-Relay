# Ayin-Relay open work

- Deliver the single signed Windows installer described in the [architecture](../spec.md). Verify clean installation, normal account and alternate-administrator UAC, cancellation, upgrade and uninstall on Windows.
- Verify the startup contract after a reboot. The deployed connector starts at user sign-in. Determine which functions need to be available before sign-in and test that separately from interactive control.
- Verify managed Windows updates on a real Windows installation using signed artifacts, explicit device targeting, reconnect confirmation and rollback. Include an offline node, an invalid package and a failed restart.
- Exercise the device capability matrix and local take-over on a second Windows node. Include detached job output capture and hardware-specific checks.
- Verify heartbeat recovery under an actual network interruption.
- Add transfer progress and cancellation. Resume transfers only with fresh destination authorization and persisted ownership.
- Verify supported-device readiness for microphone and camera and reconcile legacy screenshot and task-grant policy.
- Audit the remaining dashboard, Hermes and phone compatibility consumers before retiring their server interfaces.

## Compatibility and ownership

- Confirm external use of the voice HTTP/WS surfaces, Voice Lab entry point and provider backends. Separating optional dependencies requires compatibility tests for both a minimal wheel and existing installations.
- Obtain a product decision for continued tray and interactive CLI distribution. Before retirement, migrate CLI invocations, sign-in migration and rollback, the UI release workflow and screenshot provenance, then exercise an upgrade on Windows.
- Obtain a hosting decision for the marketing site and the guides served from its image. Inventory published URLs, redirects and design evidence retention before archiving either site.
- Inventory use of phone tools beyond native calendar and of the Dashboard manifest, SDK slots and buffered API. Keep tool schemas and bridge routing stable until consumer migration is verified.
- Profile the remaining large server and realtime-agent modules by lifecycle before further extraction. Require a behavioural oracle for event order, timeout and cancellation. Verify external Hermes provider integration with its SDK available.
