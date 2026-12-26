# ContextCon entry draft — NOT SUBMITTED

**Project:** Maintainer Handoff

**Track:** One Memory, Every Coding Agent (Coding agents and ADLC)

**Problem:** Contributors using different AI coding tools repeatedly investigate the same issue, propose duplicate changes, or miss superseding maintainer decisions because critical context is tied to one session.

**Solution:** A source-grounded cross-agent handoff backed by Meko. One coding client records a human-approved decision as a versioned memory. A second independent client retrieves that decision in a new session, checks its lineage, and cites the canonical PR or proceeds with a bounded approved change. Missing/conflicting memory asks for maintainer clarification. Human review remains mandatory before a merge.

**Why Meko:** The shared datapack provides durable cross-client memory, semantic lookup, inventory validation and conversation traces. The app itself does not store the authoritative decisions between live agent sessions. Copilot CLI and OpenCode used the same private Meko OSS datapack via native MCP; Meko Cloud Workbench recall was verified separately.

**Verification to date:** 22 offline tests pass; real Meko OSS CLI-to-Python SDK smoke test passed 5/5; separately a real Meko Cloud Workbench session retrieved the saved decision in a new session. Two real coding harnesses now ran against the same Meko OSS datapack. Copilot wrote the approved normalization decision; OpenCode retrieved it and returned an implementation. Matched no-memory control returned ask_maintainer. A separate evaluator applied the exact agent output, verified a failing baseline and 5/5 passing tests, then merged the synthetic feature locally (d8d9731). No hosted Cloud external-agent run or generalized token/latency claim. See evidence/verification.md and evidence/live-agents/.

**Submission links:** Repository and video: pending verification and user approval. No actual application or publication yet.
