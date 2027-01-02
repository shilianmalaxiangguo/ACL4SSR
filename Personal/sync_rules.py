"""Refresh the five public MMWX rule snapshots. Uses only the Python standard library."""
from __future__ import annotations

import argparse
from dataclasses import dataclass
from http.client import HTTPException
from ipaddress import ip_network
from pathlib import Path
import re
import sys
import tempfile
import time
from urllib.error import HTTPError
from urllib.request import HTTPRedirectHandler, build_opener

ROOT = Path(__file__).resolve().parent / 'rules'
RAW = 'https://raw.githubusercontent.com/'
PUBLISHED = RAW + 'shilianmalaxiangguo/ACL4SSR/master/Personal/rules/'
MAX_BYTES = 512 * 1024


@dataclass(frozen=True)
class Source:
    path: str
    minimum: int
    suffixes: tuple[str, ...]
    keywords: tuple[str, ...] = ()
    exact: tuple[str, ...] = ()
    allow_cidrs: bool = False


ACL = 'ACL4SSR/ACL4SSR/master/Clash/Ruleset/'
BM = 'blackmatrix7/ios_rule_script/master/rule/Clash/'
VPS = 'VPSDance/ai-proxy-rules/main/rules/loon/'
# Each input is checked separately, before any duplicate lines are removed.
SOURCES = {
    'AI_Rules': (
        Source('elianokk/ruleset/main/Loon/AI%20Intl.lsr', 300,
               ('anthropic.com', 'claude.ai', 'chatgpt.com', 'gemini.google.com', 'grok.x.com',
                'githubcopilot.com', 'cursor.com', 'windsurf.com', 'openrouter.ai', 'huggingface.co'),
               allow_cidrs=True),
        Source(VPS + 'factory.list', 1, ('factory.ai',)),
        Source(VPS + 'kiro.list', 1, ('kiro.dev',)),
        Source(VPS + 'together-ai.list', 2, ('together.ai', 'together.xyz')),
    ),
    'Twitter': (Source(BM + 'Twitter/Twitter.list', 24, ('twitter.com', 'x.com', 'twimg.com', 't.co'),
                       ('twitter',), allow_cidrs=True),),
    'Claude': (Source(BM + 'Claude/Claude.list', 3, ('anthropic.com', 'claude.ai'),
                      exact=('cdn.usefathom.com',)),),
    'AI': (Source(ACL + 'AI.list', 40, ('anthropic.com', 'claude.ai', 'chatgpt.com', 'gemini.google.com'),
                  ('anthropic', 'antigravity', 'claude', 'openai')),),
    'OpenAi': (Source(ACL + 'OpenAi.list', 12, ('openai.com', 'chatgpt.com', 'oaistatic.com'), ('openai',)),),
}

# Shared hosts must not be swept into an entire service by an upstream suffix.
PROTECTED = {
    'google.com', 'googleapis.com', 'gstatic.com', 'googleusercontent.com', 'accounts.google.com',
    'storage.googleapis.com', 'github.com', 'api.github.com', 'githubusercontent.com',
    'raw.githubusercontent.com', 'github.io', 'gitlab.com', 'registry.npmjs.org', 'npmjs.org',
    'apple.com', 'microsoft.com', 'bing.com', 'azure.com', 'youtube.com', 'youtu.be', 'ytimg.com',
    'googlevideo.com', 'cloudflare.com', 'cloudfront.net', 'amazonaws.com', 'qq.com', 'baidu.com',
    'com.cn', 'co.uk', 'co.jp', 'com.au', 'pages.dev', 'vercel.app', 'local', 'localhost',
    'api.aws', 's3.amazonaws.com', 'windows.net', 'core.windows.net', 'blob.core.windows.net',
    'webpubsub.azure.com', 'azureedge.net', 'cloud.microsoft', 'clients.google.com',
    'clients6.google.com', 'usercontent.goog', 'google.dev', 'livekit.cloud',
}
# Validate the original entries first. These known upstream shortcuts would route
# unrelated names, payment requests and error reports through the AI group.
AI_REPLACEMENTS = {
    'DOMAIN-KEYWORD,claude': (),
    'DOMAIN-KEYWORD,anthropic': (),
    'DOMAIN-KEYWORD,antigravity': (),
    'DOMAIN-KEYWORD,openai': ('DOMAIN-SUFFIX,openai.azure.com',),
    'DOMAIN-SUFFIX,stripe.com': ('DOMAIN,js.stripe.com',),
    'DOMAIN-SUFFIX,sentry.io': ('DOMAIN,o207216.ingest.sentry.io', 'DOMAIN,o33249.ingest.sentry.io'),
}
TWITTER = ('twitter.com', 'x.com', 't.co', 'twimg.com')
# Let the original general rules decide these CDN endpoints even if AI Intl lists them.
PASS_THROUGH = {'apple-relay.cloudflare.com', 'apple-relay.fastly-edge.com'}
LABEL = r'[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?'
DOMAIN = re.compile(rf'(?:{LABEL}\.)+[a-z][a-z0-9-]{{0,61}}[a-z0-9]')


