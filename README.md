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
cd WBG
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt

# Provide your credentials. Either copy the template and edit it:
Copy-Item .env.example .env          # then fill in your key in .env (gitignored)
# ...or set them in the shell for this session only:
$env:OPENAI_API_KEY = "sk-..."
```

`.env` is loaded automatically (via python-dotenv). Variables already set in your
shell take precedence over the `.env` file.

### Model provider

`llm.py` supports both **Azure OpenAI** and **public OpenAI**, and is the only file
that talks to the model. The provider is auto-selected: if `AZURE_OPENAI_ENDPOINT`
is set it uses Azure, otherwise it falls back to OpenAI. Override explicitly with
`LLM_PROVIDER=azure|openai`.

| Provider | Required | Optional |
|----------|----------|----------|
| Azure    | `AZURE_OPENAI_ENDPOINT`, `AZURE_OPENAI_API_KEY` | `AZURE_OPENAI_DEPLOYMENT` (default `gpt-4o-mini`), `AZURE_OPENAI_API_VERSION` |
| OpenAI   | `OPENAI_API_KEY` | `OPENAI_MODEL` (default `gpt-4o-mini`), `OPENAI_BASE_URL` |

See [`.env.example`](.env.example) for the full list of variables.

## Run

```powershell
python main.py                       # default request (config.json if present, else example 1)
python main.py --example 3           # built-in example: "...alert us when ... goes cold"
python main.py --request "Let users merge duplicate country contacts automatically."
python main.py --config config.example.json  # load system_context + request from a JSON file
```

Tuning knobs (all have sensible defaults): `--min-rounds 2 --max-rounds 6 --stall-limit 2`.

Every run prints each round live and saves the full trace to `runs/run_<timestamp>.json`.

## Configurable input

The feature request can be injected without code changes. Precedence (highest first):
`--request` → `--example N` → `DELIB_REQUEST` env var → config file → example 1.

The "config file" tier is a single source: `--config <file>` if given, otherwise
`config.json` in this folder (only one is read, not both).

A ready-to-use template ships as [`config.example.json`](config.example.json) — copy it
to `config.json` (auto-loaded) or pass it with `--config`. Both keys are optional. The format is:

```json
{
  "system_context": "A Government CRM system used in Operations and Country Engagement...",
  "request": "Let users merge duplicate country contacts automatically."
}
```

Both keys are optional: a missing `system_context` falls back to the built-in default,
and a missing `request` falls back to the next source in the precedence chain.

## Termination

See the contract documented at the top of [`orchestrator.py`](orchestrator.py) and
the rationale in [`DECISIONS.md`](DECISIONS.md).
