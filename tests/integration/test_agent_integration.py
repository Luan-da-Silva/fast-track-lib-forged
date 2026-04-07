"""Integration tests for agent + memory + config + react boundaries."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any
from unittest.mock import MagicMock, patch

from kunumi_agent_framework.core.action import Action
from kunumi_agent_framework.core.agent import (
    Agent,
    ToolBox,
    Worker,
)
from kunumi_agent_framework.core.config import (
    AgentValidator,
)
from kunumi_agent_framework.core.memory import BasicMemory, DummyMemory
from kunumi_agent_framework.core.react import React
from kunumi_agent_framework.core.skills import ToolBoxProtocol


class TestAgentMemoryIntegration:
    """Test Agent + Memory integration."""

    def test_agent_answer_with_mock_llm(self) -> None:
        """Agent.answer uses memory and LLM client."""
        mock_message = MagicMock()
        mock_message.content = "Hello! I'm your assistant."
        mock_choice = MagicMock()
        mock_choice.message = mock_message
        mock_response = MagicMock()
        mock_response.choices = [mock_choice]

        mock_client = MagicMock()
        mock_client.chat.completions.create.return_value = mock_response

        with patch("kunumi_agent_framework.core.agent.get_client", return_value=mock_client):
            agent = Agent(
                role="You are a test agent",
                client_params={"model": "test:model", "temperature": 0.5},
                memory=DummyMemory(),
            )
            result = agent.answer("Hello!")
            assert result == "Hello! I'm your assistant."

    def test_agent_with_custom_memory_backend(self) -> None:
        """Agent integrates with a custom BasicMemory subclass."""
        stored: list[dict[str, str]] = []

        class ListMemory(BasicMemory):
            def upsert(self, **kwargs: Any) -> None:
                stored.append(kwargs)

            def delete(self, **kwargs: Any) -> None:
                stored.clear()

            def retrieve(self, **kwargs: Any) -> list[dict[str, str]]:
                return [{"role": "user", "content": "remembered"}]

        mock_message = MagicMock()
        mock_message.content = "OK"
        mock_choice = MagicMock()
        mock_choice.message = mock_message
        mock_response = MagicMock()
        mock_response.choices = [mock_choice]

        mock_client = MagicMock()
        mock_client.chat.completions.create.return_value = mock_response

        with patch("kunumi_agent_framework.core.agent.get_client", return_value=mock_client):
            mem = ListMemory()
            agent = Agent(
                role="Test",
                client_params={"model": "test:model", "temperature": 0.5},
                memory=mem,
            )
            agent.answer("Hi")
            assert len(stored) >= 2  # upsert for user + assistant


class TestActionIntegration:
    """Test Action + blackboard integration."""

    def test_action_chain(self) -> None:
        """Two Actions sharing a blackboard pass data correctly."""

        @dataclass
        class Board:
            x: int = 0
            doubled: int = 0
            result: int = 0
            error: str | None = None

        def double(x: int) -> int:
            return x * 2

        def add_ten(doubled: int) -> int:
            return doubled + 10

        bb = Board(x=5)
        a1 = Action(target=double, blackboard=bb, outputs=["doubled"])
        a2 = Action(target=add_ten, blackboard=bb, outputs=["result"])

        a1.update()
        assert bb.doubled == 10
        a2.update()
        assert bb.result == 20


class TestReactIntegration:
    """Test React + Agent integration."""

    def test_react_execute_tool_chain(self) -> None:
        """React._execute_tool chains tool results."""
        agent = MagicMock()
        agent.use_tool.return_value = "42"
        react = React(agent=agent, rounds=3)

        text = "Tool: calculator\nquery: 2+2"
        result = react._execute_tool(text)
        assert "Observation: 42" in result  # type: ignore[operator]


class TestValidatorIntegration:
    """Test validators produce configs usable by Agent."""

    def test_full_validator_pipeline(self) -> None:
        """AgentValidator → Agent creation pipeline."""
        spec = AgentValidator(
            role="Integration test role",
            client_params={"model": "openai:gpt-4", "temperature": 0.2},
            memory={"enable": False},
            skills=["search"],
        )

        agent = Agent(
            role=spec.role,
            client_params=spec.client_params.model_dump(),
            memory=DummyMemory(),
        )
        assert agent.role == "Integration test role"
        assert agent.client_params.get("model") == "openai:gpt-4"


class TestWorkerIntegration:
    """Test Worker + LLM client integration."""

    def test_worker_tool_call_flow(self) -> None:
        """Worker handles tool calls then stop."""
        # First call: tool_calls finish reason
        tc = MagicMock()
        tc.function.name = "search"
        tc.function.arguments = '{"q": "test"}'
        msg1 = MagicMock()
        msg1.content = None
        msg1.tool_calls = [tc]
        choice1 = MagicMock()
        choice1.message = msg1
        choice1.finish_reason = "tool_calls"
        resp1 = MagicMock()
        resp1.choices = [choice1]

        # Second call: stop
        msg2 = MagicMock()
        msg2.content = "Found results"
        choice2 = MagicMock()
        choice2.message = msg2
        choice2.finish_reason = "stop"
        resp2 = MagicMock()
        resp2.choices = [choice2]

        mock_client = MagicMock()
        mock_client.chat.completions.create.side_effect = [resp1, resp2]

        mock_tools = MagicMock()
        mock_tools.tools.return_value = [{"type": "function"}]
        mock_tools.execute_tool.return_value = (None, [{"role": "tool", "content": "result"}])

        with patch("kunumi_agent_framework.core.agent.get_client", return_value=mock_client):
            worker = Worker()
            answer, tools_used = worker.run(
                messages=[{"role": "user", "content": "test"}],
                tools=mock_tools,
                client_params={"model": "test:model"},
            )
            assert answer == "Found results"
            assert tools_used is True

    def test_worker_length_continuation(self) -> None:
        """Worker handles 'length' finish reason with continuation."""
        # First call: truncated
        msg1 = MagicMock()
        msg1.content = "Partial..."
        choice1 = MagicMock()
        choice1.message = msg1
        choice1.finish_reason = "length"
        resp1 = MagicMock()
        resp1.choices = [choice1]

        # Second call: stop
        msg2 = MagicMock()
        msg2.content = "Complete answer"
        choice2 = MagicMock()
        choice2.message = msg2
        choice2.finish_reason = "stop"
        resp2 = MagicMock()
        resp2.choices = [choice2]

        mock_client = MagicMock()
        mock_client.chat.completions.create.side_effect = [resp1, resp2]

        with patch("kunumi_agent_framework.core.agent.get_client", return_value=mock_client):
            worker = Worker()
            answer, tools_used = worker.run(
                messages=[{"role": "user", "content": "test"}],
                tools=None,
                client_params={"model": "test:model"},
            )
            assert answer == "Complete answer"
            assert tools_used is False


class TestSkillProtocolIntegration:
    """Test ToolBoxProtocol conformance."""

    def test_toolbox_satisfies_protocol(self) -> None:
        """ToolBox satisfies ToolBoxProtocol."""
        tb = ToolBox()
        assert isinstance(tb, ToolBoxProtocol)
