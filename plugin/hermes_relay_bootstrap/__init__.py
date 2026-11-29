"""hermes_relay_bootstrap — runtime patch for vanilla upstream hermes-agent.

This package is loaded at Python interpreter startup via a `.pth` file in the
hermes-agent venv's site-packages. It installs a `sys.meta_path` import hook
that waits for `aiohttp.web` to be imported, then replaces `web.Application`
with a thin subclass that detects when hermes-agent's `APIServerAdapter`
attaches itself to a fresh app and:

1. **Injects missing compatibility-only routes** — surfaces with no native
   upstream API-server replacement yet: `/api/sessions/search`, `/api/memory`,
   `/api/skills/{name}` (legacy detail), `PUT /api/skills/toggle` (501 stub),
   `/api/config`, and `/api/available-models`. Native routes still win per
   method/path if any of these ever land in core.

   Retired and no longer injected (native upstream owns them): sessions
   CRUD/messages/fork (`/api/sessions/*`, PR #33134) and the legacy read-only
   `GET /api/skills` list (native `/v1/skills` + `/v1/toolsets`, PR #33016).
   Older pre-#33134 core builds no longer get bootstrap-provided session CRUD;
   clients degrade via capability probing to `/v1/chat/completions` / `/v1/runs`.

2. **Installs slash-command middleware** — an aiohttp middleware that intercepts
   `/v1/chat/completions` and `/v1/runs` to handle gateway slash commands
   (`/help`, `/commands`, `/profile`, `/provider`) and return decline notices
   for stateful commands (`/model`, `/new`, `/retry`, etc.), preventing the
   LLM from hallucinating responses for them. This mirrors the upstream
   Stage 1 preprocessor from `gateway/platforms/api_server_slash.py` and
   skips itself when that native module exists.

This module keeps retiring per surface, not as one broad cleanup. The
remaining config/memory/legacy skill detail+toggle/available-models/session
search/slash-command surfaces need stable native replacements or deliberate
local UX removal before the package and `.pth` hook can disappear entirely.
"""

from __future__ import annotations

from hashlib import sha256
from importlib import import_module
from pathlib import Path
import sys


_CHILDREN = ("_patch", "_handlers", "_command_middleware")


def _alias_as(name: str) -> None:
    for child in _CHILDREN:
        sys.modules[f"{name}.{child}"] = getattr(_owner, child)
    sys.modules[name] = _owner


# A managed .pth executes this file by absolute path, replacing its synthetic
# entry on each run. Keep the implementation and relative imports anchored to
# the physical installation, even when multiple host loaders share a process.
_source = str(Path(__file__).resolve()).encode("utf-8", "surrogatepass")
_identity = "_hermes_relay_bootstrap_" + sha256(_source).hexdigest()
_current = sys.modules[__name__]
_owner = sys.modules.setdefault(_identity, _current)
if _owner is _current:
    try:
        for _child in _CHILDREN:
            import_module(f"{_identity}.{_child}")
        _owner._patch.install_finder()
    except BaseException:
        for _child in _CHILDREN:
            sys.modules.pop(f"{_identity}.{_child}", None)
        sys.modules.pop(_identity, None)
        raise
_alias_as(__name__)
