#!/usr/bin/env bash
# Registers a new page in index.html's session-list and reports next steps.
# Usage: add-session.sh <repo-dir> <page-filename> <title> [date]
set -euo pipefail

if [ "$#" -lt 3 ]; then
  echo "Usage: $0 <repo-dir> <page-filename> <title> [date YYYY-MM-DD]" >&2
  exit 1
fi

repo_dir="$1"
page_file="$2"
title="$3"
date="${4:-$(date +%Y-%m-%d)}"

index="$repo_dir/index.html"
if [ ! -f "$index" ]; then
  echo "error: $index not found" >&2
  exit 1
fi

if grep -qF "/pages/$page_file" "$index"; then
  echo "note: $page_file is already listed in index.html, skipping insert"
  exit 0
fi

entry=$(cat <<EOF
    <li>
      <a href="/pages/$page_file">
        <span class="session-title">$title</span>
        <span class="session-meta">$date</span>
      </a>
    </li>
EOF
)

# Insert as the first <li> right after <ul class="session-list">, newest-first.
python3 - "$index" "$entry" <<'PYEOF'
import sys

index_path, entry = sys.argv[1], sys.argv[2]
with open(index_path, encoding="utf-8") as f:
    content = f.read()

marker = '<ul class="session-list">'
pos = content.find(marker)
if pos == -1:
    print("error: could not find <ul class=\"session-list\"> marker", file=sys.stderr)
    sys.exit(1)

insert_at = pos + len(marker)
content = content[:insert_at] + "\n" + entry + content[insert_at:]

with open(index_path, "w", encoding="utf-8") as f:
    f.write(content)
PYEOF

echo "Inserted into $index"
