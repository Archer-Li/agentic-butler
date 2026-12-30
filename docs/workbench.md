# Today and Workflows

After [setting up a personal project](../README.md#quick-start), run
`pco --config pco.json ui --open`. Expand the strip to see Today. The brief
is computed locally on refresh. Open jumps to the appropriate Butler panel.
The monitor distinguishes status reports from recent hook events. It
doesn't inspect other applications or attach to running shells.

```mermaid
flowchart LR
    A[Event or selected CI evidence] --> B[Today]
    B --> C[Choose workflow]
    C --> D[Review stage assignments]
    D --> E[Copy brief to your tool]
    D --> F[Prepare a pending stage]
    I --> L[Review result]
    L -->|Choose next stage| F
    F --> G[Inspect scope]
    G --> H{Approve?}
    H -->|Yes| I[Separate run action]
    H -->|No| J[Stop]
    E --> K[Report outcome]
    I --> K
    K --> C
```

## Try a workflow

Select CI investigation, review or task. Dynamic ranks installed candidates
using the last 500 reported outcomes in the local database, filtered to the
same workflow and stage. The score is (wins + 1) / (reports + 2), with
median successful duration and then catalog order as tie breakers. Separate
databases keep histories separate. Template takes the first installed CLI.
Custom lets you override agent, model and effort. Assignments are advisory.
They do not change provider settings or prove a model is available.

Add optional context, then copy a stage brief or use Draft in Codex.
Drafting fills the existing text editor. Check the project and exact inputs
before preparing and approving. Codex uses its existing text adapter and
defaults. To bind a diagnosis to changing files, use CI investigations
instead of copying a static brief. Changed evidence invalidates pending
analysis. Marking a fix shifts attention to verification. A verified case
leaves the queue. No automatic edits, pushes or review comments.

```sh
pco --config pco.json brief
pco --config pco.json plan ci
pco --config pco.json handoff PLAN_ID diagnose
pco --config pco.json outcome PLAN_ID diagnose success --duration-ms 2400 --cost-microusd 12500
pco --config pco.json session-report --project personal --agent agy --session demo running
pco --config pco.json memory-read --project personal --query "SQLite lock" --retrieval hybrid --limit 3
```

Replace PLAN_ID with the returned ID. Plans expire after 24 hours.
Report once per stage, through the UI or CLI. Optional time and cost are
self-reported. 12500 microdollars means $0.0125. Totals cover only reports
with prices, not account usage. Reports are retained locally. Running and
waiting sessions become stale after ten minutes without an update. Only
the latest 30 reports per project from the past day appear. Memory requires
separate opt-in. Hybrid uses BM25 and character vectors by default.

## Compatibility

| Interface | Coverage |
| --- | --- |
| Discovery and manual stage briefs | Codex, Claude Code, Antigravity CLI, Gemini CLI, Copilot CLI, Cursor Agent, OpenCode, Aider, Cline, Qwen Code, Goose, Kiro CLI, Factory Droid and Amp |
| Native event hooks | Codex and Claude Code |
| Explicit approved text generation in Butler | Codex and opt-in Claude Code workflow stages |
| External clients | MCP over stdio or manual session-report for other tools |
| Live synthetic diagnostic | Antigravity CLI with a separate opt-in test |

For a compatible MCP host, register a local stdio server with the following
command and arguments. Use absolute paths and a unique session label.
For a bridge-only project set `"tools": []` in pco.json.

```json
{
  "command": "/absolute/path/to/pco",
  "args": ["--config", "/absolute/path/to/pco.json", "mcp", "--project", "personal", "--agent", "agy", "--session", "demo"]
}
```

The bridge negotiates MCP 2025-06-18. It offers only `butler_plan` (kind
ci, review or task) and `butler_status` (running, idle, waiting, completed
or failed). It reveals the recommended CLI name to the client. Reports are
unverified local observations. There is no approval, execution, file,
transcript or memory tool. A client must actually call the status tool.

## Optional live check

From an installed checkout use `python eval/agy_smoke.py --approve-synthetic-agy`
only if you trust your local agy installation and account settings. It sends
one synthetic arithmetic question to Antigravity in plan mode from an empty
temporary workspace. The provider may bill usage and retain history.
The test requests sandboxing and never auto-approves tools. Host support for
sandboxing varies. It checks the response and records the outcome in a
temporary Butler database. This test is excluded from automated CI.

## Live stage handoff

Live execution is off by default. Set `agent.enabled` to true and list
`codex` in the project's tools for Codex stages. To also allow Claude Code
stages, include `claude` in that list and set the agent section to
`{"enabled":true,"provider":"codex+claude","timeout_seconds":60}`.
Restart the companion. This does not install a hook or authenticate a CLI.

1. Build a review workflow and choose a project. Enter only evidence you
   want the selected provider to receive. For a mixed plan use Custom and
   assign the review and draft stages to different supported providers.
2. Select **Prepare first stage**. Live text tasks shows the provider,
   prompt, and scope. Inspect it, approve that exact job, then run it.
3. Review the answer. **Prepare next stage** creates a new pending job
   containing the original context and the immediate previous answer as
   untrusted JSON data. Check the destination before approving any transfer.
   No comment is posted. No files are changed by the workflow.

The CLI equivalent uses a plan ID followed by job IDs and separate hashes.
The sample assumes a machine with Codex as the first detected CLI.

```sh
pco --config pco.json plan review --mode template
pco --config pco.json agent-stage PLAN_ID --project personal --context "Review this synthetic expression: add(a,b) returns a-b"
pco --config pco.json agent-approve FIRST_JOB --expect-scope FIRST_HASH
pco --config pco.json agent-run FIRST_JOB
pco --config pco.json agent-next FIRST_JOB
pco --config pco.json agent-approve SECOND_JOB --expect-scope SECOND_HASH
pco --config pco.json agent-run SECOND_JOB
```

A plan can prepare each position once. Rebuild after failure, revocation,
expiry or changed inputs. Plans expire after 24 hours. Pending approvals also
have their own shorter lifetime. Prompts and results remain in local job
history. Stage prompts have an 8,000 UTF-8 byte cap including prior output.
No memory is attached automatically in this mode. Model and effort controls
remain advisory. Unsupported providers require manual handoff.

The experimental Claude adapter requires a trusted native Claude executable,
existing login and support for [the Claude Code CLI flags](https://code.claude.com/docs/en/cli-reference).
It uses an empty temporary working directory, safe mode, an empty tool set,
strict empty MCP configuration and one print turn. Managed host policies
may still apply. The adapter is tested with fixtures and a synthetic
subprocess. Live Claude authentication and billing are not verified.
