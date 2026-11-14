"""
Shared test configuration.

Patches Supabase create_client globally so tests never make real HTTP calls.
Sets dummy environment variables for Settings.
"""

import os
from unittest.mock import MagicMock, patch

# ── Environment ──────────────────────────────────────────────
os.environ["SUPABASE_URL"] = "https://test.supabase.co"
os.environ["SUPABASE_ANON_KEY"] = "test-anon-key"
os.environ["SUPABASE_SERVICE_ROLE_KEY"] = "test-service-role-key"

# Clear Settings cache so dummy vars are used
from app.core.config import get_settings
get_settings.cache_clear()

# ── Patch supabase.create_client and app.core.supabase_client._create ──
_mock_supabase = patch("supabase.create_client", return_value=MagicMock())
_mock_supabase.start()

_mock_create = patch("app.core.supabase_client._create", return_value=MagicMock())
_mock_create.start()

# Also reset the singleton clients
from app.core.supabase_client import reset_clients
reset_clients()
