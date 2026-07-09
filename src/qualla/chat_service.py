from __future__ import annotations

import json
import os
from typing import Any, Callable

from anthropic import Anthropic

from .trading_context import (
    chart_levels_context,
    coin_context,
    evidence_context,
    read_strategy_markdown,
    screener_context,
    strategy_context,
    today_context,
)


CHAT_MODEL = os.getenv("QUALLA_CHAT_MODEL", "claude-opus-4-8")
CHAT_MAX_TOKENS = max(512, int(os.getenv("QUALLA_CHAT_MAX_TOKENS", "2400")))
CHAT_MAX_TOOL_ROUNDS = 6


class ChatUnavailable(RuntimeError):
    pass


TOOL_HANDLERS: dict[str, Callable[..., dict[str, Any]]] = {
    "get_todays_setups": today_context,
    "get_coin_context": coin_context,
    "get_screener_read": screener_context,
    "get_evidence_rating": evidence_context,
    "get_chart_levels": chart_levels_context,
    "get_strategy_overview": strategy_context,
}


CHAT_TOOLS: list[dict[str, Any]] = [
    {
        "name": "get_todays_setups",
        "description": (
            "Read the current on-disk live scan joined with Hyperliquid screener "
            "Smart Money flow, and compact evidence. Use for questions about what "
            "is actionable today."
        ),
        "strict": True,
        "input_schema": {
            "type": "object",
            "properties": {
                "limit": {
                    "type": "integer",
                    "minimum": 1,
                    "maximum": 100,
                    "description": "Maximum setups to return.",
                }
            },
            "additionalProperties": False,
        },
    },
    {
        "name": "get_coin_context",
        "description": (
            "Read one coin's current setup, chart levels, exact Smart Money trades, "
            "relative-pressure screen, and persisted evidence in one versioned response."
        ),
        "strict": True,
        "input_schema": {
            "type": "object",
            "properties": {
                "coin": {"type": "string", "minLength": 1},
            },
            "required": ["coin"],
            "additionalProperties": False,
        },
    },
    {
        "name": "get_screener_read",
        "description": (
            "Read Hyperliquid relative pressure versus BTC for one coin, including "
            "leader, bid-in-bear, broken-rally, capture, funding, and crowding metrics."
        ),
        "strict": True,
        "input_schema": {
            "type": "object",
            "properties": {
                "coin": {"type": "string", "minLength": 1},
                "lookback": {"type": "integer", "minimum": 10, "maximum": 120},
            },
            "required": ["coin"],
            "additionalProperties": False,
        },
    },
    {
        "name": "get_evidence_rating",
        "description": (
            "Read persisted evidence probability mode, confidence, module impacts, "
            "drivers, contradictions, and missing inputs for a coin."
        ),
        "strict": True,
        "input_schema": {
            "type": "object",
            "properties": {
                "coin": {"type": "string", "minLength": 1},
                "strategy_id": {"type": "string", "default": "live_scan"},
            },
            "required": ["coin"],
            "additionalProperties": False,
        },
    },
    {
        "name": "get_chart_levels",
        "description": (
            "Read signal time, trigger, stop, target, risk/reward, candle coverage, "
            "and exact timestamp/price Smart Money trades for one local selection."
        ),
        "strict": True,
        "input_schema": {
            "type": "object",
            "properties": {
                "coin": {"type": "string", "minLength": 1},
                "strategy_id": {"type": "string", "default": "live_scan"},
            },
            "required": ["coin"],
            "additionalProperties": False,
        },
    },
    {
        "name": "get_strategy_overview",
        "description": (
            "Read the curated strategy narrative and current per-strategy performance "
            "summaries. Use for methodology, lineage, and backtest-context questions."
        ),
        "strict": True,
        "input_schema": {
            "type": "object",
            "properties": {},
            "additionalProperties": False,
        },
    },
]


def chat_status() -> dict[str, Any]:
    return {
        "schema_version": "qualla-chat.status/v1",
        "configured": bool(os.getenv("ANTHROPIC_API_KEY", "").strip()),
        "model": CHAT_MODEL,
        "tools": list(TOOL_HANDLERS),
        "mode": "read-only research",
    }


def _normalise_messages(value: Any) -> list[dict[str, str]]:
    if not isinstance(value, list):
        raise ValueError("messages must be a list")
    messages: list[dict[str, str]] = []
    for row in value[-16:]:
        if not isinstance(row, dict):
            continue
        role = str(row.get("role") or "")
        content = str(row.get("content") or "").strip()
        if role not in {"user", "assistant"} or not content:
            continue
        messages.append({"role": role, "content": content[:6000]})
    if not messages or messages[-1]["role"] != "user":
        raise ValueError("the final chat message must be from the user")
    return messages


