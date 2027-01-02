"""Offline checks for the updater. All writes use temporary directories."""
from http.client import HTTPException
from io import BytesIO
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
from urllib.error import HTTPError, URLError

import sync_rules as sync


class DownloadTests(unittest.TestCase):
    def setUp(self):
        self.source = sync.SOURCES['AI_Rules'][0]
        self.open = self.enterContext(patch.object(sync, 'build_opener')).return_value.open
        self.sleep = self.enterContext(patch.object(sync.time, 'sleep'))

    @staticmethod
    def response(body, length=None):
        stream = BytesIO(body)
        stream.status = 200
        stream.getheader = lambda key: length
        return stream

    def test_no_redirect_or_retry_for_moved_or_missing_source(self):
        self.assertIsNone(sync.NoRedirect().redirect_request(None, None, 302, '', {}, 'https://example.org/'))
        for code in (301, 302, 403, 404):
            with self.subTest(code=code):
                self.open.reset_mock()
                self.open.side_effect = HTTPError('url', code, 'unavailable', {}, None)
                with self.assertRaises(HTTPError):
                    sync.fetch(self.source)
                self.open.assert_called_once()
                self.sleep.assert_not_called()

    def test_transient_errors_retry_and_strip_bom(self):
        self.open.side_effect = [URLError('timeout'), HTTPError('url', 503, 'busy', {}, None),
                                 self.response(b'\xef\xbb\xbfDOMAIN,test.example')]
        self.assertEqual(sync.fetch(self.source), 'DOMAIN,test.example')
        self.assertEqual(self.open.call_count, 3)
        self.open.assert_called_with(sync.RAW + self.source.path, timeout=20)

    def test_truncated_body_never_published(self):
        self.open.side_effect = [self.response(b'partial', '100') for _ in range(3)]
        with self.assertRaises(HTTPException):
            sync.fetch(self.source)
        self.assertEqual(self.open.call_count, 3)

    def test_binary_oversize_and_bad_encoding(self):
        for data in (b'\x00', b'\xff', b'x' * (sync.MAX_BYTES + 1)):
            self.open.return_value = self.response(data)
            with self.assertRaises(ValueError):
                sync.fetch(self.source)


class RuleTests(unittest.TestCase):
    def test_reject_malformed_or_broad_rules(self):
        source = sync.Source('sample', 1, (), allow_cidrs=True)
        for text in ('', '# empty', '<html>error</html>', 'MATCH,DIRECT', 'PROCESS-NAME,client',
                     'DOMAIN,site.example,DIRECT', 'DOMAIN-REGEX,.*', 'DOMAIN-KEYWORD,ai',
                     'DOMAIN-SUFFIX,com', 'DOMAIN-SUFFIX,co.uk', 'DOMAIN-SUFFIX,Google.com',
                     'DOMAIN-SUFFIX,github.com', 'DOMAIN-SUFFIX,x.com', 'DOMAIN,router.local',
                     'DOMAIN,foo.cn', 'DOMAIN,.example.com', 'DOMAIN,192.168.0.1',
                     'IP-CIDR,10.1.0.0/16,no-resolve', 'IP-CIDR,8.8.8.0/24',
                     'IP-CIDR,8.8.8.1/24,no-resolve', 'IP-CIDR,8.0.0.0/8,no-resolve',
                     'IP-CIDR6,8.8.8.0/24,no-resolve', 'IP-CIDR6,2001::/16,no-resolve',
                     'IP-CIDR6,fc00::/48,no-resolve'):
            with self.subTest(text=text), self.assertRaises(ValueError):
                sync.parse(text, source, 'AI_Rules')

    def test_source_specific_rules(self):
        source = sync.Source('sample', 1, ())
        with self.assertRaises(ValueError):
            sync.parse('IP-CIDR,8.8.8.0/24,no-resolve', source, 'AI')
        self.assertEqual(sync.parse('DOMAIN-SUFFIX,X.COM', source, 'Twitter'), {'DOMAIN-SUFFIX,x.com'})
        with self.assertRaisesRegex(ValueError, 'distinct rules'):
            sync.parse('DOMAIN,a.com\nDOMAIN,A.COM', sync.Source('sample', 2, ()), 'AI')

    def test_ai_keywords_and_shared_domains_are_narrowed_on_every_refresh(self):
        source = sync.Source('sample', 1, (), ('claude', 'anthropic', 'antigravity', 'openai'))
        original = '''DOMAIN-KEYWORD,claude
DOMAIN-KEYWORD,anthropic
DOMAIN-KEYWORD,antigravity
DOMAIN-KEYWORD,openai
DOMAIN-SUFFIX,Stripe.com
DOMAIN-SUFFIX,sentry.io
DOMAIN-SUFFIX,claude.ai'''
        self.assertEqual(sync.parse(original, source, 'AI'), {
            'DOMAIN-SUFFIX,claude.ai', 'DOMAIN-SUFFIX,openai.azure.com', 'DOMAIN,js.stripe.com',
            'DOMAIN,o207216.ingest.sentry.io', 'DOMAIN,o33249.ingest.sentry.io',
        })
        with self.assertRaises(ValueError):
            sync.parse('DOMAIN-KEYWORD,openai', sync.Source('other', 1, ()), 'AI_Rules')
        for suffix in ('blob.core.windows.net', 'webpubsub.azure.com', 'api.aws', 's3.amazonaws.com',
                       'clients.google.com', 'usercontent.goog', 'githubusercontent.com'):
            with self.subTest(suffix=suffix), self.assertRaises(ValueError):
                sync.parse(f'DOMAIN-SUFFIX,{suffix}', source, 'AI')

    def test_required_suffix_cannot_shrink_to_exact_name(self):
        source = sync.SOURCES['Claude'][0]
        for line in ('DOMAIN,anthropic.com', 'DOMAIN-SUFFIX,other.example'):
            with self.assertRaisesRegex(ValueError, 'anthropic.com'):
                sync.parse(line + '\nDOMAIN-SUFFIX,claude.ai\nDOMAIN,cdn.usefathom.com', source, 'Claude')


