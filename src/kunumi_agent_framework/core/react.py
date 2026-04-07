"""ReAct (Reasoning + Acting) loop implementation.

The :class:`React` class wraps an :class:`~kunumi_agent_framework.core.agent.Agent`
in a ``py_trees`` behaviour tree that alternates between *thinking*
(agent answer) and *acting* (tool execution) until a final answer is
detected or the round budget is exhausted.
"""

from __future__ import annotations

import ast
import re
from dataclasses import dataclass, field
from typing import Any

from loguru import logger

__all__: list[str] = ["React", "react_parser", "ANSWER_RX"]

# ---------------------------------------------------------------------------
# Compiled regex for final-answer detection
# ---------------------------------------------------------------------------
ANSWER_RX: re.Pattern[str] = re.compile(
    r"(?:\*\*\s*)?\b(?:final\s+answer|answer)\b\s*(?:\*\*)?\s*:\s*(.*)",
    re.IGNORECASE | re.DOTALL,
)


# ---------------------------------------------------------------------------
# ReAct parser
# ---------------------------------------------------------------------------
def react_parser(text: str) -> dict[str, Any]:
    """Parse a ReAct-style tool invocation from LLM output.

    Expected format::

        Tool: <tool_name>
        key1: value1
        key2: value2

    Parameters
    ----------
    text : str
        Raw LLM output.

    Returns
    -------
    dict[str, Any]
        ``{"tool": <name>, "kwargs": {<parsed args>}}`` or ``{}``
        if no tool call was found.
    """
    block_re = re.compile(
        r"(?imx)^"
        r"\s*tool\s*:\s*(?P<tool>[^\r\n]+)"
        r"(?:\r?\n"
        r"(?P<args>"
        r"(?:\s*[^:\r\n]+\s*:\s*.+(?:\r?\n|$))+"
        r")"
        r")?"
    )

    m = block_re.search(text)
    if not m:
        return {}

    tool_name = m.group("tool").strip()
    if len(tool_name) >= 2 and tool_name[0] == tool_name[-1] and tool_name[0] in ("'", '"'):
        tool_name = tool_name[1:-1]

    args_block = m.group("args") or ""

    # Special-case: conversation_tool
    if tool_name == "conversation_tool":
        answer_match = re.search(r"answer\s*:\s*(.*)", args_block, re.DOTALL)
        if answer_match:
            answer_value = answer_match.group(1).strip()
            if answer_value and answer_value[0] in ("'", '"'):
                answer_value = answer_value[1:]
            if answer_value and answer_value[-1] in ("'", '"'):
                answer_value = answer_value[:-1]
            return {"tool": tool_name, "kwargs": {"answer": answer_value}}
        return {"tool": tool_name, "kwargs": {}}

    kv_re = re.compile(r"(?m)^\s*([^:\r\n]+?)\s*:\s*(.+)$")
    raw_kwargs = {k.strip(): v.strip() for k, v in kv_re.findall(args_block)}

    kwargs: dict[str, Any] = {}
    for k, v in raw_kwargs.items():
        try:
            parsed: Any = ast.literal_eval(v)
        except (ValueError, SyntaxError):
            if len(v) >= 2 and v[0] == v[-1] and v[0] in ("'", '"'):
                parsed = v[1:-1]
            else:
                parsed = v
        kwargs[k] = parsed

    return {"tool": tool_name, "kwargs": kwargs}


# ---------------------------------------------------------------------------
# Blackboard dataclass
# ---------------------------------------------------------------------------
@dataclass
class _Board:
    """Minimal blackboard for the ReAct behaviour tree."""

    task: str
    answer: str | None = field(default=None)


# ---------------------------------------------------------------------------
# React class
# ---------------------------------------------------------------------------
class React:
    """ReAct loop wrapping an Agent in a ``py_trees`` behaviour tree.

    Parameters
    ----------
    agent : Agent
        The agent instance to drive.
    rounds : int
        Maximum number of think → act rounds.
    """

    def __init__(self, agent: Any, rounds: int = 10) -> None:
        self.agent = agent
        self.rounds = rounds

    def _execute_tool(self, answer: str) -> str | None:
        """Execute a tool parsed from the agent's answer.

        Parameters
        ----------
        answer : str
            Raw agent output.

        Returns
        -------
        str or None
            Updated prompt with observation, or ``None`` if finished.
        """
        if ANSWER_RX.search(answer):
            logger.info("Final answer detected, stopping.")
            return None
        parsed = react_parser(answer)
        if not parsed:
            logger.warning("No tool call or final answer parsed from response.")
            return None
        logger.info("Calling tool '{}' with {}", parsed["tool"], parsed["kwargs"])
        try:
            obs = self.agent.use_tool(parsed["tool"], parsed["kwargs"])
        except Exception as e:
            obs = f"Error: {e}"
            logger.error("Tool '{}' raised: {}", parsed["tool"], e)
        logger.debug("Observation: {}", obs)
        return f"{answer}\nObservation: {obs}"

    def answer(self, task: str) -> str | None:
        """Run the full ReAct loop for *task*.

        Parameters
        ----------
        task : str
            User question or instruction.

        Returns
        -------
        str or None
            Final answer text, or the last partial answer if rounds
            are exhausted.
        """
        import py_trees

        from kunumi_agent_framework.core.action import Action

        logger.info("ReAct started | rounds={} | task='{}'", self.rounds, task[:80])
        bb = _Board(task=task)
        tree = py_trees.trees.BehaviourTree(
            py_trees.composites.Sequence(
                "react",
                memory=True,
                children=[
                    Action(self.agent.answer, bb, outputs=["answer"]),
                    Action(self._execute_tool, bb, inputs={"answer": "answer"}, outputs=["task"]),
                ],
            )
        )
        for i in range(self.rounds):
            logger.debug("── Round {}/{} ──", i + 1, self.rounds)
            tree.tick()
            match = ANSWER_RX.search(bb.answer or "")
            if match:
                result = match.group(1).strip()
                logger.info("ReAct finished in {} round(s).", i + 1)
                return result
        logger.warning("ReAct exhausted all {} rounds without a final answer.", self.rounds)
        return bb.answer
