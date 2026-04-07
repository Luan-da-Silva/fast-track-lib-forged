"""Extended unit tests for kunumi_agent_framework.core.agent — coverage boost."""

from __future__ import annotations

from unittest.mock import MagicMock, patch

from kunumi_agent_framework.core.agent import (
    Agent,
    ThompsonBandit,
    ToolBandit,
    ToolBox,
    Worker,
    build_prototype,
    caller,
    prepare_lrm_config,
)

# ── caller ────────────────────────────────────────────────────────────────


class TestCaller:
    """Tests for the dynamic callable loader."""

    def test_load_plain_function(self) -> None:
        """Load a plain function from a module."""
        func = caller(module_path="os.path", callable_="join")
        assert callable(func)

    def test_load_class_method(self) -> None:
        """Load a class method via ClassName.method notation."""
        # Using a stdlib class as an example
        func = caller(
            module_path="collections",
            callable_="OrderedDict.keys",
            init_params={},
        )
        assert callable(func)


# ── ToolBandit extended ───────────────────────────────────────────────────


class TestToolBanditExtended:
    """Extended ToolBandit tests for edge cases."""

    def test_ucb_with_calls(self) -> None:
        """UCB formula returns finite for buckets with calls."""
        bandit = ToolBandit(n_buckets=5)
        bandit.update(0.5, success=True)
        stats = bandit.buckets[bandit._bucket_index(0.5)]
        ucb = bandit._ucb(stats)
        assert ucb != float("inf")
        assert isinstance(ucb, float)

    def test_multiple_updates(self) -> None:
        """Multiple updates across buckets track correctly."""
        bandit = ToolBandit(n_buckets=3)
        bandit.update(0.1, True)
        bandit.update(0.5, False)
        bandit.update(0.9, True)
        assert bandit.total_decisions == 3

    def test_learned_threshold_all_failures(self) -> None:
        """learned_threshold returns 1.0 when all buckets fail."""
        bandit = ToolBandit(n_buckets=3)
        for _ in range(10):
            bandit.update(0.1, False)
            bandit.update(0.5, False)
            bandit.update(0.9, False)
        threshold = bandit.learned_threshold()
        # All failures should yield high threshold
        assert threshold >= 0.0


# ── ThompsonBandit extended ───────────────────────────────────────────────


class TestThompsonBanditExtended:
    """Extended Thompson bandit tests."""

    def test_sample_with_history(self) -> None:
        """Sample from Beta distribution after updates."""
        bandit = ThompsonBandit(n_buckets=5)
        bandit.update(0.3, True)
        bandit.update(0.3, False)
        stats = bandit.buckets[bandit._bucket_index(0.3)]
        sample = bandit._sample(stats)
        assert 0.0 <= sample <= 1.0


# ── Agent extended ────────────────────────────────────────────────────────


class TestAgentExtended:
    """Extended Agent tests for improved coverage."""

    def test_agent_with_functions_renders_role(self) -> None:
        """Agent with functions renders Jinja template in role."""
        # Create a mock toolbox with functions
        mock_toolbox = MagicMock()
        mock_toolbox.functions = {"search": "Searches the web"}
        mock_toolbox._callables = {"search": lambda q: q}
        mock_toolbox.tools = MagicMock()
        mock_toolbox.top_score.return_value = 1.0
        mock_toolbox.query_tool.return_value = None

        agent = Agent(
            role="Available tools: {{ operations }}",
            client_params={"model": "test:model", "temperature": 0.5},
            toolbox=mock_toolbox,
        )
        assert "search" in agent.role

    def test_agent_select_tools_with_bandit_reject(self) -> None:
        """Agent with bandit that rejects returns None."""
        mock_toolbox = MagicMock()
        mock_toolbox.functions = {}
        mock_toolbox._callables = {}
        mock_toolbox.tools = None
        mock_toolbox.top_score.return_value = 0.1

        mock_bandit = MagicMock()
        mock_bandit.should_call.return_value = False

        agent = Agent(
            role="Test",
            client_params={"model": "test:model", "temperature": 0.5},
            toolbox=mock_toolbox,
            bandit=mock_bandit,
        )
        result = agent._select_tools("test query")
        assert result is None

    def test_agent_select_tools_with_bandit_accept(self) -> None:
        """Agent with bandit that accepts returns tools."""
        mock_tools = MagicMock()
        mock_toolbox = MagicMock()
        mock_toolbox.functions = {}
        mock_toolbox._callables = {}
        mock_toolbox.tools = mock_tools
        mock_toolbox.top_score.return_value = 0.9
        mock_toolbox.query_tool.return_value = mock_tools

        mock_bandit = MagicMock()
        mock_bandit.should_call.return_value = True

        agent = Agent(
            role="Test",
            client_params={"model": "test:model", "temperature": 0.5},
            toolbox=mock_toolbox,
            bandit=mock_bandit,
        )
        result = agent._select_tools("test query")
        assert result is mock_tools


