<!--
  ⚠️ DRAFT
-->

# DECISIONS

The Deliberation Engine is a three-role system (Proposer, Critic, and a bonus
Summarizer) built in Python directly on the chat-completions API - no orchestration
framework. I chose framework-free deliberately: the whole task lives in two places the
rubric weights heaviest, the prompts and the termination logic, and a framework would
have hidden both behind abstractions I'd then have to explain. The system is ~300 lines,
prompts isolated in `prompts/*.md`, control flow in `orchestrator.py`.

## 1. How I designed the agent prompts and why

Two failure modes had to be designed against at once: the agents either **agree
instantly** (trivial) or **argue forever** (broken). I made each agent's tension
*structural* - encoded in the output schema - rather than a tone request.

The **Proposer** must name hidden assumptions, commit to concrete in/out scope plus
measurable success criteria, and take an explicit **stance** on every challenge -
`defend`, `revise`, or `concede`. Making `defend` a first-class option is what stops
reflexive agreement. An early version revealed a subtle bug: the Proposer would *say*
"revise" but leave its scope text byte-identical, only adding a promise in prose. I added
a rule that stances must be **visible in the position itself** (revise edits the wording;
concede moves an item from `in` to `out`), so a reviewer can diff two rounds and see
movement.

The **Critic** bans generic pushback and tracks challenges by stable `id` with a
`status` of `open` / `resolved` / `deferred_to_human`. That status field is what makes
termination measurable rather than vibes-based.

**The key insight came from a failure.** My first prompts produced an endless `[3,3,3]`
open-issue trajectory: the Critic kept demanding one more level of detail ("but *how
exactly*?") and the Proposer kept absorbing it by growing scope. The realisation was that
they were arguing about **implementation completeness - which is infinite - instead of
scope clarity, which is finite and closable.** I reframed both prompts around that
distinction: the Critic resolves a challenge once it has a reasonable *scope-level*
answer and treats *how*-questions (metrics, audit frequency, mechanics) as out of remit;
the Proposer defends scope boundaries and routes implementation detail to open questions
instead of swallowing it. This single reframe is what turned `[3,3,3]` stalls into
`[2,1,0]` convergence with genuine `defend`/`revise`/`concede` exchanges.

I also made the Critic mark true **policy/stakeholder questions** (e.g. who may view
another team's diplomatic contacts) as `deferred_to_human` rather than "resolving" them -
this is how genuine open questions reach the final document instead of being papered over.

The **Summarizer** is a separate role that never debated, so it can't spin the result; it
only faithfully captures the agreed scope and surviving tension. All three emit strict
JSON, so the orchestrator reads *signals*, not prose - keeping domain reasoning in prompts
and control flow in code.

I tuned **temperature per role** to match each agent's job: Proposer warm (0.5, to
generate varied concrete proposals), Critic cool (0.2, to apply its rules consistently),
Summarizer cool (0.2).

## 2. How termination works and what I considered

The two failure modes are guarded on both sides. **Immediate agreement** is blocked by
the Proposer's stance rules, the Critic's ban on round-1 satisfaction, and a hard
`min_rounds = 2` floor in code (defence in depth). **Infinite looping** is blocked first
*conceptually* by the scope-vs-implementation reframe above — which gives "done" a finite
definition — and then *mechanically* by the layered exit below. The unifying device is the
Critic's `status` field: it is simultaneously the prompt mechanism that forces honest
convergence and the structured signal the controller reads, so the same artifact prevents
both failures.

A max-round counter only answers "have we talked enough?", not "are we done?". My
contract is layered and semantic-first (`orchestrator._should_stop`):

1. **`critic_satisfied`** - the healthy exit, triggered when **zero `open` challenges
   remain** (every challenge is `resolved` or `deferred_to_human`). I originally also
   required the Critic's free-text `verdict: SATISFIED`, but found the model emits that
   flag *unreliably* - it withholds SATISFIED while a `deferred_to_human` item exists,
   conflating "deferred" with "unresolved". So I now trust the **objective derived signal**
   (the open-issue count, computed from the Critic's own per-challenge labels) over its
   self-reported flag. Preferring structured state to model self-report measurably
   improved exits.
2. **`converged_stall`** - a real failure mode I catch rather than mask: if the open-issue
   count fails to strictly decrease for `stall_limit` consecutive rounds, the agents are
   rephrasing without progress, so I stop and push the residue into open questions.
3. **`max_rounds_cap`** - a pure safety valve so cost can't run away; if hit, the document
   is honestly marked unresolved rather than faking consensus.

A `min_rounds = 2` floor (also enforced in the Critic prompt) makes trivial round-1
agreement impossible. The `open_issue_history` is printed every run so a reviewer can see
*why* the loop ended.

**Alternatives rejected:** a bare round counter (ends on time, not completion); an
LLM-judge "are you done?" (extra call, unstructured); inter-round semantic-similarity
(fuzzy and unauditable versus a concrete issue count).

**An honest trade-off I observed:** lowering the Critic's temperature to 0.2 made it more
*consistent* - but its dominant instruction is "find specific gaps", so consistency also
made it more thorough, biasing it toward stalls. Across runs the same input sometimes
exits `critic_satisfied` and sometimes `converged_stall`. I treat this as a feature, not a
defect: LLM judgement on "is this answered well enough?" is genuinely borderline, an
instruction is a strong prior rather than a hard constraint, and the layered termination
exists precisely so that *both* outcomes produce a useful, honest decision document.

## 3. One thing I'd do differently with more time

I'd replace the probabilistic convergence with a **code-side guarantee**: track how many
rounds each challenge has been answered-but-still-open, and force it to `deferred_to_human`
after N, so the residual "Critic keeps nitpicking" stall can't happen regardless of
sampling. I'd also add **JSON schema validation with a repair retry** (re-prompt the agent
with the validation error before failing) and the **disagreement-delta** bonus - scoring
the gap between Proposer confidence and Critic severity each round to surface tension
numerically.
