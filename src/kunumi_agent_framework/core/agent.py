"""Agent, ToolBox, Worker, and bandit-based tool selection.

This module contains the core :class:`Agent` class, the agentic
tool-calling loop (:class:`Worker`), ephemeral :class:`WorkingMemory`,
and the non-semantic :class:`ToolBox`.

External I/O (LLM calls via ``aisuite``) is accessed through injected
clients — the module never instantiates connections directly.
"""

from __future__ import annotations

import copy
import importlib
import inspect
import re
from collections.abc import Callable
from dataclasses import dataclass
from typing import Any

import numpy as np
from jinja2 import DebugUndefined, Template
from loguru import logger

from kunumi_agent_framework.core.memory import BasicMemory, DummyMemory

__all__: list[str] = [
    "BucketStats",
    "ToolBandit",
    "ThompsonBandit",
    "ThresholdFilter",
    "ToolBox",
    "WorkingMemory",
    "Worker",
    "Agent",
    "get_client",
    "prepare_lrm_config",
    "caller",
    "serialization_checker",
    "build_prototype",
]


# ---------------------------------------------------------------------------
# Utility helpers
# ---------------------------------------------------------------------------
def serialization_checker(obj: object) -> bool:
    """Return ``True`` if *obj* can be pickled.

    Parameters
    ----------
    obj : object
        Object to test.

    Returns
    -------
    bool
    """
    import pickle

    try:
        pickle.dumps(obj)
    except Exception:
        logger.debug("Object {} is not serializable", type(obj).__name__)
        return False
    return True


def build_prototype(obj: Any) -> Any:
    """Create a deep-copy prototype of *obj*, preserving non-serialisable attrs.

    Parameters
    ----------
    obj : Any
        Object to clone.

    Returns
    -------
    Any
        Deep copy with all attributes restored.
    """
    attributes = obj.__dict__
    non_serializable: dict[str, Any] = {}
    for key, value in attributes.items():
        if not serialization_checker(value):
            non_serializable[key] = value

    for key in non_serializable:
        delattr(obj, key)
    prototype = copy.deepcopy(obj)
    obj.__dict__ = obj.__dict__ | non_serializable
    prototype.__dict__ = prototype.__dict__ | non_serializable
    return prototype


# ---------------------------------------------------------------------------
# Bandit helpers
# ---------------------------------------------------------------------------
@dataclass
class BucketStats:
    """Per-bucket statistics for bandit algorithms.

    Attributes
    ----------
    calls : int
        Total number of decisions routed to this bucket.
    successes : int
        Number of successful outcomes.
    """

    calls: int = 0
    successes: int = 0

    @property
    def success_rate(self) -> float:
        """Return the empirical success rate.

        Returns
        -------
        float
        """
        return self.successes / self.calls if self.calls > 0 else 0.5


class ToolBandit:
    """UCB1 bandit that learns which cosine-score ranges are worth a tool call.

    Parameters
    ----------
    n_buckets : int
        Number of equal-width score buckets in ``[0, 1)``.
    exploration : float
        UCB1 exploration constant (``√2 ≈ 1.41`` is a common default).
    """

    def __init__(self, n_buckets: int = 5, exploration: float = 1.41) -> None:
        self.n_buckets = n_buckets
        self.exploration = exploration
        self.buckets: dict[int, BucketStats] = {i: BucketStats() for i in range(n_buckets)}
        self.total_decisions = 0

    def _bucket_index(self, score: float) -> int:
        idx = int(score * self.n_buckets)
        return min(idx, self.n_buckets - 1)

    def _ucb(self, stats: BucketStats) -> float:
        if stats.calls == 0:
            return float("inf")
        exploitation = stats.success_rate
        exploration = self.exploration * float(np.sqrt(np.log(self.total_decisions + 1) / stats.calls))
        return exploitation + exploration

    def should_call(self, score: float) -> bool:
        """Decide whether a tool call is worthwhile for the given *score*.

        Parameters
        ----------
        score : float
            Cosine-similarity score in ``[0, 1]``.

        Returns
        -------
        bool
        """
        bucket = self._bucket_index(score)
        stats = self.buckets[bucket]
        return self._ucb(stats) >= 0.5

    def update(self, score: float, success: bool) -> None:
        """Record the outcome of a tool-call decision.

        Parameters
        ----------
        score : float
            Cosine-similarity score that led to the decision.
        success : bool
            Whether the tool call was actually useful.
        """
        bucket = self._bucket_index(score)
        self.buckets[bucket].calls += 1
        self.buckets[bucket].successes += int(success)
        self.total_decisions += 1

    def learned_threshold(self) -> float:
        """Return the lowest bucket boundary with ≥ 50 % success rate.

        Returns
        -------
        float
        """
        for i in range(self.n_buckets):
            if self.buckets[i].success_rate >= 0.5:
                return i / self.n_buckets
        return 1.0


