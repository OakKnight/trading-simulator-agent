"""Tests for the chat_graph LangGraph pipeline."""

import json
import unittest
from unittest.mock import AsyncMock, MagicMock, patch


class MockChoice:
    """Mock OpenAI completion choice."""
    def __init__(self, content, finish_reason, tool_calls=None):
        self.message = MagicMock()
        self.message.content = content
        self.message.tool_calls = tool_calls
        self.finish_reason = finish_reason


class MockToolCall:
    """Mock OpenAI tool call object."""
    def __init__(self, tid: str, name: str, arguments: str):
        self.id = tid
        self.function = MagicMock()
        self.function.name = name
        self.function.arguments = arguments


class TestChatGraph(unittest.IsolatedAsyncioTestCase):
    """Tests for the LangGraph pipeline in chat_graph.py."""

    async def asyncSetUp(self):
        self.config = {
            "configurable": {
                "client": AsyncMock(),
                "model": "deepseek-chat",
                "db": MagicMock(),
                "user_id": 1,
            }
        }

    async def _mock_detect(self, mock_choice):
        """Configure the client mock to return the given choice."""
        client = self.config["configurable"]["client"]
        client.chat = MagicMock()
        mock_create = AsyncMock()
        mock_resp = MagicMock()
        mock_resp.choices = [mock_choice]
        mock_create.return_value = mock_resp
        client.chat.completions.create = mock_create

    async def test_no_tool_calls_path(self):
        """When finish_reason=stop, the graph skips execute_tools."""
        from app.chat_graph import _chat_graph

        await self._mock_detect(MockChoice(
            content="The current Bitcoin price is $50,000.",
            finish_reason="stop",
            tool_calls=None,
        ))

        result = await _chat_graph.ainvoke(
            {
                "messages": [{"role": "user", "content": "What is Bitcoin price?"}],
                "system_prompt": "You are a trading assistant.",
            },
            self.config,
        )

        self.assertEqual(result["finish_reason"], "stop")
        self.assertEqual(result["tool_call_records"], [])
        self.assertFalse(result["has_tool_calls"])
        self.assertEqual(
            result["initial_response_content"],
            "The current Bitcoin price is $50,000.",
        )

    async def test_tool_calls_get_market_news(self):
        """When LLM calls get_market_news, the graph executes it and builds tool messages."""
        from app.chat_graph import _chat_graph

        await self._mock_detect(MockChoice(
            content="Let me search for market news.",
            finish_reason="tool_calls",
            tool_calls=[
                MockToolCall("call_1", "get_market_news", json.dumps({"symbol": "BTCUSD", "limit": 3})),
            ],
        ))

        with patch("app.chat_graph._execute_tool_call", new_callable=AsyncMock) as mock_exec:
            mock_exec.return_value = json.dumps(
                [{"title": "BTC to $100k", "summary": "Analysts predict..."}]
            )

            result = await _chat_graph.ainvoke(
                {
                    "messages": [{"role": "user", "content": "Any news on Bitcoin?"}],
                    "system_prompt": "You are a trading assistant.",
                },
                self.config,
            )

        self.assertEqual(result["finish_reason"], "tool_calls")
        self.assertEqual(len(result["tool_call_records"]), 1)
        self.assertEqual(result["tool_call_records"][0][1], "get_market_news")
        self.assertTrue(result["has_tool_calls"])
        self.assertEqual(len(result["tool_response_messages"]), 1)
        self.assertEqual(result["tool_response_messages"][0]["role"], "tool")
        self.assertEqual(len(result["suggestion_events"]), 0)
        self.assertEqual(len(result["tool_status_texts"]), 1)
        self.assertIn("BTC", result["tool_response_messages"][0]["content"])

    async def test_tool_calls_suggestion(self):
        """When LLM calls propose_trading_suggestion, the graph generates suggestion_events."""
        from app.chat_graph import _chat_graph

        await self._mock_detect(MockChoice(
            content="I see a good opportunity.",
            finish_reason="tool_calls",
            tool_calls=[
                MockToolCall(
                    "call_2",
                    "propose_trading_suggestion",
                    json.dumps({
                        "action": "open",
                        "symbol_code": "BTCUSD",
                        "side": "BUY",
                        "quantity": 0.5,
                        "order_type": "MARKET",
                    }),
                ),
            ],
        ))

        result = await _chat_graph.ainvoke(
            {
                "messages": [{"role": "user", "content": "Should I buy Bitcoin?"}],
                "system_prompt": "You are a trading assistant.",
            },
            self.config,
        )

        self.assertTrue(result["has_tool_calls"])
        self.assertEqual(len(result["suggestion_events"]), 1)
        sug = result["suggestion_events"][0]
        self.assertEqual(sug["action"], "open")
        self.assertEqual(sug["symbol_code"], "BTCUSD")
        self.assertEqual(sug["side"], "BUY")
        self.assertEqual(sug["quantity"], 0.5)
        self.assertEqual(sug["order_type"], "MARKET")
        self.assertEqual(len(result["tool_response_messages"]), 1)
        self.assertIn("pending", result["tool_response_messages"][0]["content"])


if __name__ == "__main__":
    unittest.main()
