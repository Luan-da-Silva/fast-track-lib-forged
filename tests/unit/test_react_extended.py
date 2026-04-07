"""Extended unit tests for kunumi_agent_framework.core.react — coverage boost."""

from __future__ import annotations

from unittest.mock import MagicMock

from kunumi_agent_framework.core.react import ANSWER_RX, React, react_parser


class TestReactParserExtended:
    """Extended parser tests for edge cases."""

    def test_conversation_tool_quoted_answer(self) -> None:
        """conversation_tool with quoted answer strips quotes."""
        text = "Tool: conversation_tool\nanswer: 'Hello there!'"
        result = react_parser(text)
        assert result["tool"] == "conversation_tool"
        assert result["kwargs"]["answer"] == "Hello there!"

    def test_conversation_tool_no_answer(self) -> None:
        """conversation_tool without answer key returns empty kwargs."""
        text = "Tool: conversation_tool\nother: something"
        result = react_parser(text)
        assert result["tool"] == "conversation_tool"
        assert result["kwargs"] == {}

    def test_single_quoted_tool_name(self) -> None:
        """Single-quoted tool name is stripped."""
        text = "Tool: 'my_tool'\narg: value"
        result = react_parser(text)
        assert result["tool"] == "my_tool"

    def test_dict_literal_eval(self) -> None:
        """Dict values in args are parsed correctly."""
        text = "Tool: process\nconfig: {'key': 'val'}"
        result = react_parser(text)
        assert result["kwargs"]["config"] == {"key": "val"}

    def test_quoted_string_fallback(self) -> None:
        """Quoted strings that fail literal_eval are handled."""
        text = "Tool: search\nquery: 'hello world'"
        result = react_parser(text)
        assert result["kwargs"]["query"] == "hello world"

    def test_multiline_args_block(self) -> None:
        """Multiple args across lines."""
        text = "Tool: api_call\nurl: https://example.com\nmethod: GET\ntimeout: 30"
        result = react_parser(text)
        assert result["kwargs"]["url"] == "https://example.com"
        assert result["kwargs"]["method"] == "GET"
        assert result["kwargs"]["timeout"] == 30


class TestAnswerRegexExtended:
    """Extended tests for the ANSWER_RX regex."""

    def test_case_insensitive(self) -> None:
        """ANSWER_RX is case-insensitive."""
        text = "FINAL ANSWER: 42"
        assert ANSWER_RX.search(text) is not None

    def test_mixed_case(self) -> None:
        """Mixed case matches."""
        text = "Final answer: The result is 10."
        match = ANSWER_RX.search(text)
        assert match is not None
        assert "10" in match.group(1)

    def test_multiline_answer(self) -> None:
        """Multi-line answer is captured."""
        text = "Answer: Line 1\nLine 2\nLine 3"
        match = ANSWER_RX.search(text)
        assert match is not None
        assert "Line 1" in match.group(1)


class TestReactClass:
    """Tests for the React class without py_trees."""

    def test_init(self) -> None:
        """React initialises with agent and rounds."""
        agent = MagicMock()
        react = React(agent=agent, rounds=5)
        assert react.agent is agent
        assert react.rounds == 5

    def test_execute_tool_final_answer(self) -> None:
        """_execute_tool returns None when final answer is detected."""
        agent = MagicMock()
        react = React(agent=agent)
        result = react._execute_tool("Final Answer: 42")
        assert result is None

    def test_execute_tool_no_parse(self) -> None:
        """_execute_tool returns None when no tool is parsed."""
        agent = MagicMock()
        react = React(agent=agent)
        result = react._execute_tool("I'm thinking...")
        assert result is None

    def test_execute_tool_success(self) -> None:
        """_execute_tool calls agent.use_tool and returns observation."""
        agent = MagicMock()
        agent.use_tool.return_value = "search result"
        react = React(agent=agent)
        result = react._execute_tool("Tool: search\nquery: Python")
        assert result is not None
        assert "Observation: search result" in result

    def test_execute_tool_error(self) -> None:
        """_execute_tool handles tool errors gracefully."""
        agent = MagicMock()
        agent.use_tool.side_effect = ValueError("tool error")
        react = React(agent=agent)
        result = react._execute_tool("Tool: search\nquery: Python")
        assert result is not None
        assert "Error: tool error" in result
