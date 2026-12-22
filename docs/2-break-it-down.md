# 2. Break it down

Put every step through the same seven questions. Each answer settles one design decision, so by the end you know the step's technique, safeguards, approval tier, permissions and place in the sequence.

Record your answers in the [Break it down findings template](delivery-templates/break-it-down-findings.md).

## 1. What kind of work is it?

**Decides:** whether the step needs a model at all.

| If the step is | Then use |
|----------------|----------|
| Lookup of a value | A query, code function or API call; no model |
| Calculation | Code; no model |
| Extraction from messy documents | A model or document-extraction service that returns named fields |
| Judgment | A model that drafts a recommendation with its evidence |
| Communication | A model that drafts the message |
| Action, such as updating a record | Code that makes the write; question 5 sets the approval |

*Northwind:* computing the price variance is calculation, so it is code. Choosing a resolution is judgment, so a model drafts it.

## 2. Must it be exactly right every time?

**Decides:** whether a model's output can be used as it is. Models are right most of the time, which is not enough when money moves on the answer.

| If the answer is | Then |
|------------------|------|
| Yes, and code can produce it | Use code, SQL or rules, and give the model the result as a fact |
| Yes, but only a model can read the source | Let the model extract it, then validate it in code and send failures to a person |
| No, a good draft is enough | Use a model, and let question 5 decide who reviews it |

*Northwind:* an invoice total comes from a scanned PDF, so a model extracts it and code checks that the line items add up.

## 3. Is the input structured?

**Decides:** how the step gets its data.

| If the input is | Then |
|-----------------|------|
| Structured: rows and columns, even in a spreadsheet | Query it with SQL, a code function or a REST call |
| Unstructured, and you already have the document | Extract the fields you need from it |
| Unstructured, and the answer could be in any of many documents | Search them with retrieval-augmented generation (RAG), and return citations |

Don't use RAG on tables. RAG finds text by similar meaning, not exact match, so a search for PO-10452 can return the nearly identical row for PO-10425.

*Northwind:* query the PO, extract fields from the invoice PDF, and use RAG to find the contract clause.

## 4. Is the input trusted?

**Decides:** whether to separate the component that reads the input from the one that acts.

| If the input is | Then |
|-----------------|------|
| From outside, such as a supplier's invoice or email | Treat it as data, never instructions. The component that reads it gets no write tools, and nothing it produces triggers an action without a check |
| Internal, but contains text outsiders wrote, such as a ticket opened from an email | Treat it as from outside |
| Created and controlled inside the organization | Use it normally, within the permissions from question 6 |

*Northwind:* the component that reads the invoice cannot approve it, send email or update the ERP.

## 5. What does a mistake cost, and can it be undone?

**Decides:** the approval tier.

| If a mistake is | Then |
|-----------------|------|
| Cheap and reversible | Run it automatically and log it |
| Costly or committing | A person approves before it happens, and the approval is recorded |
| Irreversible and high-risk | Never automate it; flag it and hand it to a person's existing procedure |

*Northwind:* ticket updates are automatic, supplier emails need approval, and bank-detail changes are never automated.

## 6. Who is allowed to do this today?

**Decides:** the step's identity and permissions.

| If today | Then |
|----------|------|
| Only certain people or roles can do it | Give the step its own identity, with no more access than those people have |
| People see different data depending on who they are | Filter results by the permissions of the person being served |
| One person prepares and another approves | Keep them apart: the component that recommends can never approve |
| Access is broader than the job needs | Don't copy it; grant only what the step uses |

*Northwind:* everyone can read the whole file share, but contract search returns only what the clerk should see.

## 7. Does the path change from case to case?

**Decides:** what controls the sequence. Ask it of the process as a whole as well as each step.

| If the path is | Then |
|----------------|------|
| The same every time | Write a workflow in code |
| One of a few known types | Classify the case, then route it down a fixed path |
| Different each time, because each finding determines the next step | Use an agent, with limited tools and a stopping condition |

*Northwind:* the overall sequence is fixed, so it is a workflow. Only evidence gathering varies, so only that step is an agent.

## Further reading

- [OWASP Top 10 for LLM Applications](https://genai.owasp.org/llm-top-10/): prompt injection, excessive agency and related risks

Next: [3. Map steps to technical enablers](3-map-steps-to-technical-enablers.md)
