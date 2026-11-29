"""Write the tracked Python and JS/TS local import graph in Graphviz DOT format.

Run from any directory after installing the locked desktop dev dependencies.
The graph includes tests, conditional imports, and deferred Python imports.
Host-loaded entry points, HTTP, subprocess and packaging edges are documented
in docs/architecture-map.md.
"""

from __future__ import annotations

import argparse
import ast
from graphlib import CycleError, TopologicalSorter
import json
from pathlib import Path
import subprocess


ROOT = Path(__file__).resolve().parents[1]


def python_edges(paths: list[str]) -> set[tuple[str, str]]:
    modules = {
        path.removesuffix(".py").replace("/", ".").removesuffix(".__init__"): path
        for path in paths if path.endswith(".py")
    }
    edges: set[tuple[str, str]] = set()
    for module, path in modules.items():
        package = module if path.endswith("/__init__.py") else module.rpartition(".")[0]
        for node in ast.walk(ast.parse((ROOT / path).read_bytes(), filename=path)):
            targets: list[str] = []
            if isinstance(node, ast.Import):
                targets = [item.name for item in node.names]
            elif isinstance(node, ast.ImportFrom):
                base = node.module or ""
                if node.level:
                    parts = package.split(".")
                    if node.level > len(parts):
                        continue
                    base = ".".join(filter(None, [*parts[:len(parts) - node.level + 1], base]))
                for item in node.names:
                    child = f"{base}.{item.name}"
                    targets.append(child if child in modules else base)
            for target in targets:
                if target in modules and modules[target] != path:
                    edges.add((path, modules[target]))
    return edges


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check-desktop", action="store_true",
                        help="reject cycles in local desktop/src imports, including type imports")
    args = parser.parse_args()
    tracked = subprocess.check_output(["git", "ls-files", "-z"], cwd=ROOT).decode()
    paths = [p for p in tracked.split("\0") if p and (ROOT / p).is_file()]
    js = subprocess.run(
        ["node", "scripts/architecture-js-imports.cjs"], cwd=ROOT, check=True,
        input=json.dumps(paths), text=True, stdout=subprocess.PIPE,
    )
    js_paths, js_edges = json.loads(js.stdout)
    if args.check_desktop:
        graph = TopologicalSorter()
        for source, target in js_edges:
            if source.startswith("desktop/src/") and target.startswith("desktop/src/"):
                graph.add(source, target)
        try:
            graph.prepare()
        except CycleError as exc:
            raise SystemExit("Desktop import cycle: " + " -> ".join(exc.args[1])) from exc
        return
    edges = python_edges(paths)
    edges.update((source, target) for source, target in js_edges)
    print("digraph local_imports {")
    for path in sorted([p for p in paths if p.endswith(".py")] + js_paths):
        print(f"  {json.dumps(path)};")
    for source, target in sorted(edges):
        print(f"  {json.dumps(source)} -> {json.dumps(target)};")
    print("}")


if __name__ == "__main__":
    main()
