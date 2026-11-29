"""Ayin-Relay WebSocket service and retained compatibility routes."""

from typing import TYPE_CHECKING, Any

if TYPE_CHECKING:
    from .server import create_app, main

# Checked against the server release version in pyproject.toml.
__version__ = "1.13.1"

__all__ = ["create_app", "main", "__version__"]


def __getattr__(name: str) -> Any:
    """Keep package imports lightweight until a caller needs the server."""
    if name in ("create_app", "main"):
        from . import server

        return getattr(server, name)
    raise AttributeError(f"module {__name__!r} has no attribute {name!r}")
