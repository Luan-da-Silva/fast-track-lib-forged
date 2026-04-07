"""Unit tests for kunumi_agent_framework.core.action."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from kunumi_agent_framework.core.action import Action, action


@dataclass
class MockBoard:
    """Mock blackboard for tests."""

    a: int = 10
    b: int = 20
    task: str = "test_task"
    answer: str | None = None
    error: str | None = None
    result: Any = None


class TestAction:
    """Tests for the Action class."""

    def test_auto_wire_from_signature(self) -> None:
        """Action resolves args from blackboard matching param names."""

        def add(a: int, b: int) -> int:
            return a + b

        bb = MockBoard(a=3, b=7)
        act = Action(target=add, blackboard=bb, outputs=["result"])
        result = act.update()
        assert result is not None
        assert bb.result == 10

    def test_explicit_inputs_dict(self) -> None:
        """Action resolves args from explicit dict mapping."""

        def multiply(x: int, y: int) -> int:
            return x * y

        bb = MockBoard(a=5, b=6)
        act = Action(
            target=multiply,
            blackboard=bb,
            inputs={"x": "a", "y": "b"},
            outputs=["result"],
        )
        result = act.update()
        assert result is not None
        assert bb.result == 30

    def test_explicit_inputs_list(self) -> None:
        """Action resolves positional args from explicit list."""

        def sub(x: int, y: int) -> int:
            return x - y

        bb = MockBoard(a=10, b=3)
        act = Action(
            target=sub,
            blackboard=bb,
            inputs=["a", "b"],
            outputs=["result"],
        )
        result = act.update()
        assert result is not None
        assert bb.result == 7

    def test_write_result_default(self) -> None:
        """Without outputs, result is written to bb.<name>."""

        def compute(a: int) -> int:
            return a * 2

        bb = MockBoard(a=5)
        act = Action(target=compute, blackboard=bb, name="my_result")
        act.update()
        assert getattr(bb, "my_result") == 10

    def test_write_result_tuple(self) -> None:
        """Multiple outputs from tuple return."""

        def divmod_func(a: int, b: int) -> tuple[int, int]:
            return a // b, a % b

        bb = MockBoard(a=17, b=5)
        act = Action(
            target=divmod_func,
            blackboard=bb,
            outputs=["quotient", "remainder"],
        )
        act.update()
        assert getattr(bb, "quotient") == 3
        assert getattr(bb, "remainder") == 2

    def test_none_return_means_failure(self) -> None:
        """A target returning None signals failure."""

        def return_none(a: int) -> None:
            return None

        bb = MockBoard(a=1)
        act = Action(target=return_none, blackboard=bb)
        result = act.update()
        assert result is None

    def test_exception_sets_error(self) -> None:
        """An exception in target sets bb.error."""

        def bad_func(a: int) -> int:
            raise ValueError("boom")

        bb = MockBoard(a=1)
        act = Action(target=bad_func, blackboard=bb)
        result = act.update()
        assert result is None
        assert "boom" in bb.error  # type: ignore[operator]

    def test_missing_param_raises(self) -> None:
        """Resolving a param not on the blackboard raises AttributeError."""

        def needs_xyz(xyz: int) -> int:
            return xyz

        bb = MockBoard()
        act = Action(target=needs_xyz, blackboard=bb)
        result = act.update()
        assert result is None
        assert bb.error is not None

    def test_name_defaults_to_func_name(self) -> None:
        """Action name defaults to target function name."""

        def my_func(a: int) -> int:
            return a

        act = Action(target=my_func, blackboard=MockBoard())
        assert act.name == "my_func"

    def test_custom_name(self) -> None:
        """Action uses provided name."""

        def f(a: int) -> int:
            return a

        act = Action(target=f, blackboard=MockBoard(), name="custom")
        assert act.name == "custom"


class TestActionDecorator:
    """Tests for the @action decorator."""

    def test_creates_subclass(self) -> None:
        """@action creates an Action subclass."""

        @action()
        def adder(a: int, b: int) -> int:
            return a + b

        assert issubclass(adder, Action)

    def test_subclass_works(self) -> None:
        """The created subclass can be instantiated and run."""

        @action(outputs=["result"])
        def double(a: int) -> int:
            return a * 2

        bb = MockBoard(a=7)
        node = double(bb)
        node.update()
        assert bb.result == 14

    def test_custom_name(self) -> None:
        """@action(name=...) sets the class name."""

        @action(name="my_op")
        def op(a: int) -> int:
            return a

        assert op.__name__ == "my_op"

    def test_with_inputs(self) -> None:
        """@action with explicit inputs mapping."""

        @action(inputs={"x": "a"}, outputs=["result"])
        def square(x: int) -> int:
            return x * x

        bb = MockBoard(a=4)
        node = square(bb)
        node.update()
        assert bb.result == 16
