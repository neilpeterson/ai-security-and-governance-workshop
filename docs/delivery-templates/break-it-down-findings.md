# Break it down findings

Template for the Break it down part of process discovery. Use it on any process: it turns what you learned about the work into one decision per step, a technique, an approval tier and the controls it needs. The step table it produces is what you use next to choose the architecture.

## How to use this template

1. Copy this file into the project's folder and fill in the project details.
2. List every step of the process in the step inventory, in the order the work happens today.
3. Fill in one step findings block per step; copy the block for each extra step. Answer the seven questions with what you saw or were told, and note who told you.
4. Use the [answer key](#answer-key-the-seven-questions) to pick the answer that fits, then record the action, technique, approval tier and a one-sentence reason. The action names what does the work, such as a query, a code function or an LLM. Always name the LLM if there is one: a technique such as document extraction can run with or without it.
5. Answer the path question for the process as a whole, then fill in the step table and the model split.
6. Log anything you could not answer under open questions, with an owner, before you choose the architecture.

## Project details

| Field | Entry |
|-------|-------|
| Organization | |
| Process being broken down | |
| Process owner | |
| Prepared by | |
| Date | |
| Use case scores (impact, feasibility, desirability) | |
| Sources from learning the work (interviews, walkthroughs, documents) | |
| Baseline (volume, handling time, error rate) | |
| Hard constraints (approval thresholds, never-automate rules, segregation of duties) | |

## Step inventory

List each step as the work happens today, before you decide anything about it. Include steps that look trivial: they are often where a hidden approval or exception lives.

| # | Step | Who does it today | Systems it touches | Time (min) | Volume |
|---|------|-------------------|--------------------|------------|--------|
| 1 | | | | | |
| 2 | | | | | |
| 3 | | | | | |
| 4 | | | | | |
| 5 | | | | | |

## Step findings

One block per step. Each answer settles one design decision.

### Step 1: step name

| Field | Entry |
|-------|-------|
| Who does it today | |
| Systems it touches | |

| Question | Answer | Evidence and source |
|----------|--------|---------------------|
| 1. What kind of work is it? | | |
| 2. Must it be exactly right every time? | | |
| 3. Is the input structured? | | |
| 4. Is the input trusted? | | |
| 5. What does a mistake cost, and can it be undone? | | |
| 6. Who is allowed to do this today? | | |
| 7. Does the path change from case to case? | | |

| Decision | Entry |
|----------|-------|
| Action: what does the work | |
| Technique | |
| Approval tier | |
| Reason, in one sentence | |
| Controls the answers call for | |
| Exceptions and edge cases seen | |
| Open questions for this step | |

## Process as a whole

Ask question 7 of the whole process too. The answer decides what controls the sequence, and usually shows that only one or two steps need an agent.

| Question | Answer | Evidence and source |
|----------|--------|---------------------|
| Does the path change from case to case? | | |
| Which steps vary, and why? | | |
| Can cases be classified into a few known types? | | |
| Where does one person hand off to another? | | |

## Step table

The main output of this template. Fill it from the step findings, one row per step of the process, and use it next to choose the architecture.

| # | Step | Kind of work | Action | Technique | Approval tier | Model use | Reason |
|---|------|--------------|--------|-----------|---------------|-----------|--------|
| 1 | | | | | | | |
| 2 | | | | | | | |
| 3 | | | | | | | |
| 4 | | | | | | | |
| 5 | | | | | | | |

Use these values in the table:

| Column | Choices |
|--------|---------|
| Action | Trigger · Query · Code function · Search · LLM (one model call) · LLM agent (a model that chooses its own tool calls) · Person. Join them with + when a step needs more than one, in the order they run |
| Technique | Trigger, no AI · Query or API call, no AI · Code, no AI · Write tool, no AI · Document extraction · RAG with citations · Model drafts a judgment · Model drafts a message · Not automated |
| Approval tier | None · Read-only · Automatic, logged · Person approves first · Never automated |
| Model use | Needs a model to think · Benefits from a model · No model · Person only |

**Model split.** Count the Model use column. Show this split early to anyone who expects one agent to do the whole job.

| Needs a model to think | Benefits from a model | No model | Person only |
|------------------------|-----------------------|----------|-------------|
| | | | |

## Open questions, risks and sign-off

Close or assign every open question before you choose the architecture. An unclear safeguard is a reason to stop, as it was when you qualified the use case.

| Open question or risk | Step | Owner | Due | Resolution |
|-----------------------|------|-------|-----|------------|
| | | | | |
| | | | | |
| | | | | |

| Sign-off | Name | Date | Notes |
|----------|------|------|-------|
| Process owner agrees the steps are complete | | | |
| Approval tiers agreed with the business | | | |
| Identities and permissions reviewed by security | | | |

## Answer key: the seven questions

Each question decides one thing. Pick the answer that fits what you saw, then apply what it leads to.

### 1. What kind of work is it?

Decides whether the step needs a model at all.

| If the step is | Then use |
|----------------|----------|
| An event that starts the process | A trigger; no model |
| Lookup of a value | A query, code function or API call; no model |
| Calculation | Code; no model |
| Extraction from messy documents | A model or document-extraction service that returns named fields |
| Judgment | A model that drafts a recommendation with its evidence |
| Communication | A model that drafts the message |
| Action, such as updating a record | Code that makes the write; question 5 sets the approval |

### 2. Must it be exactly right every time?

Decides whether a model's output can be used as it is.

| If the answer is | Then |
|------------------|------|
| Yes, and code can produce it | Use code, SQL or rules, and give the model the result as a fact |
| Yes, but only a model can read the source | Let the model extract it, validate it in code and send failures to a person |
| No, a good draft is enough | Use a model, and let question 5 decide who reviews it |

### 3. Is the input structured?

Decides how the step gets its data.

| If the input is | Then |
|-----------------|------|
| Structured: rows and columns, even in a spreadsheet | Query it with SQL, a code function or an API call |
| Unstructured, and you already have the document | Extract the fields you need from it |
| Unstructured, and the answer could be in any of many documents | Search them with retrieval-augmented generation (RAG) and return citations |

Don't use RAG on tables. It finds text by similar meaning, not exact match, so it can return a nearly identical but wrong row.

### 4. Is the input trusted?

Decides whether to separate the component that reads the input from the one that acts.

| If the input is | Then |
|-----------------|------|
| From outside, such as a customer's or supplier's document or email | Treat it as data, never instructions. The reader gets no write tools, and nothing it produces triggers an action without a check |
| Internal, but contains text outsiders wrote | Treat it as from outside |
| Created and controlled inside the organization | Use it normally, within the permissions from question 6 |

### 5. What does a mistake cost, and can it be undone?

Decides the approval tier.

| If a mistake is | Then |
|-----------------|------|
| Cheap and reversible | Run it automatically and log it |
| Costly or committing | A person approves before it happens, and the approval is recorded |
| Irreversible and high-risk | Never automate it; flag it and hand it to a person's existing procedure |

### 6. Who is allowed to do this today?

Decides the step's identity and permissions.

| If today | Then |
|----------|------|
| Only certain people or roles can do it | Give the step its own identity, with no more access than those people have |
| People see different data depending on who they are | Filter results by the permissions of the person being served |
| One person prepares and another approves | Keep them apart: the component that recommends can never approve |
| Access is broader than the job needs | Don't copy it; grant only what the step uses |

### 7. Does the path change from case to case?

Decides what controls the sequence. Ask it of each step and of the whole process.

| If the path is | Then |
|----------------|------|
| The same every time | Write a workflow in code |
| One of a few known types | Classify the case, then route it down a fixed path |
| Different each time, because each finding decides the next step | Use an agent, with limited tools and a stopping condition |
