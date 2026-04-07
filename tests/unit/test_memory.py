"""Unit tests for kunumi_agent_framework.core.memory."""

from __future__ import annotations

import pytest

from kunumi_agent_framework.core.memory import BasicMemory, DummyMemory


class TestBasicMemory:
    """Tests for the BasicMemory abstract base class."""

    def test_cannot_instantiate(self) -> None:
        """BasicMemory is abstract and cannot be instantiated."""
        with pytest.raises(TypeError):
            BasicMemory()  # type: ignore[abstract]

    def test_subclass_must_implement_upsert(self) -> None:
        """Subclass without upsert raises TypeError."""

        class Incomplete(BasicMemory):
            def delete(self, **kwargs):  # type: ignore[override]
                pass

            def retrieve(self, **kwargs):  # type: ignore[override]
                return []

        with pytest.raises(TypeError):
            Incomplete()  # type: ignore[abstract]

    def test_subclass_must_implement_delete(self) -> None:
        """Subclass without delete raises TypeError."""

        class Incomplete(BasicMemory):
            def upsert(self, **kwargs):  # type: ignore[override]
                pass

            def retrieve(self, **kwargs):  # type: ignore[override]
                return []

        with pytest.raises(TypeError):
            Incomplete()  # type: ignore[abstract]

    def test_subclass_must_implement_retrieve(self) -> None:
        """Subclass without retrieve raises TypeError."""

        class Incomplete(BasicMemory):
            def upsert(self, **kwargs):  # type: ignore[override]
                pass

            def delete(self, **kwargs):  # type: ignore[override]
                pass

        with pytest.raises(TypeError):
            Incomplete()  # type: ignore[abstract]

    def test_complete_subclass(self) -> None:
        """A complete subclass can be instantiated."""

        class Complete(BasicMemory):
            def upsert(self, **kwargs):  # type: ignore[override]
                pass

            def delete(self, **kwargs):  # type: ignore[override]
                pass

            def retrieve(self, **kwargs):  # type: ignore[override]
                return [{"role": "user", "content": "test"}]

        mem = Complete()
        assert mem.retrieve() == [{"role": "user", "content": "test"}]


class TestDummyMemory:
    """Tests for the DummyMemory no-op implementation."""

    def test_init_accepts_any_kwargs(self) -> None:
        """DummyMemory ignores all constructor arguments."""
        mem = DummyMemory(x=1, y="hello", z=[1, 2, 3])
        assert isinstance(mem, BasicMemory)

    def test_upsert_is_noop(self) -> None:
        """Upsert does nothing and returns None."""
        mem = DummyMemory()
        result = mem.upsert(role="user", content="hello")
        assert result is None

    def test_delete_is_noop(self) -> None:
        """Delete does nothing and returns None."""
        mem = DummyMemory()
        result = mem.delete()
        assert result is None

    def test_retrieve_returns_empty(self) -> None:
        """Retrieve always returns an empty list."""
        mem = DummyMemory()
        result = mem.retrieve()
        assert result == []
        result = mem.retrieve(context="anything", k=100)
        assert result == []

    def test_is_instance_of_basic_memory(self) -> None:
        """DummyMemory is a proper BasicMemory subclass."""
        mem = DummyMemory()
        assert isinstance(mem, BasicMemory)
