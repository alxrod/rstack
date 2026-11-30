"""Offline tests for scripts/link.sh, which links rstack skills and rules into a project."""

import os
from pathlib import Path
import shutil
import subprocess
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
LINK = ROOT / 'scripts/link.sh'
SKILLS = sorted(p.name for p in (ROOT / 'plugins/rstack/skills').iterdir() if (p / 'SKILL.md').is_file())
RULES = sorted(p.name for p in (ROOT / 'plugins/rstack/rules').glob('*.mdc'))
SKILL_DIRS = ('.agents/skills', '.claude/skills', '.cursor/skills')


def run_link(project):
    return subprocess.run(['sh', str(LINK), str(project)], capture_output=True, text=True)


class LinkTests(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp())
        self.project = self.tmp / 'project'
        self.project.mkdir()

    def tearDown(self):
        shutil.rmtree(self.tmp)

    def test_links_every_skill_and_rule_to_this_clone(self):
        result = run_link(self.project)
        self.assertEqual(result.returncode, 0, result.stderr)
        for rel in SKILL_DIRS:
            for name in SKILLS:
                path = self.project / rel / name
                self.assertTrue(path.is_symlink(), path)
                self.assertEqual(path.resolve(), (ROOT / 'plugins/rstack/skills' / name).resolve())
                self.assertTrue((path / 'SKILL.md').is_file())
        for name in RULES:
            path = self.project / '.cursor/rules' / name
            self.assertTrue(path.is_symlink(), path)
            self.assertEqual(path.resolve(), (ROOT / 'plugins/rstack/rules' / name).resolve())

    def test_rerun_is_idempotent(self):
        self.assertEqual(run_link(self.project).returncode, 0)
        before = sorted(str(p.relative_to(self.project)) for p in self.project.rglob('*'))
        result = run_link(self.project)
        self.assertEqual(result.returncode, 0, result.stderr)
        after = sorted(str(p.relative_to(self.project)) for p in self.project.rglob('*'))
        self.assertEqual(before, after)

    def test_prunes_broken_rstack_links_and_keeps_others(self):
        skills = self.project / '.claude/skills'
        skills.mkdir(parents=True)
        os.symlink('/old/path/rstack/plugins/rstack/skills/renamed-skill', skills / 'renamed-skill')
        os.symlink('/elsewhere/not-rstack', skills / 'unrelated-broken')
        (skills / 'local-skill').mkdir()
        self.assertEqual(run_link(self.project).returncode, 0)
        self.assertFalse(os.path.lexists(skills / 'renamed-skill'))
        self.assertTrue(os.path.lexists(skills / 'unrelated-broken'))
        self.assertTrue((skills / 'local-skill').is_dir())

    def test_refuses_to_replace_a_copied_skill(self):
        copied = self.project / '.agents/skills' / SKILLS[0]
        copied.mkdir(parents=True)
        (copied / 'SKILL.md').write_text('old copy\n')
        result = run_link(self.project)
        self.assertEqual(result.returncode, 1)
        self.assertIn('delete it and rerun', result.stderr)
        self.assertFalse(copied.is_symlink())
        self.assertEqual((copied / 'SKILL.md').read_text(), 'old copy\n')
        # Every other path is still linked.
        self.assertTrue((self.project / '.agents/skills' / SKILLS[1]).is_symlink())

    def test_refuses_to_link_into_itself(self):
        result = run_link(ROOT)
        self.assertEqual(result.returncode, 2)


if __name__ == '__main__':
    unittest.main()
