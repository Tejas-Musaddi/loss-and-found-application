"""
Health endpoint tests.

These tests verify the /api/health endpoint works without requiring
a live Supabase connection. Supabase is mocked via conftest.py.
"""

import pytest
from unittest.mock import patch, MagicMock
from fastapi.testclient import TestClient
from app.main import app

client = TestClient(app)


class TestHealthEndpoint:
    """Tests for GET /api/health."""

    def test_health_returns_200(self):
        """Health endpoint should always return 200."""
        response = client.get("/api/health")
        assert response.status_code == 200

    def test_health_response_structure(self):
        """Response must contain status, app_name, environment, supabase."""
        response = client.get("/api/health")
        data = response.json()
        assert "status" in data
        assert "app_name" in data
        assert "environment" in data
        assert "supabase" in data

    def test_health_status_is_healthy(self):
        """Server status should be 'healthy'."""
        response = client.get("/api/health")
        data = response.json()
        assert data["status"] == "healthy"

    def test_health_app_name(self):
        """App name should match configured value."""
        response = client.get("/api/health")
        data = response.json()
        assert data["app_name"] == "Lost & Found Management System"

    def test_health_supabase_connected(self):
        """When Supabase client creation succeeds, status should be 'connected'."""
        response = client.get("/api/health")
        data = response.json()
        assert data["supabase"] == "connected"

    def test_health_supabase_error(self):
        """When Supabase fails, supabase field should report the error type."""
        with patch(
            "app.api.health.get_supabase_admin_client",
            side_effect=ConnectionError("no network"),
        ):
            response = client.get("/api/health")
            data = response.json()
            assert response.status_code == 200
            assert "ConnectionError" in data["supabase"]

    def test_root_redirects_to_docs(self):
        """Root URL should redirect to /docs."""
        response = client.get("/", follow_redirects=False)
        assert response.status_code == 307
        assert "/docs" in response.headers["location"]