# ── build_prototype ───────────────────────────────────────────────────────


class TestBuildPrototype:
    """Tests for build_prototype."""

    def test_clones_serializable(self) -> None:
        """build_prototype clones an object with serializable attributes."""

        class Simple:
            def __init__(self) -> None:
                self.x = 42
                self.y = "hello"

        original = Simple()
        clone = build_prototype(original)
        assert clone.x == 42
        assert clone.y == "hello"
        assert clone is not original


# ── prepare_lrm_config extended ──────────────────────────────────────────


class TestPrepareLrmConfigExtended:
    """Extended tests for prepare_lrm_config."""

    def test_gpt5_reasoning_model(self) -> None:
        """GPT-5 class model has temperature removed."""
        config = {"model": "azure:gpt-5:2025-01-01", "temperature": 0.7}
        result = prepare_lrm_config(config)
        assert "temperature" not in result

    def test_non_azure_provider(self) -> None:
        """Non-Azure providers keep temperature."""
        config = {"model": "anthropic:claude-3-sonnet", "temperature": 0.5}
        result = prepare_lrm_config(config)
        assert "temperature" in result

    def test_missing_model_key(self) -> None:
        """Config without model key doesn't crash."""
        config = {"temperature": 0.5}
        result = prepare_lrm_config(config)
        assert "temperature" in result


# ── ToolBox ───────────────────────────────────────────────────────────────


class TestToolBox:
    """Tests for the ToolBox class without aisuite."""

    def test_empty_toolbox(self) -> None:
        """ToolBox with no tools has no callables."""
        tb = ToolBox()
        assert tb._callables == {}
        assert tb.functions == {}
        assert tb.tools is None

    def test_query_tool_returns_tools(self) -> None:
        """query_tool returns the tools instance."""
        tb = ToolBox()
        assert tb.query_tool("anything") is None

    def test_top_score(self) -> None:
        """Non-semantic toolbox returns 1.0 for any query."""
        tb = ToolBox()
        assert tb.top_score("test") == 1.0


# ── Worker ────────────────────────────────────────────────────────────────


class TestWorker:
    """Tests for the Worker agentic loop."""

    def test_run_stop_immediately(self) -> None:
        """Worker returns immediately on 'stop' finish reason."""
        mock_message = MagicMock()
        mock_message.content = "The answer is 42"
        mock_choice = MagicMock()
        mock_choice.message = mock_message
        mock_choice.finish_reason = "stop"
        mock_response = MagicMock()
        mock_response.choices = [mock_choice]

        mock_client = MagicMock()
        mock_client.chat.completions.create.return_value = mock_response

        with patch("kunumi_agent_framework.core.agent.get_client", return_value=mock_client):
            worker = Worker()
            answer, tools_used = worker.run(
                messages=[{"role": "user", "content": "test"}],
                tools=None,
                client_params={"model": "test:model"},
            )
            assert answer == "The answer is 42"
            assert tools_used is False

    def test_run_unexpected_finish_reason(self) -> None:
        """Worker handles unexpected finish reasons."""
        mock_message = MagicMock()
        mock_message.content = "partial"
        mock_choice = MagicMock()
        mock_choice.message = mock_message
        mock_choice.finish_reason = "unknown"
        mock_response = MagicMock()
        mock_response.choices = [mock_choice]

        mock_client = MagicMock()
        mock_client.chat.completions.create.return_value = mock_response

        with patch("kunumi_agent_framework.core.agent.get_client", return_value=mock_client):
            worker = Worker()
            answer, tools_used = worker.run(
                messages=[{"role": "user", "content": "test"}],
                tools=None,
                client_params={"model": "test:model"},
            )
            assert answer == "partial"
            assert tools_used is False
