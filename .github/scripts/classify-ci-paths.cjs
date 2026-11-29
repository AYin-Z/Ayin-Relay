'use strict';

function classifyCiPaths(paths) {
  const forceAll = paths.some((path) => [
    '.github/workflows/ci-required.yml',
    '.github/workflows/dependabot-auto-merge.yml',
    '.github/scripts/check-dependabot-merge.cjs',
    '.github/scripts/check-dependabot-merge.test.cjs',
    '.github/workflows/release-backmerge.yml',
    '.github/workflows/approve-release-train.yml',
    '.github/scripts/classify-ci-paths.cjs',
    '.github/scripts/classify-ci-paths.test.cjs',
    'scripts/plan_release_backmerge.py',
    'scripts/tests/plan_release_backmerge_test.py',
  ].includes(path));
  const exact = (values) => paths.some((path) => values.includes(path));
  const under = (prefixes) => paths.some((path) => prefixes.some((prefix) => path.startsWith(prefix)));

  return {
    desktop: forceAll || under(['desktop/']) || exact([
      '.github/workflows/ci-desktop.yml',
      'scripts/architecture-imports.py', 'scripts/architecture-js-imports.cjs', 'scripts/tests/architecture_imports_test.py',
      '.github/workflows/approve-release-extensions.yml',
      '.github/workflows/release-cli.yml',
    ]),
    plugin: forceAll || paths.some((path) =>
      path.startsWith('plugin/') && path.endsWith('.py') && !path.startsWith('plugin/dashboard/')
    ) || under(['plugin/relay/', 'plugin/tools/', 'plugin/tests/', 'relay_server/', 'hermes_relay_bootstrap/']) || exact([
        'hermes_relay_bootstrap.pth', 'plugin/requirements.txt', 'plugin/plugin.yaml', 'pyproject.toml', 'uv.lock',
        'scripts/prepare-windows-connector-deployment.py', 'scripts/tests/prepare_windows_connector_deployment_test.py',
        'scripts/smoke-relay-distribution.py',
        'scripts/build-signed-windows-connector.py', 'scripts/tests/build_signed_windows_connector_test.py',
        'scripts/package-desktop-connector.py', 'scripts/tests/package_desktop_connector_test.py', 'scripts/check-plugin-version-sync.py',
        'scripts/check-server-version-sync.py', 'scripts/bump-plugin-version.sh', 'scripts/tests/bump_plugin_version_test.py',
        'scripts/bump-server-version.sh', '.github/workflows/ci-plugin.yml',
        '.github/workflows/approve-release-extensions.yml',
        '.github/workflows/release-plugin.yml',
      ]),
    dashboard: forceAll || under(['plugin/dashboard/']) || exact([
      '.github/workflows/ci-dashboard.yml',
    ]),
    docs: forceAll || under(['user-docs/']) || exact([
      'scripts/check-privacy-policy.py',
      '.github/workflows/docs.yml',
    ]),
  };
}

module.exports = { classifyCiPaths };
