# Deliberation Engine

A two-agent (plus a third Summarizer) system that turns a **vague feature request**
for a Government CRM into a **structured decision document** — capturing what was
agreed, what was assumed, and what remains for a human to decide.

A **Proposer** commits to a concrete scope and defends it. A **Critic** attacks it
with specific, domain-aware challenges across multiple rounds. A **Summarizer**
(separate role) synthesizes the transcript into the final document.

## Architecture

```
input (system context + vague request)
        │
        ▼
   ┌─────────┐   challenges    ┌────────┐
   │ Proposer│ ───────────────▶│ Critic │
   │  scope  │◀─────────────── │  gaps  │     N rounds
   └─────────┘   defend/revise └────────┘
        │            (termination contract decides when to stop)
        ▼
   ┌────────────┐
   │ Summarizer │ ──▶ decision document (agreed scope / assumptions / open questions)
   └────────────┘
```

| File | Responsibility |
|------|----------------|
| `prompts/*.md` | Agent system prompts, isolated from code (read them to understand behavior) |
| `llm.py` | The only place that talks to the model (`call_llm`); provider-swappable |
| `agents.py` | Proposer / Critic / Summarizer call wrappers — no control flow |
| `orchestrator.py` | The loop **and** the termination contract (no domain reasoning) |
| `main.py` | CLI, config resolution, live trace printing, run saving |

## Setup

```powershell
cd Practise
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt

# Provide your API key. Either copy the template and edit it:
Copy-Item .env.example .env          # then put your key in .env (gitignored)
# ...or set it in the shell for this session only:
$env:OPENAI_API_KEY = "sk-..."
```

`.env` is loaded automatically (via python-dotenv). Variables already set in your
shell take precedence over the `.env` file.

## Run

```powershell
python main.py                       # default request (from config.json or example 1)
python main.py --example 3           # built-in example: "...alert us when ... goes cold"
python main.py --request "Let users merge duplicate country contacts automatically."
python main.py --config config.example.json
```

Tuning knobs (all have sensible defaults): `--min-rounds 2 --max-rounds 6 --stall-limit 2`.

Every run prints each round live and saves the full trace to `runs/run_<timestamp>.json`.

## Configurable input

The feature request can be injected without code changes. Precedence (highest first):
`--request` → `--config <file>` → `DELIB_REQUEST` env var → `config.json` → example 1.

## Termination

See the contract documented at the top of [`orchestrator.py`](orchestrator.py) and
the rationale in [`DECISIONS.md`](DECISIONS.md).
