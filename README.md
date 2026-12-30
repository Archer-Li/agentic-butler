# Agentic Butler

![Agentic Butler. Project memory. Human approval.](docs/assets/readme-banner.png)

Agentic Butler brings coding tasks, agent activity and project memory into one local workbench. Start with **Today**, choose a workflow, and decide which evidence to share. A recommendation never grants permission to run a tool.

**[Workflows and agent integrations](docs/workbench.md)** · 14 CLI discovery profiles · optional MCP stdio bridge · [offline retrieval benchmark](eval/README.md)

**Alpha preview · v0.4.0a2** · Python 3.10+ · [MIT License](LICENSE)

[Explore the interactive walkthrough](https://archer-li.github.io/agentic-butler/) · [Markdown overview](docs/project-overview.md)

### Chain two text reviews

In Workflows, choose Review changes, add context, and prepare the first stage.
Inspect its provider and exact input. Approve and run separately. After reading
the result, prepare a second stage to draft comments. Each stage starts
pending. [Configure live stages](docs/workbench.md#live-stage-handoff).

## Quick start

Clone the repository, open a terminal in the checkout, and install in a virtual environment. Agentic Butler has no third-party Python runtime dependencies.

**Windows PowerShell**

```powershell
python -m venv .venv
.venv/Scripts/Activate.ps1
python -m pip install -e .
pco config-init pco.json
```

If PowerShell blocks script activation, use the virtual environment executables directly as shown in [companion setup](docs/companion-setup.md#install-windows--macos).

**macOS or Linux**

```sh
python3 -m venv .venv
. .venv/bin/activate
python -m pip install -e .
pco config-init pco.json
```

In `pco.json`, replace the empty `projects` list with an entry for a project you want Butler to watch. Use an existing absolute workspace path. On Windows, use forward slashes, for example `C:/Users/you/my-project`. List only the native hooks you want to connect. Use an empty tools array for MCP or manual reports alone.

```json
"projects": [
  {
    "name": "personal",
    "workspace": "/absolute/path/to/my-project",
    "tools": ["codex", "claude"]
  }
]
```

Validate the configuration and add a sample signal to try the review flow before connecting a coding tool.

```sh
pco config-check pco.json
pco --config pco.json emit ci_failed "Sample CI failure" --repo personal --event-key quickstart-ci
pco --config pco.json ui --open
```

Keep that terminal running. After the worker picks up the signal, expand the strip, select **Review queue**, open the suggestion and inspect its actions and scope. **Approve preview** records your decision. **Run preview** separately simulates the workflow and writes the result to Activity. You can open the printed local URL in your browser or in the Codex browser panel.

![Agentic Butler's local review queue with a sample workflow awaiting approval](docs/assets/companion-review.jpg)

## How it works

```mermaid
flowchart TD
    Signal["Codex, Claude Code, or a manual signal"] --> Filter["Filter enabled project and tool, then deduplicate"]
    Filter --> Triage["Triage locally and prepare a workflow suggestion"]
    Triage --> Review["Open the review queue and inspect the exact scope"]
    Triage -.-> Notice["Optional notification"]
    Notice --> Review
    Review --> Decision{"Your decision"}
    Decision -->|Approve| Approved["Approved preview"]
    Decision -->|Dismiss| Audit["Local activity and audit log"]
    Approved -->|Choose Run preview| Preview["Recheck scope and simulate"]
    Approved -->|Revoke| Audit
    Preview --> Audit
    Review -->|Choose a configured command| Command["Review command scope and approve separately"]
    Command -->|Choose Run approved command| Result["Run project tests and record output and exit code"]
    Result --> Audit

    classDef gate fill:#d71941,stroke:#d71941,color:#faf6eb
    class Decision gate
```

Workflow previews use local, predefined actions. Optional Ollama triage requires consent, receives only the event kind and has a persistent call limit. Notifications open the review queue. The approval and run controls stay in the panel.

The separate **Live text tasks** tab can run a tool-free Codex text task after you opt in, review the exact prompt and project context, approve that task and explicitly run it. The reviewed text goes to OpenAI through your existing Codex login. See [live task setup, limits and verified behavior](docs/live-acceptance.md).

## Connect Codex and Claude Code

Run the command for each enabled tool. These generate settings snippets for you to review and merge into your host configuration.

```sh
pco --config pco.json host-config --project personal --tool codex --output codex-notify.toml
pco --config pco.json host-config --project personal --tool claude --output claude-hooks.json
```

Codex uses completed-turn notifications. Claude Code uses a Stop hook and has a separate, optional read-only native status line. The generators leave host settings untouched. See [companion setup](docs/companion-setup.md) for installation, notifications, the configuration reference and host requirements. [pco.example.json](pco.example.json) contains all settings, including the default crimson accent. Existing configurations retain their chosen accent.

## CI failure diagnosis

An opt-in investigation connects a CI failure signal to selected logs and source files, a separately approved read-only diagnosis, and a separately approved modification plan. Recommendations react to edits in the selected files. Report a fix to reduce the suggestion to verification, then run a separately approved project check to close it.

Evidence import stays local. Model tasks disclose the exact log and file snapshots sent to OpenAI. This version uses imported CI logs or failed local command output. [Setup, workflow and observation limits](docs/ci-investigations.md).

## Approved project commands

Register a personal project's test command, open **Local commands**, and review its exact arguments, working directory and permissions. Approve it, then choose **Run approved command**. Results include captured output, exit status and the approval audit trail. Workflow details can prepare a matching configured command for separate review.

Commands are disabled by default and run as your current OS user. Tests can read or write files and access the network. See [command setup and execution limits](docs/local-commands.md) before opting in.

## Project memory

Enable memory for selected project names in `pco.json`, then open **Experience updates**. Save a checkpoint with a finding, where it applies, and evidence from the attempt that verified it. For example, record a Windows encoding fix along with the focused test that confirmed it.

```mermaid
flowchart TD
    Start["Session or subagent starts"] --> Context["Read bounded project context and recent working checkpoints"]
    Context --> Work["Continue work"]
    Work --> Checkpoint["Save a checkpoint or capture structured notes at stop"]
    Checkpoint --> Draft["Local dreaming pass groups matching verified findings"]
    Draft --> Review["Review evidence and the proposed memory diff"]
    Review -->|Approve, then Apply| Revision["Save a new project memory revision"]
    Revision -->|Next session or subagent| Context

    classDef gate fill:#d71941,stroke:#d71941,color:#faf6eb
    class Review gate
```

Lifecycle hooks can read context at startup and record completion signals at stop. The foreground worker prepares drafts from verified notes. In review, you can revise or archive guidance and prepare a restore of an earlier revision. Optional model-assisted drafting uses the separately approved Codex text-task flow. Its result returns to memory review before it can become guidance. See [memory setup](docs/memory-setup.md) for hook snippets, commands and limits.

## Support and safety

| Surface | Developer preview status |
| --- | --- |
| Local companion | Browser panel with a compact status strip. Open the local URL in the Codex browser panel for in-app use. |
| Local commands | Opt-in named project commands with separate approval/run, runtime limits, cancellation and results. |
| CI investigations | Imported failure evidence, approved diagnosis and modification plan, selected-file change detection and scoped verification. |
| Codex | A live Windows completed-turn callback and an approved tool-free text task have been verified. Native Codex status-bar embedding is pending. |
| Claude Code | Stop receiver and native status-line adapter tested through their command protocols. In-host delivery and display still need live verification. |
| Notifications | Browser notifications are opt-in. Native Windows display and click-through were user-verified. Native macOS display and click-through still need live verification. |
| Project memory | Local drafting and approval/apply are tested. Verify lifecycle delivery with your installed Codex or Claude Code version. |
| Platforms | Python CI runs on Windows, macOS and Linux. See [GitHub Actions](https://github.com/Archer-Li/agentic-butler/actions). |

The companion binds to loopback and keeps its state in a local SQLite database. Configured callbacks filter by the selected workspace and tool before recording minimized signals. Lifecycle callbacks read structured notes and metadata without opening transcript files. Notifications, model triage, memory and live tasks are off by default. The local OS account and the database are within the trust boundary.

Read the [architecture](docs/architecture.md), [security model](docs/security.md), [notification verification](docs/notification-links.md) and [roadmap](docs/roadmap.md).

## Development

From the activated virtual environment, run the Python suite and the UI state tests. The second command requires Node.js.

```sh
python -m unittest discover -s tests -v
node tests/web_state.test.cjs
```

Run `pco --help` for the CLI, including diagnostics, manual event ingestion, proposal review and recovery.
