"""Advisory workflow plans. Discovery never launches a process or reads credentials."""
from __future__ import annotations

from collections import defaultdict
import os
from pathlib import Path
import re
from statistics import median

# Order doubles as the cold-start preference. Names are not executable paths.
CATALOG = {
    "codex": ("Codex", "codex"),
    "claude": ("Claude Code", "claude"),
    "agy": ("Antigravity CLI", "agy"),
    "gemini": ("Gemini CLI", "gemini"),
    "copilot": ("GitHub Copilot CLI", "copilot"),
    "cursor": ("Cursor Agent", "cursor-agent"),
    "opencode": ("OpenCode", "opencode"),
    "aider": ("Aider", "aider"),
    "cline": ("Cline", "cline"),
    "qwen": ("Qwen Code", "qwen"),
    "goose": ("Goose", "goose"),
    "kiro": ("Kiro CLI", "kiro-cli"),
    "droid": ("Factory Droid", "droid"),
    "amp": ("Amp", "amp"),
}

WORKFLOWS = {
    "ci": [("analyze", "Analyze failure log", "low"),
           ("diagnose", "Propose a fix", "high"),
           ("verify", "Verify the fix", "medium")],
    "review": [("review", "Review changes", "high"),
               ("draft", "Draft review comments", "medium")],
    "task": [("plan", "Plan the change", "medium"),
             ("implement", "Implement the change", "high"),
             ("verify", "Verify the change", "medium")],
}


def discover() -> list[dict]:
    """Report PATH availability only, not authentication, permissions or health."""
    dirs = [p for p in map(Path, os.get_exec_path()) if p.is_absolute()]
    suffixes = (".exe", ".cmd", ".bat", ".com") if os.name == "nt" else ("",)

    def available(name):
        paths = (folder / (name + suffix) for folder in dirs for suffix in suffixes)
        return any(os.access(p, os.X_OK) and p.is_file() for p in paths)

    return [{"id": key, "label": label, "installed": available(name)}
            for key, (label, name) in CATALOG.items()]


def _validate(choice, known):
    if not isinstance(choice, dict) or choice.keys() - {"agent", "model", "effort"}:
        raise ValueError("invalid stage overrides")
    if "agent" in choice and (not isinstance(choice["agent"], str) or choice["agent"] not in known):
        raise ValueError("unknown agent")
    model = choice.get("model", "default")
    if not isinstance(model, str) or not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9._:/+-]{0,95}", model):
        raise ValueError("invalid model identifier")
    if choice.get("effort", "medium") not in ("low", "medium", "high"):
        raise ValueError("effort must be low, medium or high")


def _score(records):
    # One prior win and loss reduce overconfidence on sparse feedback.
    wins = sum(row["success"] for row in records)
    times = [row["duration_ms"] for row in records if row["success"] and row.get("duration_ms")]
    return (wins + 1) / (len(records) + 2), -median(times) if times else -float("inf")


def plan(kind, mode, agents, overrides, outcomes) -> list[dict]:
    """Return proposals only. The caller supplies project-scoped history."""
    if not isinstance(kind, str) or kind not in WORKFLOWS or mode not in ("dynamic", "template", "custom"):
        raise ValueError("unknown workflow or mode")
    ids = {key for key, _, _ in WORKFLOWS[kind]}
    if not isinstance(overrides, dict) or overrides.keys() - ids or (overrides and mode != "custom"):
        raise ValueError("overrides require known stages and custom mode")
    known = {a["id"] for a in agents if a["id"] in CATALOG}
    installed = [a for a in CATALOG if any(row["id"] == a and row["installed"] is True for row in agents)]
    history = defaultdict(list)
    if mode == "dynamic":
        for row in outcomes:
            history[row["stage"], row["agent"]].append(row)

    result = []
    for key, label, effort in WORKFLOWS[kind]:
        choice = overrides.get(key, {})
        _validate(choice, known)
        agent = installed[0] if installed else None
        reason = "First available CLI"
        if "agent" in choice:
            agent = choice["agent"]
            reason = "Custom selection"
        elif mode == "dynamic" and installed:
            agent = max(installed, key=lambda a: _score(history[key, a]))
            records = history[key, agent]
            if records:
                wins = sum(row["success"] for row in records)
                reason = f"{wins}/{len(records)} successful on this stage"
            else:
                reason = "No prior results for this CLI on this stage"
        if agent not in installed:
            reason = "Selected CLI unavailable" if agent else "No supported CLI found"
        result.append({"id": key, "label": label, "agent": agent, "installed": agent in installed,
                       "model": choice.get("model", "default"), "effort": choice.get("effort", effort),
                       "reason": reason, "requires_approval": True})
    return result
