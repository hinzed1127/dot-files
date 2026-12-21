---
name: deduplicate-daily-links
description: Remove duplicate links from daily notes by comparing today's note against one or more previous notes. Use when the user asks to "clean up today's note", "remove duplicate links", "deduplicate links", or references carryover links between daily notes. Also triggers on phrases like "there's overlap between [date] and [date]" or "same links in both notes".
---

# Deduplicate Daily Links

The goal is to remove links from a target note that already appear in one or more reference notes, then add a callout indicating carryover.

Use `scripts/dedup_links.py` for the actual comparison and edit — don't hand-roll this with manual file edits. It normalizes URLs (stripping tracking params), removes duplicate link lines from the target's `## #links` section only, cleans up headings left empty, collapses stray blank lines, and inserts the carryover callout.

## Finding the notes

Daily notes live in the notes vault’s `Daily Notes/` directory, named like `26.06.05.md` (YY.MM.DD format). If the current directory contains the intended `Daily Notes/`, use it. Otherwise resolve the vault with `python3 ~/bin/agent-skills.py path notes` and run the commands below from that directory. If the resolver fails, ask Dan for the vault location.

**Default behavior** (no dates specified): find the two most recent files in `Daily Notes/` by modification time:

```bash
ls -t Daily\ Notes/*.md | head -5
```

The most recent is the **target** (to clean up). The second most recent is the **reference** (to compare against).

**If the user specifies dates or a range** (e.g., "starting from Sunday", "across this week"): use that as the reference set — pass all of them to the script (see below). The most recent note in the set is still the target; all others are references.

**If processing a longer backlog** (e.g., "do this for the rest of July"): walk the note list most-recent-first, comparing each note only to its immediately preceding note. Skip a pair if the gap between them is large (more than ~3 days) — a bigger gap means retained links are more likely still a deliberate signal rather than something that just got missed. A weekend gap (e.g. Friday to Monday) is fine to compare.

## Running the script

First do a dry run to see what would change:

```bash
python3 ~/.agents/skills/deduplicate-daily-links/scripts/dedup_links.py "Daily Notes/26.07.28.md" "Daily Notes/26.07.27.md"
```

Review the report — it lists every removed link grouped by heading breadcrumb, plus any headings that would end up empty. If it looks right, apply it:

```bash
python3 ~/.agents/skills/deduplicate-daily-links/scripts/dedup_links.py "Daily Notes/26.07.28.md" "Daily Notes/26.07.27.md" --write
```

For multiple reference notes, list them all after the target:

```bash
python3 ~/.agents/skills/deduplicate-daily-links/scripts/dedup_links.py "Daily Notes/26.07.28.md" "Daily Notes/26.07.24.md" "Daily Notes/26.07.22.md" --write
```

The callout will list all reference dates: `> Some links carried over from [[26.07.24]], [[26.07.22]]`.

For a backlog of many pairs, loop target/reference pairs through the script (dry run all of them first, skim the combined output for anything surprising, then re-run with `--write`) rather than editing files by hand.

## What the script does NOT do

- It won't rename or rewrite link labels.
- It won't reorganize categories or headings beyond removing ones left empty.
- It won't fetch URLs to improve titles — that's handled by `/organize-tabs`.
- It won't touch anything outside the `## #links` section (verified by scoping all edits to that heading's range before writing).

If a false-positive duplicate or a formatting quirk shows up in the dry-run report, fix it by hand with manual file edits for that one file rather than fighting the script — but check first whether it's worth fixing the script's tracking-param list or heading logic so the same issue doesn't recur.

## Report when done

After writing, summarize what was removed per file, grouped by section heading (e.g., "26.07.27.md: removed 3 links from Music — 15 Questions, 1 from Miscellaneous"). This helps Dan verify nothing was dropped by mistake. For a multi-file backlog run, a compact per-file table (file, ref, links removed, empty headings removed) is enough — Dan can ask for detail on any file's dry-run breadcrumbs if something looks off.
