"""Shared HTTP policy and representations for paired Relay sessions."""

from __future__ import annotations

import json
import logging
import math
import secrets
from typing import TYPE_CHECKING, Any

from aiohttp import web

from .auth import Session

if TYPE_CHECKING:
    from .server import RelayServer

logger = logging.getLogger("hermes_relay")


def _session_to_dict(session: Session, current_token: str | None) -> dict[str, Any]:
    """Serialize a :class:`Session` for the ``GET /sessions`` response.

    ``math.inf`` expiries serialize as JSON ``null`` (phones render null
    as "never expires"). The full token value is NEVER included — only
    ``token_prefix`` (first 8 chars) — so a phone holding auth for its
    own session cannot exfiltrate another phone's credentials.
    """
    def _norm(ts: float) -> float | None:
        return None if math.isinf(ts) else ts

    grants_out = {k: _norm(v) for k, v in session.grants.items()}
    payload = {
        "token_prefix": session.token[:8],
        "device_name": session.device_name,
        "device_id": session.device_id,
        "desktop_only": session.desktop_only,
        "created_at": session.created_at,
        "first_seen": session.first_seen,
        "last_seen": session.last_seen,
        "expires_at": _norm(session.expires_at),
        "grants": grants_out,
        "transport_hint": session.transport_hint,
        "client_surface": session.client_surface,
        "device_form_factor": session.device_form_factor,
        "device_model": session.device_model,
        "device_platform": session.device_platform,
        "is_current": current_token is not None and session.token == current_token,
    }
    if session.supervised_mode.active:
        payload["supervised_mode"] = session.supervised_mode.to_public_dict()
    return payload


def require_bearer_session(
    request: web.Request,
) -> tuple[RelayServer, Session]:
    """Validate ``Authorization: Bearer <token>`` and return the session.

    Raises :class:`aiohttp.web.HTTPUnauthorized` on any failure. Callers
    get back the :class:`RelayServer` instance for convenience.
    """
    auth_header = request.headers.get("Authorization", "")
    if not auth_header.startswith("Bearer "):
        raise web.HTTPUnauthorized(
            text="Authorization: Bearer <session_token> required",
        )
    bearer = auth_header[len("Bearer ") :].strip()
    if not bearer:
        raise web.HTTPUnauthorized(text="empty bearer token")

    server: RelayServer = request.app["server"]
    session = server.sessions.get_session(bearer)
    if session is None:
        logger.info(
            "Sessions API: rejected invalid bearer from %s",
            request.remote or "unknown",
        )
        raise web.HTTPUnauthorized(text="invalid or expired session token")
    if session.desktop_only:
        raise web.HTTPForbidden(text="Desktop connector credentials cannot manage server resources")
    return server, session


async def handle_sessions_list(request: web.Request) -> web.Response:
    """List all paired devices.

    GET /sessions
      → 200 {"sessions": [...]}
      → 401 missing/invalid bearer
    """
    # Loopback-without-bearer branch — used by the co-hosted dashboard
    # plugin to enumerate paired devices without minting a bearer. The
    # response omits the is_current highlight (there is no calling
    # session). Bearer-authenticated callers fall through to the
    # existing code path below.
    is_loopback = request.remote in ("127.0.0.1", "::1")
    if is_loopback and not request.headers.get("Authorization"):
        server: RelayServer = request.app["server"]
        entries = [
            _session_to_dict(s, None) for s in server.sessions.list_sessions()
        ]
        entries.sort(key=lambda e: e["last_seen"], reverse=True)
        return web.json_response({"sessions": entries})

    server, current_session = require_bearer_session(request)
    entries = [
        _session_to_dict(s, current_session.token)
        for s in server.sessions.list_sessions()
    ]
    # Stable ordering: most-recent-first.
    entries.sort(key=lambda e: e["last_seen"], reverse=True)
    return web.json_response({"sessions": entries})


async def handle_sessions_revoke(request: web.Request) -> web.Response:
    """Revoke a paired device by token prefix.

    DELETE /sessions/{token_prefix}
      → 200 {"ok": true, "revoked": "abc12345"}
      → 401 missing/invalid bearer
      → 404 no match
      → 409 multiple matches — caller should retry with more chars
    """
    # Loopback-without-bearer branch — co-hosted dashboard plugin revokes
    # sessions on behalf of the operator without minting its own bearer.
    is_loopback = request.remote in ("127.0.0.1", "::1")
    if is_loopback and not request.headers.get("Authorization"):
        server: RelayServer = request.app["server"]
        current_token: str | None = None
    else:
        server, current_session = require_bearer_session(request)
        current_token = current_session.token

    prefix = request.match_info.get("token_prefix", "").strip()
    if not prefix:
        return web.json_response(
            {"ok": False, "error": "missing token_prefix"}, status=400
        )

    matches = server.sessions.find_by_prefix(prefix)
    if len(matches) == 0:
        raise web.HTTPNotFound(text=f"no session matches prefix {prefix!r}")
    if len(matches) > 1:
        return web.json_response(
            {
                "ok": False,
                "error": (
                    f"{len(matches)} sessions match prefix {prefix!r} — "
                    "retry with more characters"
                ),
            },
            status=409,
        )

    target = matches[0]
    revoked_self = current_token is not None and target.token == current_token
    await server.revoke_session(target)
    logger.info(
        "Revoked session %s... (%s)%s",
        target.token[:8],
        target.device_name,
        " [self]" if revoked_self else "",
    )
    return web.json_response(
        {
            "ok": True,
            "revoked": target.token[:8],
            "revoked_self": revoked_self,
        }
    )


