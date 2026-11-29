"""Legacy import shim for the plugin-owned Hermes-Relay bootstrap.

New installs load ``plugin/hermes_relay_bootstrap`` through ``hermes relay
compat install``. This top-level package stays as a backward-compatible import
target for older editable installs and existing ``hermes_relay_bootstrap.pth``
files.
"""

from __future__ import annotations

from importlib import import_module
import sys

_module = import_module("plugin.hermes_relay_bootstrap")
# Python caches modules by qualified name. Keep callers using the old names
# on the same finder, handler state and middleware registry as plugin callers.
for _child in ("_patch", "_handlers", "_command_middleware"):
    sys.modules[f"{__name__}.{_child}"] = import_module(f"{_module.__name__}.{_child}")
sys.modules[__name__] = _module
