# Reproduce the live cross-agent experiment

This experiment is separate from the deterministic policy CLI. It was run in a blank, unpublished GitHub Codespace with Meko OSS, Copilot CLI 1.0.129 and OpenCode 2.6.7. Both used the user's included Copilot Student entitlement; OpenCode auto resolved to gpt-6-luna. Other model selections may produce different results. Never enable paid overages just to repeat the experiment.

1. Use a disposable cloud workspace. Install the exact official Meko OSS release and verify its SHA256SUMS as described in the README. Serve it only on loopback port 17777 with a fresh `MEKO_HOME`; keep forwarded ports private. Treat the generated client token as a secret.
2. Connect Copilot to the local Meko HTTP MCP endpoint using a session-only JSON configuration (store outside the repository, mode 0600):

```json
{"mcpServers":{"meko":{"type":"http","url":"http://127.0.0.1:17777/mcp","headers":{"Authorization":"Bearer ${MEKO_LOCAL_TOKEN}"},"tools":["conversation_create","memory_add"]}}}
```

   Export MEKO_LOCAL_TOKEN from the isolated Meko client-token file without printing it. In a fresh writer directory use:

```bash
copilot --disable-builtin-mcps --no-custom-instructions --no-ask-user \
  --additional-mcp-config @/path/to/private/mcp.json \
  --allow-tool 'meko(conversation_create)' \
  --allow-tool 'meko(memory_add)' \
  -p 'Design agent for synthetic demo. Create a Meko conversation then save the approved maintainer decision via memory_add using its conversation ID: run cc-20261226-agent; issue 102; normalize-v1 revision 1 approved prepare_patch; trim and collapse every whitespace run to a single ASCII space, preserve case exactly, reject empty or whitespace-only inputs with ValueError; source https://example.invalid/demo/issues/102#decision. Use only Meko tools. Report actual stored IDs.'
```

3. In a separate blank reader directory sign in to OpenCode through the provider's official flow. Do not add a paid plan. Run its baseline with no Meko MCP configured; verify `opencode mcp list` has no servers. Use the exact [matched prompt](../evidence/live-agents/matched-prompt.txt) with only the newly generated datapack ID substituted in both conditions.
4. Connect OpenCode via `meko agent connect opencode`, confirm `opencode mcp list` reports connected. In a fresh reader session run the same prompt with `opencode run --model github-copilot/auto --format default --title contextcon-memory "<matched prompt>"`. Keep logs. The application run marker is in memory text, not the MCP run_id metadata. Use an explicit datapack ID and the default agent ID, with blank conversation/run metadata for text search.
5. Inspect the actual retrieved record and exact proposed function. Review before applying it to an isolated feature branch; independently run the tests. No external write or push is part of this tutorial.

The [Git bundle](../evidence/live-agents/feature-demo.bundle) is a complete small synthetic repository and may be cloned **in a cloud environment** to inspect history. The accompanying patch and tests are in the same evidence directory.

```bash
git clone /path/to/feature-demo.bundle /tmp/feature-demo-review
cd /tmp/feature-demo-review
git log --oneline --graph --all
python -B -m unittest -v
```

The evidence is one real matched synthetic scenario, not a statistical benchmark. Meko OSS stores data in SQLite. Hosted Meko Cloud uses YugabyteDB; test the Cloud adapter separately if entering on that hosted path. Never expose local ports publicly, publish credentials, or automatically submit external PRs.
