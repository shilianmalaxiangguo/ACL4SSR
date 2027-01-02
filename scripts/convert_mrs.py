"""Convert each final Mihomo ruleset once, using the existing source precedence."""
import subprocess
import sys
from pathlib import Path
from tempfile import TemporaryDirectory


def inputs(clash):
    # Later sources used to overwrite earlier conversions of the same name.
    sources = {}
    for folder, extension in [('Providers', 'yaml'), ('Providers/Ruleset', 'yaml'), ('Ruleset', 'list')]:
        for suffix in ('domain', 'ip'):
            for path in sorted((clash / folder).glob(f'*_{suffix}.{extension}')):
                if path.is_symlink() or not path.is_file() or not path.stat().st_size:
                    raise ValueError(f'Invalid MRS source: {path}')
                sources[path.stem + '.mrs'] = path
    return sources


def check_domains(mihomo, target, ruleset):
    # Read back the actual MRS. Partial-label wildcards in the historic AutoProxy
    # list have no lossless domain-MRS equivalent. Never broaden them to '*'.
    expected = set()
    skipped = 0
    for line in ruleset.read_text(encoding='utf-8').splitlines():
        if not line.startswith('DOMAIN-SUFFIX,'):
            continue
        domain = line.split(',', 1)[1].lower()
        if any('*' in label and label != '*' for label in domain.split('.')):
            skipped += 1
        else:
            expected.add('+.' + domain)
    restored = target.with_suffix('.txt')
    subprocess.run([mihomo, 'convert-ruleset', 'domain', 'mrs', target, restored],
                   check=True, timeout=30)
    actual = set(restored.read_text(encoding='utf-8').splitlines())
    if not expected or actual != expected:
        raise ValueError(f'{target.name}: MRS does not match domain rules')
    print(f'{target.name}: verified {len(actual)} domains, {skipped} partial wildcards unsupported')


def convert(mihomo, clash=Path('Clash')):
    sources = inputs(clash)
    destination = clash / 'mrs'
    missing = {p.name for p in destination.glob('*.mrs')} - sources.keys()
    if missing or not {'ProxyGFWlist_domain.mrs', 'UnBan_domain.mrs'} <= sources.keys():
        raise ValueError(f'Incomplete MRS input set. Review removed or renamed sources: {sorted(missing)}')

    # A failed converter must not pass by leaving a previous build in place.
    destination.mkdir(exist_ok=True)
    with TemporaryDirectory(dir=destination) as temporary:
        for name, source in sources.items():
            target = Path(temporary) / name
            kind = 'domain' if source.stem.endswith('_domain') else 'ipcidr'
            fmt = 'text' if source.suffix == '.list' else 'yaml'
            subprocess.run([mihomo, 'convert-ruleset', kind, fmt, source, target],
                           check=True, timeout=30)
            # Mihomo v1.19.36 writes a Zstandard frame for each MRS.
            if target.is_symlink() or not target.is_file() or target.stat().st_size <= 4:
                raise ValueError(f'Missing or empty MRS: {name}')
            with target.open('rb') as stream:
                if stream.read(4) != b'\x28\xb5\x2f\xfd':
                    raise ValueError(f'Invalid MRS header: {name}')
        for name in ('ProxyGFWlist', 'UnBan'):
            check_domains(mihomo, Path(temporary) / f'{name}_domain.mrs',
                          clash / 'Ruleset' / f'{name}.list')
        for name in sources:
            (Path(temporary) / name).replace(destination / name)
    print(f'Converted {len(sources)} distinct MRS files')
    return sorted(sources)


if __name__ == '__main__':
    names = convert(sys.argv[1])
    if len(sys.argv) > 2:
        Path(sys.argv[2]).write_text(''.join(f'{name}\n' for name in names), encoding='utf-8')
