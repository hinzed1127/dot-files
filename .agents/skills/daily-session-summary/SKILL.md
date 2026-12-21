---
name: daily-session-summary
description: Creates a daily executive summary of the user’s Claude Code and Codex sessions worked on today. Reads local JSONL session files, extracts what was requested and accomplished in each session, and writes a YYYY.MM.DD-tasks.md file in the notes vault’s Daily Summaries directory. Use this skill when the user asks to summarize today’s agent sessions, review what was worked on today, create a daily tasks file, or generate an end-of-day summary. Trigger even if the user phrases it casually like "what did we do today" or "recap today's sessions".
---

# Daily Session Summary

The goal is to give the user a clean, readable record of everything accomplished across all their Claude Code and Codex sessions today — grouped by project, ordered chronologically, with enough detail to be useful as a reference but concise enough to scan quickly.

## What to produce

Resolve the existing notes vault with `python3 ~/bin/agent-skills.py path notes`. Write the Markdown file in its `Daily Summaries/YYYY.MM.DD-tasks.md` subdirectory (create `Daily Summaries` if missing). If the resolver cannot locate the vault, ask Dan for its location before writing.

Use today's actual date for the filename and the `# YYYY-MM-DD Daily Summary` heading.

## How to find today's sessions

Include both harnesses unless Dan specifies one. Label the harness for each session.

Claude Code session files:

```bash
find ~/.claude/projects/ -name "*.jsonl" | xargs ls -lt 2>/dev/null | head -50
```

Filter to files modified today (compare against today's date in the `ls` output). Skip subagent files — they're nested under a parent session directory and named like `agent-*.jsonl`. Focus on the top-level session files.

For Codex, inspect JSONL files recursively under `~/.codex/sessions/`. Use the same modification-date filter. Read the initial `session_meta` record for `payload.cwd`, `payload.timestamp`, and `payload.source`; skip subagent sessions (`payload.source` is an object containing `subagent`). Read `response_item` entries whose `payload.type` is `message` and whose `payload.role` is `user` or `assistant`. Use the message content and task completion events to identify outcomes. Do not include system/developer instructions or raw tool arguments in the summary.

## How to read each session

JSONL session files can be large (1–5MB). To avoid loading everything:
- For files under ~200KB: read the first 200 lines
- For larger files: read the first 100 lines and last 100 lines

You're looking for:
- **Human messages** (`"role": "user"`) — what was requested
- **Assistant summary messages** near the end — what was accomplished
- The **project path** (Claude encodes it in the directory name, e.g., `-Users-dan-hinze-innovation-nj-gov-Code-navigator-business-nj-gov` → `navigator-business-nj.gov`)

## Delegating to a subagent

Because there can be many large files, delegate the reading work to a single subagent if available and authorized, or read the sessions directly. Give it the list of session files to read (from the `ls -lt` output), ask it to return a structured summary per session: project name, approximate time, what was requested, what was accomplished/outcome.

The subagent should do research only — no file writes, no code changes.

## Output format

Group sessions by project. Within each project, list sessions in chronological order. Use this structure:

```markdown
# YYYY-MM-DD Daily Summary

## Project Name

### Short session title (HH:MM, Claude Code or Codex)
- What was requested / the goal
- What was built, fixed, or decided
- Key outcomes: files created, tests passing, branch name, etc.

### Another session (HH:MM)
...

---

## Another Project

...
```

Keep each session entry tight — 3–5 bullet points max. The reader wants to know what changed and what the outcome was, not a blow-by-blow of every tool call.

For the project name, use a human-readable form (e.g., "Navigator — business.nj.gov", "Personal Site", "House Projects", "Shell / Tooling") rather than the raw directory slug.

## After writing the file

Tell the user:
- The path where the file was saved
- How many sessions were summarized
- A one-line overview of the day (e.g., "Heavy day on Navigator auth work and personal site feature build.")
