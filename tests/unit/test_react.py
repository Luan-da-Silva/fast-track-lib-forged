"""Unit tests for kunumi_agent_framework.core.react."""

from __future__ import annotations

import pytest

from kunumi_agent_framework.core.react import ANSWER_RX, react_parser


class TestAnswerRegex:
    """Tests for the ANSWER_RX compiled regex."""

    def test_matches_final_answer(self) -> None:
        """Detects 'Final Answer: ...' pattern."""
        text = "Final Answer: The result is 42."
        match = ANSWER_RX.search(text)
        assert match is not None
        assert "42" in match.group(1)

    def test_matches_answer_colon(self) -> None:
        """Detects 'Answer: ...' pattern."""
        text = "Answer: Paris is the capital."
        match = ANSWER_RX.search(text)
        assert match is not None
        assert "Paris" in match.group(1)

    def test_matches_bold_answer(self) -> None:
        """Detects '**Answer**: ...' pattern."""
        text = "**Final Answer**: 42"
        match = ANSWER_RX.search(text)
        assert match is not None

    def test_no_match(self) -> None:
        """Returns None when no answer pattern is present."""
        text = "I need to search for more information."
        match = ANSWER_RX.search(text)
        assert match is None


class TestReactParser:
    """Tests for react_parser."""

    def test_basic_tool_call(self) -> None:
        """Parses a simple tool call with arguments."""
        text = "Tool: calculator\nquery: 2+2"
        result = react_parser(text)
        assert result["tool"] == "calculator"
        assert result["kwargs"]["query"] == "2+2"

    def test_tool_call_no_args(self) -> None:
        """Parses a tool call without arguments."""
        text = "Tool: help"
        result = react_parser(text)
        assert result["tool"] == "help"
        assert result["kwargs"] == {}

    def test_tool_call_multiple_args(self) -> None:
        """Parses a tool call with multiple arguments."""
        text = "Tool: search\nquery: Python\nlimit: 5"
        result = react_parser(text)
        assert result["tool"] == "search"
        assert result["kwargs"]["query"] == "Python"
        assert result["kwargs"]["limit"] == 5

    def test_quoted_tool_name(self) -> None:
        """Strips quotes from tool name."""
        text = 'Tool: "calculator"\nquery: 1+1'
        result = react_parser(text)
        assert result["tool"] == "calculator"

    def test_conversation_tool_special(self) -> None:
        """conversation_tool gets special answer handling."""
        text = "Tool: conversation_tool\nanswer: Hello there!"
        result = react_parser(text)
        assert result["tool"] == "conversation_tool"
        assert result["kwargs"]["answer"] == "Hello there!"

    def test_no_tool_found(self) -> None:
        """Returns empty dict when no tool pattern matches."""
        text = "I'm thinking about what to do next."
        result = react_parser(text)
        assert result == {}

    def test_literal_eval_for_numbers(self) -> None:
        """Arguments that look like numbers are parsed as numbers."""
        text = "Tool: calc\nvalue: 42\nfraction: 3.14"
        result = react_parser(text)
        assert result["kwargs"]["value"] == 42
        assert result["kwargs"]["fraction"] == pytest.approx(3.14)

    def test_literal_eval_for_lists(self) -> None:
        """Arguments that look like lists are parsed correctly."""
        text = "Tool: process\nitems: [1, 2, 3]"
        result = react_parser(text)
        assert result["kwargs"]["items"] == [1, 2, 3]

    def test_string_value_preserved(self) -> None:
        """String values that can't be parsed are kept as strings."""
        text = "Tool: search\nquery: how to use Python"
        result = react_parser(text)
        assert isinstance(result["kwargs"]["query"], str)
