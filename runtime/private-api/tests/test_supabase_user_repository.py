from __future__ import annotations

import os
import sys
import types
from typing import Any

from app.users import repository as repository_module


class FakeResponse:
    ok = True

    def __init__(self, rows: list[dict[str, Any]] | None = None) -> None:
        self._rows = rows or []

    def json(self) -> list[dict[str, Any]]:
        return self._rows


def test_supabase_user_repository_uses_atlas_scoped_tables(monkeypatch) -> None:
    monkeypatch.setenv("SUPABASE_URL", "https://atlas-test.supabase.co")
    monkeypatch.setenv("SUPABASE_PUBLISHABLE_KEY", "sb_publishable_test")
    auth_package = types.ModuleType("app.auth")
    auth_package.__path__ = []
    auth_module = types.ModuleType("app.auth.supabase_auth")
    auth_module.supabase_publishable_key = lambda: os.getenv("SUPABASE_PUBLISHABLE_KEY", "")
    auth_module.current_access_token = lambda: "user-access-token"
    monkeypatch.setitem(sys.modules, "app.auth", auth_package)
    monkeypatch.setitem(sys.modules, "app.auth.supabase_auth", auth_module)

    calls: list[tuple[str, str]] = []

    def record(method: str):
        def request(url: str, **kwargs: Any) -> FakeResponse:
            calls.append((method, url))
            return FakeResponse([{"payload": {"draft_id": "draft-1"}, "status": "WAITING_CONFIRMATION"}])
        return request

    monkeypatch.setattr(repository_module.requests, "post", record("POST"))
    monkeypatch.setattr(repository_module.requests, "get", record("GET"))
    monkeypatch.setattr(repository_module.requests, "patch", record("PATCH"))

    repo = repository_module.SupabaseUserRepository()
    repo.add_executive_event("user-1", {"decision": "WAIT", "simulation_only": True})
    repo.list_executive_events("user-1")
    repo.add_execution_guard_event("user-1", {"decision_id": "decision-1", "status": "BLOCKED"})
    repo.list_execution_guard_events("user-1")
    draft = {
        "draft_id": "draft-1",
        "decision_id": "decision-1",
        "status": "WAITING_CONFIRMATION",
        "expires_at": "2026-12-29T03:00:00+00:00",
    }
    repo.save_trade_draft("user-1", draft)
    repo.get_trade_draft("user-1", "draft-1")
    repo.mark_trade_draft("user-1", "draft-1", "EXPIRED")

    paths = [url.removeprefix("https://atlas-test.supabase.co/rest/v1/") for _, url in calls]
    assert paths == [
        "atlas_user_demo_executive_events",
        "atlas_user_demo_executive_events",
        "atlas_execution_guard_events",
        "atlas_execution_guard_events",
        "atlas_execution_guard_drafts",
        "atlas_execution_guard_drafts",
        "atlas_execution_guard_drafts",
    ]
    assert all(method in {"GET", "POST", "PATCH"} for method, _ in calls)
