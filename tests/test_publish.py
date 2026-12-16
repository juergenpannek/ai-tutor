"""Tests of publish_github.py with a temporary main repository and a local bare repository in
place of GitHub; no network. Run: python3 -m unittest discover tests"""
import contextlib
import io
import os
import subprocess
import sys
import tempfile
import unittest
import unittest.mock
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import publish_github as pg  # noqa: E402

ENV = {'GIT_AUTHOR_NAME': 'Test', 'GIT_AUTHOR_EMAIL': 'test@example.org',
       'GIT_COMMITTER_NAME': 'Test', 'GIT_COMMITTER_EMAIL': 'test@example.org'}


class Publish(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        root = Path(self.tmp.name)
        self.main, self.mirror = root / 'main', root / 'mirror.git'
        self.git('init', '-q', '-b', 'main', str(self.main), cwd=root)
        self.git('init', '-q', '--bare', '-b', 'main', str(self.mirror), cwd=root)

    def tearDown(self):
        self.tmp.cleanup()

    def git(self, *args, cwd=None):
        return subprocess.run(['git', *args], cwd=cwd or self.main, capture_output=True, text=True, check=True,
                              env={**os.environ, **ENV}).stdout.strip()

    def commit(self, text):
        (self.main / 'file.txt').write_text(text, encoding='utf-8')
        self.git('add', 'file.txt')
        self.git('commit', '-q', '-m', text)
        self.git('update-ref', 'refs/remotes/origin/main', 'HEAD')  # as if pushed to GitLab
        return self.git('rev-parse', 'HEAD')

    def release(self, name, annotated=True):
        self.git('tag', *(['-a', '-m', name] if annotated else []), name)

    def publish(self, name, dry_run=False):
        with contextlib.redirect_stdout(io.StringIO()):
            return pg.publish(name, str(self.mirror), 'Jane Doe', 'jane@users.noreply.github.com', dry_run,
                              cwd=self.main)

    def mirror_log(self):
        return self.git('log', '--format=%H %P|%s', 'main', cwd=self.mirror).splitlines()

    def test_baselines_carry_only_the_released_files(self):
        self.commit('one')
        first = self.commit('two')
        self.release('release-2026-01-01')
        self.commit('three')
        second = self.commit('four')
        self.release('release-2026-02-01')

        a = self.publish('release-2026-01-01')
        b = self.publish('release-2026-02-01')
        log = self.mirror_log()
        self.assertEqual(len(log), 2)  # one commit per baseline, nothing in between
        self.assertEqual(log[0].split('|')[0].split(), [b, a])
        self.assertEqual(log[1].split('|')[0].split(), [a])
        self.assertEqual(self.git('rev-parse', f'{a}^{{tree}}', cwd=self.mirror),
                         self.git('rev-parse', f'{first}^{{tree}}'))
        self.assertEqual(self.git('rev-parse', f'{b}^{{tree}}', cwd=self.mirror),
                         self.git('rev-parse', f'{second}^{{tree}}'))
        self.assertIn(second, self.git('log', '-1', '--format=%B', b, cwd=self.mirror))
        self.assertEqual(self.git('log', '-1', '--format=%an <%ae>', b, cwd=self.mirror),
                         'Jane Doe <jane@users.noreply.github.com>')
        self.assertEqual(self.git('rev-parse', 'release-2026-02-01^{commit}', cwd=self.mirror), b)
        self.assertEqual(self.git('cat-file', '-t', 'release-2026-02-01', cwd=self.mirror), 'tag')

    def test_a_baseline_is_published_once(self):
        self.commit('one')
        self.release('release-2026-01-01')
        self.publish('release-2026-01-01')
        with self.assertRaises(SystemExit):
            self.publish('release-2026-01-01')

    def test_unchanged_files_are_not_published_again(self):
        self.commit('one')
        self.release('release-2026-01-01')
        self.publish('release-2026-01-01')
        self.git('commit', '-q', '--allow-empty', '-m', 'empty')
        self.git('update-ref', 'refs/remotes/origin/main', 'HEAD')
        self.release('release-2026-01-02')
        with self.assertRaises(SystemExit):
            self.publish('release-2026-01-02')

    def test_dry_run_pushes_nothing(self):
        self.commit('one')
        self.release('release-2026-01-01')
        self.assertIsNone(self.publish('release-2026-01-01', dry_run=True))
        self.assertEqual(self.git('for-each-ref', cwd=self.mirror), '')

    def test_only_annotated_release_tags_on_main(self):
        self.commit('one')
        self.release('v1.0')
        self.release('release-2026-01-01', annotated=False)
        for name in ('v1.0', 'release-2026-01-01', 'release-2026-01-09'):
            with self.assertRaises(SystemExit):
                self.publish(name)
        self.git('switch', '-q', '-c', 'side')
        (self.main / 'file.txt').write_text('side', encoding='utf-8')
        self.git('commit', '-q', '-am', 'side')
        self.release('release-2026-01-02')
        with self.assertRaises(SystemExit):
            self.publish('release-2026-01-02')  # not on origin/main

    def test_origin_main_must_be_known(self):
        self.commit('one')
        self.release('release-2026-01-01')
        self.git('update-ref', '-d', 'refs/remotes/origin/main')
        with self.assertRaises(SystemExit) as ctx:
            self.publish('release-2026-01-01')
        self.assertIn('origin/main is unknown', str(ctx.exception))


class LocalSetting(unittest.TestCase):
    def test_settings_from_the_environment_and_from_env(self):
        with tempfile.TemporaryDirectory() as tmp:
            saved, pg.HERE = pg.HERE, Path(tmp)
            try:
                (pg.HERE / '.env').write_text('# comment\nAI_TUTOR_X_FILE="$HOME/token"\nAI_TUTOR_X_EMPTY=""\n'
                                              "AI_TUTOR_X_PLAIN='a/b'\n", encoding='utf-8')
                env = {k: v for k, v in os.environ.items() if not k.startswith('AI_TUTOR_X_')}
                with unittest.mock.patch.dict(os.environ, env, clear=True):
                    self.assertEqual(pg.local_setting('AI_TUTOR_X_FILE'), os.path.expanduser('~/token'))
                    self.assertIsNone(pg.local_setting('AI_TUTOR_X_EMPTY'))
                    self.assertIsNone(pg.local_setting('AI_TUTOR_X_MISSING'))
                    self.assertEqual(pg.local_setting('AI_TUTOR_X_PLAIN'), 'a/b')
                    os.environ['AI_TUTOR_X_PLAIN'] = 'from/env'
                    self.assertEqual(pg.local_setting('AI_TUTOR_X_PLAIN'), 'from/env')
            finally:
                pg.HERE = saved


if __name__ == '__main__':
    unittest.main()