class ThompsonBandit:
    """Thompson Sampling bandit with Beta priors per score bucket.

    Parameters
    ----------
    n_buckets : int
        Number of equal-width score buckets.
    prior_alpha : float
        Beta prior α.
    prior_beta : float
        Beta prior β.
    """

    def __init__(
        self, n_buckets: int = 5, prior_alpha: float = 1.0, prior_beta: float = 1.0
    ) -> None:
        self.n_buckets = n_buckets
        self.buckets: dict[int, BucketStats] = {i: BucketStats() for i in range(n_buckets)}
        self.prior_alpha = prior_alpha
        self.prior_beta = prior_beta

    def _bucket_index(self, score: float) -> int:
        idx = int(score * self.n_buckets)
        return min(idx, self.n_buckets - 1)

    def _sample(self, stats: BucketStats) -> float:
        alpha = self.prior_alpha + stats.successes
        beta = self.prior_beta + (stats.calls - stats.successes)
        return float(np.random.beta(alpha, beta))

    def should_call(self, score: float) -> bool:
        """Decide via Thompson Sampling whether a tool call is worthwhile.

        Parameters
        ----------
        score : float
            Cosine-similarity score.

        Returns
        -------
        bool
        """
        bucket = self._bucket_index(score)
        stats = self.buckets[bucket]
        return self._sample(stats) >= 0.5

    def update(self, score: float, success: bool) -> None:
        """Record the outcome of a tool-call decision.

        Parameters
        ----------
        score : float
            Cosine-similarity score that led to the decision.
        success : bool
            Whether the tool call was useful.
        """
        bucket = self._bucket_index(score)
        self.buckets[bucket].calls += 1
        self.buckets[bucket].successes += int(success)

    def learned_threshold(self) -> float:
        """Return the lowest bucket boundary with ≥ 50 % success rate.

        Returns
        -------
        float
        """
        for i in range(self.n_buckets):
            if self.buckets[i].success_rate >= 0.5:
                return i / self.n_buckets
        return 1.0


class ThresholdFilter:
    """Simple hard-threshold gating for tool calls.

    Parameters
    ----------
    threshold : float
        Minimum cosine score to trigger a tool call.
    """

    def __init__(self, threshold: float = 0.5) -> None:
        self.threshold = threshold

    def should_call(self, score: float) -> bool:
        """Return ``True`` if *score* exceeds the threshold.

        Parameters
        ----------
        score : float
            Cosine-similarity score.

        Returns
        -------
        bool
        """
        return score >= self.threshold


# ---------------------------------------------------------------------------
# aisuite client helper
# ---------------------------------------------------------------------------
def get_client() -> Any:
    """Create and return a configured ``aisuite.Client``.

    Returns
    -------
    aisuite.Client
        Client with Ollama timeout of 600 s.
    """
    import aisuite as ai

    logger.debug("Creating aisuite client")
    client = ai.Client()
    client.configure({"ollama": {"timeout": 600}})
    return client


# ---------------------------------------------------------------------------
# LRM config helper
# ---------------------------------------------------------------------------
def prepare_lrm_config(config: dict[str, Any]) -> dict[str, Any]:
    """Remove ``temperature`` for reasoning-model providers that reject it.

    Parameters
    ----------
    config : dict[str, Any]
        Client parameters including ``model`` and ``temperature``.

    Returns
    -------
    dict[str, Any]
        Possibly modified copy.
    """
    regex_dict: dict[str, str] = {"azure": r"^azure:(o\d+[^:]*|gpt-([5-9]|\d{2,})[^:]*):.+$"}
    provider = config.get("model", "")
    provider_name = str(provider).split(":")[0]
    model_regex = regex_dict.get(provider_name, "")
    if model_regex and re.match(model_regex, str(provider)):
        config = {k: v for k, v in config.items() if k != "temperature"}
    return config


# ---------------------------------------------------------------------------
# Caller — dynamic module/callable loader
# ---------------------------------------------------------------------------
def caller(
    module_path: str,
    callable_: str,
    init_params: dict[str, Any] | None = None,
    description: str | None = None,
) -> Callable[..., Any]:
    """Load a callable from a module path.

    Parameters
    ----------
    module_path : str
        Dotted module path (e.g., ``"my_calculator"``).
    callable_ : str
        ``"plain_func"`` or ``"ClassName.method"``.
    init_params : dict or None
        Keyword arguments for the class constructor when *callable_*
        is ``ClassName.method``.
    description : str or None
        Ignored — present for YAML compatibility.

    Returns
    -------
    Callable[..., Any]
    """
    logger.debug("Loading callable {}.{}", module_path, callable_)
    parts = callable_.rsplit(".", 1)

    if len(parts) == 2:
        class_name, method_name = parts
        module = importlib.import_module(module_path)
        cls = getattr(module, class_name)
        instance = cls(**(init_params or {}))
        func: Callable[..., Any] = getattr(instance, method_name)
    else:
        module = importlib.import_module(module_path)
        func = getattr(module, callable_)

    return func


