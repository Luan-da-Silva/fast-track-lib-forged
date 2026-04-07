"""Unit tests for kunumi_agent_framework.core.agent."""

from __future__ import annotations

from unittest.mock import MagicMock

import pytest

from kunumi_agent_framework.core.agent import (
    Agent,
    BucketStats,
    ThompsonBandit,
    ThresholdFilter,
    ToolBandit,
    WorkingMemory,
    prepare_lrm_config,
    serialization_checker,
)
from kunumi_agent_framework.core.memory import DummyMemory

# ── BucketStats ───────────────────────────────────────────────────────────


class TestBucketStats:
    """Tests for BucketStats dataclass."""

    def test_defaults(self) -> None:
        """Default calls and successes are zero."""
        stats = BucketStats()
        assert stats.calls == 0
        assert stats.successes == 0

    def test_success_rate_no_calls(self) -> None:
        """Success rate defaults to 0.5 when no calls."""
        stats = BucketStats()
        assert stats.success_rate == 0.5

    def test_success_rate_with_calls(self) -> None:
        """Success rate is computed correctly."""
        stats = BucketStats(calls=10, successes=7)
        assert stats.success_rate == pytest.approx(0.7)


# ── ToolBandit ────────────────────────────────────────────────────────────


class TestToolBandit:
    """Tests for the UCB1 ToolBandit."""

    def test_initial_should_call_true(self) -> None:
        """With no history, UCB1 returns inf → should_call is True."""
        bandit = ToolBandit(n_buckets=5)
        assert bandit.should_call(0.5) is True

    def test_update_and_query(self) -> None:
        """After updates, bandit adjusts decisions."""
        bandit = ToolBandit(n_buckets=5)
        for _ in range(20):
            bandit.update(0.1, success=False)
        # Low scores with all failures should eventually reduce confidence
        # but UCB still explores
        result = bandit.should_call(0.1)
        assert isinstance(result, bool)

    def test_learned_threshold(self) -> None:
        """learned_threshold returns a float in [0, 1]."""
        bandit = ToolBandit(n_buckets=5)
        threshold = bandit.learned_threshold()
        assert 0.0 <= threshold <= 1.0

    def test_bucket_index_bounds(self) -> None:
        """Bucket index is clamped to [0, n_buckets-1]."""
        bandit = ToolBandit(n_buckets=5)
        assert bandit._bucket_index(0.0) == 0
        assert bandit._bucket_index(0.99) == 4
        assert bandit._bucket_index(1.0) == 4  # clamped


# ── ThompsonBandit ────────────────────────────────────────────────────────


class TestThompsonBandit:
    """Tests for the ThompsonBandit."""

    def test_should_call_returns_bool(self) -> None:
        """should_call always returns bool."""
        bandit = ThompsonBandit(n_buckets=5)
        result = bandit.should_call(0.5)
        assert isinstance(result, bool)

    def test_update_increments(self) -> None:
        """Update correctly increments stats."""
        bandit = ThompsonBandit(n_buckets=5)
        bandit.update(0.5, success=True)
        bucket = bandit._bucket_index(0.5)
        assert bandit.buckets[bucket].calls == 1
        assert bandit.buckets[bucket].successes == 1

    def test_learned_threshold(self) -> None:
        """learned_threshold returns a float in [0, 1]."""
        bandit = ThompsonBandit(n_buckets=5)
        threshold = bandit.learned_threshold()
        assert 0.0 <= threshold <= 1.0


# ── ThresholdFilter ───────────────────────────────────────────────────────


class TestThresholdFilter:
    """Tests for ThresholdFilter."""

    def test_above_threshold(self) -> None:
        """Scores above threshold return True."""
        f = ThresholdFilter(threshold=0.5)
        assert f.should_call(0.7) is True

    def test_below_threshold(self) -> None:
        """Scores below threshold return False."""
        f = ThresholdFilter(threshold=0.5)
        assert f.should_call(0.3) is False

    def test_at_threshold(self) -> None:
        """Score equal to threshold returns True."""
        f = ThresholdFilter(threshold=0.5)
        assert f.should_call(0.5) is True


# ── WorkingMemory ─────────────────────────────────────────────────────────


