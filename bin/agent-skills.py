#!/usr/bin/env python3
"""Prepare an existing machine for shared skills, install their supporting repos,
and locate the notes vault and session publishing repository."""

import argparse
import json
import os
import shutil
from pathlib import Path
import subprocess
import sys
import tempfile

SKILL_PATHS = ['.agents/skills', '.claude/skills', '.codex/AGENTS.md']


def git_environment():
    env = os.environ.copy()
    # yadm exports these variables to hooks; external clones need their own repo.
    for name in ('GIT_DIR', 'GIT_WORK_TREE', 'GIT_COMMON_DIR', 'GIT_INDEX_FILE', 'GIT_PREFIX'):
        env.pop(name, None)
    return env


def git_paths(root, command, *args):
    data = subprocess.check_output([*command, *args], cwd=root, env=git_environment())
    return {os.fsdecode(path) for path in data.split(b'\0') if path}


def skill_root(path):
    return '/'.join(Path(path).parts[:3])


def untracked_paths(root, path, tracked):
    if not path.exists() and not path.is_symlink():
        return []
    relative = path.relative_to(root).as_posix()
    if relative in tracked:
        return []
    if not any(name.startswith(relative + '/') for name in tracked):
        return [path]
    return [item for child in path.iterdir() for item in untracked_paths(root, child, tracked)]


def prepare(root, command, ref):
    """Back up local files that would obstruct the first checkout of ref."""
    target = git_paths(root, command, 'ls-tree', '-r', '--name-only', '-z', ref, '--', *SKILL_PATHS)
    tracked = git_paths(root, command, 'ls-files', '-z', '--', *SKILL_PATHS)
    additions = target - tracked
    roots = {skill_root(path) for path in additions}
    if not roots:
        print('Shared skills are already tracked; no migration backup needed.')
        return None
    dirty = git_paths(root, command, 'diff', 'HEAD', '--name-only', '-z', '--', *sorted(roots),
                      '.claude/commands', '.config/yadm/encrypt', '.local/share/yadm/archive')
    if dirty:
        raise RuntimeError('Resolve modified tracked skill files before upgrading: ' + ', '.join(sorted(dirty)))

    conflicts = []
    for name in sorted(roots):
        path = root / name
        if name in target or not any(item.startswith(name + '/') for item in tracked):
            conflicts.extend(untracked_paths(root, path, tracked))
        else:
            # An already tracked shared skill may gain files in future updates.
            # Only preserve entries that conflict with newly tracked files.
            for item in sorted(additions):
                if item.startswith(name + '/'):
                    conflicts.extend(untracked_paths(root, root / item, tracked))
    # Restoring the updated encrypted archive can also overwrite protected files
    # outside the skill folders. Preserve their current local contents first.
    manifest = root / '.config/yadm/encrypt'
    protected = []
    if manifest.is_file():
        for name in manifest.read_text().splitlines():
            if not name or name.startswith('#'):
                continue
            path = root / name
            if Path(name).is_absolute() or '..' in Path(name).parts or any(char in name for char in '*?[') or name.startswith('!'):
                raise RuntimeError('Review the encryption manifest before upgrading; expected literal relative file paths.')
            if path.is_file() and not any(path == entry or entry in path.parents for entry in conflicts):
                protected.append(path)
    if not conflicts and not protected:
        print('No local skill files conflict with the target layout.')
        return None

    (root / '.agents').mkdir(exist_ok=True)
    backup = Path(tempfile.mkdtemp(prefix='skill-upgrade-', dir=root / '.agents'))
    print(f'Preserving local files in {backup}', flush=True)
    for path in protected:
        destination = backup / path.relative_to(root)
        destination.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(path, destination)
    for path in conflicts:
        destination = backup / path.relative_to(root)
        destination.parent.mkdir(parents=True, exist_ok=True)
        path.rename(destination)
    print(f'Preserved {len(conflicts)} local entries and copied {len(protected)} protected files.')
    return backup


