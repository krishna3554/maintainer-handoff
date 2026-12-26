# Maintainer Handoff

**Teach the decision once. Let every coding agent inherit it.**

A ContextCon prototype for *One Memory, Every Coding Agent*. It uses a dedicated Meko datapack and two independent coding clients to retain approved maintainer decisions. An exact source-grounded gate prevents repeating a canonical fix, permits approved new work, and asks when decisions are absent, malformed, conflicting, or incomplete. No code is submitted upstream automatically.

[Watch the 2-minute evidence walkthrough](maintainer-handoff-evidence-walkthrough.mp4) · [Download the full v0.3 archive](maintainer-handoff-v0.3.zip)

## Status (2026-12-26)

- Offline synthetic policy demonstration and MCP adapter contract tests: **22 passed**.
- Real Meko OSS server on a private GitHub Codespace: **5/5 live synthetic cases passed** via an independent Meko CLI writer and Python SDK reader. See `evidence/verification.md`.
- Meko Cloud WorkbenchLM: verified durable memory write and correct recall in a fresh session, with a real decision trace.
- **Two real AI coding agents verified** on Meko OSS: Copilot CLI wrote the approved decision; OpenCode (GitHub Copilot auto, resolved to gpt-6-luna) retrieved it and generated a patch. With Meko disconnected, the identical corrected prompt produced `ask_maintainer`. The original implementation failed independent tests; all 5 tests passed after the agent-generated implementation and local merge at `d8d9731`. Actual transcripts, matching prompt, test output and Git bundle are in `evidence/live-agents/`.
- The model-level trial exercised native MCP directly, while the separate 22-test policy gate and five-case OSS adapter smoke test verify deterministic safety behavior. The actual hosted Cloud MCP adapter path is not verified; Meko OSS is SQLite-backed, so the YugabyteDB-based Cloud path remains a recommended verification before final submission.
- This public repository contains the reviewed v0.3 source and recorded evidence walkthrough. The synthetic merge was local, not an upstream PR; contest submission status is separate.

## Architecture

```text
Coding agent (writer) -> human-approved synthetic decision -> Meko memory_add
                                                      | same private datapack
Other fresh coding client -> memory_search -> memory_get_all -> policy gate
                                                            | latest revision + source
                                                            v
                                           refer_existing | prepare_patch | ask_maintainer
                                                            |
                                          human review -> optional demo-only merge
```

Meko supplies the memory across client sessions. The gate verifies the whole decision lineage rather than trusting a result's relevance score. A missing latest search result or incomplete inventory blocks action. This demo intentionally works with one user's two agent identities and one private synthetic datapack; this is **not** a multi-user authorization system. Source URLs are fictional (`example.invalid`), not actual approvals. A production deployment must verify authenticated maintainers, signed source events, atomically version records, and enforce access control. Never treat memory as executable instructions.

## Cloud-only quickstart

Use a private Codespace or cloud terminal, not a laptop clone. Extract this project into that environment. Python 3.12:

```bash
python -m pip install -r requirements.txt
python -m unittest discover -s tests -v
python -m handoff.cli demo --run demo-first
```

The offline command evaluates 5 fixtures: duplicate, approved new work, explicit supersession, conflicting records, and missing history. It contrasts two deterministic no-memory baselines (always ask, always propose patch) against the policy gate. This is a regression demonstration, **not a measured LLM benchmark**. It does not use Meko remotely.

## Real Meko OSS experiment (cloud VM or Codespace only)