class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None  # Changing publisher requires reviewing the new source.


def fetch(source: Source) -> str:
    opener = build_opener(NoRedirect)
    for attempt in range(3):
        try:
            with opener.open(RAW + source.path, timeout=20) as response:
                if response.status != 200:
                    raise ValueError(f'HTTP {response.status}')
                data = response.read(MAX_BYTES + 1)
                if len(data) > MAX_BYTES or b'\x00' in data:
                    raise ValueError('oversized or binary response')
                length = response.getheader('Content-Length')
                if length is not None and len(data) != int(length):
                    raise HTTPException('truncated response')
                return data.decode('utf-8-sig')
        except HTTPError as exc:
            exc.close()
            if attempt == 2 or exc.code not in (408, 429, 500, 502, 503, 504):
                raise
        except (OSError, HTTPException):
            if attempt == 2:
                raise
        time.sleep(2 ** attempt)


def parse(text: str, source: Source, name: str) -> set[str]:
    rules = set()
    for number, raw in enumerate(text.splitlines(), 1):
        line = raw.strip()
        if not line or line.startswith(('#', ';', '//')):
            continue
        parts = line.split(',')
        valid = False
        if len(parts) == 2 and parts[0] in ('DOMAIN', 'DOMAIN-SUFFIX'):
            domain = parts[1].lower()
            if domain in PASS_THROUGH:
                continue
            valid = (len(domain) <= 253 and DOMAIN.fullmatch(domain) and domain not in PROTECTED
                     and not domain.endswith(('.cn', '.local', '.localhost'))
                     and (domain not in TWITTER or name == 'Twitter'))
            line = parts[0] + ',' + domain
        elif len(parts) == 2 and parts[0] == 'DOMAIN-KEYWORD':
            valid = parts[1] in source.keywords
        elif (source.allow_cidrs and len(parts) == 3 and parts[0] in ('IP-CIDR', 'IP-CIDR6')
              and parts[2] == 'no-resolve'):
            net = ip_network(parts[1], strict=True)
            valid = (net.is_global and not net.is_multicast and parts[1] == str(net)
                     and ((parts[0] == 'IP-CIDR' and net.version == 4 and net.prefixlen >= 16)
                          or (parts[0] == 'IP-CIDR6' and net.version == 6 and net.prefixlen >= 32)))
        if not valid:
            raise ValueError(f'unexpected or overly broad rule at line {number}')
        rules.add(line)
    if len(rules) < source.minimum:
        raise ValueError(f'only {len(rules)} distinct rules, need at least {source.minimum}')
    required = {f'DOMAIN-SUFFIX,{host}' for host in source.suffixes}
    required.update(f'DOMAIN,{host}' for host in source.exact)
    if required - rules:
        raise ValueError(f'missing required rules: {sorted(required - rules)}')
    if name != 'Twitter':
        rules = {item for rule in rules for item in AI_REPLACEMENTS.get(rule, (rule,))}
        if len(rules) < source.minimum:
            raise ValueError(f'only {len(rules)} distinct rules after filtering, need at least {source.minimum}')
    return rules


def render(name: str, previous: str, download) -> str:
    rules = set()
    header = ['# Personal/' + name + ' | Sources and licenses: Personal/rules/README.md']
    for source in SOURCES[name]:
        try:
            rules.update(parse(download(source), source, name))
        except (OSError, HTTPException, ValueError) as exc:
            raise ValueError(f'{source.path}: {exc}') from exc
        header.append('# ' + RAW + source.path)
    old = {line for line in previous.splitlines() if line and not line.startswith('#')}
    if old and any(rule.startswith('IP-CIDR') for rule in rules - old):
        raise ValueError(f'{name}: new IP ranges require review')
    if old and (len(old - rules) > max(1, len(old) // 5) or len(rules - old) > max(3, len(old) // 3)):
        raise ValueError(f'{name}: unusual change (+{len(rules - old)} -{len(old - rules)}), review upstream')
    # Stable ordering and no timestamps: a daily check is not a daily commit.
    return '\n'.join([*header, '', *sorted(rules), ''])


def sync(directory: Path = ROOT, download=fetch, *, check=False) -> list[str]:
    changes = {}
    for name in SOURCES:
        file = directory / (name + '.list')
        previous = file.read_text(encoding='utf-8') if file.exists() else ''
        content = render(name, previous, download)
        if content != previous:
            changes[file] = content
    # Do not touch any snapshot until the entire batch has passed validation.
    if changes and not check:
        directory.mkdir(parents=True, exist_ok=True)
        with tempfile.TemporaryDirectory(dir=directory) as tmp:
            for path, content in changes.items():
                (Path(tmp) / path.name).write_bytes(content.encode())
            for path in changes:
                (Path(tmp) / path.name).replace(path)
    return [f.name for f in changes]


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--check', action='store_true', help='Fetch and compare without writing files')
    args = parser.parse_args()
    try:
        changed = sync(check=args.check)
    except (ValueError, OSError) as error:
        sys.exit(f'Sync failed: {error}')
    print('Changed snapshots: ' + ', '.join(changed) if changed else 'All snapshots up to date')
