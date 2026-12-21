# Shared agent skills

The tracked skills live in `~/.agents/skills/`. Claude Code uses the symlinks in `~/.claude/skills/`; Codex reads the shared directory directly. Both use the same global instructions through the relative `~/.codex/AGENTS.md` symlink.

## First upgrade on an existing machine

Before pulling the commit that replaces legacy skill directories, fetch the desired ref and run its migration helper from a temporary copy. This preserves untracked skill copies that would block checkout and backs up the current local encrypted files before restoring the new archive. The helper stops if relevant tracked files have local changes.

In fish, after the change is merged to `main`:

```fish
yadm fetch origin
set migration (mktemp)
yadm show origin/main:bin/agent-skills.py > "$migration"
python3 "$migration" prepare origin/main
```

If testing the pull request before it merges, use `origin/wip/shared-agent-skills` for both commands. Check that the helper succeeds before switching to or pulling the intended branch. Keep the backup path it reports. It is a private, git-ignored directory in `~/.agents/`. Compare any locally changed protected files against the newly restored versions before discarding the backup.

After checking out the target commit:

```fish
brew bundle install --file ~/.Brewfile --no-upgrade
yadm decrypt
python3 ~/bin/agent-skills.py setup
```

Use your existing encryption password for `yadm decrypt`. On a fresh installation, the upgrade helper is unnecessary. The setup command also runs after successful yadm pulls and clones. It clones missing Gmail triage, Jane Street agent skills, session publishing and Pocket Casts repositories and installs Gmail triage's Bun dependencies when needed. Existing checkouts and their local changes are preserved.

GitHub, Gmail (`gws`), Azure and Netlify authentication remain local to each machine. Before using a publishing skill, authenticate with Netlify and link the sessions project if necessary.

The Pocket Casts skill needs Ardia running and logged in at pocketcasts.com. Its listening data is git-ignored, so run `./export.sh` in `~/Code/pocketcasts-history` on each machine to create it.

## Local path overrides

Defaults are `~/Documents/md-notes` for the notes vault and `~/Code/claude-sessions-html` for session publishing. If the usual notes path is absent, the helper also checks Obsidian's configured `md-notes` vault. It never creates a new vault.

For alternate locations, create the git-ignored `~/.config/yadm/agent-skills.local.json` on that machine. Both harnesses read the same file through the path helper.

```json
{
  "notes_dir": "~/Documents/md-notes",
  "sessions_repo": "~/Code/claude-sessions-html"
}
```

Optional `AGENT_NOTES_DIR` and `AGENT_SESSIONS_REPO` environment variables take precedence over this file. You can inspect the resolved paths with `python3 ~/bin/agent-skills.py path notes` and `python3 ~/bin/agent-skills.py path sessions`.

## Verification

```fish
python3 -B -m unittest discover -s ~/.config/yadm/tests -v
```

The tests exercise actual Git checkouts, repository cloning, Bun installation with a local fixture and the path resolver.
