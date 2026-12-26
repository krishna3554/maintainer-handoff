# Demo walkthrough (under 5 minutes)

Use actual captured output; do not represent evidence replay as a new live run.

0:00–0:25 Explain repeated investigations and unshared maintainer decisions.
0:25–0:50 Explain architecture: one private Meko datapack, writer and reader, source/revision gate.
0:50–1:25 Show real Copilot conversation and memory-write receipts; explain the initial missing-conversation failure and correction.
1:25–2:05 Show the matched corrected OpenCode baseline (Meko disconnected): ask_maintainer.
2:05–2:45 Show the fresh connected OpenCode run, actual memory_search invocation, retrieved decision, revision and source, and generated function.
2:45–3:20 Show exact applied diff, failed original test run, passing feature tests and Git merge d8d9731.
3:20–3:45 Distinguish the separate 22 automated policy/adapter tests and 5/5 live OSS cross-client tests.
3:45–4:15 Discuss single-scenario limits, synthetic data, OSS vs hosted Meko Cloud, fail-closed behavior and human review.

## Release checklist

- [x] Dedicated Meko Cloud datapack and Workbench recall verified.
- [x] Real OSS smoke verified with separate CLI and SDK clients.
- [x] Two distinct actual coding-agent harnesses with separate sessions.
- [x] Exact matched model-level control and assisted run; failed attempts retained.
- [x] Agent-produced local feature, independent regression tests and local merge.
- [ ] Hosted Meko Cloud external-agent run or confirmed organizer acceptance of OSS.
- [ ] Review public repository and video with owner; publish with explicit approval.
- [ ] Owner approves hackathon submission; verify receipt.

Target completion January 16, 2027. Registration email gives earlier event end January 17 at 23:00 IST; the public timeline gives January 18 at 13:29 IST. Use the earlier planning cutoff until reconciled.
