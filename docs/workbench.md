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
    D --> F[Draft in Codex]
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
| Explicit approved text generation in Butler | Codex |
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