async def handle_sessions_extend(request: web.Request) -> web.Response:
    """Reduce the calling device's session TTL and/or channel grants.

    A normal Relay bearer is session identity, not session-management
    authority.  It may reduce only its own live policy.  Extending a
    lifetime, adding or lengthening a grant, or changing another session
    requires a fresh operator-approved pairing flow.

    PATCH /sessions/{token_prefix}
      Body: {"ttl_seconds": 300}                  # shorten only
           | {"grants": {"terminal": 60}}         # reduce grants
           | {"ttl_seconds": 300, "grants": {...}}  # both
      → 200 {"ok": true, "expires_at": ..., "grants": {...}}
      → 400 missing/invalid body or no fields provided
      → 401 missing/invalid bearer
      → 404 prefix doesn't match any active session
      → 403 cross-session target or policy expansion
      → 409 prefix matches multiple sessions
    """
    server, current_session = require_bearer_session(request)
    prefix = request.match_info.get("token_prefix", "").strip()
    if not prefix:
        return web.json_response(
            {"ok": False, "error": "missing token_prefix"}, status=400
        )

    try:
        body = await request.json()
    except (json.JSONDecodeError, ValueError):
        return web.json_response(
            {"ok": False, "error": "invalid JSON body"}, status=400
        )
    if not isinstance(body, dict):
        return web.json_response(
            {"ok": False, "error": "body must be a JSON object"}, status=400
        )

    ttl_seconds = body.get("ttl_seconds")
    grants = body.get("grants")

    if ttl_seconds is None and grants is None:
        return web.json_response(
            {
                "ok": False,
                "error": "must provide at least one of 'ttl_seconds' or 'grants'",
            },
            status=400,
        )

    if ttl_seconds is not None:
        if not isinstance(ttl_seconds, int) or ttl_seconds < 0:
            return web.json_response(
                {
                    "ok": False,
                    "error": "'ttl_seconds' must be a non-negative integer (0 = never expire)",
                },
                status=400,
            )
    if grants is not None:
        if not isinstance(grants, dict):
            return web.json_response(
                {"ok": False, "error": "'grants' must be an object"}, status=400
            )
        for k, v in grants.items():
            if (
                not isinstance(k, str)
                or not isinstance(v, (int, float))
                or not math.isfinite(v)
                or v < 0
            ):
                return web.json_response(
                    {
                        "ok": False,
                        "error": (
                            "'grants' must map string channel names to "
                            "non-negative numeric seconds-from-now values"
                        ),
                    },
                    status=400,
                )

    matches = server.sessions.find_by_prefix(prefix)
    if len(matches) == 0:
        raise web.HTTPNotFound(text=f"no session matches prefix {prefix!r}")
    if len(matches) > 1:
        return web.json_response(
            {
                "ok": False,
                "error": (
                    f"{len(matches)} sessions match prefix {prefix!r} — "
                    "retry with more characters"
                ),
            },
            status=409,
        )

    target = matches[0]
    if not secrets.compare_digest(target.token, current_session.token):
        raise web.HTTPForbidden(text="cannot modify another session")

    try:
        updated = server.sessions.reduce_session_policy(
            target.token,
            ttl_seconds=ttl_seconds,
            grants=grants,
        )
    except ValueError as exc:
        return web.json_response({"ok": False, "error": str(exc)}, status=400)
    except PermissionError as exc:
        raise web.HTTPForbidden(text=str(exc)) from exc
    if updated is None:
        # Raced with expiry or revocation between find_by_prefix and update.
        raise web.HTTPNotFound(text="session vanished mid-update, retry")

    logger.info(
        "Reduced session policy %s... (%s) [self]",
        target.token[:8],
        target.device_name,
    )
    return web.json_response(
        {
            "ok": True,
            "token_prefix": target.token[:8],
            "expires_at": (
                None if math.isinf(updated.expires_at) else updated.expires_at
            ),
            "grants": {
                k: (None if math.isinf(v) else v)
                for k, v in updated.grants.items()
            },
        }
    )
