# DECISIONS
The Deliberation Engine is a simple three-role system - Proposer, Critic, and Summarizer - built in plain Python using the OpenAI chat completions API (gpt-4o-mini). I deliberately avoided using any agent framework like LangGraph or CrewAI. The core of this task lives in two places: the quality of the prompts and the termination logic. Hiding that behind a framework would have made it harder to explain what I actually built (I wanted something simple and direct). The whole thing is around 300 lines of code, with prompts kept in clean markdown files and the main control flow in *orchestrator.py*.
I also save every run as a timestamped JSON file in the /runs folder for easy debugging.

## 1. How I designed the agent prompts and why
My biggest worry was avoiding the two classic failure modes: the agents either agree too quickly with almost no discussion, or they argue forever without making progress.

I tried to make the tension structural rather than just asking them to "be critical" or "be constructive."
For the **Proposer**, I required it to:

- Surface hidden assumptions.
- Define clear scope (what’s in, what’s out).
- Set measurable success criteria.
- Take an explicit stance on every challenge: defend, revise, or concede.

I learned the hard way that just saying "revise" wasn’t enough. In early versions the Proposer would claim it was revising but leave the actual scope text unchanged. So I added a rule that any revision must be visible in the scope/assumptions themselves.

For the Critic, I banned generic feedback like "this needs more detail." It has to track every challenge with a stable ID (C1, C2, etc.) and mark each one as open, resolved, or deferred_to_human.

The real breakthrough came after seeing a bunch of bad runs. The agents kept fighting over implementation details instead of scope. Once I explicitly told both of them to focus on scope clarity (what the feature is) versus implementation (how it’s built), things improved dramatically.

The Critic now closes a challenge once it gets a reasonable answer at the scoping level. The Proposer defends its boundaries instead of endlessly expanding scope. I also made sure the Critic marks genuine policy questions (like confidentiality and access rules) as deferred_to_human instead of pretending they’re resolved. These are things only real stakeholders should decide.

The Summarizer is a neutral third role that only sees the final transcript and produces the decision document. All three agents are forced to output strict JSON, which makes the orchestrator’s job much cleaner.
I also tuned temperature per role: 0.5 for the Proposer (to get more creative proposals) and 0.2 for both Critic and Summarizer (for consistency).

Lowering the Critic to 0.2 made it more consistent, but because its instinct is to find gaps, that also made it stall more often. The variance is real - which is exactly why the layered termination matters: every path still ends with a useful document.

## 2. How termination works and what I considered
I put a lot of thought into when the loop should stop. I block trivial one-round agreements with a hard *min_rounds = 2*, plus rules in the Critic prompt. For infinite loops, I rely on two things:

- The scope-vs-implementation distinction (which makes "done" a finite goal)
- A layered stopping logic in code.

The main exit conditions are:

- *critic_satisfied*: No open challenges left.
- *converged_stall*: Open issues stopped decreasing for several rounds.
- *max_rounds_cap*: a hard safety limit.

NB:A bare max-round counter only answers "have we talked enough?", not "are we done?" - so the cap is deliberately the last of the three, a pure safety net, with the two meaningful exits ahead of it.

I track the number of open issues each round so it’s easy to see what happened. I learned that trusting the Critic’s structured status fields is more reliable than trusting its free-text "SATISFIED" verdict.

I considered a bare round counter (rejected - ends on time, not completion) and an LLM 'are you done?' judge call (rejected -an extra call and another unreliable free-text flag), and chose the open-issue count because it's derived from the Critic's own labels.

## 3. One thing I'd do differently
With more time, I’d add a hard code-level rule that automatically marks a challenge as *deferred_to_human* after it stays open for too many rounds. That would prevent the Critic from nitpicking forever.

I’d also add proper JSON schema validation with automatic retries when an agent returns bad output.

Overall, this was a really interesting project. It showed me how much of agent behavior comes down to careful prompt design and having good exit conditions.