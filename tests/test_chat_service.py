from __future__ import annotations

from types import SimpleNamespace

import pytest

from qualla import chat_service


class FakeBlock:
    def __init__(self, block_type: str, **values: object) -> None:
        self.type = block_type
        for key, value in values.items():
            setattr(self, key, value)

    def model_dump(self, exclude_none: bool = True) -> dict[str, object]:
        del exclude_none
        return dict(self.__dict__)


class FakeResponse:
    def __init__(self, stop_reason: str, blocks: list[FakeBlock]) -> None:
        self.stop_reason = stop_reason
        self.content = blocks
        self.usage = SimpleNamespace(input_tokens=100, output_tokens=25)


class FakeMessagesApi:
    def __init__(self, responses: list[FakeResponse]) -> None:
        self.responses = list(responses)
        self.calls: list[dict[str, object]] = []

    def create(self, **kwargs: object) -> FakeResponse:
        self.calls.append(kwargs)
        return self.responses.pop(0)


class FakeClient:
    def __init__(self, responses: list[FakeResponse]) -> None:
        self.messages = FakeMessagesApi(responses)


def test_chat_reply_runs_qualla_tool_loop(monkeypatch) -> None:
    monkeypatch.setattr(chat_service, "_system_prompt", lambda: "desk context")
    monkeypatch.setitem(
        chat_service.TOOL_HANDLERS,
        "get_chart_levels",
        lambda coin, strategy_id="live_scan": {
            "coin": coin,
            "strategy_id": strategy_id,
            "levels": {"trigger": 100, "stop": 90, "target": 130},
        },
    )
    client = FakeClient(
        [
            FakeResponse(
                "tool_use",
                [
                    FakeBlock(
                        "tool_use",
                        id="tool_1",
                        name="get_chart_levels",
                        input={"coin": "SOL"},
                    )
                ],
            ),
            FakeResponse(
                "end_turn",
                [FakeBlock("text", text="SOL risks 10 points to the stop.")],
            ),
        ]
    )

    payload = chat_service.chat_reply(
        [{"role": "user", "content": "Check SOL levels."}],
        client=client,
    )

    assert payload["schema_version"] == "qualla-chat.reply/v1"
    assert payload["answer"] == "SOL risks 10 points to the stop."
    assert payload["tools_used"] == [
        {"name": "get_chart_levels", "input": {"coin": "SOL"}, "is_error": False}
    ]
    assert payload["usage"] == {"input_tokens": 200, "output_tokens": 50}
    second_messages = client.messages.calls[1]["messages"]
    assert second_messages[-1]["content"][0]["type"] == "tool_result"


def test_chat_reply_rejects_invalid_history() -> None:
    with pytest.raises(ValueError, match="final chat message"):
        chat_service.chat_reply(
            [{"role": "assistant", "content": "What should we inspect?"}],
            client=FakeClient([]),
        )


def test_chat_without_api_key_fails_closed(monkeypatch) -> None:
    monkeypatch.delenv("ANTHROPIC_API_KEY", raising=False)

    with pytest.raises(chat_service.ChatUnavailable, match="ANTHROPIC_API_KEY"):
        chat_service.chat_reply([{"role": "user", "content": "What is live?"}])
