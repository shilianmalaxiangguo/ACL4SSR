"""Offline regression checks for the inline rules and the five managed providers only."""
from pathlib import Path
import re
import unittest

import yaml

import sync_rules as sync


PERSONAL = Path(__file__).resolve().parent
AI = '🤖 AI 服务'
TWITTER = '🐦 Twitter'


def matches(host, kind, value):
    if kind == 'DOMAIN':
        return host == value
    if kind == 'DOMAIN-SUFFIX':
        return host == value or host.endswith('.' + value)
    if kind == 'DOMAIN-KEYWORD':
        return value in host
    if kind == 'DOMAIN-REGEX':
        return re.search(value, host) is not None
    return False


class TemplateTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.template = yaml.safe_load((PERSONAL / 'acl4-full-personal__v3.yaml').read_text(encoding='utf-8'))
        cls.providers = cls.template['rule-providers']
        cls.rules = cls.template['rules']
        cls.snapshots = {}
        for name in sync.SOURCES:
            lines = (sync.ROOT / (name + '.list')).read_text(encoding='utf-8').splitlines()
            cls.snapshots[name] = [line.split(',')[:2] for line in lines if line and not line.startswith('#')]

    def first_match(self, host, offline=False):
        # Stop at the end of the managed block, before the ordinary service lists.
        for rule in self.rules:
            kind, value, policy = rule.split(',', 2)
            if kind == 'RULE-SET':
                if value == 'UnBan':
                    return None
                if offline:
                    continue
                if any(matches(host, *entry) for entry in self.snapshots.get(value, ())):
                    return policy
            elif matches(host, kind, value):
                return policy
        self.fail('Missing end of managed rules')

    def test_provider_urls_tags_and_caches(self):
        self.assertIsNone(self.template['proxies'])
        self.assertFalse({'proxy-providers', 'secret'} & self.template.keys())
        paths = [p['path'] for p in self.providers.values()]
        self.assertEqual(len(paths), len(set(paths)))
        self.assertEqual(self.providers['ProxyGFWlist']['url'], sync.RAW + 'ACL4SSR/ACL4SSR/master/Clash/ProxyGFWlist.list')
        self.assertEqual(self.providers['ProxyGFWlistAuto']['url'], sync.RAW + sync.ACL + 'ProxyGFWlist.list')
        managed = {k for k, p in self.providers.items() if p['url'].startswith(sync.PUBLISHED)}
        self.assertEqual(managed, {'AI_Rules', 'Twitter', 'Claude', 'AI', 'OpenAi'})
        self.assertEqual(managed, set(self.snapshots))
        for name in managed:
            p = self.providers[name]
            self.assertEqual(p['url'], sync.PUBLISHED + name + '.list')
            self.assertEqual(p['path'], f'./ruleset/acl4-personal-{name}.list')
            self.assertEqual((p['type'], p['behavior'], p['format']), ('http', 'classical', 'text'))
            self.assertEqual((p['proxy'], p['interval']), ('🚀 节点选择', 86400))
            self.assertIn(f'RULE-SET,{name},{TWITTER if name == "Twitter" else AI}', self.rules)
        groups = {g['name']: g for g in self.template['proxy-groups']}
        self.assertEqual(groups[AI]['type'], 'select')
        self.assertEqual(groups[AI]['proxies'], ['🇺🇸 美国节点', '🇯🇵 日本节点'])

    def test_ai_endpoints(self):
        hosts = '''chatgpt.com api.openai.com auth.openai.com chatgpt-async-webps-prod-eastus-12.webpubsub.azure.com
                   claude.ai api.anthropic.com claudeusercontent.com claude.app gemini.google.com
                   generativelanguage.googleapis.com aistudio.google.com notebooklm.google.com antigravity.google
                   api.githubcopilot.com copilot.microsoft.com grok.com grok.x.com api.x.ai cursor.com api2.cursor.sh
                   windsurf.com server.self-serve.windsurf.com huggingface.co openrouter.ai perplexity.ai kiro.dev
                   openclaw.ai factory.ai opencode.ai cline.bot deepwiki.com api.together.xyz'''
        for host in hosts.split():
            with self.subTest(host=host):
                self.assertEqual(self.first_match(host), AI)
                self.assertEqual(self.first_match(host, offline=True), AI)

    def test_ai_app_and_model_hosts_before_all_remote_rules(self):
        hosts = '''abc.livepreview.claude.app demo.claudemcpcontent.com app.claudemcpclient.com
                   demo.claudepages.dev claude.site anthropic.auth0.com aws-external-anthropic.us-east-1.api.aws
                   resource.services.ai.azure.com sample.openai.azure.com ws.chatgpt.com files.oaiusercontent.com
                   cdn.openaimerge.com api.oaistatsig.com chatgpt.livekit.cloud openai-api.arkoselabs.com
                   aiplatform.googleapis.com asia-northeast1-aiplatform.googleapis.com eu-aiplatform.googleapis.com
                   europe-west10-aiplatform.googleapis.com aiplatform.eu.rep.googleapis.com aiplatform.mtls.googleapis.com
                   bedrock-runtime.us-east-1.amazonaws.com bedrock-runtime-fips.us-west-2.amazonaws.com
                   bedrock-mantle.us-east-1.api.aws geminiweb-pa.clients6.google.com daily-cloudcode-pa.googleapis.com
                   cloudaicompanion.googleapis.com antigravity.static.usercontent.goog notebooklm-pa.googleapis.com
                   copilot-telemetry.githubusercontent.com origin-tracker.githubusercontent.com copilot-reports.github.com
                   copilotprodattachments.blob.core.windows.net production-copilot-host.webpubsub.azure.com
                   production-copilot-host-centralus-02.webpubsub.azure.com copilot.cloud.microsoft cursor-cdn.com
                   abc.us.cursorvm.com cursor.blob.core.windows.net anysphere-binaries.s3.us-east-1.amazonaws.com
                   agent-stores.s3.us-east-1.amazonaws.com agent-stores.s3.amazonaws.com accounts.spacexsi.com
                   runtime.eu-central-1.kiro.dev q.us-east-1.amazonaws.com q.eu-central-1.amazonaws.com'''
        for host in hosts.split():
            with self.subTest(host=host):
                self.assertEqual(self.first_match(host), AI)
                self.assertEqual(self.first_match(host, offline=True), AI)

    def test_similar_names_and_other_cloud_tenants_are_not_ai(self):
        controls = '''demo.livepreview.claude.app.example.org claude-notes.example.com www.anthropics.example.org
                      docs-openai.example.org antigravity-game.example.com unrelated-openai.azure.com
                      another.ingest.sentry.io docs.sentry.io api.stripe.com dashboard.stripe.com checkout.stripe.com
                      not-aiplatform.googleapis.com accounts.google.com oauth2.googleapis.com sts.us-east-1.amazonaws.com
                      bedrock-runtime.us-east-1.amazonaws.com.example.org bedrock-runtime.example.amazonaws.com
                      q.us-east-1.amazonaws.com.example.org another.s3.us-east-1.amazonaws.com
                      other.blob.core.windows.net ordinary.webpubsub.azure.com production-copilot-host.webpubsub.azure.com.example.org
                      example.api.aws uploads.github.com login.microsoftonline.com'''
        for host in controls.split():
            with self.subTest(host=host):
                self.assertIsNone(self.first_match(host))
        for host in ('js.stripe.com', 'o207216.ingest.sentry.io', 'o33249.ingest.sentry.io'):
            self.assertEqual(self.first_match(host), AI)

    def test_claude_without_remote_ai(self):
        hosts = '''api.anthropic.com claude.ai claude.com platform.claude.com sso.claude.com hcaptcha.com
                   newassets.hcaptcha.com challenges.cloudflare.com mcp-proxy.anthropic.com downloads.claude.ai
                   bridge.claudeusercontent.com demo.frame.claudeusercontent.com'''
        for host in hosts.split():
            with self.subTest(host=host):
                self.assertEqual(self.first_match(host, offline=True), AI)
        self.assertEqual(self.first_match('grok.x.com', offline=True), AI)

    def test_binance_uses_japan_before_remote_lists(self):
        japan = '🇯🇵 日本节点'
        groups = {g['name']: g for g in self.template['proxy-groups']}
        self.assertEqual(groups[japan]['type'], 'select')
        first_remote = next(i for i, rule in enumerate(self.rules) if rule.startswith('RULE-SET,'))
        hosts = '''binance.com www.binance.com accounts.binance.com accounts.binance.info
                   api.binance.com api1.binance.com fapi.binance.com stream.binance.com
                   ws-api.binance.com api.binanceapi.com data-api.binance.vision
                   data-stream.binance.vision public.bnbstatic.com bntrace.com binance.me
                   bnappzh.co bsappapi.com bscdnweb.com saasexch.com saasexch.cc'''
        for host in hosts.split():
            with self.subTest(host=host):
                self.assertEqual(self.first_match(host), japan)
                self.assertTrue(any(rule.endswith(',' + japan) and matches(host, *rule.split(',')[:2])
                                    for rule in self.rules[:first_remote]))
        for host in ('notbinance.com', 'binance.com.example.org', 'binance.us', 'www.okx.com',
                     'accounts.google.com', 'appleid.apple.com', 'challenges.cloudflare.com', 'hcaptcha.com'):
            with self.subTest(host=host):
                self.assertNotEqual(self.first_match(host), japan)

    def test_other_services_are_not_captured(self):
        controls = {
            TWITTER: 'x.com api.twitter.com abs.twimg.com t.co twitter.example.org',
            '🔍 谷歌服务': 'www.google.com maps.googleapis.com fonts.gstatic.com play.google.com',
            '🍎 苹果服务': 'apple-relay.apple.com gspe1-ssl.ls.apple.com',
            '🍃 应用净化': 'googleads.g.doubleclick.net td.doubleclick.net static.doubleclick.net',
            '🎯 全球直连': 'qwen.ai hunyuan.tencent.com www.googletagmanager.com',
            '📰 刷帖': 'nodeseek.com www.v2ex.com linux.do',
            None: ('github.com api.github.com raw.githubusercontent.com storage.googleapis.com mail.google.com '
                   'www.youtube.com i.ytimg.com youtubei.googleapis.com www.bing.com www.microsoft.com '
                   'apple-relay.cloudflare.com apple-relay.fastly-edge.com test.webpubsub.azure.com'),
        }
        for expected, hosts in controls.items():
            for host in hosts.split():
                with self.subTest(host=host):
                    self.assertEqual(self.first_match(host), expected)
