"""
Supabase client factory.

Provides two clients:
- get_supabase_client(): Uses the anon / publishable key. Suitable for operations
  that respect RLS and act on behalf of a specific authenticated user.
- get_supabase_admin_client(): Uses the service-role / secret key. Bypasses RLS.
  Use only for server-side administrative operations.

Supports both modern Supabase key formats (sb_publishable_*, sb_secret_*)
and legacy JWT format keys (eyJ...).
"""

from __future__ import annotations
import re
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from supabase import Client

from app.core.config import get_settings

# Module-level singletons (initialised on first call)
_client: "Client | None" = None
_admin_client: "Client | None" = None


_std_re_match = re.match


def _patch_supabase_key_validator():
    """Ensure supabase-py allows modern Supabase keys (sb_publishable_*, sb_secret_*)."""
    def permissive_match(pattern, string, flags=0):
        if string and isinstance(string, str) and (
            string.startswith("sb_publishable_")
            or string.startswith("sb_secret_")
            or string.startswith("sb_")
        ):
            return True
        return _std_re_match(pattern, string, flags)

    for mod_name in ("supabase._sync.client", "supabase._async.client"):
        try:
            import importlib
            mod = importlib.import_module(mod_name)
            if hasattr(mod, "re"):
                mod.re.match = permissive_match
        except Exception:
            pass


def _patch_postgrest_http2():
    """Disable http2 in postgrest client on Windows to prevent SSL negotiation timeouts."""
    try:
        import postgrest._sync.client
        from httpx import Client as SyncHttpxClient

        def patched_sync_create_session(self, base_url, headers, timeout, verify=True, proxy=None):
            return SyncHttpxClient(
                base_url=base_url,
                headers=headers,
                timeout=timeout,
                verify=verify,
                proxy=proxy,
                follow_redirects=True,
                http2=False,
            )

        postgrest._sync.client.SyncPostgrestClient.create_session = patched_sync_create_session
    except Exception:
        pass

    try:
        import postgrest._async.client
        from httpx import AsyncClient as AsyncHttpxClient

        def patched_async_create_session(self, base_url, headers, timeout, verify=True, proxy=None):
            return AsyncHttpxClient(
                base_url=base_url,
                headers=headers,
                timeout=timeout,
                verify=verify,
                proxy=proxy,
                follow_redirects=True,
                http2=False,
            )

        postgrest._async.client.AsyncPostgrestClient.create_session = patched_async_create_session
    except Exception:
        pass


def _patch_gotrue_http2():
    """Disable http2 in gotrue (Supabase Auth) client to prevent Windows SSL negotiation hangs."""
    try:
        import gotrue._sync.gotrue_base_api
        from httpx import Client as SyncClient

        orig_sync_init = gotrue._sync.gotrue_base_api.SyncGoTrueBaseAPI.__init__

        def patched_sync_init(self, url, headers, http_client=None, verify=True, proxy=None):
            http_client = http_client or SyncClient(
                verify=bool(verify),
                proxy=proxy,
                follow_redirects=True,
                http2=False,
            )
            orig_sync_init(self, url=url, headers=headers, http_client=http_client, verify=verify, proxy=proxy)

        gotrue._sync.gotrue_base_api.SyncGoTrueBaseAPI.__init__ = patched_sync_init
    except Exception:
        pass

    try:
        import gotrue._async.gotrue_base_api
        from httpx import AsyncClient

        orig_async_init = gotrue._async.gotrue_base_api.AsyncGoTrueBaseAPI.__init__

        def patched_async_init(self, url, headers, http_client=None, verify=True, proxy=None):
            http_client = http_client or AsyncClient(
                verify=bool(verify),
                proxy=proxy,
                follow_redirects=True,
                http2=False,
            )
            orig_async_init(self, url=url, headers=headers, http_client=http_client, verify=verify, proxy=proxy)

        gotrue._async.gotrue_base_api.AsyncGoTrueBaseAPI.__init__ = patched_async_init
    except Exception:
        pass


_patch_supabase_key_validator()
_patch_postgrest_http2()
_patch_gotrue_http2()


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
