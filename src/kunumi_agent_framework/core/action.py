"""``py_trees`` Action behaviour and ``@action`` decorator.

The :class:`Action` class wraps any callable into a ``py_trees``
``Behaviour`` node, auto-wiring parameters from a blackboard dataclass.
The :func:`action` decorator turns a plain function or callable instance
into a first-class ``Behaviour`` subclass.
"""

from __future__ import annotations

import inspect
from collections.abc import Callable
from typing import Any

from loguru import logger

__all__: list[str] = ["Action", "action"]


class Action:
    """Generic node that wraps any callable into a Behaviour.

    Provides auto-wired argument resolution from a blackboard dataclass
    and write-back of return values.

    Parameters
    ----------
    target : Callable
        The callable to execute on each ``update()`` tick.
    blackboard : Any
        Dataclass or object whose attributes are read/written.
    name : str or None
        Node name (defaults to the callable's ``__name__``).
    inputs : list or dict or None
        Explicit input mapping.  ``None`` → auto-wire from signature.
    outputs : list or None
        Attribute names to write the return value(s) to.
    """

    def __init__(
        self,
        target: Callable[..., Any],
        blackboard: Any,
        name: str | None = None,
        inputs: list[str] | dict[str, str] | None = None,
        outputs: list[str] | None = None,
    ) -> None:
        node_name = name or getattr(target, "__name__", type(target).__name__.lower())
        self.name = node_name
        self.target = target
        self.bb = blackboard
        self.inputs = inputs
        self.outputs = outputs

    def _resolve_args(self) -> list[Any] | dict[str, Any]:
        """Resolve arguments from the blackboard.

        Returns
        -------
        list or dict
            Positional or keyword arguments.

        Raises
        ------
        AttributeError
            If a required parameter is not on the blackboard.
        """
        if self.inputs is None:
            sig = inspect.signature(self.target)
            kwargs: dict[str, Any] = {}
            for param_name, param in sig.parameters.items():
                if param.default is inspect.Parameter.empty:
                    if hasattr(self.bb, param_name):
                        kwargs[param_name] = getattr(self.bb, param_name)
                    else:
                        raise AttributeError(
                            f"Action '{self.name}': required parameter "
                            f"'{param_name}' not found on blackboard"
                        )
            return kwargs
        if isinstance(self.inputs, list):
            return [getattr(self.bb, key) for key in self.inputs]
        return {param: getattr(self.bb, key) for param, key in self.inputs.items()}

    def _write_result(self, result: Any) -> None:
        """Write the callable's return value(s) to the blackboard.

        Parameters
        ----------
        result : Any
            Return value from the target callable.
        """
        if self.outputs is not None:
            if not isinstance(result, tuple):
                result = (result,)
            for key, value in zip(self.outputs, result):
                setattr(self.bb, key, value)
        else:
            setattr(self.bb, str(self.name), result)

    def update(self) -> Any:
        """Execute the target callable (``py_trees`` tick entry point).

        Returns
        -------
        Any
            SUCCESS or FAILURE status.
        """
        try:
            args = self._resolve_args()
            if isinstance(args, list):
                result = self.target(*args)
            else:
                result = self.target(**args)
            if result is None:
                return None
            self._write_result(result)
            return result
        except Exception as e:
            logger.error("Action '{}' failed: {}", self.name, e)
            self.bb.error = str(e)
            return None


def action(
    name: str | None = None,
    inputs: list[str] | dict[str, str] | None = None,
    outputs: list[str] | None = None,
) -> Callable[[Callable[..., Any]], type]:
    """Turn a callable into an Action subclass via decoration.

    Parameters
    ----------
    name : str or None
        Node name (defaults to the callable's ``__name__``).
    inputs : list or dict or None
        * ``None`` → auto-wire from signature (param names = blackboard keys).
        * ``list``  → pull keys from blackboard, pass positionally.
        * ``dict``  → mapping ``{param_name: blackboard_key}``.
    outputs : list or None
        * ``None`` → single return written to ``bb.<name>``.
        * ``list``  → tuple return unpacked positionally to those keys.

    Returns
    -------
    type
        A class derived from Action.
    """

    def wrap(target: Callable[..., Any]) -> type:
        raw_name: str = getattr(target, "__name__", "action")
        node_name: str = name if name is not None else raw_name

        class WrappedAction(Action):
            """Dynamically created Action subclass."""

            def __init__(self, blackboard: Any, **kwargs: Any) -> None:
                super().__init__(
                    target=target,
                    blackboard=blackboard,
                    name=node_name,
                    inputs=inputs,
                    outputs=outputs,
                )

        WrappedAction.__name__ = node_name
        WrappedAction.__qualname__ = node_name
        return WrappedAction

    return wrap