# ---------------------------------------------------------------------------
# ToolBox
# ---------------------------------------------------------------------------
class ToolBox:
    """Non-semantic toolbox wrapping callables as an ``aisuite.Tools`` instance.

    Parameters
    ----------
    **kwargs : dict
        Mapping of skill names to YAML-style specs
        (``{"module_path": ..., "callable_": ..., ...}``).
    """

    def __init__(self, **kwargs: Any) -> None:
        self._callables: dict[str, Callable[..., Any]] = {}
        self.functions: dict[str, str] = {}
        self._load(kwargs)
        self.tools: Any = None
        if self._callables:
            from aisuite import Tools

            self.tools = Tools(list(self._callables.values()))

    def _load(self, tool_dict: dict[str, Any]) -> None:
        for attr, spec in tool_dict.items():
            func = caller(**spec)
            self._callables[attr] = func
            self.functions[func.__name__] = inspect.getdoc(func) or ""

    def query_tool(self, query: str, **kwargs: Any) -> Any:
        """Return all tools — the LLM decides which to call.

        Parameters
        ----------
        query : str
            Ignored for the non-semantic toolbox.
        **kwargs : Any
            Ignored.

        Returns
        -------
        Any
            ``aisuite.Tools`` instance or ``None``.
        """
        return self.tools

    def top_score(self, query: str) -> float:
        """Return a dummy max score of 1.0 (non-semantic).

        Parameters
        ----------
        query : str
            Ignored.

        Returns
        -------
        float
            Always ``1.0``.
        """
        return 1.0


# ---------------------------------------------------------------------------
# WorkingMemory
# ---------------------------------------------------------------------------
class WorkingMemory:
    """Ephemeral memory for the agentic tool-calling loop.

    Holds tool calls, tool results, and continuations. Discarded after
    the loop finishes — only the final answer reaches persistent memory.

    Parameters
    ----------
    messages : list[dict[str, Any]]
        Initial messages to seed the working memory.
    """

    def __init__(self, messages: list[dict[str, Any]]) -> None:
        self.messages: list[dict[str, Any]] = copy.deepcopy(messages)

    def append(self, message: dict[str, Any] | Any) -> None:
        """Append a single message.

        Parameters
        ----------
        message : dict[str, Any]
            Message dict or aisuite message object.
        """
        self.messages.append(message)

    def extend(self, messages: list[Any]) -> None:
        """Extend with multiple messages.

        Parameters
        ----------
        messages : list
            Messages to append.
        """
        self.messages.extend(messages)

    def to_list(self) -> list[dict[str, Any]]:
        """Return the message list.

        Returns
        -------
        list[dict[str, Any]]
        """
        return self.messages


# ---------------------------------------------------------------------------
# Worker — agentic tool-calling loop
# ---------------------------------------------------------------------------
class Worker:
    """Execution strategy for the agentic tool-calling loop.

    Injected into :class:`Agent` — keeps the loop separate from the
    agent, respecting the Open-Closed Principle.
    """

    def run(
        self,
        messages: list[dict[str, Any]],
        tools: Any,
        client_params: dict[str, Any],
    ) -> tuple[str, bool]:
        """Execute the agentic loop.

        Parameters
        ----------
        messages : list[dict[str, Any]]
            System + retrieval + user messages.
        tools : Any
            ``aisuite.Tools`` instance.
        client_params : dict[str, Any]
            Passed to ``client.chat.completions.create``.

        Returns
        -------
        tuple[str, bool]
            ``(final_answer, tools_were_used)``.
        """
        logger.debug("Worker.run started with {} messages", len(messages))
        working_memory = WorkingMemory(messages)
        client = get_client()
        tools_used = False

        while True:
            create_kwargs: dict[str, Any] = {
                "messages": working_memory.to_list(),
                **client_params,
            }
            if tools:
                create_kwargs["tools"] = tools.tools()

            logger.debug("Sending request to LLM")
            response = client.chat.completions.create(**create_kwargs)
            message = response.choices[0].message
            finish_reason = response.choices[0].finish_reason

            if finish_reason == "stop":
                logger.info("LLM finished with stop")
                return message.content, tools_used

            if finish_reason == "tool_calls":
                tools_used = True
                for tc in message.tool_calls:
                    logger.info("Tool call: {}({})", tc.function.name, tc.function.arguments)
                working_memory.append(message)
                _, tool_messages = tools.execute_tool(message.tool_calls)
                working_memory.extend(tool_messages)
                continue

            if finish_reason == "length":
                logger.warning("Response truncated by max_tokens")
                working_memory.append(message)
                working_memory.append(
                    {"role": "user", "content": "Your response was cut off. Continue from where you stopped."}
                )
                continue

            logger.error("Unexpected finish_reason: {}", finish_reason)
            return message.content or "", tools_used


