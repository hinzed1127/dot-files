"""Integration tests for the shared-agent-skills migration and setup helper."""
import importlib.util
import json
import os
from pathlib import Path
import subprocess
import tempfile
import unittest
from contextlib import contextmanager

@contextmanager
def environment(values):
    original = {name: os.environ.get(name) for name in values}
    os.environ.update(values)
    try:
        yield
    finally:
        for name, value in original.items():
            if value is None:
                os.environ.pop(name, None)
            else:
                os.environ[name] = value


SCRIPT = Path(__file__).resolve().parents[3] / 'bin/agent-skills.py'


def git(root, *args):
    return subprocess.run(['git', '-C', str(root), *args], check=True, capture_output=True, text=True).stdout.strip()


def commit(root, message):
    git(root, 'add', '.')
    git(root, '-c', 'user.name=Skill test', '-c', 'user.email=skill-test@example.invalid', 'commit', '-qm', message)


class AgentSkillsTests(unittest.TestCase):
    def setUp(self):
        self.assertTrue(SCRIPT.is_file(), 'Agent skills setup helper is missing')
        spec = importlib.util.spec_from_file_location('agent_skills', SCRIPT)
        self.helper = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(self.helper)

    def test_prepare_preserves_legacy_untracked_files_and_allows_checkout(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            git(root, 'init', '-q', '-b', 'main')
            old = root / '.claude/skills/gmail-category-cleanup'
            old.mkdir(parents=True)
            (old / 'SKILL.md').write_text('original tracked skill\n')
            manifest = root / '.config/yadm/encrypt'
            manifest.parent.mkdir(parents=True)
            manifest.write_text('.claude/hevy/.env\n.claude/skills/gmail-category-cleanup/keep_senders.json\n')
            commit(root, 'old layout')
            git(root, 'switch', '-qc', 'shared')
            (old / 'SKILL.md').unlink()
            old.rmdir()
            for name in ['gmail-category-cleanup', 'copy-edit']:
                shared = root / '.agents/skills' / name
                shared.mkdir(parents=True)
                (shared / 'SKILL.md').write_text('new shared skill\n')
                (root / '.claude/skills' / name).symlink_to(f'../../.agents/skills/{name}')
            (root / '.codex').mkdir()
            (root / '.codex/AGENTS.md').symlink_to('../.claude/CLAUDE.md')
            manifest.write_text('.claude/hevy/.env\n.agents/skills/gmail-category-cleanup/keep_senders.json\n')
            commit(root, 'new layout')
            git(root, 'switch', '-q', 'main')
            (root / '.git/info/exclude').write_text('/.claude/skills/gmail-category-cleanup/keep_senders.json\n')
            (old / 'keep_senders.json').write_text('private sentinel')
            hevy = root / '.claude/hevy/.env'
            hevy.parent.mkdir(parents=True)
            hevy.write_text('local Hevy sentinel')
            hevy.chmod(0o600)
            codex = root / '.agents/skills/copy-edit'
            codex.mkdir(parents=True)
            (codex / 'SKILL.md').write_text('local Codex copy')
            claude = root / '.claude/skills/copy-edit'
            claude.mkdir()
            (claude / 'SKILL.md').write_text('local Claude copy')
            (root / '.codex').mkdir(exist_ok=True)
            (root / '.codex/AGENTS.md').write_text('local instructions')
            (root / 'unrelated.txt').write_text('do not touch')

            try:
                backup = self.helper.prepare(root, ['git'], 'shared')
            except subprocess.CalledProcessError as error:
                self.fail(f'Git operated outside the intended work tree: {error}')
            self.assertEqual((backup / '.claude/skills/gmail-category-cleanup/keep_senders.json').read_text(), 'private sentinel')
            self.assertTrue((backup / '.claude/hevy/.env').is_file(), 'Hevy local secret must be backed up before decrypt')
            self.assertEqual((backup / '.claude/hevy/.env').read_text(), 'local Hevy sentinel')
            self.assertEqual(hevy.read_text(), 'local Hevy sentinel')
            self.assertEqual((backup / '.agents/skills/copy-edit/SKILL.md').read_text(), 'local Codex copy')
            self.assertEqual((backup / '.claude/skills/copy-edit/SKILL.md').read_text(), 'local Claude copy')
            self.assertEqual((backup / '.codex/AGENTS.md').read_text(), 'local instructions')
            self.assertEqual((old / 'SKILL.md').read_text(), 'original tracked skill\n')
            self.assertEqual((root / 'unrelated.txt').read_text(), 'do not touch')
            self.assertEqual(backup.stat().st_mode & 0o077, 0)
            git(root, 'switch', '-q', 'shared')
            (root / '.agents/skills/gmail-category-cleanup/keep_senders.json').write_text('restored private file')
            self.assertIsNone(self.helper.prepare(root, ['git', '-C', str(root)], 'shared'))
            self.assertEqual((root / '.agents/skills/gmail-category-cleanup/keep_senders.json').read_text(), 'restored private file')

    def test_prepare_refuses_modified_tracked_skill_before_moving_files(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            git(root, 'init', '-q', '-b', 'main')
            old = root / '.claude/skills/example'
            old.mkdir(parents=True)
            (old / 'SKILL.md').write_text('tracked')
            commit(root, 'old layout')
            git(root, 'switch', '-qc', 'shared')
            (old / 'SKILL.md').unlink()
            old.rmdir()
            old.symlink_to('../../.agents/skills/example')
            target = root / '.agents/skills/example'
            target.mkdir(parents=True)
            (target / 'SKILL.md').write_text('new')
            commit(root, 'new layout')
            git(root, 'switch', '-q', 'main')
            (old / 'SKILL.md').write_text('user edits')
            (old / 'local.txt').write_text('local file')
            with self.assertRaisesRegex(RuntimeError, 'modified tracked'):
                self.helper.prepare(root, ['git', '-C', str(root)], 'shared')
            self.assertEqual((old / 'local.txt').read_text(), 'local file')
            self.assertEqual((old / 'SKILL.md').read_text(), 'user edits')

    def test_notes_path_uses_override_then_default_then_obsidian_config(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            override = root / 'alternate vault'
            override.mkdir()
            default = root / 'Documents/md-notes'
            default.mkdir(parents=True)
            with environment({'AGENT_NOTES_DIR': str(override)}):
                self.assertEqual(self.helper.notes_path(root), override)
            with environment({'AGENT_NOTES_DIR': ''}):
                self.assertEqual(self.helper.notes_path(root), default)
                default.rmdir()
                config = root / 'Library/Application Support/obsidian/obsidian.json'
                config.parent.mkdir(parents=True)
                relocated = root / 'Obsidian/md-notes'
                relocated.mkdir(parents=True)
                config.write_text(json.dumps({'vaults': {'example': {'path': str(relocated)}}}))
                self.assertEqual(self.helper.notes_path(root), relocated)
                relocated.rmdir()
                with self.assertRaisesRegex(RuntimeError, 'AGENT_NOTES_DIR'):
                    self.helper.notes_path(root)

    def test_local_config_is_shared_across_harnesses_and_environment_can_override(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            alternate = root / 'notes-vault'
            alternate.mkdir()
            config = root / '.config/yadm/agent-skills.local.json'
            config.parent.mkdir(parents=True)
            config.write_text(json.dumps({'notes_dir': str(alternate), 'sessions_repo': 'work/session-site'}))
            with environment({'AGENT_NOTES_DIR': '', 'AGENT_SESSIONS_REPO': ''}):
                try:
                    notes = self.helper.notes_path(root)
                except RuntimeError as error:
                    self.fail(str(error))
                self.assertEqual(notes, alternate)
                self.assertEqual(self.helper.sessions_path(root), root / 'work/session-site')
            with environment({'AGENT_SESSIONS_REPO': str(root / 'override')}):
                self.assertEqual(self.helper.sessions_path(root), root / 'override')

    def test_setup_clones_missing_repositories_and_retains_existing_clones(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp) / 'home'
            root.mkdir()
            sources = Path(temp) / 'sources'
            sources.mkdir()
            specs = [
                ('https://github.com/hinzed1127/gmail-triage.git', 'gmail-triage', 'SKILL.md'),
                ('https://github.com/janestreet/agent_skills.git', 'janestreet-agent-skills', 'socratic-tutor/SKILL.md'),
                ('https://github.com/hinzed1127/claude-sessions-html.git', 'claude-sessions-html', 'index.html'),
                ('https://github.com/hinzed1127/pocketcasts-history.git', 'pocketcasts-history', 'library.py'),
            ]
            (Path(temp) / 'tmp').mkdir()
            (Path(temp) / 'cache').mkdir()
            env = {'GIT_CONFIG_COUNT': str(len(specs)), 'AGENT_SESSIONS_REPO': str(root / 'elsewhere/sessions'),
                   'TMPDIR': str(Path(temp) / 'tmp'), 'BUN_INSTALL_CACHE_DIR': str(Path(temp) / 'cache'),
                   'GIT_DIR': str(root / 'yadm-repo.git'), 'GIT_WORK_TREE': str(root)}
            for i, (url, name, marker) in enumerate(specs):
                source = sources / name
                source.mkdir()
                git(source, 'init', '-q', '-b', 'main')
                file = source / marker
                file.parent.mkdir(parents=True, exist_ok=True)
                file.write_text('fixture')
                if name == 'gmail-triage':
                    (source / 'package.json').write_text(json.dumps({'name': 'fixture', 'dependencies': {'fixture-dependency': 'file:vendor/fixture-dependency'}}))
                    dependency = source / 'vendor/fixture-dependency'
                    dependency.mkdir(parents=True)
                    (dependency / 'package.json').write_text(json.dumps({'name': 'fixture-dependency', 'version': '1.0.0'}))
                    subprocess.run(['bun', 'install', '--lockfile-only'], cwd=source, check=True, capture_output=True, env={**os.environ, 'TMPDIR': env['TMPDIR'], 'BUN_INSTALL_CACHE_DIR': env['BUN_INSTALL_CACHE_DIR']})
                commit(source, 'fixture')
                env[f'GIT_CONFIG_KEY_{i}'] = f'url.{source.as_uri()}.insteadOf'
                env[f'GIT_CONFIG_VALUE_{i}'] = url
            with environment(env):
                self.helper.setup(root)
                self.assertTrue((root / 'Code/gmail-triage/node_modules/fixture-dependency').exists())
                self.assertTrue((root / 'Code/janestreet-agent-skills/socratic-tutor/SKILL.md').is_file())
                self.assertTrue((root / 'elsewhere/sessions/index.html').is_file())
                self.assertTrue((root / 'Code/pocketcasts-history/library.py').is_file())
                local = root / 'Code/gmail-triage/local.txt'
                local.write_text('local work')
                self.helper.setup(root)
                self.assertEqual(local.read_text(), 'local work')

    def test_setup_refuses_to_replace_an_unrelated_existing_directory(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            occupied = root / 'Code/gmail-triage'
            occupied.mkdir(parents=True)
            (occupied / 'local.txt').write_text('local work')
            with self.assertRaisesRegex(RuntimeError, 'does not contain SKILL.md'):
                self.helper.setup(root)
            self.assertEqual((occupied / 'local.txt').read_text(), 'local work')


if __name__ == '__main__':
    unittest.main()
