"""Verify the desktop cycle gate with real NodeNext import resolution."""
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest


ROOT = Path(__file__).resolve().parents[2]


class DesktopImportGateTest(unittest.TestCase):
    def test_cycle_across_esm_commonjs_and_declaration_files(self) -> None:
        with tempfile.TemporaryDirectory() as raw:
            root = Path(raw)
            (root / 'scripts').mkdir()
            (root / 'desktop/src').mkdir(parents=True)
            (root / 'desktop/node_modules').symlink_to(ROOT / 'desktop/node_modules', target_is_directory=True)
            for tool in ('architecture-imports.py', 'architecture-js-imports.cjs'):
                shutil.copy(ROOT / 'scripts' / tool, root / 'scripts' / tool)
            sources = {
                'entry.mts': "import './middle.cjs'\n",
                'middle.cts': "import type { Value } from './types.js'\n",
                'types.d.ts': "export type Value = typeof import('./entry.mjs')\n",
            }
            for name, source in sources.items():
                (root / 'desktop/src' / name).write_text(source)
            subprocess.run(['git', 'init', '-q'], cwd=root, check=True)
            subprocess.run(['git', 'add', 'desktop/src'], cwd=root, check=True)
            command = [sys.executable, 'scripts/architecture-imports.py', '--check-desktop']
            result = subprocess.run(command, cwd=root, capture_output=True, text=True)
            self.assertNotEqual(result.returncode, 0)
            self.assertIn('Desktop import cycle:', result.stderr)
            for name in sources:
                self.assertIn(name, result.stderr)
            (root / 'desktop/src/types.d.ts').write_text('export type Value = string\n')
            subprocess.run(command, cwd=root, check=True)


if __name__ == '__main__':
    unittest.main()
