"""
Supabase client factory.

Provides two clients:
- get_supabase_client(): Uses the anon key. Suitable for operations that
  respect RLS and act on behalf of a specific authenticated user (by passing
  the user's JWT).
- get_supabase_admin_client(): Uses the service-role key. Bypasses RLS.
  Use only for server-side administrative operations.

Both functions are lazy — the Supabase client is created on first call.
"""

from __future__ import annotations
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from supabase import Client

from app.core.config import get_settings

# Module-level singletons (initialised on first call)
_client: "Client | None" = None
_admin_client: "Client | None" = None


def _create(url: str, key: str) -> "Client":
    """Create a Supabase client. Isolated for easy mocking in tests."""
    from supabase import create_client
    return create_client(url, key)


def get_supabase_client() -> "Client":
    """Return the anon-key Supabase client (respects RLS)."""
    global _client
    if _client is None:
        settings = get_settings()
        _client = _create(settings.supabase_url, settings.supabase_anon_key)
    return _client


def get_supabase_admin_client() -> "Client":
    """Return the service-role Supabase client (bypasses RLS). Server-side only."""
    global _admin_client
    if _admin_client is None:
        settings = get_settings()
        _admin_client = _create(
            settings.supabase_url, settings.supabase_service_role_key
        )
    return _admin_client


def reset_clients() -> None:
    """Reset singleton clients. Used in tests."""
    global _client, _admin_client
    _client = None
    _admin_client = None
