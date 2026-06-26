from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Callable

import agents


@dataclass
class Config:
    min_rounds: int = 2
    max_rounds: int = 6
    stall_limit: int = 2  # consecutive non-improving rounds before declaring stall


@dataclass
class Result:
    transcript: list[dict[str, Any]] = field(default_factory=list)
    termination_reason: str = ""
    rounds: int = 0
    open_issue_history: list[int] = field(default_factory=list)
    decision_document: dict[str, Any] | None = None


def _open_count(critique: dict[str, Any]) -> int:
    return sum(1 for c in critique.get("challenges", []) if c.get("status") == "open")


def _should_stop(round_no: int, critique: dict[str, Any],
                 open_history: list[int], cfg: Config) -> str | None:
    """Return a termination reason, or None to continue. Pure function of signals."""
    if round_no < cfg.min_rounds:
        return None  # do not conclude before the minimum back-and-forth

    if _open_count(critique) == 0:
        return "critic_satisfied"

    # Stall: == stall_limit+1
    window = open_history[-(cfg.stall_limit + 1):]
    if len(window) == cfg.stall_limit + 1 and all(
        window[i] <= window[i + 1] for i in range(len(window) - 1)
    ):
        return "converged_stall"

    if round_no >= cfg.max_rounds:
        return "max_rounds_cap"

    return None


def deliberate(system_context: str, request: str, cfg: Config,
               on_turn: Callable[[dict[str, Any]], None] | None = None) -> Result:
    """Run the Proposer/Critic loop, then synthesize the decision document."""
    result = Result()

    def record(role: str, round_no: int, content: dict[str, Any]) -> None:
        turn = {"role": role, "round": round_no, "content": content}
        result.transcript.append(turn)
        if on_turn:
            on_turn(turn)

    # Round 1: Proposer opens.
    proposal = agents.proposer(system_context, request, result.transcript, 1)
    record("proposer", 1, proposal)

    round_no = 1
    while True:
        critique = agents.critic(system_context, request, result.transcript, round_no)
        record("critic", round_no, critique)
        result.open_issue_history.append(_open_count(critique))

        reason = _should_stop(round_no, critique, result.open_issue_history, cfg)
        if reason:
            result.termination_reason = reason
            result.rounds = round_no
            break

        round_no += 1
        proposal = agents.proposer(system_context, request, result.transcript, round_no)
        record("proposer", round_no, proposal)

    # Finalize: use summarizer role
    result.decision_document = agents.summarizer(
        system_context, request, result.transcript, result.termination_reason
    )
    return result
