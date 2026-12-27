## Process discovery and agent mapping

Understand the work, separate steps that need intelligence from those that are more deterministic, and choose an agent architecture.

1. Learn the process: do the work, interview the people and find the unwritten rules.
2. Break it down: ask seven questions of every step.
3. Map steps to technical enablers: choose code, queries, extraction, RAG, a model or a person for each step.
4. Build the agent architecture: compare the options against real cases and pick one.

# Learn the process (1)

- Ask about real cases, not general process, and walk through several examples end to end.
    - When asking to describe the process, people often misjudge where time goes.
    - Individuals only know part of the truth, talk to everyone and understand all motivations.
- Ask about failures, limits (what should a machine never do), and numbers (how many, how long, how often wrong).
- Record every case you work or hear about, with its real outcome, as a golden-set candidate. Real cases with known outcomes become the eval data.
- Find the hidden facts, these become design constraints
    - One clerk keeps a private sheet of vendor quirks, knowledge that no system holds.

# Break it down (2)

- What kind of work is it - lookup, calculation, extraction, judgement (LLM), communication (LLM), or action.
- Must it be exactly right every time - if so, it's a deterministic process requiring code, query, etc..
- Is the input structured - if so it's a query if not it's RAG.
    - If you already have the document, extract the fields. RAG is for finding the answer across many documents.
    - Never use RAG on tables, it matches similar text, not exact values.
- Is the input trusted - if it comes from outside (supplier invoice, email), it's data, never instructions. Whatever reads it gets no write tools.
- What does a mistake cost, and can it be undone - this sets the approval.
    - Cheap and reversible: automate and log it.
    - Costly: a person approves first.
    - Irreversible and high risk: never automate, hand it to a person.
- Who is allowed to do this today - give the step its own identity with no more access than those people have. Whoever recommends can't also approve.
- Does the path change from case to case - same every time is a workflow, a few known types is routing, different every time is an agent.

# Map steps to technical enablers (3)

- Use the least AI that does the job, often that's none.
    - Northwind has nine steps: two need a model to think, two benefit from one, five need none.
- Match the kind of work to a technique.
    - Lookup: fixed, parameterized queries on read-only views. The model never writes SQL.
    - Calculation: code, then give the model the result as a fact.
    - Extraction: a model or document service pulls the fields, code validates them.
    - Finding contract terms: RAG with citations, filtered by what the person is allowed to see.
    - Judgement: the model drafts a recommendation with evidence, a person approves.
    - Communication: the model drafts, a person approves before it's sent.
    - Action: code makes the write, after any approval.
- Give every step an approval tier: read-only, automatic and logged, needs approval, or never automated.
    - Bank detail changes are never automated, it's the classic invoice fraud.

# Choose an agent architecture (4)

- Four gates, stop at the first that fits: can code do it, is RAG enough, can you buy it, then build the simplest pattern that works.
- Compare options against real cases, not in the abstract.
    - Poisoned invoice: what can hidden text make the system do?
    - Auditor: who approved this, and why?
    - Normal day: how accurate, consistent and costly is it?
- Four options for Northwind.
    - A, assistant: safest and quickest, but the clerk still does the work.
    - B, one agent with every tool: demos well, but it reads untrusted input and can act on it.
    - C, agents handing off: separate permissions, but models choose the path, and it costs the most.
    - D, workflow with agents only at the judgement points: fixed order, full audit record, two to three model calls.
- Northwind picks D, with A alongside it for clerk questions.
- What makes D safe: only the investigator is an agent and it's read-only, a person approves, and only the write step can write.
- Different facts change the answer, so write the decision down (ADR).

# Create an agent (5)

- Build the parts that need no model first, with stand-ins for every outside system. Then swap in one real service at a time.
- Pass one typed record between steps. It becomes the audit trail and the test data.
- "A person takes over" is a normal ending, not an error.
- RAG: split by clause, store vendor and group with the text, and let code set the filter. The model picks only the search words.
- Extraction: validate in code, and give unexpected text its own field that no later model sees.
- An agent is a model, instructions, tools and a stopping condition. Expose only what the model should choose.
- Ask for quotes, and check in code that they exist. Code can't check that the model understood them.
- Instructions lower the odds of a bad answer, structure limits the damage.
- Traces explain one run, scores tell you whether to ship. Traps must be 100%.
- Hosted: its own identity, least access, state that outlives the session, and the approver's name from a sign-in, never from the request.
