from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from llm import call_llm

PROMPTS = Path(__file__).parent / "prompts"


def _system(name: str) -> str:
    return (PROMPTS / f"{name}.md").read_text(encoding="utf-8")


def _context_block(system_context: str, request: str) -> str:
    return (
        f"SYSTEM CONTEXT:\n{system_context}\n\n"
        f"ORIGINAL FEATURE REQUEST:\n\"{request}\""
    )


def _transcript_block(transcript: list[dict[str, Any]]) -> str:
    """Render prior turns as readable JSON so each agent sees the full history."""
    lines = []
    for turn in transcript:
        lines.append(
            f"--- {turn['role'].upper()} (round {turn['round']}) ---\n"
            f"{json.dumps(turn['content'], indent=2)}"
        )
    return "\n\n".join(lines)


def proposer(system_context: str, request: str,
             transcript: list[dict[str, Any]], round_no: int) -> dict[str, Any]:
    user = _context_block(system_context, request)
    if transcript:
        user += (
            "\n\nDELIBERATION SO FAR:\n" + _transcript_block(transcript) +
            "\n\nRespond to the Critic's most recent challenges (defend/revise/concede "
            "each by id) and restate your full current position."
        )
    else:
        user += "\n\nThis is round 1. Produce your initial concrete proposal."
    messages = [{"role": "system", "content": _system("proposer")},
                {"role": "user", "content": user}]
    # Slightly warmer: the Proposer's job is to generate concrete, varied proposals.
    return call_llm(messages, temperature=0.5)


def critic(system_context: str, request: str,
           transcript: list[dict[str, Any]], round_no: int) -> dict[str, Any]:
    user = (
        _context_block(system_context, request) +
        "\n\nDELIBERATION SO FAR:\n" + _transcript_block(transcript) +
        f"\n\nThis is review round {round_no}. Challenge the Proposer's latest "
        "position specifically, update the status of earlier challenges by id, and "
        "set your verdict."
    )
    if round_no < 2:
        user += " You may NOT declare SATISFIED yet (minimum two rounds)."
    messages = [{"role": "system", "content": _system("critic")},
                {"role": "user", "content": user}]
    return call_llm(messages, temperature=0.2)


def summarizer(system_context: str, request: str,
               transcript: list[dict[str, Any]], termination_reason: str) -> dict[str, Any]:
    user = (
        _context_block(system_context, request) +
        "\n\nFULL DELIBERATION TRANSCRIPT:\n" + _transcript_block(transcript) +
        f"\n\nThe deliberation ended because: {termination_reason}.\n"
        "Synthesize the final decision document."
    )
    messages = [{"role": "system", "content": _system("summarizer")},
                {"role": "user", "content": user}]
    return call_llm(messages, temperature=0.2)
