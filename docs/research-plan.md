# Research plan and design notes

This document records how `rag-quality-skills` was designed and what still needs to be validated.

## 1. Questions

1. What do agent-skill repositories that gain traction have in common, and what format must a skill follow to be portable?
2. Which retrieval-quality tasks does a RAG team repeat every week that an agent can do reliably?
3. Can an LLM judge replace human relevance labels, and under what safeguards?
4. Which metrics and statistical checks are enough for a ship / hold decision without a dedicated IR team?

## 2. Sources reviewed (December 2026)

| Topic | Source | What we took from it |
|---|---|---|
| Skill format | Agent Skills specification (agentskills.io) | Required `name` / `description` frontmatter, naming rules, `scripts/` `references/` `assets/` layout, progressive disclosure, SKILL.md under 500 lines |
| Market signal | GitHub trending, early December 2026 (`mattpocock/skills`, `cursor/plugins`) | Developers are adopting small, task-focused skill collections; a narrow domain collection can stand out |
| LLM judging works at system level | Upadhyay et al., *A Large-Scale Study of Relevance Assessments with LLMs* (TREC 2024 RAG, arXiv:2411.08275) | LLM (UMBRELA) labels produced system rankings that correlated highly with fully manual NIST labels; humans applied stricter relevance criteria |
| LLM judging has limits | Clarke & Dietz, *LLM-based relevance assessment still can't replace human relevance assessment* (arXiv:2412.17156) | Circularity when the same LLM reranks and judges, susceptibility to gaming, bias toward LLM rankers, weak agreement at the top of the ranking |

## 3. Design decisions

| Decision | Reason |
|---|---|
| Three skills (analysis → judging → regression) instead of one large skill | Each maps to a separate weekly task; smaller skills trigger more reliably and load less context |
| Graded 0–3 labels, TREC formats | Compatible with existing IR tooling and TREC-style evaluation |
| Mandatory human-agreement check in the judging skill | Addresses the limits reported by Clarke & Dietz while keeping the speed reported by Upadhyay et al. |
| "No circular grading" rule | Directly from the circularity finding |
| Per-query wins/losses and per-segment deltas in every report | Averages hide regressions in small but important query types |
| Paired randomization test | No normality assumption; works for 50–300 queries |
| Standard library only | Runs in any agent sandbox without installs |

## 4. Validation plan (not done yet)

1. Run the three skills on a public benchmark with human qrels (for example a BEIR subset or TREC RAG topics) and report judge–human kappa.
2. Compare the skill's ship/hold verdicts against known reranker improvements on the same benchmark.
3. Test the query-analysis taxonomy on a Korean query set and measure inter-annotator agreement between two humans and the agent.
4. Publish results in `results/` and a write-up on ncue.net.

## 5. Known limitations

- Toy data in `examples/` is synthetic and only demonstrates the file formats and scripts.
- Rule-based flags in `analyze_queries.py` are English/Korean heuristics and will miss cases.
- Kappa thresholds (0.4 / 0.7) are conventional rules of thumb, not guarantees.
