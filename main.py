"""CLI entry point for the Deliberation Engine.

Run:
    python main.py                          # uses config.json / default example
    python main.py --request "..."          # override the feature request
    python main.py --config my_config.json  # load context + request from a file
    python main.py --example 3              # use built-in example input #3

Input precedence (highest first): --request > --config > DELIB_REQUEST env > config.json.
The deliberation trace is printed live and saved under runs/.
"""

from __future__ import annotations

import argparse
import json
import os
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from orchestrator import Config, deliberate

HERE = Path(__file__).parent

# Load a local .env (OPENAI_API_KEY etc.) if python-dotenv is installed. Optional:
# real env vars set in the shell still work without it.
try:
    from dotenv import load_dotenv

    load_dotenv(HERE / ".env")
except ImportError:
    pass

DEFAULT_SYSTEM_CONTEXT = (
    "A Government CRM system used in Operations and Country Engagement. It is the "
    "central record of relationships between the organization and its government "
    "counterparts: country representatives, ministry contacts, project leads, and "
    "mission delegates. It tracks contact details, engagement history, project "
    "affiliations, and active missions across ~100 member countries. Users include "
    "regional coordinators, project managers, and executive-level staff. Some "
    "contact records carry diplomatic or confidentiality considerations."
)

EXAMPLES = {
    1: "We need a better way to track who is the right person to contact in each country.",
    2: ("Project managers should be able to see the full history of engagement with a "
        "country before starting a new mission."),
    3: "The CRM should alert us when our relationship with a country goes cold.",
}


def resolve_input(args: argparse.Namespace) -> tuple[str, str]:
    """Return (system_context, request) using the documented precedence."""
    system_context = DEFAULT_SYSTEM_CONTEXT
    request: str | None = None

    config_path = Path(args.config) if args.config else HERE / "config.json"
    if config_path.exists():
        cfg = json.loads(config_path.read_text(encoding="utf-8"))
        system_context = cfg.get("system_context", system_context)
        request = cfg.get("request", request)

    request = os.getenv("DELIB_REQUEST", request)
    if args.example:
        request = EXAMPLES[args.example]
    if args.request:
        request = args.request
    if not request:
        request = EXAMPLES[1]

    return system_context, request


def print_turn(turn: dict[str, Any]) -> None:
    header = f"  ROUND {turn['round']} · {turn['role'].upper()}  "
    print("\n" + "=" * len(header))
    print(header)
    print("=" * len(header))
    print(json.dumps(turn["content"], indent=2, ensure_ascii=False))


def main() -> None:
    parser = argparse.ArgumentParser(description="Deliberation Engine")
    parser.add_argument("--request", help="feature request text (highest precedence)")
    parser.add_argument("--config", help="path to a JSON config file")
    parser.add_argument("--example", type=int, choices=[1, 2, 3],
                        help="use a built-in example feature request")
    parser.add_argument("--min-rounds", type=int, default=2)
    parser.add_argument("--max-rounds", type=int, default=6)
    parser.add_argument("--stall-limit", type=int, default=2)
    args = parser.parse_args()

    system_context, request = resolve_input(args)
    cfg = Config(min_rounds=args.min_rounds, max_rounds=args.max_rounds,
                 stall_limit=args.stall_limit)

    print("\n" + "#" * 70)
    print("# DELIBERATION ENGINE")
    print("#" * 70)
    print(f"\nFEATURE REQUEST:\n  {request}\n")

    result = deliberate(system_context, request, cfg, on_turn=print_turn)

    print("\n" + "#" * 70)
    print(f"# DELIBERATION ENDED — reason: {result.termination_reason} "
          f"({result.rounds} round(s))")
    print(f"# open-issue trajectory: {result.open_issue_history}")
    print("#" * 70)
    print("\nFINAL DECISION DOCUMENT:\n")
    print(json.dumps(result.decision_document, indent=2, ensure_ascii=False))

    runs_dir = HERE / "runs"
    runs_dir.mkdir(exist_ok=True)
    stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    out_path = runs_dir / f"run_{stamp}.json"
    out_path.write_text(json.dumps({
        "request": request,
        "system_context": system_context,
        "termination_reason": result.termination_reason,
        "rounds": result.rounds,
        "open_issue_history": result.open_issue_history,
        "transcript": result.transcript,
        "decision_document": result.decision_document,
    }, indent=2, ensure_ascii=False), encoding="utf-8")
    print(f"\nSaved full trace -> {out_path.relative_to(HERE)}")


if __name__ == "__main__":
    main()