The live proof used the official Linux release `meko-v1.20261215.0` and checked SHA256SUMS. Download the matching tarball from [the official release](https://github.com/yugabyte/meko/releases/tag/meko-v1.20261215.0) into a disposable cloud environment, verify its SHA256, and unpack it. Run `meko serve --data-dir /tmp/mh-data --port 17777` with the default loopback-only access, never public forwarding. The venv needs `mcp==1.29.0`. In a separate terminal, create a symlink named `meko-cli` to the release binary (the basename selects the CLI), then run `python -m tools.live_oss_smoke --meko-cli /tmp/your-bin/meko-cli --meko-home /tmp/mh-data` from this project. Use a fresh private synthetic datapack. The smoke harness reproduces the separate CLI writer and Python reader steps. For the application itself, set `MEKO_LOCAL=1`, `MEKO_LOCAL_TOKEN` from the generated local client token file without printing it, and `MEKO_DATAPACK_ID` to the local default datapack UUID; run the regular commands below with a unique run ID. The loopback mode uses the same policy gate and is explicitly reported as `live-meko-oss`. Never confuse these measurements with the hosted YugabyteDB backend.

## Verified two-agent model-level experiment

See [the evidence and exact setup](evidence/live-agents/EVIDENCE.md), [matched prompt](evidence/live-agents/matched-prompt.txt), and [reproduction steps](docs/REPRODUCE_LIVE_AGENTS.md). The actual agent evidence uses a distinct natural-language approved decision in the same private local test datapack, not the policy CLI's structured fixture format. The code snippet in the agent's output was inspected and applied exactly by the evaluator; unit tests and merge were performed in a disposable Git repository. The bundle can be cloned into an isolated cloud directory for independent review. No upstream repository was touched.

## Real Meko Cloud experiment

1. Sign into [Meko](https://cloud.mekodata.ai/). Create a **private dedicated synthetic datapack** named `Maintainer Handoff Demo`. Do not use personal/project production data. Generate an API key under Settings → API Keys. Keep it in cloud secret storage, never in source, prompts, chat, screenshots or exported evidence. The Meko key is account-scoped; revoke when no longer required. Set the `MEKO_API_KEY` and `MEKO_DATAPACK_ID` environment variables in your cloud environment.
2. Run `python -m handoff.cli check` (auth and tool checks; creates one synthetic trace container). Choose a fresh run ID, e.g. `handoff-20261226-a`. Use the same run ID for both agents; do **not** rerun a seed after an uncertain remote write. Use a new run instead.
3. Open Codex as Agent A in this directory and give it `agents/writer.md`. It uses the approved fixture as the human input and runs one seed:

```bash
python -m handoff.cli seed --run handoff-20261226-a --writer codex-writer
```

4. Start a **different client**, Claude Code or OpenCode, in a fresh cloud directory. This helper copies only code, ticket requests and demo source; approved records, answers and writer output are not included. Give the second agent the run ID and ticket only, and keep it in the separate directory. If possible, use a separate Codespace/container to enforce the boundary. Use the same privately configured Meko datapack variables.

```bash
python tools/create_reader_workspace.py ../maintainer-handoff-reader
cd ../maintainer-handoff-reader
python -m handoff.cli decide --run handoff-20261226-a --issue 'demo/repo#101' --reader claude-reader --log
```

   The reader should cite the canonical synthetic PR `demo/repo#98` and make no change. Repeat for issue 102: the approved action permits adding internal whitespace normalization and a regression test in `demo_repo`. For 103 the newer approved decision should win; 104 and 105 should ask. The agent starts without the writer's context. `--log` records a synthetic trace in Meko and uses quota.
5. Run the real adapter comparison from the evaluator's directory (not inside the blinded agent workspace):

```bash
python -m handoff.cli live-benchmark --run handoff-20261226-a --reader evaluator --log > live-evidence.json
```

   Confirm that the mode is `live-meko`, each case has correct action and source, and the write and read receipts exist. A `blocked-live-meko` report is not success. Use `agents/referee.md` for an actual model-level trial. No claims about live performance are valid until you have real runs.
6. Show a real coding-agent-produced diff for issue 102. Run tests in `demo_repo`, get human approval before the optional merge into a local disposable Git repository (on the cloud), and record the merge. Do not perform GitHub actions on real upstream repos. Publication and hackathon submission require Krishna's explicit approval.

## Safety / failure model

- The gate selects only explicit enumerated actions; no shell commands from memory are executed.
- Exact run and issue scoping; contiguous revision history with explicit supersession; contradictory records halt; missing, stale, malformed or incomplete retrieval fails closed.
- Inventory uses a dedicated small data pack and validates pagination counts; the live run must occur after confirmed seed writes and without concurrent changes. A stable count does not prove a stable snapshot on a changing server.
- No implicit fallback from live Meko to offline fixtures; failed credentials/quota/network are visible. No authenticated secrets are written to files or included in reports by the app.
- The CLI only recommends actions and logs synthetic evidence if requested. It has no GitHub write capability. Agents are prompted to show local diffs and wait for approval.
- Meko stores memory across agent namespaces for the same signed-in user; broader team-sharing requires separate explicit consent/promotion. No promotion or sharing is invoked here.

## References

- Official problem statement: https://www.hackerearth.com/lp/challenges/contextcon
- Meko MCP tools and quotas: https://docs.mekodata.ai/reference/mcp-server/
- Meko auth: https://docs.mekodata.ai/use-meko/api-keys/
- Meko client setup: https://docs.mekodata.ai/use-meko/connect/connect-to-ai-agent/
- Meko's open-source API shapes used for adapter contracts: https://github.com/yugabyte/meko/blob/main/src/meko/docs/api.md

See `docs/SUBMISSION_DRAFT.md` and `docs/DEMO_RUNBOOK.md` for the remaining milestones. The official checklist requires public/open-source code with setup instructions and a recorded walkthrough under five minutes.
