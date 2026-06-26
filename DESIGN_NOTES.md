# Deliberation Engine — Design Scratchpad

> My working notes. NOT the deliverable. The graded `DECISIONS.md` gets written later,
> in my own words, once these choices are settled.

## 1. What the system does (one sentence)
Takes a vague feature request (Government CRM domain) + system context, runs a Proposer
and a Critic through N rounds of structured argument, then emits a decision document:
**agreed scope / surfaced assumptions / open questions**.

## 2. Chosen example input
- [ ] Pick one of the 3 examples (or write my own). Note which: ____________________

## 3. Architecture (4 parts — keep them separate)
- **State** — transcript of turns (round, role, content).
- **Agents** — Proposer & Critic = same `call_llm(messages)` with different system prompts.
- **Controller** — owns the loop + round counter + reads stop signal. NO domain logic.
- **Finalizer** — transcript -> structured decision doc. (Bonus: dedicated Summarizer agent.)

Flow: Proposer(init) -> Critic -> [stop?] -> Proposer(respond) -> Critic -> ... -> Finalizer

## 4. Termination contract — DECIDE THESE (the 25% question)
1. Critic's stop signal, concretely (enum? empty issue list? both)? What exact output field(s)?
   - 

2. How do I prevent (a) instant agreement in round 1, and (b) endless looping later?
   - (a) min-rounds guard + prompt rule "cannot be satisfied in round 1":
   - (b) 

3. What does the controller check each round (state it WITHOUT domain knowledge):
   - 

4. Safety cap hit without satisfaction -> what does the final doc say?
   - 

## 5. Proposed file layout (create as I go)
```
Practise/
  README.md            # setup + single run command
  main.py              # CLI entry; wires config -> orchestrator -> output
  orchestrator.py      # the controller loop + termination check
  agents.py            # call_llm + Proposer/Critic/Finalizer call wrappers
  prompts/             # system prompts as standalone files (transparency = SHOULD)
    proposer.md
    critic.md
    summarizer.md
  config.example.*     # injectable feature request (SHOULD: CLI/env/config)
  runs/                # saved deliberation traces (deliverable: sample run output)
  DECISIONS.md         # 500-1000 word narrative (write LAST, in my own words)
```

## 6. Rubric weights (where the points are)
- Agent prompt quality 30% | Termination 25% | Output quality 20% | Architecture 15% | DECISIONS.md 10%

## 7. Open todos
- [ ] Answer the 4 termination questions in section 4
- [ ] Decide LLM client (OpenAI chat model) + how key is configured
- [ ] Draft Proposer prompt (distinct: defends positions)
- [ ] Draft Critic prompt (distinct: specific challenges, min 2 rounds)
- [ ] Implement loop + termination
- [ ] Implement finalizer / structured output
- [ ] Capture one full sample run into runs/
- [ ] Write DECISIONS.md