def _system_prompt() -> str:
    strategy = read_strategy_markdown()
    today = json.dumps(today_context(limit=25), ensure_ascii=False, separators=(",", ":"))
    return f"""You are the Momentum Research Terminal assistant for a momentum/swing desk.

Your job is to help a trader inspect the supplied research, not to manufacture
conviction. Distinguish pattern quality, Hyperliquid relative pressure, labeled
Smart Money flow, and evidence probability. State missing or provisional data
plainly. Never imply a guaranteed outcome, autonomous execution, or position
size based only on model
confidence. When discussing a setup, anchor the answer in trigger, stop, target,
risk/reward, liquidity, Smart Money confirmation or contradiction, evidence
drivers, contradictions, and confidence.

Use the read-only terminal tools whenever the user asks about a current coin,
today's candidates, current metrics, or persisted evidence. Keep answers concise
and decision-oriented.

<strategy_markdown>
{strategy}
</strategy_markdown>

<today_snapshot>
{today}
</today_snapshot>
"""


def _content_block(block: Any) -> dict[str, Any]:
    if hasattr(block, "model_dump"):
        return block.model_dump(exclude_none=True)
    if isinstance(block, dict):
        return dict(block)
    data: dict[str, Any] = {"type": getattr(block, "type", "")}
    for key in ("id", "name", "input", "text", "signature", "thinking"):
        value = getattr(block, key, None)
        if value is not None:
            data[key] = value
    return data


def _usage(response: Any) -> tuple[int, int]:
    usage = getattr(response, "usage", None)
    return (
        int(getattr(usage, "input_tokens", 0) or 0),
        int(getattr(usage, "output_tokens", 0) or 0),
    )


def _execute_tool(name: str, payload: Any) -> dict[str, Any]:
    handler = TOOL_HANDLERS.get(name)
    if handler is None:
        raise ValueError(f"unknown terminal tool: {name}")
    arguments = payload if isinstance(payload, dict) else {}
    return handler(**arguments)


def chat_reply(
    raw_messages: Any,
    *,
    client: Any | None = None,
) -> dict[str, Any]:
    messages: list[dict[str, Any]] = list(_normalise_messages(raw_messages))
    if client is None:
        if not os.getenv("ANTHROPIC_API_KEY", "").strip():
            raise ChatUnavailable(
                "AI Assistant is not enabled on this server. ANTHROPIC_API_KEY is missing."
            )
        client = Anthropic()

    tools_used: list[dict[str, Any]] = []
    input_tokens = 0
    output_tokens = 0
    response: Any | None = None

    try:
        for _ in range(CHAT_MAX_TOOL_ROUNDS):
            response = client.messages.create(
                model=CHAT_MODEL,
                max_tokens=CHAT_MAX_TOKENS,
                system=_system_prompt(),
                tools=CHAT_TOOLS,
                tool_choice={"type": "auto"},
                thinking={"type": "adaptive"},
                output_config={"effort": "medium"},
                messages=messages,
            )
            used_input, used_output = _usage(response)
            input_tokens += used_input
            output_tokens += used_output
            blocks = [_content_block(block) for block in response.content]
            if response.stop_reason != "tool_use":
                break

            messages.append({"role": "assistant", "content": blocks})
            results = []
            for block in blocks:
                if block.get("type") != "tool_use":
                    continue
                name = str(block.get("name") or "")
                arguments = block.get("input") if isinstance(block.get("input"), dict) else {}
                try:
                    result = _execute_tool(name, arguments)
                    tool_content = json.dumps(result, ensure_ascii=False, separators=(",", ":"))
                    is_error = False
                except Exception as exc:
                    tool_content = json.dumps({"error": str(exc)}, separators=(",", ":"))
                    is_error = True
                results.append(
                    {
                        "type": "tool_result",
                        "tool_use_id": block.get("id"),
                        "content": tool_content,
                        "is_error": is_error,
                    }
                )
                tools_used.append({"name": name, "input": arguments, "is_error": is_error})
            messages.append({"role": "user", "content": results})
        else:
            raise ChatUnavailable("AI Assistant reached its context limit.")
    except ChatUnavailable:
        raise
    except Exception as exc:
        raise ChatUnavailable(f"AI Assistant request failed: {exc}") from exc

    answer_parts = [
        str(getattr(block, "text", ""))
        for block in (getattr(response, "content", None) or [])
        if getattr(block, "type", "") == "text" and getattr(block, "text", "")
    ]
    answer = "\n".join(answer_parts).strip()
    if not answer:
        raise ChatUnavailable(
            f"AI Assistant stopped without a text answer ({getattr(response, 'stop_reason', 'unknown')})."
        )
    return {
        "schema_version": "qualla-chat.reply/v1",
        "model": CHAT_MODEL,
        "answer": answer,
        "tools_used": tools_used,
        "usage": {
            "input_tokens": input_tokens,
            "output_tokens": output_tokens,
        },
    }