class BatchTests(unittest.TestCase):
    def setUp(self):
        self.directory = Path(self.enterContext(tempfile.TemporaryDirectory()))
        self.sources = {'A': (sync.Source('first', 1, ('a.example',), allow_cidrs=True),
                              sync.Source('second', 1, ('b.example',))),
                        'B': (sync.Source('last', 1, ('c.example',)),)}
        self.enterContext(patch.object(sync, 'SOURCES', self.sources))
        self.data = {'first': '# test\nDOMAIN-SUFFIX,A.example\nDOMAIN-SUFFIX,b.example',
                     'second': '  // note\n; note\nDOMAIN-SUFFIX,b.example', 'last': 'DOMAIN-SUFFIX,c.example'}
        self.download = lambda source: self.data[source.path]
        self.assertEqual(sync.sync(self.directory, self.download), ['A.list', 'B.list'])
        self.before = self.state()

    def state(self):
        return {f.name: (f.read_bytes(), f.stat().st_mtime_ns) for f in self.directory.iterdir()}

    def test_merge_sort_deduplicate_and_no_op(self):
        lines = self.before['A.list'][0].decode().split('\n\n')[1].splitlines()
        self.assertEqual(lines, ['DOMAIN-SUFFIX,a.example', 'DOMAIN-SUFFIX,b.example'])
        self.data['first'] = '\n'.join(reversed(self.data['first'].splitlines()))
        self.assertEqual(sync.sync(self.directory, self.download), [])
        self.assertEqual(self.before, self.state())

    def test_check_only_and_publish_changed_file(self):
        self.data['second'] += '\nDOMAIN,new.example'
        self.assertEqual(sync.sync(self.directory, self.download, check=True), ['A.list'])
        self.assertEqual(self.before, self.state())
        self.assertEqual(sync.sync(self.directory, self.download), ['A.list'])
        self.assertEqual(self.before['B.list'], self.state()['B.list'])
        self.assertEqual(sync.sync(self.directory, self.download), [])

    def test_failed_last_download_keeps_all_previous_files(self):
        self.data['first'] += '\nDOMAIN,new.example'
        missing = self.enterContext(HTTPError('url', 404, 'missing', {}, None))
        for failure in (missing, URLError('timeout'), HTTPException('truncated'), '', '<html>bad response</html>'):
            def download(source):
                if source.path != 'last':
                    return self.download(source)
                if isinstance(failure, Exception):
                    raise failure
                return failure
            with self.subTest(failure=failure), self.assertRaisesRegex(ValueError, 'last'):
                sync.sync(self.directory, download)
            self.assertEqual(self.before, self.state())

    def test_invalid_supplement_cannot_hide_behind_duplicates(self):
        self.data['second'] = 'DOMAIN,wrong.example'
        with self.assertRaisesRegex(ValueError, 'second'):
            sync.sync(self.directory, self.download)
        self.assertEqual(self.before, self.state())

    def test_surges_shrinkage_and_new_ip_require_review(self):
        extra = ''.join(f'DOMAIN,test{i}.example\n' for i in range(20))
        old = self.before['A.list'][0].decode()
        with self.assertRaisesRegex(ValueError, 'unusual change'):
            sync.render('A', old + extra, self.download)
        with self.assertRaisesRegex(ValueError, 'unusual change'):
            sync.render('A', old, lambda source: extra + self.download(source))
        self.data['first'] += '\nIP-CIDR,8.8.8.0/24,no-resolve'
        with self.assertRaisesRegex(ValueError, 'IP ranges'):
            sync.sync(self.directory, self.download)
        self.assertEqual(self.before, self.state())


if __name__ == '__main__':
    unittest.main()
