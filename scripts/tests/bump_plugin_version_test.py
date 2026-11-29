"""A resolver failure must leave the release-preparation checkout untouched."""
import os
from pathlib import Path
import shutil
import subprocess
import tempfile
import unittest


ROOT = Path(__file__).resolve().parents[2]


class ServerReleasePreparationTests(unittest.TestCase):
    def test_lock_failure_preserves_every_input(self) -> None:
        paths = (
            'pyproject.toml', 'uv.lock', 'plugin/relay/__init__.py', 'plugin/plugin.yaml',
            'plugin/dashboard/manifest.json', 'plugin/dashboard/package.json',
            'plugin/dashboard/package-lock.json', 'scripts/bump-plugin-version.sh',
            'scripts/check-plugin-version-sync.py',
        )
        with tempfile.TemporaryDirectory() as raw:
            root = Path(raw)
            for name in paths:
                (root / name).parent.mkdir(parents=True, exist_ok=True)
                shutil.copy2(ROOT / name, root / name)
            uv = root / 'uv'
            uv.write_text('#!/bin/sh\necho simulated-lock-failure >&2\nexit 1\n')
            uv.chmod(0o755)
            result = subprocess.run(
                ['bash', 'scripts/bump-plugin-version.sh', '3.0.0-rc.1'],
                cwd=root, capture_output=True, text=True,
                env={**os.environ, 'PATH': str(root) + os.pathsep + os.environ['PATH']},
            )
            self.assertNotEqual(result.returncode, 0)
            self.assertIn('simulated-lock-failure', result.stderr)
            for name in paths:
                self.assertEqual((root / name).read_bytes(), (ROOT / name).read_bytes(), name)


if __name__ == '__main__':
    unittest.main()
