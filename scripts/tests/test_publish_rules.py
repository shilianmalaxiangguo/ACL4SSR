"""Exercise the actual publish script using an isolated local Git remote."""
import os
import subprocess
import tempfile
import unittest
from pathlib import Path


PUBLISH = Path(__file__).resolve().parents[1] / 'publish_rules.sh'
PERSONAL = [f'Personal/rules/{name}.list' for name in ('AI_Rules', 'Twitter', 'Claude', 'AI', 'OpenAi')]
GENERAL = ['Acl/fullgfwlist.acl', 'Clash/Providers/ProxyGFWlist.yaml', 'Clash/Providers/UnBan.yaml',
           'Clash/Ruleset/ProxyGFWlist.list', 'Clash/Ruleset/UnBan.list']
MRS = 'Clash/mrs/ProxyGFWlist_domain.mrs'


class PublishTests(unittest.TestCase):
    def setUp(self):
        tmp = Path(self.enterContext(tempfile.TemporaryDirectory()))
        self.checkout = tmp / 'work'
        self.checkout.mkdir()
        self.remote = tmp / 'remote.git'
        self.env = dict(HOME=str(tmp), PATH=os.environ['PATH'], GIT_CONFIG_NOSYSTEM='1',
                        GIT_ALLOW_PROTOCOL='file', GITHUB_SERVER_URL='https://example.invalid',
                        GITHUB_REPOSITORY='test/test', GITHUB_STEP_SUMMARY=str(tmp / 'summary'),
                        RUNNER_TEMP=str(tmp))
        self.manifest = tmp / 'mrs-files'
        self.manifest.write_text('ProxyGFWlist_domain.mrs\n')
        self.git('init', '--bare', '-b', 'master', self.remote)
        self.git('init', '-b', 'master')
        self.git('remote', 'add', 'origin', self.remote)
        for name in [*PERSONAL, *GENERAL, MRS, 'README.md']:
            path = self.checkout / name
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text('initial\n')
        self.git('add', '.')
        self.git('-c', 'user.name=Test', '-c', 'user.email=test@example.invalid', 'commit', '-m', '测试基线')
        self.git('push', 'origin', 'master')
        self.initial = self.git('rev-parse', 'HEAD')

    def git(self, *args):
        return subprocess.check_output(['git', *args], cwd=self.checkout, env=self.env,
                                       stderr=subprocess.PIPE, text=True).strip()

    def publish(self, group, success=True):
        result = subprocess.run(['bash', PUBLISH, group], cwd=self.checkout, env=self.env,
                                capture_output=True, text=True, timeout=15)
        self.assertEqual(result.returncode == 0, success, result.stderr)

    def remote_files(self):
        return set(self.git('--git-dir', self.remote, 'diff', '--name-only', self.initial, 'master').splitlines())

    def test_personal_publishes_only_changed_snapshots_and_skips_noop(self):
        for name in (PERSONAL[0], 'README.md', 'Personal/rules/extra.list', MRS):
            (self.checkout / name).write_text('change\n')
        self.publish('personal')
        self.assertEqual(self.remote_files(), {PERSONAL[0]})
        published = self.git('rev-parse', 'HEAD')
        self.publish('personal')
        self.assertEqual(self.git('rev-parse', 'HEAD'), published)

    def test_general_accepts_only_listed_outputs(self):
        for name in (GENERAL[0], MRS, 'Clash/mrs/extra_domain.mrs', 'Clash/ProxyGFWlist.list', PERSONAL[0]):
            (self.checkout / name).write_text('change\n')
        self.publish('gfwlist')
        self.assertEqual(self.remote_files(), {GENERAL[0], MRS})

    def test_invalid_manifest_or_preexisting_index_is_rejected(self):
        self.manifest.write_text('../../README.md\n')
        self.publish('gfwlist', success=False)
        (self.checkout / 'README.md').write_text('unrelated\n')
        self.git('add', 'README.md')
        self.publish('personal', success=False)
        self.assertFalse(self.remote_files())

    def test_stale_checkout_cannot_overwrite_new_remote_commit(self):
        self.publish('personal')
        self.assertEqual(self.git('rev-parse', 'HEAD'), self.initial)
        (self.checkout / 'README.md').write_text('remote change\n')
        self.git('add', 'README.md')
        self.git('-c', 'user.name=Test', '-c', 'user.email=test@example.invalid', 'commit', '-m', '并行修改')
        self.git('push', 'origin', 'master')
        self.git('checkout', '--detach', self.initial)
        (self.checkout / PERSONAL[0]).write_text('new rules\n')
        self.publish('personal', success=False)
        self.assertEqual(self.remote_files(), {'README.md'})


if __name__ == '__main__':
    unittest.main()
