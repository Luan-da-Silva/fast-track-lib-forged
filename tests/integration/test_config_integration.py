"""Integration tests for config + agent + memory boundaries."""

from __future__ import annotations

from pathlib import Path
from typing import Any

from kunumi_agent_framework.core.agent import Agent
from kunumi_agent_framework.core.config import (
    AgentValidator,
    configure,
    get_project_root,
    load_yaml,
    resolve_conf_path,
)
from kunumi_agent_framework.core.memory import BasicMemory, DummyMemory


class TestConfigAgentIntegration:
    """Integration tests: Config → Agent."""

    def test_agent_uses_dummy_memory_by_default(self) -> None:
        """Agent with no memory arg defaults to DummyMemory."""
        agent = Agent(
            role="Integration test role",
            client_params={"model": "test:model", "temperature": 0.5},
        )
        assert isinstance(agent.memory, DummyMemory)
        assert agent.memory.retrieve() == []

    def test_agent_validator_produces_valid_config(self) -> None:
        """AgentValidator output can configure an Agent."""
        spec = AgentValidator(
            role="Test role",
            client_params={"model": "openai:gpt-4o", "temperature": 0.3},
            memory={"enable": False},
        )
        agent = Agent(
            role=spec.role,
            client_params=spec.client_params.model_dump(),
            memory=DummyMemory(),
        )
        assert agent.role == "Test role"
        assert agent.client_params.get("model") == "openai:gpt-4o"


class TestConfigPathIntegration:
    """Integration tests: Config → Path Resolution."""

    def test_configure_and_resolve(self, tmp_path: Path) -> None:
        """configure(project_root=...) makes resolve_conf_path find user files."""
        import kunumi_agent_framework.core.config as cfg_mod

        original = cfg_mod._USER_PROJECT_ROOT
        conf_dir = tmp_path / "conf"
        conf_dir.mkdir()
        (conf_dir / "integration_test.yml").write_text("status: ok")

        configure(project_root=str(tmp_path))
        path = resolve_conf_path("integration_test.yml")
        data = load_yaml(path)
        assert data["status"] == "ok"

        cfg_mod._USER_PROJECT_ROOT = original

    def test_project_root_changes_after_configure(self, tmp_path: Path) -> None:
        """get_project_root reflects the configured root."""
        import kunumi_agent_framework.core.config as cfg_mod

        original = cfg_mod._USER_PROJECT_ROOT
        configure(project_root=str(tmp_path))
        assert get_project_root() == tmp_path
        cfg_mod._USER_PROJECT_ROOT = original


class TestMemoryProtocolIntegration:
    """Integration tests: Memory protocol adherence."""

    def test_custom_memory_works_with_agent(self) -> None:
        """A custom BasicMemory subclass integrates with Agent."""
        recorded: list[dict[str, str]] = []

        class InMemory(BasicMemory):
            def upsert(self, **kwargs: Any) -> None:
                recorded.append(kwargs)

            def delete(self, **kwargs: Any) -> None:
                recorded.clear()

            def retrieve(self, **kwargs: Any) -> list[dict[str, str]]:
                return [
                    {"role": r.get("role", "user"), "content": r.get("content", "")}
                    for r in recorded
                ]

        mem = InMemory()
        agent = Agent(
            role="Memory test",
            client_params={"model": "test:model", "temperature": 0.5},
            memory=mem,
        )
        # Trigger upsert via internal state check
        mem.upsert(role="user", content="hello")
        result = mem.retrieve(context="hello")
        assert len(result) >= 1
        assert result[0]["content"] == "hello"

        agent.clear_memory()
        assert mem.retrieve() == []