class TestWorkingMemory:
    """Tests for WorkingMemory."""

    def test_init_copies(self) -> None:
        """WorkingMemory deep-copies the input messages."""
        msgs = [{"role": "user", "content": "hi"}]
        wm = WorkingMemory(msgs)
        msgs[0]["content"] = "modified"
        assert wm.messages[0]["content"] == "hi"

    def test_append(self) -> None:
        """Append adds a message."""
        wm = WorkingMemory([])
        wm.append({"role": "user", "content": "hello"})
        assert len(wm.to_list()) == 1

    def test_extend(self) -> None:
        """Extend adds multiple messages."""
        wm = WorkingMemory([])
        wm.extend([{"role": "a", "content": "1"}, {"role": "b", "content": "2"}])
        assert len(wm.to_list()) == 2

    def test_to_list(self) -> None:
        """to_list returns the internal message list."""
        msgs = [{"role": "system", "content": "sys"}]
        wm = WorkingMemory(msgs)
        assert wm.to_list()[0]["role"] == "system"


# ── prepare_lrm_config ───────────────────────────────────────────────────


class TestPrepareLrmConfig:
    """Tests for prepare_lrm_config."""

    def test_non_reasoning_model_keeps_temperature(self) -> None:
        """Normal models keep temperature."""
        config = {"model": "openai:gpt-4", "temperature": 0.7}
        result = prepare_lrm_config(config)
        assert "temperature" in result

    def test_reasoning_model_removes_temperature(self) -> None:
        """Azure reasoning models have temperature removed."""
        config = {"model": "azure:o1-preview:2024-01-01", "temperature": 0.7}
        result = prepare_lrm_config(config)
        assert "temperature" not in result

    def test_empty_model(self) -> None:
        """Empty model string doesn't crash."""
        config = {"model": "", "temperature": 0.5}
        result = prepare_lrm_config(config)
        assert "temperature" in result


# ── serialization_checker ─────────────────────────────────────────────────


class TestSerializationChecker:
    """Tests for serialization_checker."""

    def test_serializable_object(self) -> None:
        """Simple objects are serializable."""
        assert serialization_checker(42) is True
        assert serialization_checker("hello") is True
        assert serialization_checker([1, 2, 3]) is True

    def test_non_serializable_object(self) -> None:
        """Lambda functions are not serializable."""
        assert serialization_checker(lambda: None) is False


# ── Agent ─────────────────────────────────────────────────────────────────


class TestAgent:
    """Tests for the Agent class."""

    def test_init_with_dummy_memory(self) -> None:
        """Agent initialises with DummyMemory when no memory provided."""
        agent = Agent(
            role="Test role",
            client_params={"model": "test:model", "temperature": 0.5},
        )
        assert isinstance(agent.memory, DummyMemory)
        assert agent.role == "Test role"

    def test_init_with_explicit_memory(self) -> None:
        """Agent uses provided memory instance."""
        mem = DummyMemory()
        agent = Agent(
            role="Test role",
            client_params={"model": "test:model", "temperature": 0.5},
            memory=mem,
        )
        assert agent.memory is mem

    def test_messages_contain_system(self) -> None:
        """Agent creates a system message from the role."""
        agent = Agent(
            role="You are a test bot",
            client_params={"model": "test:model", "temperature": 0.5},
        )
        assert agent.messages[0]["role"] == "system"
        assert "test bot" in agent.messages[0]["content"]

    def test_select_tools_no_toolbox(self) -> None:
        """_select_tools returns None without a toolbox."""
        agent = Agent(
            role="Test",
            client_params={"model": "test:model", "temperature": 0.5},
        )
        assert agent._select_tools("query") is None

    def test_use_tool_not_found(self) -> None:
        """use_tool raises ValueError for unknown tools."""
        agent = Agent(
            role="Test",
            client_params={"model": "test:model", "temperature": 0.5},
        )
        with pytest.raises(ValueError, match="not found"):
            agent.use_tool("nonexistent_tool")

    def test_clear_memory(self) -> None:
        """clear_memory calls memory.delete()."""
        mem = MagicMock(spec=DummyMemory)
        mem.retrieve.return_value = []
        agent = Agent(
            role="Test",
            client_params={"model": "test:model", "temperature": 0.5},
            memory=mem,
        )
        agent.clear_memory()
        mem.delete.assert_called_once()
