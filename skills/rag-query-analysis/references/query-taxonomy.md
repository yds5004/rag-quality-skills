# Query taxonomy

Assign exactly one **intent** and zero or more **risk flags** to each query.

## Intents

| Intent | Definition | Example |
|---|---|---|
| `lookup` | A single fact that one passage can answer | "What is the travel per diem for managers?" |
| `procedure` | How to do something; answer is a sequence of steps | "How do I request a new laptop?" |
| `definition` | Meaning of a term, acronym or code | "What does RMA stand for?" |
| `comparison` | Two or more items compared | "Difference between plan A and plan B" |
| `aggregation` | Needs counting, listing or combining many passages | "List all policies updated this year" |
| `multi_hop` | Needs facts from two passages chained together | "Who approves expenses for the team that owns product X?" |
| `troubleshooting` | Symptom → cause/fix | "Error E42 when exporting the report" |
| `navigational` | Wants a specific document or page | "Expense policy PDF" |
| `chit_chat` | Not an information need | "Thanks!" |
| `out_of_scope` | Answer is not in the corpus by design | "Weather tomorrow" |
| `unclear` | Cannot tell without more context | "the new one" |

## Risk flags

| Flag | Why it is risky |
|---|---|
| `ambiguous` | Several readings; retrieval may pick the wrong one |
| `numeric` | Numbers, amounts, dates — small retrieval errors become wrong answers |
| `time_sensitive` | Depends on "latest", "this year", versions |
| `negation` | "not", "without", "except" — embeddings often ignore it |
| `rare_term` | Product codes, part numbers, names — lexical match matters |
| `long_query` | More than ~30 words; may need decomposition |
| `code_mixed` | Mixed languages or scripts |
| `personal_data` | Contains or asks for personal information |

## Tips

- Short keyword queries (1–2 tokens) are usually `navigational` or `lookup` with `rare_term`.
- If a query needs a table or a chart to answer, mark `aggregation` and `numeric`.
- `out_of_scope` queries belong in the eval set: a good system should retrieve nothing relevant and say so.