def path_setting(root, variable, key):
    if os.environ.get(variable):
        return os.environ[variable]
    config = root / '.config/yadm/agent-skills.local.json'
    if config.is_file():
        value = json.loads(config.read_text()).get(key)
        if value is not None and not isinstance(value, str):
            raise RuntimeError(f'{key} must be a path string in {config}.')
        return value
    return None


def configured_path(root, value, default):
    if not value:
        return root / default
    if value.startswith('~/'):
        return root / value[2:]
    path = Path(value)
    return path if path.is_absolute() else root / path


def notes_path(root):
    value = path_setting(root, 'AGENT_NOTES_DIR', 'notes_dir')
    candidate = configured_path(root, value, 'Documents/md-notes')
    if candidate.is_dir():
        return candidate
    if not value:
        config = root / 'Library/Application Support/obsidian/obsidian.json'
        if config.is_file():
            vaults = json.loads(config.read_text()).get('vaults', {})
            matches = {Path(vault['path']) for vault in vaults.values()
                       if 'path' in vault and Path(vault['path']).name == 'md-notes'
                       and Path(vault['path']).is_dir()}
            if len(matches) == 1:
                return matches.pop()
    raise RuntimeError('Notes vault not found. Set AGENT_NOTES_DIR or notes_dir in agent-skills.local.json to your existing notes directory.')


def sessions_path(root):
    return configured_path(root, path_setting(root, 'AGENT_SESSIONS_REPO', 'sessions_repo'), 'Code/claude-sessions-html')


def ensure_repository(path, url, marker):
    if not path.exists() and not path.is_symlink():
        path.parent.mkdir(parents=True, exist_ok=True)
        print(f'Cloning {url} to {path}', flush=True)
        subprocess.run(['git', 'clone', '--', url, str(path)], check=True, env=git_environment())
    if not (path / marker).is_file():
        raise RuntimeError(f'{path} does not contain {marker}; inspect the existing directory.')


def setup(root):
    """Install missing repositories without modifying existing checkouts."""
    gmail = root / 'Code/gmail-triage'
    ensure_repository(gmail, 'https://github.com/hinzed1127/gmail-triage.git', 'SKILL.md')
    ensure_repository(root / 'Code/janestreet-agent-skills',
                      'https://github.com/janestreet/agent_skills.git', 'socratic-tutor/SKILL.md')
    ensure_repository(sessions_path(root), 'https://github.com/hinzed1127/claude-sessions-html.git', 'index.html')
    ensure_repository(root / 'Code/pocketcasts-history',
                      'https://github.com/hinzed1127/pocketcasts-history.git', 'library.py')
    if not (gmail / 'node_modules').is_dir():
        subprocess.run(['bun', 'install', '--frozen-lockfile'], cwd=gmail,
                       check=True, env=git_environment())
    print('Shared skill repositories are ready.')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest='command', required=True)
    migration = commands.add_parser('prepare', help='Back up conflicting local files before first pulling the shared skills')
    migration.add_argument('ref', help='Fetched Git ref containing the shared skills layout')
    commands.add_parser('setup', help='Clone missing repositories and install Gmail triage dependencies')
    path = commands.add_parser('path', help='Print a configured local path')
    path.add_argument('name', choices=['notes', 'sessions'])
    args = parser.parse_args()
    root = Path(os.environ.get('YADM_HOOK_WORK', str(Path.home())))
    try:
        if args.command == 'prepare':
            prepare(root, ['yadm'], args.ref)
        elif args.command == 'setup':
            setup(root)
        else:
            print(notes_path(root) if args.name == 'notes' else sessions_path(root))
    except (OSError, RuntimeError, ValueError, subprocess.CalledProcessError) as error:
        print(f'Agent skills setup: {error}', file=sys.stderr)
        return 1
    return 0


if __name__ == '__main__':
    sys.exit(main())
