"""Local mutation-token authority for the Arbiter agent server.

One token, two readers: this module is the server side. The environment
token (``SKILL_ARBITER_AGENT_TOKEN``) wins when set; otherwise the file
token at ``agent_token_path()`` is used, generated on first use. SPC's
bridge is the client side and reads the same two sources (see
``references/asim-alignment-token-and-catalog.md`` for the unified story,
including the seam: SPC never generates a token and sends Bearer only).
"""

from __future__ import annotations

import hmac
import os
import secrets
from http.server import BaseHTTPRequestHandler

from .paths import agent_token_path

TOKEN_ENV_VAR = "SKILL_ARBITER_AGENT_TOKEN"
ALT_TOKEN_HEADER = "X-Skill-Arbiter-Token"


def _clean_token(value: object) -> str:
    return str(value or "").strip()


def _env_token() -> str:
    return _clean_token(os.environ.get(TOKEN_ENV_VAR))


def _read_file_token() -> str:
    path = agent_token_path()
    if not path.exists():
        return ""
    return _clean_token(path.read_text(encoding="utf-8"))


def ensure_agent_token() -> str:
    """Return the configured local mutation token, creating a file token if needed.

    The loopback agent is single-user/local-first, but browser pages can reach
    loopback.  A per-user token gives mutation routes an operator authorization
    boundary without putting a shared secret in repo-tracked config.
    """

    env_token = _env_token()
    if env_token:
        return env_token

    path = agent_token_path()
    existing = _read_file_token()
    if existing:
        return existing

    token = secrets.token_urlsafe(32)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(f"{token}\n", encoding="utf-8")
    try:
        path.chmod(0o600)
    except OSError:
        # Windows ACLs are the real boundary on Eddie's host; chmod is best-effort.
        pass
    return token


def valid_agent_tokens() -> tuple[str, ...]:
    env_token = _env_token()
    if env_token:
        file_token = _read_file_token()
        tokens = [env_token]
        if file_token and file_token != env_token:
            tokens.append(file_token)
        return tuple(tokens)
    return (ensure_agent_token(),)


def _bearer_token(header_value: object) -> str:
    value = _clean_token(header_value)
    if not value:
        return ""
    prefix = "Bearer "
    if value.lower().startswith(prefix.lower()):
        return _clean_token(value[len(prefix):])
    return ""


def request_agent_token(handler: BaseHTTPRequestHandler) -> str:
    bearer = _bearer_token(handler.headers.get("Authorization"))
    if bearer:
        return bearer
    return _clean_token(handler.headers.get(ALT_TOKEN_HEADER))


def mutation_authorized(handler: BaseHTTPRequestHandler) -> bool:
    supplied = request_agent_token(handler)
    if not supplied:
        return False
    return any(hmac.compare_digest(supplied, expected) for expected in valid_agent_tokens() if expected)