# ---------------------------------------------------------------------------
# Agent
# ---------------------------------------------------------------------------
class Agent:
    """Core agent that orchestrates LLM calls, tool use, and memory.

    Parameters
    ----------
    role : str
        System prompt text.
    client_params : dict[str, Any]
        LLM client parameters (``model``, ``temperature``).
    memory : BasicMemory or None
        Persistent memory backend.
    summarizer : Any or None
        Optional summariser instance.
    toolbox : ToolBox or None
        Tool-box for skill/tool calling.
    bandit : ToolBandit or ThompsonBandit or ThresholdFilter or None
        Bandit for tool-call gating.
    """

    def __init__(
        self,
        role: str,
        client_params: dict[str, Any],
        memory: BasicMemory | None = None,
        summarizer: Any = None,
        toolbox: ToolBox | None = None,
        bandit: Any | None = None,
    ) -> None:
        self.toolbox = toolbox
        self.functions: dict[str, str] = self.toolbox.functions if self.toolbox else {}
        self.worker: Worker | None = Worker() if self.toolbox else None
        self.memory: BasicMemory = memory if memory is not None else DummyMemory()
        self.summarizer = summarizer
        self.client_params = prepare_lrm_config(client_params)
        self.bandit = bandit
        self._set_role(role)

    def _set_role(self, role: str) -> None:
        """Set the system prompt, optionally rendering tool descriptions.

        Parameters
        ----------
        role : str
            System prompt text.
        """
        self.role = role
        if self.functions:
            template_str = role
            template = Template(template_str, undefined=DebugUndefined)
            self.role = template.render(
                operations=list(self.functions.keys()),
                functions=self.functions,
            )
        self.messages: list[dict[str, str]] = [{"role": "system", "content": self.role}]

    def _select_tools(self, question: str) -> Any:
        """Bandit-gated tool selection.

        Parameters
        ----------
        question : str
            User query.

        Returns
        -------
        Any
            ``aisuite.Tools`` instance or ``None``.
        """
        if not self.toolbox:
            return None
        if self.bandit:
            score = self.toolbox.top_score(question)
            if not self.bandit.should_call(score):
                logger.debug("Bandit rejected tool call (score={})", score)
                return None
        return self.toolbox.query_tool(question)

    def answer(self, task: str, as_: str = "user") -> str:
        """Process a user task and return the agent's response.

        Parameters
        ----------
        task : str
            User message / question.
        as_ : str
            Role for the user message (default ``"user"``).

        Returns
        -------
        str
            Agent's response text.
        """
        logger.debug("Agent.answer called with task length={}", len(task))
        self.memory.upsert(role=as_, content=task)

        tools = self._select_tools(task)

        messages: list[Any] = (
            self.messages + self.memory.retrieve(context=task) + [{"role": as_, "content": task}]
        )
        last = [messages[-1]]
        retrieve = messages[:-1]

        if self.summarizer is not None:
            messages = self.summarizer.summarize(task, retrieve) + last
        else:
            messages = retrieve + last

        if self.worker and tools:
            answer_text, tools_used = self.worker.run(messages, tools, self.client_params)
            if self.bandit and hasattr(self.bandit, "update"):
                score = self.toolbox.top_score(task)  # type: ignore[union-attr]
                self.bandit.update(score, tools_used)
        else:
            client = get_client()
            response = client.chat.completions.create(messages=messages, **self.client_params)
            answer_text = response.choices[0].message.content

        self.memory.upsert(role="assistant", content=answer_text)
        logger.info("Agent.answer completed (response length={})", len(answer_text))
        return str(answer_text)

    def clear_memory(self) -> None:
        """Delete all entries in the agent's memory."""
        self.memory.delete()

    def clone(self) -> Agent:
        """Create a deep-copy clone of this agent.

        Returns
        -------
        Agent
        """
        result: Agent = build_prototype(self)
        return result

    def use_tool(self, tool: str, kwargs: dict[str, Any] | None = None) -> Any:
        """Execute a tool by name.

        Parameters
        ----------
        tool : str
            Tool name.
        kwargs : dict or None
            Arguments to pass to the tool callable.

        Returns
        -------
        Any
            Tool result.

        Raises
        ------
        ValueError
            If the tool is not found.
        """
        if kwargs is None:
            kwargs = {}
        if self.toolbox and tool in self.toolbox._callables:
            logger.debug("Executing tool '{}' with kwargs={}", tool, kwargs)
            return self.toolbox._callables[tool](**kwargs)
        raise ValueError(f"Tool '{tool}' not found.")
