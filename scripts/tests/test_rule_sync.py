import base64
import importlib.util
import subprocess
import tempfile
import unittest
from http.client import HTTPException
from pathlib import Path
from unittest.mock import patch
from urllib.error import HTTPError


def load(name):
    path = Path(__file__).resolve().parents[1] / (name + '.py')
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


parser = load('gfwlist_parser')
mrs = load('convert_mrs')


class DownloadTests(unittest.TestCase):
    def setUp(self):
        self.opener = self.enterContext(patch.object(parser, 'build_opener')).return_value
        self.sleep = self.enterContext(patch.object(parser.time, 'sleep'))
        response = self.opener.open.return_value.__enter__.return_value
        response.status = 200
        response.getheader.return_value = None
        self.response = response

    def test_transient_failure_then_valid_base64_with_wrapped_lines(self):
        data = '[AutoProxy 0.2.9]\n||example.com\n@@||ok.example.com\n'
        encoded = base64.encodebytes(data.encode())
        self.response.read.return_value = encoded
        self.response.getheader.return_value = str(len(encoded))
        error = self.enterContext(HTTPError('https://example.invalid', 503, 'down', {}, None))
        self.opener.open.side_effect = [error, TimeoutError(), self.opener.open.return_value]
        self.assertEqual(parser.fetch_gfwlist(), data)
        self.assertEqual(parser.parse_gfwlist(data), parser.parse_gfwlist(encoded.decode()))
        self.assertEqual(self.sleep.call_count, 2)

    def test_redirect_and_permanent_failure_are_not_retried(self):
        self.assertIsNone(parser.NoRedirect().redirect_request(None, None, 302, '', {}, ''))
        for status in (302, 404):
            self.opener.open.side_effect = self.enterContext(HTTPError('https://example.invalid', status, '', {}, None))
            with self.assertRaises(HTTPError):
                parser.fetch_gfwlist()
        self.sleep.assert_not_called()

    def test_truncated_response_is_rejected_after_three_attempts(self):
        self.response.read.return_value = b'eA=='
        self.response.getheader.return_value = '50'
        with self.assertRaises(HTTPException):
            parser.fetch_gfwlist()
        self.assertEqual(self.opener.open.call_count, 3)

    def test_invalid_payloads(self):
        for data in (b'', b'<html>down</html>', b'x' * (parser.MAX_BYTES + 1),
                     base64.b64encode(b'not AutoProxy'), base64.b64encode(b'[AutoProxy 0.2.9]\n\x00')):
            self.response.read.return_value = data
            with self.assertRaises(ValueError):
                parser.fetch_gfwlist()


class SourceTests(unittest.TestCase):
    def setUp(self):
        self.root = Path(self.enterContext(tempfile.TemporaryDirectory()))
        self.blocked = {f'b{i}.example.com' for i in range(4500)} | parser.REQUIRED_DOMAINS | {'legacy*e.org'}
        self.allowed = {f'a{i}.example.com' for i in range(30)}
        for name, rules in [('ProxyGFWlist', self.blocked), ('UnBan', self.allowed)]:
            (self.root / (name + '.list')).write_text(''.join(f'DOMAIN-SUFFIX,{d}\n' for d in rules))

    def test_normal_change_preserves_legacy_rules(self):
        parser.validate_gfwlist(self.blocked | {'new.example.org'}, self.allowed, [], [], self.root)

    def test_unexpected_domains_ip_ranges_and_large_deltas_are_blocked(self):
        for domains in (set(), self.blocked - {'google.com'}, self.blocked | {'com'},
                        self.blocked | {'*.example.com'}, self.blocked | {'site.com,REJECT'},
                        self.blocked - {f'b{i}.example.com' for i in range(475)},
                        self.blocked | {f'new{i}.example.org' for i in range(1000)}):
            with self.assertRaises(ValueError):
                parser.validate_gfwlist(domains, self.allowed, [], [], self.root)
        with self.assertRaises(ValueError):
            parser.validate_gfwlist(self.blocked, set(), [], [], self.root)
        with self.assertRaises(ValueError):
            parser.validate_gfwlist(self.blocked, self.allowed, ['0.0.0.0/0'], [], self.root)


class ConversionTests(unittest.TestCase):
    def setUp(self):
        self.root = Path(self.enterContext(tempfile.TemporaryDirectory()))
        for path in ('Providers/Ruleset', 'Ruleset', 'mrs'):
            (self.root / path).mkdir(parents=True)
        for name in ('ProxyGFWlist', 'UnBan'):
            (self.root / 'Ruleset' / (name + '.list')).write_text('DOMAIN-SUFFIX,Example.com\n')
            (self.root / 'Ruleset' / (name + '_domain.list')).write_text('+.Example.com\n')
            (self.root / 'mrs' / (name + '_domain.mrs')).write_bytes(b'original')

    def test_priority_and_conversion_types(self):
        for folder in ('Providers', 'Providers/Ruleset'):
            (self.root / folder / 'ProxyGFWlist_domain.yaml').write_text('payload:\n  - +.older.example\n')
            (self.root / folder / 'Other_ip.yaml').write_text('payload:\n  - 192.0.2.0/24\n')
        calls = []

        def run(args, **kwargs):
            _, _, kind, fmt, source, target = args
            if fmt == 'mrs':
                target.write_text('+.example.com\n')
            else:
                calls.append((kind, fmt, source.relative_to(self.root).as_posix()))
                target.write_bytes(b'\x28\xb5\x2f\xfdmock')

        with patch.object(subprocess, 'run', run):
            mrs.convert('mihomo', self.root)
        self.assertCountEqual(calls, [('domain', 'text', 'Ruleset/ProxyGFWlist_domain.list'),
                                      ('domain', 'text', 'Ruleset/UnBan_domain.list'),
                                      ('ipcidr', 'yaml', 'Providers/Ruleset/Other_ip.yaml')])

    def test_missing_input_or_output_cannot_reuse_old_mrs(self):
        with patch.object(subprocess, 'run') as run:
            with self.assertRaisesRegex(ValueError, 'Missing or empty'):
                mrs.convert('mihomo', self.root)
            (self.root / 'Ruleset/UnBan_domain.list').unlink()
            with self.assertRaisesRegex(ValueError, 'Incomplete'):
                mrs.convert('mihomo', self.root)
            self.assertEqual(run.call_count, 1)

    def test_partial_conversion_or_failed_readback_preserves_entire_batch(self):
        def run(args, **kwargs):
            args[-1].write_bytes(b'\x28\xb5\x2f\xfdmock' if args[3] != 'mrs' else b'+.wrong.example\n')

        with patch.object(subprocess, 'run', run):
            with self.assertRaisesRegex(ValueError, 'does not match'):
                mrs.convert('mihomo', self.root)
        for path in (self.root / 'mrs').iterdir():
            self.assertEqual(path.read_bytes(), b'original')


if __name__ == '__main__':
    unittest.main()
